"""
Ayuntamiento — Plataforma de Asistencia Cognitiva
FastAPI entry point.

Arrancar:
  uvicorn backend.main:app --reload

Docs:
  http://localhost:8000/docs
"""

import asyncio
import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings
from backend.db.database import engine, ensure_pgvector, SessionLocal
from backend.db import models  # noqa: F401 — trigger model registration
from backend.routes import auth, cuarentena, expedientes, webhooks
from backend.services.email_poller import run_poller

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s — %(message)s",
)
logger = logging.getLogger("main")

settings = get_settings()

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Ayuntamiento — Asistencia Cognitiva",
    description=(
        "Plataforma MVP de asistencia cognitiva para administración local. "
        "Ley 40/2015 — IA como Técnico Virtual Asistente."
    ),
    version="0.1.0",
)

# CORS — permite el frontend de desarrollo
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router)
app.include_router(webhooks.router)
app.include_router(cuarentena.router)
app.include_router(expedientes.router)


# ---------------------------------------------------------------------------
# Startup / shutdown
# ---------------------------------------------------------------------------

@app.on_event("startup")
async def startup():
    # Asegurar extensión pgvector
    with SessionLocal() as db:
        try:
            ensure_pgvector(db)
        except Exception as e:
            logger.warning(f"pgvector setup: {e}")

    # Crear tablas si no existen (dev only — en prod usar Alembic)
    if os.getenv("AYTO_SKIP_CREATEALL") != "1":
        models.Base.metadata.create_all(bind=engine)

    # Crear carpeta de PDFs
    os.makedirs(settings.pdf_output_dir, exist_ok=True)

    # Arrancar email poller en background
    asyncio.create_task(run_poller())
    logger.info("Ayuntamiento API arrancada.")


@app.on_event("shutdown")
async def shutdown():
    logger.info("Ayuntamiento API detenida.")


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health", tags=["sistema"])
def health():
    return {"status": "ok", "version": app.version}


# ---------------------------------------------------------------------------
# Seed endpoint (solo en desarrollo)
# ---------------------------------------------------------------------------

@app.post("/dev/seed", tags=["sistema"], summary="Crear datos de prueba")
def dev_seed():
    """Crea un funcionario admin y una solicitud de prueba."""
    from backend.db.database import SessionLocal
    from backend.db.models import Funcionario, RolEnum
    from backend.security.auth import hash_password

    with SessionLocal() as db:
        # Funcionario admin
        if not db.query(Funcionario).filter_by(email="admin@ayuntamiento.es").first():
            db.add(Funcionario(
                nombre="Admin Técnico",
                email="admin@ayuntamiento.es",
                password_hash=hash_password("admin1234"),
                departamento="Administración",
                rol=RolEnum.admin,
            ))
            db.commit()

    return {"detail": "Seed completado. Email: admin@ayuntamiento.es / admin1234"}
