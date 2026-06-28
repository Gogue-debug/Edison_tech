# Agente Clasificador de Correos — Ayuntamiento

## Descripción del agente

Este agente recibe correos de la bandeja de entrada de Gmail de un ayuntamiento, los clasifica por nivel de importancia usando Claude y guarda un resumen + enlace al correo original en carpetas de Google Drive organizadas por prioridad. Marca cada correo como leído tras procesarlo para evitar duplicados.

---

## Qué hace y cómo funciona

### Flujo completo

```
Gmail (UNREAD/INBOX)
        ↓
  [gmail_fetch]      →  lee hasta 50 correos no leídos
        ↓
  [classify_email]   →  Claude analiza y clasifica cada correo
        ↓
  [drive_save]       →  crea archivo .txt en Drive + marca leído en Gmail
        ↓
Google Drive: Correos Ayuntamiento / {Alta Importancia | Importancia Media | Prioridad Baja}
```

### Estructura de carpetas en Google Drive

```
Correos Ayuntamiento/
  Alta Importancia/      ← reformas, sanidad, empresas ya colaboradoras, urgencias legales
  Importancia Media/     ← consultas generales, peticiones de ciudadanos
  Prioridad Baja/        ← quejas menores, spam, empresas prospectando contratos
```

### Formato de cada archivo guardado en Drive

```
ASUNTO: <asunto del correo>
REMITENTE: <nombre> <email>
FECHA: YYYY-MM-DD HH:MM
PRIORIDAD: ALTA / IMPORTANCIA MEDIA / PRIORIDAD BAJA

========================================
RESUMEN
========================================
<Resumen en español de 3-5 frases generado por Claude>

========================================
MOTIVO DE CLASIFICACIÓN
========================================
<Una frase explicando por qué tiene esa prioridad>

========================================
ENLACE AL CORREO ORIGINAL
========================================
https://mail.google.com/mail/u/0/#inbox/<messageId>
```

### Anti-duplicados

Los IDs de mensajes procesados se guardan en `.tmp/processed_ids.json`. En cada ejecución se saltan automáticamente.

---

## Credenciales y configuración necesaria

| Variable / Archivo | Descripción |
|---|---|
| `ANTHROPIC_API_KEY` | API key de Anthropic (en `.env`) |
| `credentials.json` | OAuth2 client secrets descargado de Google Cloud Console |
| `token.json` | Generado automáticamente por `auth_setup.py` (una sola vez) |
| Gmail API | Debe estar activada en el proyecto de Google Cloud Console |
| Drive API | Debe estar activada en el proyecto de Google Cloud Console |

**Scopes OAuth2 requeridos:**
- `https://www.googleapis.com/auth/gmail.modify`
- `https://www.googleapis.com/auth/drive.file`

---

## System Prompt del agente

```
Eres un asistente especializado en gestión municipal.
Clasificas correos electrónicos recibidos por un ayuntamiento según su nivel de importancia.

CRITERIOS DE CLASIFICACIÓN:

ALTA importancia:
- Solicitudes de licencias de obras, reformas o trámites urbanísticos significativos
- Trámites administrativos de alta relevancia para el ciudadano (herencias, empadronamiento urgente, etc.)
- Cualquier asunto relacionado con sanidad, salud o servicios médicos municipales
- Comunicaciones de empresas o entidades que YA trabajan con el ayuntamiento (proveedores, contratistas actuales)
- Urgencias ciudadanas o situaciones que requieren respuesta inmediata
- Asuntos legales, judiciales o requerimientos de otras administraciones

MEDIA importancia:
- Consultas generales de ciudadanos sobre servicios municipales
- Peticiones de información sobre trámites no urgentes
- Sugerencias o propuestas de mejora fundamentadas
- Solicitudes de citas o reuniones sobre asuntos de interés moderado
- Reclamaciones formales que requieren seguimiento

BAJA importancia:
- Quejas menores o comentarios de escasa relevancia operativa
- Peticiones de información de baja prioridad
- Empresas o particulares que se presentan por primera vez buscando contratos o colaboraciones comerciales con el ayuntamiento
- Correos promocionales, ofertas de servicios no solicitados
- Newsletters o suscripciones
- Spam o correos irrelevantes

Responde ÚNICAMENTE con un JSON válido con esta estructura exacta:
{
  "priority": "ALTA" | "MEDIA" | "BAJA",
  "summary": "Resumen en español de 3-5 frases del contenido y propósito del correo",
  "reason": "Una frase explicando por qué tiene esta prioridad"
}

No incluyas texto fuera del JSON.
```

