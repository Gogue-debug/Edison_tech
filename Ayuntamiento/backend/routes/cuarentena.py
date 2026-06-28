"""
Bandeja de cuarentena — validación humana de solicitudes entrantes.

GET  /cuarentena          — listar solicitudes (filtros: estado, canal)
GET  /cuarentena/{id}     — detalle
POST /cuarentena/{id}/aprobar   — aprobar y disparar motor cognitivo
POST /cuarentena/{id}/rechazar  — rechazar con motivo
POST /cuarentena/lote/aprobar   — aprobar lista de IDs
"""

from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import (
    AuditLog,
    EstadoExpedienteEnum,
    EstadoSolicitudEnum,
    Expediente,
    Funcionario,
    SolicitudCuarentena,
)
from backend.security.auth import get_current_user

router = APIRouter(prefix="/cuarentena", tags=["cuarentena"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class RechazarPayload(BaseModel):
    motivo: Optional[str] = None


class LoteAprobarPayload(BaseModel):
    ids: list[int]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_solicitud_or_404(db: Session, sol_id: int) -> SolicitudCuarentena:
    sol = db.get(SolicitudCuarentena, sol_id)
    if not sol:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada")
    return sol


def _log(db: Session, funcionario: Funcionario, accion: str, entidad_id: int, detalle: dict):
    db.add(AuditLog(
        funcionario_id=funcionario.id,
        accion=accion,
        entidad_tipo="solicitud_cuarentena",
        entidad_id=entidad_id,
        detalle_json=detalle,
    ))


def _solicitud_to_dict(sol: SolicitudCuarentena) -> dict:
    return {
        "id": sol.id,
        "canal": sol.canal,
        "nombre_ciudadano": sol.nombre_ciudadano,
        "dni": sol.dni,
        "tramite": sol.tramite,
        "descripcion_raw": sol.descripcion_raw,
        "estado": sol.estado,
        "created_at": sol.created_at.isoformat() if sol.created_at else None,
        "expediente_id": sol.expediente.id if sol.expediente else None,
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("", summary="Listar solicitudes en cuarentena")
def listar(
    estado: Optional[str] = None,
    canal: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    _: Funcionario = Depends(get_current_user),
):
    q = select(SolicitudCuarentena)
    if estado:
        q = q.where(SolicitudCuarentena.estado == estado)
    if canal:
        q = q.where(SolicitudCuarentena.canal == canal)
    q = q.order_by(SolicitudCuarentena.created_at.desc()).offset(skip).limit(limit)
    rows = db.scalars(q).all()
    return [_solicitud_to_dict(r) for r in rows]


@router.get("/{sol_id}", summary="Detalle solicitud")
def detalle(
    sol_id: int,
    db: Session = Depends(get_db),
    _: Funcionario = Depends(get_current_user),
):
    return _solicitud_to_dict(_get_solicitud_or_404(db, sol_id))


@router.post("/{sol_id}/aprobar", summary="Aprobar y disparar motor cognitivo")
def aprobar(
    sol_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current: Funcionario = Depends(get_current_user),
):
    sol = _get_solicitud_or_404(db, sol_id)
    if sol.estado != EstadoSolicitudEnum.PENDIENTE:
        raise HTTPException(status_code=409, detail=f"Estado actual: {sol.estado}")

    sol.estado = EstadoSolicitudEnum.APROBADA
    sol.funcionario_validador_id = current.id
    _log(db, current, "APROBAR_SOLICITUD", sol.id, {"tramite": sol.tramite})
    db.commit()

    # Disparar motor cognitivo en background
    background_tasks.add_task(_trigger_motor, sol_id)

    return {"id": sol.id, "estado": sol.estado}


@router.post("/{sol_id}/rechazar", summary="Rechazar solicitud")
def rechazar(
    sol_id: int,
    payload: RechazarPayload,
    db: Session = Depends(get_db),
    current: Funcionario = Depends(get_current_user),
):
    sol = _get_solicitud_or_404(db, sol_id)
    if sol.estado != EstadoSolicitudEnum.PENDIENTE:
        raise HTTPException(status_code=409, detail=f"Estado actual: {sol.estado}")

    sol.estado = EstadoSolicitudEnum.RECHAZADA
    sol.funcionario_validador_id = current.id
    _log(db, current, "RECHAZAR_SOLICITUD", sol.id, {"motivo": payload.motivo})
    db.commit()
    return {"id": sol.id, "estado": sol.estado}


@router.post("/lote/aprobar", summary="Aprobar múltiples solicitudes")
def lote_aprobar(
    payload: LoteAprobarPayload,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current: Funcionario = Depends(get_current_user),
):
    resultados = []
    for sol_id in payload.ids:
        sol = db.get(SolicitudCuarentena, sol_id)
        if not sol or sol.estado != EstadoSolicitudEnum.PENDIENTE:
            resultados.append({"id": sol_id, "ok": False})
            continue
        sol.estado = EstadoSolicitudEnum.APROBADA
        sol.funcionario_validador_id = current.id
        _log(db, current, "APROBAR_SOLICITUD", sol.id, {"lote": True})
        background_tasks.add_task(_trigger_motor, sol_id)
        resultados.append({"id": sol_id, "ok": True})

    db.commit()
    return {"resultados": resultados}


# ---------------------------------------------------------------------------
# Background task — motor cognitivo
# ---------------------------------------------------------------------------

def _trigger_motor(sol_id: int):
    """Se ejecuta en background tras aprobar una solicitud."""
    from backend.db.database import SessionLocal
    from backend.cognitive.rag import buscar_ordenanzas
    from backend.cognitive.llm import generar_borrador
    from backend.services.pdf_generator import generar_pdf

    db = SessionLocal()
    try:
        sol = db.get(SolicitudCuarentena, sol_id)
        if not sol:
            return

        # RAG
        query = f"{sol.tramite or ''} {sol.descripcion_raw or ''}"
        ordenanzas = buscar_ordenanzas(query, db, top_k=3)

        # LLM
        borrador = generar_borrador(sol, ordenanzas)

        # PDF
        pdf_path = generar_pdf(sol_id, borrador)

        # Crear expediente
        exp = Expediente(
            solicitud_id=sol.id,
            tramite=sol.tramite,
            borrador_texto=borrador,
            borrador_pdf_path=pdf_path,
            ordenanzas_usadas_json=[
                {"titulo": o["titulo"], "fuente": o["fuente"]} for o in ordenanzas
            ],
            estado=EstadoExpedienteEnum.BORRADOR,
        )
        db.add(exp)
        db.commit()
    finally:
        db.close()
