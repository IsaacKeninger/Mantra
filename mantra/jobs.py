import json

import boto3

from mantra.config import settings

_sqs = boto3.client("sqs", region_name=settings.aws_region)


def enqueue_activity_event(event: dict) -> None:
    message = {
        "activity_id": event["object_id"],
        "aspect_type": event["aspect_type"],
        "owner_id": event["owner_id"],
        "event_time": event["event_time"],
    }

    _sqs.send_message(
        QueueUrl=settings.sqs_queue_url,
        MessageBody=json.dumps(message)
    )