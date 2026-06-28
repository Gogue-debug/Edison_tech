"""
Webhook endpoints — normaliza los 4 canales de entrada y los inserta
en la tabla solicitudes_cuarentena con estado=PENDIENTE.

Canales:
  POST /webhook/web        — formulario sede electrónica
  POST /webhook/whatsapp   — Meta WhatsApp Business API
  POST /webhook/voz        — transcripción STT externa (ej. Whisper)
  POST /webhook/email      — usado internamente por el email_poller
"""

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import CanalEnum, SolicitudCuarentena

router = APIRouter(prefix="/webhook", tags=["webhooks"])


# ---------------------------------------------------------------------------
# Pydantic schemas — una por canal
# ---------------------------------------------------------------------------

class WebhookWeb(BaseModel):
    nombre: str
    dni: Optional[str] = None
    tramite: str
    descripcion: str
    email: Optional[str] = None
    telefono: Optional[str] = None


class WebhookWhatsApp(BaseModel):
    """Payload simplificado de la Meta Cloud API (campo 'entry')."""
    entry: list[dict[str, Any]]


class WebhookVoz(BaseModel):
    """Recibe la transcripción ya procesada por un STT externo."""
    transcripcion: str
    nombre: Optional[str] = None
    dni: Optional[str] = None
    tramite: Optional[str] = None
    metadata: Optional[dict] = None


class WebhookEmailInternal(BaseModel):
    """Enviado internamente por el email_poller."""
    nombre_ciudadano: Optional[str] = None
    email_origen: str
    asunto: str
    cuerpo: str
    datos_extra: Optional[dict] = None


# ---------------------------------------------------------------------------
# Helper — persiste en cuarentena
# ---------------------------------------------------------------------------

def _crear_solicitud(
    db: Session,
    canal: CanalEnum,
    nombre: Optional[str],
    dni: Optional[str],
    tramite: Optional[str],
    descripcion: str,
    datos_json: Optional[dict] = None,
) -> SolicitudCuarentena:
    sol = SolicitudCuarentena(
        canal=canal,
        nombre_ciudadano=nombre,
        dni=dni,
        tramite=tramite,
        descripcion_raw=descripcion,
        datos_json=datos_json or {},
    )
    db.add(sol)
    db.commit()
    db.refresh(sol)
    return sol


# ---------------------------------------------------------------------------
# Canal WEB
# ---------------------------------------------------------------------------

@router.post("/web", status_code=201, summary="Entrada canal Web")
def webhook_web(payload: WebhookWeb, db: Session = Depends(get_db)):
    sol = _crear_solicitud(
        db,
        canal=CanalEnum.web,
        nombre=payload.nombre,
        dni=payload.dni,
        tramite=payload.tramite,
        descripcion=payload.descripcion,
        datos_json={"email": payload.email, "telefono": payload.telefono},
    )
    return {"id": sol.id, "estado": sol.estado, "canal": sol.canal}


# ---------------------------------------------------------------------------
# Canal WHATSAPP
# ---------------------------------------------------------------------------

def _extraer_whatsapp(entry: list[dict]) -> dict:
    """Extrae nombre, teléfono y texto del payload de Meta Cloud API."""
    try:
        change = entry[0]["changes"][0]["value"]
        msg = change["messages"][0]
        contact = change.get("contacts", [{}])[0]
        return {
            "nombre": contact.get("profile", {}).get("name"),
            "telefono": msg.get("from"),
            "texto": msg.get("text", {}).get("body", ""),
            "wa_id": msg.get("id"),
        }
    except (KeyError, IndexError):
        return {"nombre": None, "telefono": None, "texto": str(entry), "wa_id": None}


@router.post("/whatsapp", status_code=201, summary="Entrada canal WhatsApp")
def webhook_whatsapp(payload: WebhookWhatsApp, db: Session = Depends(get_db)):
    datos = _extraer_whatsapp(payload.entry)
    if not datos["texto"]:
        return {"detail": "no_message"}

    sol = _crear_solicitud(
        db,
        canal=CanalEnum.whatsapp,
        nombre=datos["nombre"],
        dni=None,
        tramite=None,   # el funcionario lo clasifica en cuarentena
        descripcion=datos["texto"],
        datos_json={"telefono": datos["telefono"], "wa_id": datos["wa_id"]},
    )
    return {"id": sol.id, "estado": sol.estado, "canal": sol.canal}


# Verificación GET requerida por Meta
@router.get("/whatsapp", summary="Verificación Meta webhook")
def verificar_whatsapp(
    hub_mode: str | None = None,
    hub_verify_token: str | None = None,
    hub_challenge: str | None = None,
):
    # En producción comprobar hub_verify_token contra un secreto
    if hub_mode == "subscribe" and hub_challenge:
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Token incorrecto")


# ---------------------------------------------------------------------------
# Canal VOZ
# ---------------------------------------------------------------------------

@router.post("/voz", status_code=201, summary="Entrada canal Voz (STT)")
def webhook_voz(payload: WebhookVoz, db: Session = Depends(get_db)):
    sol = _crear_solicitud(
        db,
        canal=CanalEnum.voz,
        nombre=payload.nombre,
        dni=payload.dni,
        tramite=payload.tramite,
        descripcion=payload.transcripcion,
        datos_json=payload.metadata or {},
    )
    return {"id": sol.id, "estado": sol.estado, "canal": sol.canal}


# ---------------------------------------------------------------------------
# Canal EMAIL (llamado internamente por email_poller)
# ---------------------------------------------------------------------------

@router.post("/email", status_code=201, summary="Entrada canal Email (interno)")
def webhook_email(payload: WebhookEmailInternal, db: Session = Depends(get_db)):
    descripcion = f"Asunto: {payload.asunto}\n\n{payload.cuerpo}"
    sol = _crear_solicitud(
        db,
        canal=CanalEnum.email,
        nombre=payload.nombre_ciudadano,
        dni=None,
        tramite=None,
        descripcion=descripcion,
        datos_json={"email_origen": payload.email_origen, **(payload.datos_extra or {})},
    )
    return {"id": sol.id, "estado": sol.estado, "canal": sol.canal}
