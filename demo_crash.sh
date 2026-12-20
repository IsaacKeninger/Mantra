#!/usr/bin/env bash
set -a; source .env; set +a

ID=$(date +%s)   # fresh activity ID each run

counts() {
  aws sqs get-queue-attributes --queue-url "$SQS_QUEUE_URL" \
    --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible \
    --query 'Attributes' --output text \
    | awk '{print "  waiting:", $1, "| in flight:", $2}'
}

echo "1. Sending event $ID"
curl -s -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -d "{\"object_type\":\"activity\",\"object_id\":$ID,\"aspect_type\":\"create\",\"owner_id\":1,\"subscription_id\":1,\"event_time\":$ID}" >/dev/null

sleep 1
echo "2. Killing the worker mid-message (kill -9)"
pkill -9 -f mantra.worker

echo "3. Queue right after the kill:"
counts

echo "4. Waiting 65s for the visibility timeout..."
sleep 65

echo "5. Queue after the timeout (message should be waiting again):"
counts

echo "Now restart the worker: python -m mantra.worker"
echo "It should process activity $ID and delete it."
