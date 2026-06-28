"""
Email poller — lee una bandeja IMAP dedicada y crea solicitudes en cuarentena.

Se ejecuta como background task asyncio cada EMAIL_POLL_INTERVAL_SECONDS segundos.
Para desactivar en desarrollo: EMAIL_POLLING_ENABLED=false en .env
"""

import asyncio
import email
import imaplib
import logging
from email.header import decode_header
from email.utils import parseaddr

import httpx

from backend.config import get_settings

logger = logging.getLogger("email_poller")
settings = get_settings()

WEBHOOK_URL = "http://localhost:8000/webhook/email"


def _decode_header_value(value: str | bytes) -> str:
    if isinstance(value, bytes):
        decoded, charset = decode_header(value)[0]
        return decoded.decode(charset or "utf-8", errors="replace") if isinstance(decoded, bytes) else decoded
    parts = decode_header(value)
    result = []
    for part, charset in parts:
        if isinstance(part, bytes):
            result.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            result.append(part)
    return " ".join(result)


def _extraer_texto_plano(msg: email.message.Message) -> str:
    """Extrae texto/plain del mensaje (multipart o simple)."""
    if msg.is_multipart():
        for part in msg.walk():
            ct = part.get_content_type()
            disp = str(part.get("Content-Disposition", ""))
            if ct == "text/plain" and "attachment" not in disp:
                payload = part.get_payload(decode=True)
                charset = part.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="replace")
    else:
        payload = msg.get_payload(decode=True)
        charset = msg.get_content_charset() or "utf-8"
        if payload:
            return payload.decode(charset, errors="replace")
    return ""


def _poll_once():
    """Conecta al servidor IMAP, lee mensajes no vistos y los envía al webhook."""
    try:
        mail = imaplib.IMAP4_SSL(settings.email_imap_host, settings.email_imap_port)
        mail.login(settings.email_address, settings.email_password)
        mail.select("INBOX")

        _, data = mail.search(None, "UNSEEN")
        ids = data[0].split()
        logger.info(f"Email poller: {len(ids)} mensajes nuevos")

        for msg_id in ids:
            _, msg_data = mail.fetch(msg_id, "(RFC822)")
            raw = msg_data[0][1]
            msg = email.message_from_bytes(raw)

            asunto = _decode_header_value(msg.get("Subject", "Sin asunto"))
            from_raw = msg.get("From", "")
            nombre_real, email_origen = parseaddr(from_raw)
            nombre_real = _decode_header_value(nombre_real) if nombre_real else None
            cuerpo = _extraer_texto_plano(msg)

            payload = {
                "nombre_ciudadano": nombre_real,
                "email_origen": email_origen,
                "asunto": asunto,
                "cuerpo": cuerpo[:4000],  # límite razonable
            }

            resp = httpx.post(WEBHOOK_URL, json=payload, timeout=10)
            if resp.status_code == 201:
                logger.info(f"Email procesado: {email_origen} → solicitud {resp.json().get('id')}")
                # Marcar como leído
                mail.store(msg_id, "+FLAGS", "\\Seen")
            else:
                logger.warning(f"Webhook rechazó email {msg_id}: {resp.status_code}")

        mail.logout()
    except imaplib.IMAP4.error as e:
        logger.error(f"IMAP error: {e}")
    except Exception as e:
        logger.error(f"Email poller error inesperado: {e}")


async def run_poller():
    """Loop asyncio que ejecuta el poller periódicamente."""
    if not settings.email_polling_enabled:
        logger.info("Email poller desactivado (EMAIL_POLLING_ENABLED=false)")
        return

    logger.info(
        f"Email poller iniciado — intervalo: {settings.email_poll_interval_seconds}s "
        f"— cuenta: {settings.email_address}"
    )
    while True:
        _poll_once()
        await asyncio.sleep(settings.email_poll_interval_seconds)
