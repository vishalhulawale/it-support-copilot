# Gateway container for Cloud Run (built by `gcloud run deploy --source gateway`).
FROM python:3.12-slim

# Don't write .pyc files; print logs immediately (Cloud Logging reads stdout).
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY pricing.yaml .

# Cloud Run tells the container which port to listen on via $PORT (8080 by default).
# No .env in the image: settings come from Cloud Run env vars; Google credentials from the service account.
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080} --ws-ping-interval 20
