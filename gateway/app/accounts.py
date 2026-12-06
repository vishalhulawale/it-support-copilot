"""Account lookup for the "Customer" column: plan, region, contact, last deploy, recent tickets.

Read-only. Accounts live in Firestore `accounts/{accountId}` (seeded from data/accounts.json by
gateway/tools/seed_accounts.py). One document read per account ID per call, cached per process.
"""

import logging
import time

from google.cloud import firestore

from .config import settings

log = logging.getLogger(__name__)

RECENT_TICKETS_SHOWN = 3
_FIELDS = ("accountId", "name", "plan", "region", "processor", "contact", "accountManager",
           "customerSince", "lastDeploy", "openTickets")


def account_view(doc: dict) -> dict:
    """The part of an account document the panel shows (newest tickets first)."""
    view = {k: doc.get(k) for k in _FIELDS}
    tickets = sorted(doc.get("recentTickets") or [], key=lambda t: t.get("date", ""), reverse=True)
    view["recentTickets"] = [{k: t.get(k) for k in ("id", "title", "severity", "status", "date")}
                             for t in tickets[:RECENT_TICKETS_SHOWN]]
    return view


class AccountDirectory:
    def __init__(self, db=None):
        self._db = db                       # created lazily: tests pass a fake
        self._cache: dict[str, dict] = {}

    def db(self):
        if self._db is None:
            self._db = firestore.AsyncClient(project=settings.project)
        return self._db

    async def lookup(self, account_id: str) -> tuple[dict | None, int]:
        """(account view or None if unknown, milliseconds taken)."""
        t0 = time.perf_counter()
        view = self._cache.get(account_id)
        if view is None:
            snap = await self.db().collection("accounts").document(account_id).get()
            view = account_view(snap.to_dict()) if snap.exists else None
            if view:
                self._cache[account_id] = view   # misses aren't cached, so a later seed shows up at once
        return view, int((time.perf_counter() - t0) * 1000)
