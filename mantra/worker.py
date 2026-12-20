import json, logging, signal, time, boto3, random
from mantra.config import settings
from mantra import idempotency, activities
from mantra.strava import client as strava

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("worker")

sqs = boto3.client("sqs", region_name=settings.aws_region)

running = True


def _stop(signum, frame):
    global running
    logger.info("Shutdown requested (signal %s)", signum)
    running = False

signal.signal(signal.SIGINT, _stop)
signal.signal(signal.SIGTERM, _stop)

def handle_message(body: dict) -> None:
    activity_id = body["activity_id"]
    aspect = body["aspect_type"]
    logger.info("Processing activity %s (%s)", activity_id, aspect)

    if aspect == "delete":
        activities.delete_activity(activity_id)
        return

    try:
        data = strava.get_activity(activity_id)
    except strava.ActivityNotFound:
        logger.warning("Activity %s not found (deleted or privated), skipping", activity_id)
        return

    activities.save_activity(data)
    logger.info("Saved activity %s: %s (%s)", activity_id, data.get("name"), data.get("type"))


def backoff_seconds(attempt: int) -> int:
    "30s, 60s, 120s, 240s, capped at 15 mins. added a little wiggle room too."
    base = min(30 * 2 ** (attempt - 1), 900)
    return base + random.randint(0, 10)

def main() -> None:
    logger.info("Worker Started, polling %s", settings.sqs_queue_url)
    while running:
        resp = sqs.receive_message(
            QueueUrl=settings.sqs_queue_url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=20,
            AttributeNames=["ApproximateRecieveCount"]
        )

        for msg in resp.get("Messages", []):
            try:
                body = json.loads(msg["Body"])
                key = (body["activity_id"], body["aspect_type"], body["event_time"])

                state = idempotency.claim_event(*key)
                if state == "duplicate":
                    logger.info("Duplicate event %s, skipping", key)
                elif state == "in_progress":
                    attempt = int(msg.get("Attributes", {}).get("ApproximateReceiveCount", 1))
                    logger.info("Event %s in progress elsewhere, retrying later", key)
                    sqs.change_message_visibility(
                    QueueUrl=settings.sqs_queue_url,
                    ReceiptHandle=msg["ReceiptHandle"],
                    VisibilityTimeout=backoff_seconds(attempt),
                    )
                    continue
                else:
                    try:
                        handle_message(body)
                    except Exception:
                        idempotency.release_claim(*key)
                        raise
                    idempotency.mark_done(*key)
            except Exception:
                attempt = int(msg.get("Attributes", {}).get("ApproximateReceiveCount", 1))
                delay = backoff_seconds(attempt)
                logger.exception(
                    "Failed (attempt %s), retrying in %ss", attempt, delay
                )
                sqs.change_message_visibility(
                    QueueUrl=settings.sqs_queue_url,
                    ReceiptHandle=msg["ReceiptHandle"],
                    VisibilityTimeout=delay,
                )
                continue
            sqs.delete_message(
                QueueUrl=settings.sqs_queue_url,
                ReceiptHandle=msg["ReceiptHandle"],
            )
    logger.info("Worker Stopped")

if __name__ == "__main__":
    main()