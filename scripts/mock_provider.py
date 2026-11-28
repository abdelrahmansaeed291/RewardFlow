import argparse
import hashlib
import hmac
import json
import os
import time
import urllib.request
import uuid
from datetime import UTC, datetime

parser = argparse.ArgumentParser(description="Send a signed RewardFlow provider event")
parser.add_argument("tracking_id")
parser.add_argument("offer_id", type=int)
parser.add_argument("milestone")
parser.add_argument("--event-id", default=None)
parser.add_argument("--url", default="http://localhost/api/webhooks/completion")
args = parser.parse_args()
secret = os.environ.get("WEBHOOK_SECRET")
if not secret:
    raise SystemExit("Set WEBHOOK_SECRET before running this script")
payload = {"event_id": args.event_id or f"evt_{uuid.uuid4().hex}", "tracking_id": args.tracking_id, "offer_id": args.offer_id, "milestone": args.milestone, "timestamp": datetime.now(UTC).isoformat()}
body = json.dumps(payload, separators=(",", ":")).encode()
timestamp = int(time.time())
signature = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
request = urllib.request.Request(args.url, data=body, headers={"Content-Type": "application/json", "X-RewardFlow-Timestamp": str(timestamp), "X-RewardFlow-Signature": signature})
with urllib.request.urlopen(request) as response:
    print(response.read().decode())

