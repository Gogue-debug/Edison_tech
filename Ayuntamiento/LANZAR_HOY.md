# Guía de Lanzamiento — Lo que TÚ tienes que hacer

> Todo lo que Claude no puede ejecutar por ti (permisos, claves reales, instaladores).

---

## Pre-requisitos — instala esto si no lo tienes

| Herramienta | Cómo instalarlo |
|-------------|----------------|
| **Docker Desktop** | https://www.docker.com/products/docker-desktop/ → instalar y arrancar |
| **Python 3.11+** | https://www.python.org/downloads/ — marcar "Add to PATH" |
| **Node.js 20+** | https://nodejs.org/en/download — versión LTS |
| **Git** | ya lo tienes (el repo existe) |

---

## Paso 1 — Copiar y rellenar el archivo `.env`

```bash
# En la carpeta Ayuntamiento/
cp .env.example .env
```

Abre `.env` y rellena **solo estas 3 líneas** (el resto puede quedar igual para empezar):

```
ANTHROPIC_API_KEY=sk-ant-...    ← tu clave real de console.anthropic.com
JWT_SECRET_KEY=pon-aqui-cualquier-frase-larga-y-aleatoria-min-32-chars
EMAIL_POLLING_ENABLED=false     ← déjalo en false para la primera prueba
```

> La `DATABASE_URL` ya apunta a Docker en localhost, no hace falta tocarla.

---

## Paso 2 — Arrancar la base de datos (PostgreSQL + pgvector)

```bash
# En la carpeta Ayuntamiento/
docker-compose up -d
```

Espera ~10 segundos. Verifica que funciona:
```bash
docker ps
# Debe aparecer: ayuntamiento_db   Up
```

---

## Paso 3 — Instalar dependencias Python

```bash
# En la carpeta Ayuntamiento/
pip install -r requirements.txt
```

Si tienes varias versiones de Python: `python -m pip install -r requirements.txt`

---

## Paso 4 — Crear las tablas en la base de datos

```bash
# En la carpeta Ayuntamiento/
alembic upgrade head
```

Si da error de conexión: asegúrate de que Docker está corriendo (Paso 2).

---

## Paso 5 — Arrancar el backend

```bash
# En la carpeta Ayuntamiento/
uvicorn backend.main:app --reload
```

Deberías ver:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Ayuntamiento API arrancada.
```

Deja esta terminal abierta.

---

## Paso 6 — Crear usuario de prueba

Abre un navegador y ve a:
```
http://localhost:8000/dev/seed
```
O con curl en otra terminal:
```bash
curl -X POST http://localhost:8000/dev/seed
```

Resultado esperado:
```json
{"detail": "Seed completado. Email: admin@ayuntamiento.es / admin1234"}
```

---

## Paso 7 — Indexar las ordenanzas de ejemplo (RAG)

```bash
# En la carpeta Ayuntamiento/
python -m backend.cognitive.indexar_ordenanzas
```

Preguntará si quieres re-indexar → pulsa Enter (no hay nada previo).
Debe terminar con: `Indexación completada. Total chunks: XX`

> Este paso descarga el modelo de embeddings (~90 MB) la primera vez. Puede tardar 1-2 min.

---

## Paso 8 — Arrancar el frontend

Abre **una segunda terminal** y ejecuta:

```bash
cd frontend
npm install
npm run dev
```

Deberías ver:
```
  VITE v5.x.x  ready in XXX ms
  ➜  Local:   http://localhost:5173/
```

---

## Paso 9 — Probar el flujo completo

### 9.1 Login
- Abre http://localhost:5173
- Email: `admin@ayuntamiento.es`
- Contraseña: `admin1234`

### 9.2 Crear una solicitud de prueba (simula un ciudadano)
En una tercera terminal:
```bash
curl -X POST http://localhost:8000/webhook/web \
  -H "Content-Type: application/json" \
  -d "{\"nombre\":\"Juan Pérez\",\"dni\":\"12345678A\",\"tramite\":\"vado_permanente\",\"descripcion\":\"Necesito instalar un vado permanente frente a mi garaje en Calle Mayor 5\"}"
```

### 9.3 Aprobar en la bandeja
- Ve a http://localhost:5173/cuarentena
- Verás la solicitud de Juan Pérez con estado PENDIENTE
- Pulsa "Ver" → "Aprobar y procesar"
- El motor cognitivo se activa en background (~5-10 segundos con buena conexión)

### 9.4 Ver el borrador
- Ve a http://localhost:5173/expedientes
- Espera ~10 seg y pulsa "Actualizar"
- Aparecerá el expediente en estado BORRADOR
- Pulsa "Ver borrador" → lees el texto generado por Claude con referencias a las ordenanzas
- Pulsa "Descargar PDF" para ver el documento

### 9.5 Modo Demo
- En el expediente, pulsa "Enviar al Gestor"
- Aparece el modal **Modo Demo** explicando que la integración está pendiente
- El expediente pasa a estado ENVIADO_MOCK

---

## Solución de problemas frecuentes

| Problema | Solución |
|----------|---------|
| `connection refused` en alembic | Docker no está corriendo → `docker-compose up -d` |
| `ANTHROPIC_API_KEY not set` | Revisa el `.env`, no el `.env.example` |
| Frontend no conecta al backend | Asegúrate de que el backend corre en puerto 8000 |
| `sentence_transformers` error al indexar | `pip install sentence-transformers` por separado |
| PDF no descarga | El directorio `.tmp/pdfs/` se crea solo; si no existe créalo manualmente |
| Error 401 en todas las llamadas | Token expirado → vuelve a hacer login |

---

## Ver la documentación interactiva de la API

```
http://localhost:8000/docs
```
Desde ahí puedes probar todos los endpoints directamente.

---

## Resumen de URLs

| Servicio | URL |
|---------|-----|
| Frontend (React) | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| Docs API (Swagger) | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 |

---

## Para parar todo

```bash
# Parar backend: Ctrl+C en su terminal
# Parar frontend: Ctrl+C en su terminal
# Parar base de datos:
docker-compose down
```
