import argparse
import concurrent.futures
import os
import subprocess

parser = argparse.ArgumentParser(description="Send the same event five times concurrently")
parser.add_argument("tracking_id")
parser.add_argument("offer_id")
parser.add_argument("milestone")
args = parser.parse_args()
event_id = "demo_duplicate_event"


def send(_: int) -> str:
    result = subprocess.run([os.sys.executable, "scripts/mock_provider.py", args.tracking_id, args.offer_id, args.milestone, "--event-id", event_id], capture_output=True, text=True)
    return result.stdout.strip() or result.stderr.strip()


with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    for output in pool.map(send, range(5)):
        print(output)
print("Inspect /api/admin/events and /api/wallet/transactions: one event/job and one credit are expected.")

