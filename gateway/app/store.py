"""Saving approved tickets. Called ONLY from the approve endpoint (engineer pressed Approve).

- Firestore (google-cloud-firestore 2.34.1, AsyncClient): `tickets/{ticketId}` and `calls/{callId}`.
  Firestore is a serverless document database: collections of JSON-like documents, no schema.
- Knowledge base: the call note goes to gs://<bucket>/kb/calls/<ticketId>-<customer>.txt and is
  imported (INCREMENTAL) into the acme-kb data store, so Gemini Enterprise can answer
  "what did we promise Metro Gadgets?" a few minutes later.
"""

import asyncio
import logging
import re
from datetime import datetime, timezone

from google.cloud import discoveryengine_v1 as de
from google.cloud import firestore, storage

from .actions import TicketDraft, call_notes_text, is_resolved
from .config import settings

log = logging.getLogger(__name__)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "customer"


def ticket_id_for(now: datetime) -> str:
    return f"SUP-{now:%m%d-%H%M%S}"


def ticket_doc(ticket: TicketDraft, call_id: str, ticket_id: str, kb_uri: str | None) -> dict:
    d = ticket.model_dump()
    d.update({
        "ticketId": ticket_id, "callId": call_id,
        "customerKey": slug(ticket.customer),   # for exact-match lookups by the agent
        "status": "resolved" if is_resolved(ticket.resolution) else "open",
        "approvedBy": "engineer",              # nothing reaches Firestore without approval
        "kbDoc": kb_uri,
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return d


class TicketStore:
    def __init__(self):
        self.db = firestore.AsyncClient(project=settings.project)
        self.gcs = storage.Client(project=settings.project)
        self.docs = de.DocumentServiceAsyncClient()

    async def save_approved(self, call_id: str, ticket: TicketDraft, call_record: dict) -> dict:
        now = datetime.now(timezone.utc)
        ticket_id = ticket_id_for(now)
        kb_uri = None
        if settings.kb_bucket:
            kb_uri = f"gs://{settings.kb_bucket}/kb/calls/{ticket_id}-{slug(ticket.customer)}.txt"
            text = call_notes_text(ticket_id, ticket.model_dump(), now.strftime("%Y-%m-%d %H:%M UTC"))
            # storage.Client is synchronous; to_thread runs it on a worker thread (like an @Async method)
            await asyncio.to_thread(self._upload, kb_uri, text)

        await self.db.collection("tickets").document(ticket_id).set(ticket_doc(ticket, call_id, ticket_id, kb_uri))
        await self.db.collection("calls").document(call_id).set(
            {**call_record, "ticketId": ticket_id, "customer": ticket.customer,
             "customerKey": slug(ticket.customer), "endedAt": firestore.SERVER_TIMESTAMP}, merge=True)

        if kb_uri:
            asyncio.create_task(self._import(kb_uri))  # indexing takes minutes; don't make the engineer wait
        return {"ticketId": ticket_id, "kbDoc": kb_uri}

    async def save_metrics(self, call_id: str, doc: dict) -> None:
        await self.db.collection("metrics").document(call_id).set(
            {**doc, "callId": call_id, "savedAt": firestore.SERVER_TIMESTAMP})

    def _upload(self, uri: str, text: str) -> None:
        bucket, path = uri[5:].split("/", 1)
        self.gcs.bucket(bucket).blob(path).upload_from_string(text, content_type="text/plain; charset=utf-8")

    async def _import(self, uri: str) -> None:
        try:
            parent = self.docs.branch_path(settings.project, settings.ge_location, settings.data_store,
                                           "default_branch")
            op = await self.docs.import_documents(request=de.ImportDocumentsRequest(
                parent=parent,
                gcs_source=de.GcsSource(input_uris=[uri], data_schema="content"),
                reconciliation_mode=de.ImportDocumentsRequest.ReconciliationMode.INCREMENTAL))
            result = await op.result()
            log.info("KB import of %s done: %s", uri, result.error_samples or "ok")
        except Exception:
            log.exception("KB import of %s failed", uri)
