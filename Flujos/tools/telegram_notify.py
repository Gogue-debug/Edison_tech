"""
telegram_notify.py — Utilidad para enviar mensajes a Telegram

Usado por drive_save.py para notificar cada correo clasificado.
Lee TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID del .env.
"""

import os
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"


def send_message(text: str, chat_id: str = None) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        return False

    try:
        resp = requests.post(
            TELEGRAM_API.format(token=token, method="sendMessage"),
            json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
            timeout=10,
        )
        return resp.ok
    except Exception:
        return False


def format_email_notification(email: dict) -> str:
    priority = email.get("priority", "BAJA")
    folder = {
        "ALTA":  "Alta Importancia",
        "MEDIA": "Importancia Media",
        "BAJA":  "Prioridad Baja",
    }.get(priority, priority)

    icon = {"ALTA": "🔴", "MEDIA": "🟡", "BAJA": "🟢"}.get(priority, "⚪")

    subject = email.get("subject", "(Sin asunto)")[:80]
    sender  = email.get("sender",  "(Desconocido)")[:60]
    summary = email.get("summary", "")[:200]
    link    = email.get("link", "")

    return (
        f"{icon} <b>Nuevo correo — {folder}</b>\n\n"
        f"<b>Asunto:</b> {subject}\n"
        f"<b>De:</b> {sender}\n\n"
        f"{summary}\n\n"
        f'<a href="{link}">Ver correo en Gmail</a>'
    )
