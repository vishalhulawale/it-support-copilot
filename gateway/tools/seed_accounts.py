"""Write the demo customer accounts (data/accounts.json) to Firestore `accounts/{accountId}`.

Safe to re-run: each document is overwritten with the file's contents. Writes ~10 small documents.

Usage (from gateway/, venv active, gcloud ADC logged in):
    python tools/seed_accounts.py            # show what would be written
    python tools/seed_accounts.py --write    # write to Firestore
"""

import argparse
import json
import sys
from pathlib import Path

from google.cloud import firestore

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import settings  # noqa: E402

ACCOUNTS_FILE = Path(__file__).resolve().parents[2] / "data" / "accounts.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="actually write (default: dry run)")
    args = ap.parse_args()

    accounts = json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
    print(f"{len(accounts)} accounts in {ACCOUNTS_FILE.name}, project {settings.project}")
    if not args.write:
        for a in accounts:
            print(f"  would write accounts/{a['accountId']}  {a['name']} ({a['plan']})")
        print("Dry run. Add --write to write them.")
        return

    db = firestore.Client(project=settings.project)
    batch = db.batch()  # one atomic write for all documents
    for a in accounts:
        batch.set(db.collection("accounts").document(a["accountId"]), a)
    batch.commit()
    print(f"Wrote {len(accounts)} documents to accounts/.")


if __name__ == "__main__":
    main()
