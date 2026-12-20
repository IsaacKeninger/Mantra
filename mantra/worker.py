import json, logging, signal, time, boto3
from mantra.config import settings
from mantra import idempotency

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
    logger.info("Processing activity %s (%s)", body["activity_id"], body["aspect_type"])
    time.sleep(2) # pretend to work for now
    logger.info("Done with activity %s", body["activity_id"])


def main() -> None:
    logger.info("Worker Started, polling %s", settings.sqs_queue_url)
    while running:
        resp = sqs.receive_message(
            QueueUrl=settings.sqs_queue_url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=20,
        )

        for msg in resp.get("Messages", []):
            try:
                body = json.loads(msg["Body"])
                key = (body["activity_id"], body["aspect_type"], body["event_time"])

                state = idempotency.claim_event(*key)
                if state == "duplicate":
                    logger.info("Duplicate event %s, skipping", key)
                elif state == "in_progress":
                    logger.info("Event %s in progress elsewhere, will retry", key)
                    continue  # leave the message for retry
                else:
                    handle_message(body)
                    idempotency.mark_done(*key)
            except Exception:
                logger.exception("Failed processing message, leaving it for retry")
                continue
            sqs.delete_message(
                QueueUrl=settings.sqs_queue_url,
                ReceiptHandle=msg["ReceiptHandle"],
            )
    logger.info("Worker Stopped")

if __name__ == "__main__":
    main()