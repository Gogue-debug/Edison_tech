"""
drive_save.py - Guarda correos clasificados en Google Drive y marca como leídos

Lee .tmp/emails_classified.json, crea archivos .txt en las carpetas
correctas de Drive según la prioridad, y marca cada correo como leído en Gmail.

Estructura en Drive:
  Correos Ayuntamiento/
    Alta Importancia/
    Importancia Media/
    Prioridad Baja/
"""

import json
import os
import re
import sys
from pathlib import Path
from datetime import datetime
from email.utils import parsedate_to_datetime

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaInMemoryUpload

sys.path.insert(0, str(Path(__file__).parent))
from telegram_notify import send_message, format_email_notification

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

TOKEN_PATH     = BASE_DIR / "token.json"
TMP_DIR        = BASE_DIR / ".tmp"
INPUT_PATH     = TMP_DIR / "emails_classified.json"
PROCESSED_PATH = TMP_DIR / "processed_ids.json"
HISTORY_PATH   = TMP_DIR / "emails_history.json"

MAX_HISTORY = 500

ROOT_FOLDER_NAME = "Correos Ayuntamiento"
PRIORITY_FOLDERS = {
    "ALTA": "Alta Importancia",
    "MEDIA": "Importancia Media",
    "BAJA": "Prioridad Baja",
}
PRIORITY_LABELS = {
    "ALTA": "ALTA",
    "MEDIA": "IMPORTANCIA MEDIA",
    "BAJA": "PRIORIDAD BAJA",
}


def load_credentials():
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return creds


def load_processed_ids() -> set:
    if PROCESSED_PATH.exists():
        return set(json.loads(PROCESSED_PATH.read_text(encoding="utf-8")))
    return set()


def save_processed_ids(ids: set):
    TMP_DIR.mkdir(exist_ok=True)
    PROCESSED_PATH.write_text(json.dumps(list(ids), ensure_ascii=False), encoding="utf-8")


def append_to_history(email: dict, folder_name: str):
    """Añade el correo procesado al historial persistente (más reciente primero)."""
    history = []
    if HISTORY_PATH.exists():
        history = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))

    entry = {
        "id":           email["id"],
        "subject":      email.get("subject", ""),
        "sender":       email.get("sender", ""),
        "date":         email.get("date", ""),
        "priority":     email.get("priority", "BAJA"),
        "summary":      email.get("summary", ""),
        "reason":       email.get("reason", ""),
        "folder":       folder_name,
        "link":         email.get("link", ""),
        "processed_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    history.insert(0, entry)
    history = history[:MAX_HISTORY]

    HISTORY_PATH.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")


def get_or_create_folder(drive_service, name: str, parent_id: str = None) -> str:
    """Devuelve el ID de una carpeta, creándola si no existe."""
    query = f"name='{name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
    if parent_id:
        query += f" and '{parent_id}' in parents"

    response = drive_service.files().list(
        q=query, fields="files(id, name)", spaces="drive"
    ).execute()

    files = response.get("files", [])
    if files:
        return files[0]["id"]

    metadata = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
    }
    if parent_id:
        metadata["parents"] = [parent_id]

    folder = drive_service.files().create(body=metadata, fields="id").execute()
    return folder["id"]


def sanitize_filename(text: str, max_len: int = 80) -> str:
    """Elimina caracteres inválidos para nombres de archivo en Drive."""
    text = re.sub(r'[\\/:*?"<>|]', "", text)
    text = re.sub(r'\s+', " ", text).strip()
    return text[:max_len]


def format_date(date_str: str) -> str:
    """Convierte una fecha de cabecera de correo a YYYY-MM-DD HH:MM."""
    try:
        dt = parsedate_to_datetime(date_str)
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return date_str


