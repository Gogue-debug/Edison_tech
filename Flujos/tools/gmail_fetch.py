"""
gmail_fetch.py — Obtiene solo los correos nuevos desde la última ejecución

Usa el historyId de Gmail para pedir únicamente los mensajes añadidos
desde la última vez que se ejecutó el pipeline. En la primera ejecución
guarda el historyId actual sin procesar nada (punto de partida limpio).

Salida: .tmp/emails_raw.json
"""

import base64
import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).parent.parent
TOKEN_PATH = BASE_DIR / "token.json"
TMP_DIR = BASE_DIR / ".tmp"
OUTPUT_PATH = TMP_DIR / "emails_raw.json"
HISTORY_PATH = TMP_DIR / "last_history_id.json"


def load_credentials():
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return creds


def load_history_id() -> str | None:
    if HISTORY_PATH.exists():
        return json.loads(HISTORY_PATH.read_text(encoding="utf-8")).get("historyId")
    return None


def save_history_id(history_id: str):
    TMP_DIR.mkdir(exist_ok=True)
    HISTORY_PATH.write_text(json.dumps({"historyId": history_id}), encoding="utf-8")


def decode_body(payload) -> str:
    if payload.get("mimeType") == "text/plain":
        data = payload.get("body", {}).get("data", "")
        if data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
    if payload.get("mimeType", "").startswith("multipart/"):
        for part in payload.get("parts", []):
            text = decode_body(part)
            if text:
                return text
    return ""


def extract_header(headers: list, name: str) -> str:
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def fetch_emails() -> list[dict]:
    creds = load_credentials()
    service = build("gmail", "v1", credentials=creds)

    # Obtener el historyId actual del buzón
    profile = service.users().getProfile(userId="me").execute()
    current_history_id = profile["historyId"]

    last_history_id = load_history_id()

    # Primera ejecución: guardar punto de partida y salir sin procesar nada
    if last_history_id is None:
        save_history_id(current_history_id)
        print("Primera ejecución: historyId guardado. A partir de ahora se procesarán solo correos nuevos.")
        TMP_DIR.mkdir(exist_ok=True)
        OUTPUT_PATH.write_text("[]", encoding="utf-8")
        return []

    # Pedir solo los cambios desde la última ejecución
    new_message_ids = set()
    page_token = None

    while True:
        kwargs = {
            "userId": "me",
            "startHistoryId": last_history_id,
            "historyTypes": ["messageAdded"],
            "labelId": "INBOX",
        }
        if page_token:
            kwargs["pageToken"] = page_token

        try:
            history_response = service.users().history().list(**kwargs).execute()
        except Exception as e:
            # historyId expirado (>30 días sin ejecutar) — reiniciar punto de partida
            if "404" in str(e) or "invalid" in str(e).lower():
                print("historyId expirado. Reiniciando punto de partida.")
                save_history_id(current_history_id)
                OUTPUT_PATH.write_text("[]", encoding="utf-8")
                return []
            raise

        for record in history_response.get("history", []):
            for added in record.get("messagesAdded", []):
                msg = added.get("message", {})
                labels = msg.get("labelIds", [])
                if "INBOX" in labels:
                    new_message_ids.add(msg["id"])

        page_token = history_response.get("nextPageToken")
        if not page_token:
            break

    # Actualizar historyId para la próxima ejecución
    save_history_id(current_history_id)

    if not new_message_ids:
        print("No hay correos nuevos desde la última ejecución.")
        OUTPUT_PATH.write_text("[]", encoding="utf-8")
        return []

    # Obtener detalle de cada mensaje nuevo
    emails = []
    for msg_id in new_message_ids:
        msg = service.users().messages().get(
            userId="me", id=msg_id, format="full"
        ).execute()

        headers = msg["payload"].get("headers", [])
        subject  = extract_header(headers, "Subject") or "(Sin asunto)"
        sender   = extract_header(headers, "From")    or "(Desconocido)"
        date_str = extract_header(headers, "Date")    or ""
        body     = decode_body(msg["payload"])[:3000].strip()

        emails.append({
            "id": msg_id,
            "subject": subject,
            "sender": sender,
            "date": date_str,
            "body": body,
            "link": f"https://mail.google.com/mail/u/0/#inbox/{msg_id}",
        })

    print(f"Correos nuevos: {len(emails)}")
    TMP_DIR.mkdir(exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(emails, ensure_ascii=False, indent=2), encoding="utf-8")
    return emails


if __name__ == "__main__":
    fetch_emails()