---

## Scripts de Python

### Estructura de archivos

```
proyecto/
  .env
  token.json              ← generado por auth_setup.py
  credentials.json        ← descargado de Google Cloud Console
  tools/
    auth_setup.py
    gmail_fetch.py
    classify_email.py
    drive_save.py
    run_pipeline.py
  .tmp/
    emails_raw.json        ← intermedio
    emails_classified.json ← intermedio
    processed_ids.json     ← persistente (anti-duplicados)
```

### `.env`

```env
ANTHROPIC_API_KEY=sk-ant-XXXXXXXXXXXXXXXXXXXXXXXX

# Opcional: ID de carpeta de Drive donde crear "Correos Ayuntamiento"
# Dejar vacío = raíz de Mi unidad
DRIVE_PARENT_FOLDER_ID=
```

### `requirements.txt`

```
requests>=2.31.0
google-api-python-client>=2.100.0
google-auth-httplib2>=0.1.1
google-auth-oauthlib>=1.1.0
anthropic>=0.25.0
python-dotenv>=1.0.0
```

---

### `tools/auth_setup.py`

```python
"""
auth_setup.py — Configuración OAuth2 (ejecutar una sola vez)

Abre el navegador para autorizar acceso a Gmail y Google Drive.
Guarda el token en token.json para uso posterior.

Uso:
    python tools/auth_setup.py
"""

import os
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/drive.file",
]

BASE_DIR = Path(__file__).parent.parent
CREDENTIALS_PATH = BASE_DIR / "credentials.json"
TOKEN_PATH = BASE_DIR / "token.json"


def main():
    if not CREDENTIALS_PATH.exists():
        print(f"ERROR: No se encontró credentials.json en {CREDENTIALS_PATH}")
        print("Descárgalo desde Google Cloud Console y colócalo en la raíz del proyecto.")
        return

    print("Iniciando flujo de autorización OAuth2...")
    print("Scopes solicitados:")
    for s in SCOPES:
        print(f"  - {s}")
    print()

    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
    creds = flow.run_local_server(port=0)

    TOKEN_PATH.write_text(creds.to_json())
    print(f"\nToken guardado en: {TOKEN_PATH}")
    print("Autorización completada. Ya puedes ejecutar run_pipeline.py")


if __name__ == "__main__":
    main()
```

---

### `tools/gmail_fetch.py`

```python
"""
gmail_fetch.py — Obtiene correos no leídos de Gmail

Lee la bandeja de entrada (UNREAD + INBOX), extrae asunto, remitente,
fecha, cuerpo y enlace de cada mensaje. Salta los ya procesados.

Salida: .tmp/emails_raw.json
"""

import base64
import json
import re
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).parent.parent
TOKEN_PATH = BASE_DIR / "token.json"
TMP_DIR = BASE_DIR / ".tmp"
OUTPUT_PATH = TMP_DIR / "emails_raw.json"
PROCESSED_PATH = TMP_DIR / "processed_ids.json"

MAX_RESULTS = 50


def load_credentials():
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json())
    return creds


def load_processed_ids() -> set:
    if PROCESSED_PATH.exists():
        return set(json.loads(PROCESSED_PATH.read_text()))
    return set()


def decode_body(payload) -> str:
    """Extrae el cuerpo en texto plano del payload MIME."""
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
    processed_ids = load_processed_ids()

    response = service.users().messages().list(
        userId="me",
        labelIds=["INBOX", "UNREAD"],
        maxResults=MAX_RESULTS,
    ).execute()

    messages = response.get("messages", [])
    if not messages:
        print("No hay correos nuevos no leídos.")
        return []

    emails = []
    for msg_ref in messages:
        msg_id = msg_ref["id"]
        if msg_id in processed_ids:
            continue

        msg = service.users().messages().get(
            userId="me", id=msg_id, format="full"
        ).execute()

        headers = msg["payload"].get("headers", [])
        subject = extract_header(headers, "Subject") or "(Sin asunto)"
        sender  = extract_header(headers, "From")    or "(Desconocido)"
        date_str = extract_header(headers, "Date")   or ""

        body = decode_body(msg["payload"])[:3000].strip()
        gmail_link = f"https://mail.google.com/mail/u/0/#inbox/{msg_id}"

        emails.append({
            "id": msg_id,
            "subject": subject,
            "sender": sender,
            "date": date_str,
            "body": body,
            "link": gmail_link,
        })

    print(f"Correos obtenidos: {len(emails)}")
    TMP_DIR.mkdir(exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(emails, ensure_ascii=False, indent=2))
    return emails


if __name__ == "__main__":
    fetch_emails()
```

