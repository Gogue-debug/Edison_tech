"""
webhook_server.py — FastAPI para trigger manual del pipeline y webhooks externos

Endpoints:
  POST /pipeline/run   — trigger manual del clasificador de correos
  POST /gmail/push     — notificaciones Gmail Pub/Sub
  POST /whatsapp       — webhook de Twilio para el chatbot WhatsApp de 3dtone
  POST /anguila/chat        — chatbot web embebido en la página de Anguila
  POST /facturacion/analizar — agente de extracción de datos de facturas (PDF/imagen)

Uso desde cualquier dispositivo:
  curl -X POST http://<ip>:8000/pipeline/run \
       -H "X-Webhook-Token: tu_secreto"

Pensado para trigger manual o futuro Gmail Pub/Sub.
"""

import os
import sys
import threading
import logging
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")
sys.path.insert(0, str(BASE_DIR / "tools"))

from tools.run_pipeline import run as run_pipeline
from tools.chatbot_3dtone import handle_message, _extract_media
from tools.chatbot_anguila import handle_message as handle_anguila
from tools.chatbot_facturacion import analyze_invoice

log = logging.getLogger("webhook")

WEBHOOK_SECRET    = os.getenv("WEBHOOK_SECRET", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")

# Dominio(s) del sitio Anguila — ajustar cuando se conozca la URL real
ANGUILA_ORIGINS = os.getenv("ANGUILA_ORIGINS", "*").split(",")

app = FastAPI(title="EDISON TEK Webhook", docs_url=None, redoc_url=None)

# CORS para que el widget embebido en Anguila pueda llamar al endpoint
app.add_middleware(
    CORSMiddleware,
    allow_origins=ANGUILA_ORIGINS,
    allow_methods=["POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

_pipeline_lock = threading.Lock()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/pipeline/run")
def trigger_pipeline(x_webhook_token: str = Header(default="")):
    if WEBHOOK_SECRET and x_webhook_token != WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Token inválido")

    if not _pipeline_lock.acquire(blocking=False):
        return {"status": "already_running", "message": "El pipeline ya está en ejecución"}

    def _run():
        try:
            run_pipeline()
        except Exception as e:
            log.error(f"Error en pipeline: {e}")
        finally:
            _pipeline_lock.release()

    threading.Thread(target=_run, name="pipeline-trigger", daemon=True).start()
    return {"status": "started", "message": "Pipeline iniciado en background"}


@app.post("/gmail/push")
def gmail_push(token: str = Query(default="")):
    """
    Endpoint para notificaciones push de Gmail Pub/Sub.

    Google Cloud envía un POST con query param ?token=<WEBHOOK_SECRET>.
    Cuerpo JSON (no se usa directamente — el historyId se lee de disco):
      {"message": {"data": "<base64 de {emailAddress, historyId}>"}}

    El lock compartido evita ejecuciones paralelas con el scheduler o
    con el endpoint /pipeline/run.
    """
    if WEBHOOK_SECRET and token != WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Token inválido")

    if not _pipeline_lock.acquire(blocking=False):
        return {"status": "already_running", "message": "El pipeline ya está en ejecución"}

    def _run():
        try:
            run_pipeline()
        except Exception as e:
            log.error(f"Error en pipeline (Pub/Sub): {e}")
        finally:
            _pipeline_lock.release()

    threading.Thread(target=_run, name="pubsub-trigger", daemon=True).start()
    return {"status": "started", "message": "Pipeline iniciado por Gmail Pub/Sub"}


@app.post("/whatsapp", response_class=PlainTextResponse)
async def whatsapp_webhook(request: Request):
    """
    Webhook de Twilio para el chatbot WhatsApp de 3dtone.

    Twilio envía un POST con form data cuando el usuario manda un mensaje
    al número de WhatsApp. El servidor responde con TwiML XML.

    Configurar en Twilio Console:
      Messaging → Senders → número → "When a message comes in"
      URL: http://178.104.155.156/whatsapp  |  Method: POST
    """
    # Leer form data una sola vez (Twilio envía multipart/form-data)
    form_data = dict(await request.form())

    # Validar firma de Twilio si TWILIO_AUTH_TOKEN está configurado
    if TWILIO_AUTH_TOKEN:
        try:
            from twilio.request_validator import RequestValidator
            validator = RequestValidator(TWILIO_AUTH_TOKEN)
            signature = request.headers.get("X-Twilio-Signature", "")
            # Usar la URL tal como la ve Twilio (con host correcto)
            url = str(request.url)
            if not validator.validate(url, form_data, signature):
                log.warning("Firma Twilio inválida — petición rechazada")
                raise HTTPException(status_code=403, detail="Invalid Twilio signature")
        except ImportError:
            log.warning("twilio no instalado — saltando validación de firma")

    from_number = form_data.get("From", "")
    body        = form_data.get("Body", "").strip()
    media_url   = form_data.get("MediaUrl0", "")

    if not from_number:
        raise HTTPException(status_code=400, detail="Missing From field")

    # Si el usuario envió una imagen sin texto
    if not body and media_url:
        body = "[imagen recibida]"

    log.info(f"WhatsApp entrante — from={from_number} body={body[:60]}")

    try:
        response_text = handle_message(from_number, body)
    except Exception as e:
        log.error(f"Error en handle_message: {e}", exc_info=True)
        response_text = "Lo siento, ha ocurrido un error. Por favor inténtalo de nuevo."

    text_part, image_url = _extract_media(response_text)

    # Escapar caracteres especiales XML en el texto
    text_part = (text_part
                 .replace("&", "&amp;")
                 .replace("<", "&lt;")
                 .replace(">", "&gt;"))

    if image_url:
        twiml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Response><Message>'
            f'<Body>{text_part}</Body>'
            f'<Media>{image_url}</Media>'
            '</Message></Response>'
        )
    else:
        twiml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<Response><Message>{text_part}</Message></Response>'
        )

    return PlainTextResponse(content=twiml, media_type="application/xml")


# ---------------------------------------------------------------------------
# Anguila — chatbot web
# ---------------------------------------------------------------------------

class AnquilaChatRequest(BaseModel):
    session_id: str   # UUID generado por el widget en el navegador del visitante
    message: str      # Texto del mensaje del visitante


@app.post("/anguila/chat")
async def anguila_chat(payload: AnquilaChatRequest):
    """
    Endpoint REST para el chatbot web embebido en la página de Anguila.

    El widget JS del frontend envía:
      { "session_id": "<uuid>", "message": "<texto>" }

    El servidor responde:
      { "reply": "<texto de respuesta>" }

    La sesión se mantiene en memoria RAM — se pierde al reiniciar el servicio.

    Configurar ANGUILA_ORIGINS en .env con el dominio real de la web:
      ANGUILA_ORIGINS=https://anguila.es,https://www.anguila.es
    """
    if not payload.session_id or not payload.message:
        raise HTTPException(status_code=400, detail="session_id y message son obligatorios")

    log.info(f"[Anguila] session={payload.session_id[:8]}... msg={payload.message[:60]}")

    try:
        reply = handle_anguila(payload.session_id, payload.message)
    except Exception as e:
        log.error(f"Error en anguila_chat: {e}", exc_info=True)
        reply = "Lo siento, ha ocurrido un error. Por favor inténtalo de nuevo."

    return JSONResponse({"reply": reply})


# ---------------------------------------------------------------------------
# Facturación — agente de extracción de datos de facturas
# ---------------------------------------------------------------------------

@app.post("/facturacion/analizar")
async def facturacion_analizar(request: Request):
    """
    Endpoint multipart para el agente de facturación de Anguila.AI.

    El frontend envía:
      - file:    archivo de la factura (PDF, JPEG, PNG, WebP)
      - message: (opcional) texto del usuario

    El servidor responde:
      { "reply": "<html con tabla de datos>" }

    Stateless — sin sesiones. Cada petición es independiente.
    """
    form = await request.form()

    upload = form.get("file")
    if not upload:
        raise HTTPException(status_code=400, detail="No se ha enviado ningún archivo (campo 'file' requerido)")

    file_bytes  = await upload.read()
    media_type  = upload.content_type or "application/octet-stream"
    user_message = str(form.get("message", "")).strip()

    log.info(f"[Facturación] tipo={media_type} tamaño={len(file_bytes)/1024:.1f}KB")

    try:
        reply = analyze_invoice(file_bytes, media_type, user_message)
    except Exception as e:
        log.error(f"Error en facturacion_analizar: {e}", exc_info=True)
        reply = "Ha ocurrido un error al procesar el documento. Por favor inténtalo de nuevo."

    return JSONResponse({"reply": reply})
