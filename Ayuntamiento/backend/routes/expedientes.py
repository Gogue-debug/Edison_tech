"""
Expedientes — seguimiento y resolución de expedientes en el gestor propio.

GET  /expedientes              — listar expedientes
GET  /expedientes/{id}         — detalle + texto de resolución
GET  /expedientes/{id}/pdf     — descargar PDF
POST /expedientes/{id}/resolver — funcionario aprueba y cierra el expediente
POST /expedientes/{id}/rechazar — funcionario rechaza borrador
"""

import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import AuditLog, EstadoExpedienteEnum, Expediente, Funcionario
from backend.security.auth import get_current_user

router = APIRouter(prefix="/expedientes", tags=["expedientes"])


class RechazarBorradorPayload(BaseModel):
    motivo: str | None = None


def _exp_to_dict(exp: Expediente) -> dict:
    return {
        "id": exp.id,
        "solicitud_id": exp.solicitud_id,
        "tramite": exp.tramite,
        "borrador_texto": exp.borrador_texto,
        "borrador_pdf_path": exp.borrador_pdf_path,
        "ordenanzas_usadas": exp.ordenanzas_usadas_json,
        "estado": exp.estado,
        "created_at": exp.created_at.isoformat() if exp.created_at else None,
    }


@router.get("", summary="Listar expedientes")
def listar(
    estado: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    _: Funcionario = Depends(get_current_user),
):
    q = select(Expediente)
    if estado:
        q = q.where(Expediente.estado == estado)
    q = q.order_by(Expediente.created_at.desc()).offset(skip).limit(limit)
    return [_exp_to_dict(e) for e in db.scalars(q).all()]


@router.get("/{exp_id}", summary="Detalle expediente")
def detalle(
    exp_id: int,
    db: Session = Depends(get_db),
    _: Funcionario = Depends(get_current_user),
):
    exp = db.get(Expediente, exp_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")
    return _exp_to_dict(exp)


@router.get("/{exp_id}/pdf", summary="Descargar PDF del expediente")
def descargar_pdf(
    exp_id: int,
    db: Session = Depends(get_db),
    _: Funcionario = Depends(get_current_user),
):
    exp = db.get(Expediente, exp_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")
    if not exp.borrador_pdf_path or not os.path.exists(exp.borrador_pdf_path):
        raise HTTPException(status_code=404, detail="PDF aún no generado")
    return FileResponse(
        exp.borrador_pdf_path,
        media_type="application/pdf",
        filename=f"expediente_{exp_id}.pdf",
    )


@router.post("/{exp_id}/resolver", summary="Aprobar y resolver expediente")
def resolver_expediente(
    exp_id: int,
    db: Session = Depends(get_db),
    current: Funcionario = Depends(get_current_user),
):
    exp = db.get(Expediente, exp_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")
    if exp.estado != EstadoExpedienteEnum.BORRADOR:
        raise HTTPException(status_code=409, detail=f"Estado actual: {exp.estado}")

    exp.estado = EstadoExpedienteEnum.RESUELTO
    resolucion_info = {
        "resuelto_por": current.id,
        "resuelto_por_nombre": current.nombre,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "numero_expediente": f"EXP-{exp_id:06d}",
        "tramite": exp.tramite,
    }
    db.add(AuditLog(
        funcionario_id=current.id,
        accion="RESOLVER_EXPEDIENTE",
        entidad_tipo="expediente",
        entidad_id=exp.id,
        detalle_json=resolucion_info,
    ))
    db.commit()
    return resolucion_info


@router.post("/{exp_id}/rechazar", summary="Rechazar borrador")
def rechazar_borrador(
    exp_id: int,
    payload: RechazarBorradorPayload,
    db: Session = Depends(get_db),
    current: Funcionario = Depends(get_current_user),
):
    exp = db.get(Expediente, exp_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")
    exp.estado = EstadoExpedienteEnum.RECHAZADO
    db.add(AuditLog(
        funcionario_id=current.id,
        accion="RECHAZAR_BORRADOR",
        entidad_tipo="expediente",
        entidad_id=exp.id,
        detalle_json={"motivo": payload.motivo},
    ))
    db.commit()
    return {"id": exp.id, "estado": exp.estado}