---

### `tools/classify_email.py`

```python
"""
classify_email.py — Clasifica correos por prioridad usando Claude

Lee .tmp/emails_raw.json, llama a la API de Anthropic para clasificar
cada correo y escribe el resultado en .tmp/emails_classified.json.

Prioridades:
  ALTA   — trámites importantes, sanidad, empresas colaboradoras
  MEDIA  — peticiones menores, consultas generales
  BAJA   — quejas menores, spam, empresas buscando contratos nuevos
"""

import json
import os
from pathlib import Path

import anthropic
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

TMP_DIR   = BASE_DIR / ".tmp"
INPUT_PATH  = TMP_DIR / "emails_raw.json"
OUTPUT_PATH = TMP_DIR / "emails_classified.json"

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """Eres un asistente especializado en gestión municipal.
Clasificas correos electrónicos recibidos por un ayuntamiento según su nivel de importancia.

CRITERIOS DE CLASIFICACIÓN:

ALTA importancia:
- Solicitudes de licencias de obras, reformas o trámites urbanísticos significativos
- Trámites administrativos de alta relevancia para el ciudadano (herencias, empadronamiento urgente, etc.)
- Cualquier asunto relacionado con sanidad, salud o servicios médicos municipales
- Comunicaciones de empresas o entidades que YA trabajan con el ayuntamiento (proveedores, contratistas actuales)
- Urgencias ciudadanas o situaciones que requieren respuesta inmediata
- Asuntos legales, judiciales o requerimientos de otras administraciones

MEDIA importancia:
- Consultas generales de ciudadanos sobre servicios municipales
- Peticiones de información sobre trámites no urgentes
- Sugerencias o propuestas de mejora fundamentadas
- Solicitudes de citas o reuniones sobre asuntos de interés moderado
- Reclamaciones formales que requieren seguimiento

BAJA importancia:
- Quejas menores o comentarios de escasa relevancia operativa
- Peticiones de información de baja prioridad
- Empresas o particulares que se presentan por primera vez buscando contratos o colaboraciones comerciales con el ayuntamiento
- Correos promocionales, ofertas de servicios no solicitados
- Newsletters o suscripciones
- Spam o correos irrelevantes

Responde ÚNICAMENTE con un JSON válido con esta estructura exacta:
{
  "priority": "ALTA" | "MEDIA" | "BAJA",
  "summary": "Resumen en español de 3-5 frases del contenido y propósito del correo",
  "reason": "Una frase explicando por qué tiene esta prioridad"
}

No incluyas texto fuera del JSON."""


def classify_email(client: anthropic.Anthropic, email: dict) -> dict:
    user_content = f"""Clasifica este correo recibido por el ayuntamiento:

ASUNTO: {email['subject']}
REMITENTE: {email['sender']}
FECHA: {email['date']}

CUERPO:
{email['body'] or '(Sin cuerpo)'}"""

    message = client.messages.create(
        model=MODEL,
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    raw = message.content[0].text.strip()
    start = raw.find("{")
    end   = raw.rfind("}") + 1
    return json.loads(raw[start:end])


def classify_all():
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY no está definida en .env")

    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"No se encontró {INPUT_PATH}. Ejecuta gmail_fetch.py primero.")

    emails = json.loads(INPUT_PATH.read_text())
    if not emails:
        print("No hay correos que clasificar.")
        return []

    client  = anthropic.Anthropic(api_key=api_key)
    results = []

    for i, email in enumerate(emails, 1):
        print(f"Clasificando {i}/{len(emails)}: {email['subject'][:60]}...")
        classification = classify_email(client, email)
        results.append({**email, **classification})
        print(f"  → {classification['priority']}: {classification['reason']}")

    TMP_DIR.mkdir(exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print(f"\nClasificación completada. Resultado en {OUTPUT_PATH}")
    return results


if __name__ == "__main__":
    classify_all()
```

