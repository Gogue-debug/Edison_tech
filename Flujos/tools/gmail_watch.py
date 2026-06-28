"""
gmail_watch.py — Suscribe el buzón de Gmail a un topic de Google Cloud Pub/Sub

Gmail notifica en tiempo real cuando llega un correo nuevo al INBOX.
El watch expira a los 7 días — se renueva automáticamente desde main.py
cada 6 días vía APScheduler.

Variables requeridas en .env:
  GOOGLE_CLOUD_PROJECT_ID  — ID del proyecto en Google Cloud Console
  PUBSUB_TOPIC_NAME        — nombre del topic (ej: gmail-push-notifications)

Uso standalone:
    python tools/gmail_watch.py
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

TOKEN_PATH   = BASE_DIR / "token.json"
TMP_DIR      = BASE_DIR / ".tmp"
EXPIRY_PATH  = TMP_DIR / "watch_expiry.json"


def load_credentials() -> Credentials:
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return creds


def renew_watch() -> dict:
    """
    Activa (o renueva) el Gmail push watch hacia el topic de Pub/Sub.
    Guarda la fecha de expiración en .tmp/watch_expiry.json.
    Devuelve la respuesta de la API de Gmail.
    """
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT_ID", "").strip()
    topic_name = os.getenv("PUBSUB_TOPIC_NAME", "").strip()

    if not project_id:
        raise ValueError("GOOGLE_CLOUD_PROJECT_ID no está definida en .env")
    if not topic_name:
        raise ValueError("PUBSUB_TOPIC_NAME no está definida en .env")

    # Aceptar tanto nombre corto ("mi-topic") como ruta completa ("projects/.../topics/...")
    if topic_name.startswith("projects/"):
        full_topic = topic_name
    else:
        full_topic = f"projects/{project_id}/topics/{topic_name}"

    creds   = load_credentials()
    service = build("gmail", "v1", credentials=creds)

    response = service.users().watch(
        userId="me",
        body={
            "topicName": full_topic,
            "labelIds": ["INBOX"],
        },
    ).execute()

    # Guardar expiración para diagnóstico
    expiry_ms = int(response.get("expiration", 0))
    expiry_dt = datetime.fromtimestamp(expiry_ms / 1000, tz=timezone.utc).isoformat()

    TMP_DIR.mkdir(exist_ok=True)
    EXPIRY_PATH.write_text(
        json.dumps({"expiration_ms": expiry_ms, "expiration_utc": expiry_dt}, indent=2),
        encoding="utf-8",
    )

    print(f"Gmail watch activo. Topic: {full_topic}")
    print(f"Expira: {expiry_dt}")
    return response


def stop_watch():
    """Detiene el Gmail push watch (útil para limpiar al dar de baja el agente)."""
    creds   = load_credentials()
    service = build("gmail", "v1", credentials=creds)
    service.users().stop(userId="me").execute()
    print("Gmail watch detenido.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stop":
        stop_watch()
    else:
        renew_watch()
