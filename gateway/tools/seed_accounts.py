"""Write the demo customer accounts (data/accounts.json) to Firestore `accounts/{accountId}`.

Safe to re-run: each document is overwritten with the file's contents. Writes ~10 small documents.

Usage (from gateway/, venv active, gcloud ADC logged in):
    python tools/seed_accounts.py            # show what would be written
    python tools/seed_accounts.py --write    # write to Firestore
    python tools/seed_accounts.py --write --gcloud-token
        # use the active gcloud account's token instead of application-default credentials
        # (e.g. CLOUDSDK_ACTIVE_CONFIG_NAME=echoops, so the machine-wide ADC stays untouched)
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from google.cloud import firestore
from google.oauth2.credentials import Credentials

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import settings  # noqa: E402

ACCOUNTS_FILE = Path(__file__).resolve().parents[2] / "data" / "accounts.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="actually write (default: dry run)")
    ap.add_argument("--gcloud-token", action="store_true", help="authenticate with `gcloud auth print-access-token`")
    args = ap.parse_args()

    accounts = json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
    print(f"{len(accounts)} accounts in {ACCOUNTS_FILE.name}, project {settings.project}")
    if not args.write:
        for a in accounts:
            print(f"  would write accounts/{a['accountId']}  {a['name']} ({a['plan']})")
        print("Dry run. Add --write to write them.")
        return

    creds = None
    if args.gcloud_token:
        gcloud = shutil.which("gcloud") or shutil.which("gcloud.cmd")
        token = subprocess.run([gcloud, "auth", "print-access-token"], capture_output=True, text=True,
                               check=True).stdout.strip()
        creds = Credentials(token=token)   # short-lived (1 h), plenty for one batch write
    db = firestore.Client(project=settings.project, credentials=creds)
    batch = db.batch()  # one atomic write for all documents
    for a in accounts:
        batch.set(db.collection("accounts").document(a["accountId"]), a)
    batch.commit()
    print(f"Wrote {len(accounts)} documents to accounts/.")


if __name__ == "__main__":
    main()
