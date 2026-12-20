import json, logging, signal, time, boto3
from mantra.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("worker")

sqs = boto3.client("sqs", region_name=settings.aws_region)

running = True


def _stop(signum, frame):
    global running
    logger.info("Shutdown Requested, finishing current message...")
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
                handle_message(json.loads(msg["Body"]))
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