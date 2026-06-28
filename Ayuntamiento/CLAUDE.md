# CLAUDE.md — Ayuntamiento (Gestor de Expedientes con IA)

## Propósito del Proyecto

Plataforma completa de gestión de expedientes municipales con asistencia cognitiva integrada. Recoge solicitudes ciudadanas por 4 canales (Web, WhatsApp, Email, Voz), las filtra en una bandeja de cuarentena con validación humana, y genera borradores de resolución con IA+RAG para el funcionario. El funcionario aprueba y cierra el expediente íntegramente dentro del sistema.

**Marco legal:** Ley 40/2015 — la IA actúa como "Técnico Virtual Asistente". Nunca firma ni decide.

**Autonomía total:** La plataforma no depende de ningún gestor municipal externo (Gestiona, Sedipualba ni ningún otro). Somos el gestor. Todo el ciclo de vida del expediente se gestiona internamente.

---

## Arquitectura

```
Capa 1 — Entrada y Cuarentena
  Webhooks (web/whatsapp/voz/email) → solicitudes_cuarentena → Validación funcionario

Capa 2 — Motor Cognitivo (solo tras aprobación)
  RAG (pgvector + ordenanzas) → Claude API → Borrador → PDF

Capa 3 — Registro y Resolución (Portafirmas Interno)
  Funcionario aprueba → estado RESUELTO → EXP-XXXXXX → Notificación ciudadano
```

---

## Stack

| Capa | Tecnología |
|------|-----------|
| Backend API | Python 3.11 + FastAPI |
| Base de datos | PostgreSQL 15 + pgvector |
| ORM / migraciones | SQLAlchemy 2 + Alembic |
| LLM | Anthropic claude-sonnet-4-6 |
| Embeddings | sentence-transformers (local, sin coste) |
| Email poller | imaplib (background task asyncio) |
| PDF | ReportLab |
| Frontend | React 18 + Vite + TailwindCSS |
| Auth | JWT (python-jose) |
| Infra local | Docker Compose |

---

## Estructura de Directorios

```
Ayuntamiento/
├── Proyecto/                  # Docs funcionales/técnicos
├── backend/
│   ├── main.py                # FastAPI entry point
│   ├── config.py              # Settings desde .env
│   ├── routes/
│   │   ├── webhooks.py        # POST /webhook/{canal}
│   │   ├── cuarentena.py      # Bandeja + trigger motor
│   │   └── expedientes.py     # Registro + PDF + resolver/rechazar
│   ├── cognitive/
│   │   ├── rag.py             # Búsqueda semántica pgvector
│   │   └── llm.py             # Wrapper Claude API
│   ├── db/
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── database.py        # Engine + session
│   │   └── migrations/        # Alembic
│   ├── services/
│   │   ├── email_poller.py    # IMAP background task
│   │   └── pdf_generator.py   # ReportLab borrador → PDF
│   └── security/
│       └── auth.py            # JWT + RBAC
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Login.jsx
│   │   │   ├── Cuarentena.jsx
│   │   │   └── Expedientes.jsx
│   │   └── components/
│   │       └── ModalResolucion.jsx
│   ├── package.json
│   └── vite.config.js
├── rag-data/                  # Ordenanzas ejemplo (TXT)
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── CLAUDE.md
```

---

## Estados del Expediente

```
BORRADOR   → generado por el motor cognitivo, pendiente de revisión
RESUELTO   → aprobado por el funcionario competente, expediente cerrado con número EXP-XXXXXX
RECHAZADO  → borrador rechazado por el funcionario, con motivo registrado
```

---

## Reglas Operativas

- Revisar `backend/` antes de crear scripts nuevos.
- No llamar a la API de Claude con ordenanzas reales sin confirmar con el usuario.
- El email poller es un background task — arranca con uvicorn. Para desactivarlo: `EMAIL_POLLING_ENABLED=false` en `.env`.
- Los PDFs se guardan en `.tmp/pdfs/` (disposable). En producción irían a un bucket.
- No hay integración con gestores externos. El endpoint `/expedientes/{id}/resolver` cierra el expediente internamente.
- Audit log es append-only. No borrar registros de `audit_logs`.

## Variables de Entorno Requeridas

Ver `.env.example`. Mínimo para arrancar:
- `DATABASE_URL` — PostgreSQL con pgvector
- `ANTHROPIC_API_KEY` — Claude API
- `JWT_SECRET_KEY` — clave larga aleatoria
- `EMAIL_*` — opcional, solo si se usa canal email