def build_file_content(email: dict) -> str:
    priority_label = PRIORITY_LABELS.get(email["priority"], email["priority"])
    date_formatted = format_date(email["date"])

    return f"""ASUNTO: {email['subject']}
REMITENTE: {email['sender']}
FECHA: {date_formatted}
PRIORIDAD: {priority_label}

========================================
RESUMEN
========================================
{email.get('summary', '')}

========================================
MOTIVO DE CLASIFICACIÓN
========================================
{email.get('reason', '')}

========================================
ENLACE AL CORREO ORIGINAL
========================================
{email['link']}
"""


def build_filename(email: dict) -> str:
    try:
        dt = parsedate_to_datetime(email["date"])
        date_prefix = dt.strftime("%Y-%m-%d")
    except Exception:
        date_prefix = datetime.now().strftime("%Y-%m-%d")

    subject_clean = sanitize_filename(email["subject"], 50)
    # Extraer solo el email del remitente si viene con nombre
    sender_raw = email["sender"]
    email_match = re.search(r"<(.+?)>", sender_raw)
    sender_short = email_match.group(1) if email_match else sanitize_filename(sender_raw, 30)

    return f"{date_prefix} {subject_clean} - {sender_short}.txt"


def mark_as_read(gmail_service, msg_id: str):
    gmail_service.users().messages().modify(
        userId="me",
        id=msg_id,
        body={"removeLabelIds": ["UNREAD"]},
    ).execute()


def save_to_drive():
    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"No se encontró {INPUT_PATH}. Ejecuta classify_email.py primero.")

    emails = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    if not emails:
        print("No hay correos que guardar.")
        return

    creds = load_credentials()
    drive_service = build("drive", "v3", credentials=creds)
    gmail_service = build("gmail", "v1", credentials=creds)

    processed_ids = load_processed_ids()

    # Obtener ID de carpeta raíz opcional desde .env
    parent_id = os.getenv("DRIVE_PARENT_FOLDER_ID") or None

    # Crear/encontrar estructura de carpetas
    print("Verificando estructura de carpetas en Drive...")
    root_id = get_or_create_folder(drive_service, ROOT_FOLDER_NAME, parent_id)
    folder_ids = {
        priority: get_or_create_folder(drive_service, folder_name, root_id)
        for priority, folder_name in PRIORITY_FOLDERS.items()
    }
    print(f"  Carpeta raíz: {ROOT_FOLDER_NAME}")
    for p, name in PRIORITY_FOLDERS.items():
        print(f"  {p}: {name}")

    counters = {"ALTA": 0, "MEDIA": 0, "BAJA": 0}

    for email in emails:
        msg_id = email["id"]
        if msg_id in processed_ids:
            print(f"  [saltado] {email['subject'][:50]}")
            continue

        priority = email.get("priority", "BAJA")
        folder_id = folder_ids.get(priority, folder_ids["BAJA"])
        filename = build_filename(email)
        content = build_file_content(email)

        # Subir archivo de texto a Drive
        media = MediaInMemoryUpload(
            content.encode("utf-8"),
            mimetype="text/plain",
            resumable=False,
        )
        drive_service.files().create(
            body={"name": filename, "parents": [folder_id]},
            media_body=media,
            fields="id",
        ).execute()

        # Marcar como leído en Gmail
        mark_as_read(gmail_service, msg_id)

        # Guardar en historial y notificar por Telegram
        folder_name = PRIORITY_FOLDERS.get(priority, "Prioridad Baja")
        append_to_history(email, folder_name)
        send_message(format_email_notification(email))

        processed_ids.add(msg_id)
        counters[priority] += 1
        print(f"  [{priority}] {filename}")

    save_processed_ids(processed_ids)

    total = sum(counters.values())
    print(f"\nGuardados en Drive: {total} correos")
    print(f"  Alta Importancia : {counters['ALTA']}")
    print(f"  Importancia Media: {counters['MEDIA']}")
    print(f"  Prioridad Baja   : {counters['BAJA']}")


if __name__ == "__main__":
    save_to_drive()