---

### `tools/drive_save.py`

```python
"""
drive_save.py — Guarda correos clasificados en Google Drive y marca como leídos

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
from pathlib import Path
from datetime import datetime
from email.utils import parsedate_to_datetime

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaInMemoryUpload

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

TOKEN_PATH     = BASE_DIR / "token.json"
TMP_DIR        = BASE_DIR / ".tmp"
INPUT_PATH     = TMP_DIR / "emails_classified.json"
PROCESSED_PATH = TMP_DIR / "processed_ids.json"

ROOT_FOLDER_NAME = "Correos Ayuntamiento"
PRIORITY_FOLDERS = {
    "ALTA":  "Alta Importancia",
    "MEDIA": "Importancia Media",
    "BAJA":  "Prioridad Baja",
}
PRIORITY_LABELS = {
    "ALTA":  "ALTA",
    "MEDIA": "IMPORTANCIA MEDIA",
    "BAJA":  "PRIORIDAD BAJA",
}


def load_credentials():
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json())
    return creds


def load_processed_ids() -> set:
    if PROCESSED_PATH.exists():
        return set(json.loads(PROCESSED_PATH.read_text()))
    return set()


def save_processed_ids(ids: set):
    TMP_DIR.mkdir(exist_ok=True)
    PROCESSED_PATH.write_text(json.dumps(list(ids), ensure_ascii=False))


def get_or_create_folder(drive_service, name: str, parent_id: str = None) -> str:
    """Devuelve el ID de una carpeta existente o la crea."""
    query = f"name='{name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
    if parent_id:
        query += f" and '{parent_id}' in parents"

    response = drive_service.files().list(
        q=query, fields="files(id, name)", spaces="drive"
    ).execute()

    files = response.get("files", [])
    if files:
        return files[0]["id"]

    metadata = {"name": name, "mimeType": "application/vnd.google-apps.folder"}
    if parent_id:
        metadata["parents"] = [parent_id]

    folder = drive_service.files().create(body=metadata, fields="id").execute()
    return folder["id"]


def sanitize_filename(text: str, max_len: int = 80) -> str:
    text = re.sub(r'[\\/:*?"<>|]', "", text)
    text = re.sub(r'\s+', " ", text).strip()
    return text[:max_len]


def format_date(date_str: str) -> str:
    try:
        return parsedate_to_datetime(date_str).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return date_str


def build_file_content(email: dict) -> str:
    priority_label = PRIORITY_LABELS.get(email["priority"], email["priority"])
    return f"""ASUNTO: {email['subject']}
REMITENTE: {email['sender']}
FECHA: {format_date(email['date'])}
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
        date_prefix = parsedate_to_datetime(email["date"]).strftime("%Y-%m-%d")
    except Exception:
        date_prefix = datetime.now().strftime("%Y-%m-%d")

    subject_clean = sanitize_filename(email["subject"], 50)
    email_match   = re.search(r"<(.+?)>", email["sender"])
    sender_short  = email_match.group(1) if email_match else sanitize_filename(email["sender"], 30)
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

    emails = json.loads(INPUT_PATH.read_text())
    if not emails:
        print("No hay correos que guardar.")
        return

    creds         = load_credentials()
    drive_service = build("drive", "v3", credentials=creds)
    gmail_service = build("gmail", "v1", credentials=creds)
    processed_ids = load_processed_ids()

    parent_id = os.getenv("DRIVE_PARENT_FOLDER_ID") or None

    print("Verificando estructura de carpetas en Drive...")
    root_id    = get_or_create_folder(drive_service, ROOT_FOLDER_NAME, parent_id)
    folder_ids = {
        priority: get_or_create_folder(drive_service, folder_name, root_id)
        for priority, folder_name in PRIORITY_FOLDERS.items()
    }

    counters = {"ALTA": 0, "MEDIA": 0, "BAJA": 0}

    for email in emails:
        msg_id = email["id"]
        if msg_id in processed_ids:
            continue

        priority  = email.get("priority", "BAJA")
        folder_id = folder_ids.get(priority, folder_ids["BAJA"])
        filename  = build_filename(email)
        content   = build_file_content(email)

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

        mark_as_read(gmail_service, msg_id)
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
```

