"""Settings, read once from the repo-root .env (like Spring's application.properties)."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@dataclass(frozen=True)  # frozen = immutable, like a Java record
class Settings:
    project: str = os.environ.get("GCP_PROJECT_ID", "")
    # Spike A: chirp_3 + hi-IN is only served from the "us"/"eu" multi-regions.
    stt_location: str = os.environ.get("STT_LOCATION", "us")
    stt_model: str = "chirp_3"
    stt_languages: list[str] = field(default_factory=lambda: ["hi-IN", "en-IN"])
    sample_rate: int = 16000
    # Google closes a streaming session after ~5 min, so we roll over to a new one before that.
    stt_soft_restart_s: float = 240.0  # restart at the next final result after this age
    stt_hard_restart_s: float = 285.0  # restart no matter what after this age

    # Gemini (Vertex AI). gemini-3.5-flash is only served on the "global" endpoint here.
    vertex_location: str = os.environ.get("VERTEX_LOCATION", "global")
    # Measured 29 Nov: 3.5-flash p50 4.1 s with a 178 s outlier; 3.5-flash-lite p50 1.2 s, max 3.9 s.
    understand_model: str = os.environ.get("UNDERSTAND_MODEL", "gemini-3.5-flash-lite")
    card_model: str = os.environ.get("CARD_MODEL", "gemini-3.5-flash-lite")
    llm_timeout_s: float = 8.0  # give up on a single Gemini request after this (we retry/hedge)

    # Gemini Enterprise data store with the runbooks + past tickets
    ge_location: str = os.environ.get("GE_LOCATION", "global")
    data_store: str = os.environ.get("DATA_STORE_ID", "acme-kb")
    # Gemini Enterprise app (engine) whose assistant answers "Deep answer" requests (streamAssist).
    ge_app_id: str = os.environ.get("GE_APP_ID", "")
    # Bucket the data store imports from; approved call notes go to kb/calls/ there.
    kb_bucket: str = os.environ.get("SEED_BUCKET", "").removeprefix("gs://").strip("/")
    ticket_model: str = os.environ.get("TICKET_MODEL", "gemini-3.5-flash-lite")
    # Access key the extension must send (Cloud Run: injected from Secret Manager). Empty = no check (localhost).
    client_key: str = os.environ.get("CLIENT_KEY", "")


settings = Settings()
