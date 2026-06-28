"""SQLAlchemy models for the Ayuntamiento platform."""

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from backend.db.database import Base


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class CanalEnum(str, enum.Enum):
    web = "web"
    whatsapp = "whatsapp"
    voz = "voz"
    email = "email"


class EstadoSolicitudEnum(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    APROBADA = "APROBADA"
    RECHAZADA = "RECHAZADA"


class EstadoExpedienteEnum(str, enum.Enum):
    BORRADOR = "BORRADOR"
    RESUELTO = "RESUELTO"
    RECHAZADO = "RECHAZADO"


class RolEnum(str, enum.Enum):
    admin = "admin"
    funcionario = "funcionario"
    revisor = "revisor"


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------

class Funcionario(Base):
    __tablename__ = "funcionarios"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    departamento: Mapped[Optional[str]] = mapped_column(String(200))
    rol: Mapped[RolEnum] = mapped_column(
        Enum(RolEnum, name="rol_enum"), default=RolEnum.funcionario
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    solicitudes_validadas = relationship("SolicitudCuarentena", back_populates="funcionario_validador")
    audit_logs = relationship("AuditLog", back_populates="funcionario")


class SolicitudCuarentena(Base):
    __tablename__ = "solicitudes_cuarentena"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    canal: Mapped[CanalEnum] = mapped_column(
        Enum(CanalEnum, name="canal_enum"), nullable=False
    )
    nombre_ciudadano: Mapped[Optional[str]] = mapped_column(String(300))
    dni: Mapped[Optional[str]] = mapped_column(String(20))
    tramite: Mapped[Optional[str]] = mapped_column(String(200))
    descripcion_raw: Mapped[Optional[str]] = mapped_column(Text)
    datos_json: Mapped[Optional[dict]] = mapped_column(JSONB)
    estado: Mapped[EstadoSolicitudEnum] = mapped_column(
        Enum(EstadoSolicitudEnum, name="estado_solicitud_enum"),
        default=EstadoSolicitudEnum.PENDIENTE,
    )
    funcionario_validador_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("funcionarios.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    funcionario_validador = relationship("Funcionario", back_populates="solicitudes_validadas")
    expediente = relationship("Expediente", back_populates="solicitud", uselist=False)


class Expediente(Base):
    __tablename__ = "expedientes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    solicitud_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("solicitudes_cuarentena.id"), unique=True
    )
    tramite: Mapped[Optional[str]] = mapped_column(String(200))
    borrador_texto: Mapped[Optional[str]] = mapped_column(Text)
    borrador_pdf_path: Mapped[Optional[str]] = mapped_column(String(500))
    ordenanzas_usadas_json: Mapped[Optional[dict]] = mapped_column(JSONB)
    estado: Mapped[EstadoExpedienteEnum] = mapped_column(
        Enum(EstadoExpedienteEnum, name="estado_expediente_enum"),
        default=EstadoExpedienteEnum.BORRADOR,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    solicitud = relationship("SolicitudCuarentena", back_populates="expediente")


class OrdenanzaChunk(Base):
    """Fragmentos de ordenanzas indexados para RAG."""
    __tablename__ = "ordenanza_chunks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    titulo: Mapped[str] = mapped_column(String(400))
    contenido: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list] = mapped_column(Vector(384))  # all-MiniLM-L6-v2 dim
    fuente: Mapped[Optional[str]] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class AuditLog(Base):
    """Registro inmutable de acciones de funcionarios."""
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    funcionario_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("funcionarios.id")
    )
    accion: Mapped[str] = mapped_column(String(100))
    entidad_tipo: Mapped[Optional[str]] = mapped_column(String(100))
    entidad_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    detalle_json: Mapped[Optional[dict]] = mapped_column(JSONB)
    ip: Mapped[Optional[str]] = mapped_column(String(50))
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    funcionario = relationship("Funcionario", back_populates="audit_logs")
