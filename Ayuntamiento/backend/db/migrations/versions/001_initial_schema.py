"""Initial schema — all tables

Revision ID: 001
Revises:
Create Date: 2025-01-01 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.execute("""
        CREATE TYPE canal_enum AS ENUM ('web', 'whatsapp', 'voz', 'email')
    """)
    op.execute("""
        CREATE TYPE estado_solicitud_enum AS ENUM ('PENDIENTE', 'APROBADA', 'RECHAZADA')
    """)
    op.execute("""
        CREATE TYPE estado_expediente_enum AS ENUM ('BORRADOR', 'RESUELTO', 'RECHAZADO')
    """)
    op.execute("""
        CREATE TYPE rol_enum AS ENUM ('admin', 'funcionario', 'revisor')
    """)

    op.execute("""
        CREATE TABLE funcionarios (
            id BIGSERIAL PRIMARY KEY,
            nombre VARCHAR(200) NOT NULL,
            email VARCHAR(200) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            departamento VARCHAR(200),
            rol rol_enum DEFAULT 'funcionario',
            created_at TIMESTAMPTZ DEFAULT now()
        )
    """)

    op.execute("""
        CREATE TABLE solicitudes_cuarentena (
            id BIGSERIAL PRIMARY KEY,
            canal canal_enum NOT NULL,
            nombre_ciudadano VARCHAR(300),
            dni VARCHAR(20),
            tramite VARCHAR(200),
            descripcion_raw TEXT,
            datos_json JSONB,
            estado estado_solicitud_enum DEFAULT 'PENDIENTE',
            funcionario_validador_id BIGINT REFERENCES funcionarios(id),
            created_at TIMESTAMPTZ DEFAULT now(),
            updated_at TIMESTAMPTZ DEFAULT now()
        )
    """)

    op.execute("""
        CREATE TABLE expedientes (
            id BIGSERIAL PRIMARY KEY,
            solicitud_id BIGINT NOT NULL UNIQUE REFERENCES solicitudes_cuarentena(id),
            tramite VARCHAR(200),
            borrador_texto TEXT,
            borrador_pdf_path VARCHAR(500),
            ordenanzas_usadas_json JSONB,
            estado estado_expediente_enum DEFAULT 'BORRADOR',
            created_at TIMESTAMPTZ DEFAULT now()
        )
    """)

    op.execute("""
        CREATE TABLE ordenanza_chunks (
            id BIGSERIAL PRIMARY KEY,
            titulo VARCHAR(400) NOT NULL,
            contenido TEXT NOT NULL,
            embedding TEXT,
            fuente VARCHAR(300),
            created_at TIMESTAMPTZ DEFAULT now()
        )
    """)
    op.execute(
        "ALTER TABLE ordenanza_chunks "
        "ALTER COLUMN embedding TYPE vector(384) "
        "USING embedding::vector(384)"
    )
    op.execute(
        "CREATE INDEX ON ordenanza_chunks USING hnsw (embedding vector_cosine_ops)"
    )

    op.execute("""
        CREATE TABLE audit_logs (
            id BIGSERIAL PRIMARY KEY,
            funcionario_id BIGINT REFERENCES funcionarios(id),
            accion VARCHAR(100) NOT NULL,
            entidad_tipo VARCHAR(100),
            entidad_id BIGINT,
            detalle_json JSONB,
            ip VARCHAR(50),
            timestamp TIMESTAMPTZ DEFAULT now()
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS audit_logs CASCADE")
    op.execute("DROP TABLE IF EXISTS ordenanza_chunks CASCADE")
    op.execute("DROP TABLE IF EXISTS expedientes CASCADE")
    op.execute("DROP TABLE IF EXISTS solicitudes_cuarentena CASCADE")
    op.execute("DROP TABLE IF EXISTS funcionarios CASCADE")
    op.execute("DROP TYPE IF EXISTS rol_enum")
    op.execute("DROP TYPE IF EXISTS estado_expediente_enum")
    op.execute("DROP TYPE IF EXISTS estado_solicitud_enum")
    op.execute("DROP TYPE IF EXISTS canal_enum")