---

### `tools/run_pipeline.py`

```python
"""
run_pipeline.py — Orquestador del flujo clasificador de correos

Ejecuta las tres etapas en secuencia:
  1. gmail_fetch    → obtiene correos no leídos
  2. classify_email → clasifica con Claude
  3. drive_save     → guarda en Drive y marca como leídos

Uso:
    python tools/run_pipeline.py
"""

import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from gmail_fetch    import fetch_emails
from classify_email import classify_all
from drive_save     import save_to_drive


def run():
    print("=" * 50)
    print("CLASIFICADOR DE CORREOS — AYUNTAMIENTO")
    print("=" * 50)

    print("\n[1/3] Obteniendo correos de Gmail...")
    try:
        emails = fetch_emails()
    except Exception as e:
        print(f"ERROR en gmail_fetch: {e}")
        traceback.print_exc()
        sys.exit(1)

    if not emails:
        print("\nNo hay correos nuevos. Pipeline finalizado.")
        return

    print(f"\n[2/3] Clasificando {len(emails)} correos con Claude...")
    try:
        classify_all()
    except Exception as e:
        print(f"ERROR en classify_email: {e}")
        traceback.print_exc()
        sys.exit(1)

    print("\n[3/3] Guardando en Google Drive...")
    try:
        save_to_drive()
    except Exception as e:
        print(f"ERROR en drive_save: {e}")
        traceback.print_exc()
        sys.exit(1)

    print("\n" + "=" * 50)
    print("Pipeline completado con éxito.")
    print("=" * 50)


if __name__ == "__main__":
    run()
```

---

## Instrucciones de despliegue para el agente

Cuando recibas este documento, ejecuta los siguientes pasos en orden:

### 1. Crear estructura de directorios

```bash
mkdir -p tools .tmp
```

### 2. Crear todos los archivos

Copia cada bloque de código de este documento en su archivo correspondiente tal como se indica en el nombre de sección (`tools/auth_setup.py`, `tools/gmail_fetch.py`, etc.).

### 3. Crear `.env`

```env
ANTHROPIC_API_KEY=sk-ant-XXXXXXXXXXXXXXXXXXXXXXXX
DRIVE_PARENT_FOLDER_ID=
```

### 4. Instalar dependencias

```bash
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib anthropic python-dotenv
```

### 5. Colocar `credentials.json`

Descarga el archivo OAuth2 client secrets desde Google Cloud Console (APIs & Services → Credentials → OAuth 2.0 Client ID → Descargar JSON) y colócalo en la raíz del proyecto como `credentials.json`.

Asegúrate de que en ese proyecto de Google Cloud estén activadas:
- **Gmail API**
- **Google Drive API**

### 6. Autorización OAuth2 (una sola vez)

```bash
python tools/auth_setup.py
```

Abrirá el navegador. Acepta los permisos solicitados. Se creará `token.json` automáticamente.

### 7. Ejecutar el pipeline

```bash
python tools/run_pipeline.py
```

---

## Manejo de errores comunes

| Error | Causa | Solución |
|---|---|---|
| `token.json not found` | No se ejecutó `auth_setup.py` | `python tools/auth_setup.py` |
| `invalid_grant` | Token expirado o revocado | Borrar `token.json` y re-ejecutar `auth_setup.py` |
| `ANTHROPIC_API_KEY no definida` | Falta en `.env` | Añadir la key en `.env` |
| `credentials.json not found` | No está en la raíz | Descargarlo de Google Cloud Console |
| `403 insufficient permissions` | Scopes insuficientes | Borrar `token.json` y re-ejecutar `auth_setup.py` |
| Gmail/Drive API not enabled | APIs no activadas | Activar en console.cloud.google.com |
