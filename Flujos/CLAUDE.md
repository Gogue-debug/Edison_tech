# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Self-Documentation Rule

**Every time you make a significant change, add a discovery, or solve a non-obvious problem, update this file.** Do not document trivial commands or things obvious from the code. Document things that would take the next Claude time to figure out: server quirks, integration constraints, decisions made and why, things that failed and why.

---

## Production Server

**All agents run on a remote Linux server. Do not run `main.py` or any pipeline locally.**

| Field | Value |
|---|---|
| **Provider** | Hetzner Cloud |
| **IP** | `178.104.155.156` |
| **OS** | Ubuntu 24.04 LTS ARM64 |
| **Project path** | `/opt/edison-tek-flujos/` |
| **Python venv** | `/opt/edison-tek-flujos/.venv` |
| **Systemd service** | `edison-tek.service` |
| **Entry point** | `main.py` |
| **Webhook port** | 8000 (internal) — exposed via nginx on port 80 |
| **Health check** | `curl http://178.104.155.156/health` → `{"status":"ok"}` |

**SSH access:**
```bash
ssh root@178.104.155.156
```

**Key operational commands:**
```bash
sudo systemctl status edison-tek              # estado del servicio
sudo journalctl -u edison-tek -f              # logs en tiempo real
sudo journalctl -u edison-tek --since "10 minutes ago"  # logs recientes
sudo systemctl restart edison-tek             # reiniciar tras cambios
```

**Deploy updates from local to server:**
```bash
# Desde la raíz del proyecto local:
scp -r tools/ root@178.104.155.156:/opt/edison-tek-flujos/
scp main.py webhook_server.py root@178.104.155.156:/opt/edison-tek-flujos/
# Luego en el servidor:
sudo systemctl restart edison-tek
```

Full deployment documentation: `DEPLOY_LINUX.md`

---

## Active Agents

### Agente 1 — Clasificador de correos del Ayuntamiento

| Field | Value |
|---|---|
| **Service** | `edison-tek.service` — active and running |
| **Workflow** | `workflows/AGENTE_CLASIFICADOR_CORREOS.md` |
| **Pipeline** | `tools/run_pipeline.py` |
| **Frequency** | Every 10 min via APScheduler (Pub/Sub real-time pending — needs domain + SSL) |
| **Telegram bot** | Active — long-polling in daemon thread |
| **Webhook** | `POST /pipeline/run` — manual trigger |

**What it does:**
1. `gmail_fetch.py` — Fetches new Gmail messages via incremental historyId
2. `classify_email.py` — Claude classifies each email: ALTA / MEDIA / BAJA
3. `drive_save.py` — Saves summary to Google Drive, marks email as read, notifies via Telegram
4. `gmail_watch.py` — Activates Gmail Pub/Sub watch on start, renews every 6 days

**Pending (real-time mode):** Gmail Pub/Sub requires HTTPS with a valid domain. Currently only polling every 10 min. See `DEPLOY_LINUX.md` steps 7 and 7b to activate.

---

### Agente 2 — Chatbot Telegram Godella Assist

| Field | Value |
|---|---|
| **Service** | `edison-tek.service` — daemon thread dentro del proceso principal |
| **Handler** | `tools/chatbot_godella.py` → `run_godella_bot()` |
| **Conocimiento** | `tools/skills_godella.py` — CORE_PROMPT + SKILL_1…6 |
| **Modelo** | `claude-haiku-4-5-20251001` |
| **Transporte** | Telegram long-polling (no webhook) |
| **Cliente** | Ayuntamiento de Godella |
| **Arquitectura completa** | `docs/arquitectura_chatbot_godella.md` |

**Arquitectura SKILL INJECTION:**
- CORE_PROMPT (~1 200 tokens) se carga siempre.
- Una de 6 SKILLs (~500–950 tokens) se inyecta según intent detectado por keyword matching.
- Coste por consulta: ≈ 1 700–2 000 tokens (vs. ~5 500 si se cargara todo el conocimiento).
- Sesiones en memoria RAM — se pierden al reiniciar el servicio.
- Idioma: solo castellano. Si el ciudadano escribe en valenciano, responde en castellano sin comentarlo.

---

### Agente 3 — Chatbot WhatsApp 3dtone

| Field | Value |
|---|---|
| **Service** | `edison-tek.service` — mismo servicio, endpoint webhook |
| **Webhook** | `POST /whatsapp` — recibe mensajes de Twilio |
| **Handler** | `tools/chatbot_3dtone.py` → `handle_message()` |
| **Tools** | `tools/tools_3dtone.py` (buscar_producto, buscar_faq, listar_categorias) |
| **Datos** | `data/3dtone/productos.json`, `data/3dtone/faqs.json` |
| **Modelo** | `claude-haiku-4-5-20251001` |
| **Cliente** | 3dtone.com — tienda de impresión 3D |
| **Número Twilio** | +34960165101 |

**Arquitectura (webhook, sin polling):**
- No tiene thread propio. Twilio envía POST a `/whatsapp` cuando llega un mensaje.
- `webhook_server.py` llama a `handle_message(from_number, body)` de forma síncrona.
- La respuesta se devuelve como TwiML XML en la misma request (Twilio tiene timeout de 15s).
- Si el producto tiene `imagen_url`, Claude incluye `[IMAGEN: url]` en su respuesta y el endpoint genera `<Media>` en el TwiML.

**Variables `.env` requeridas:**
```
TWILIO_AUTH_TOKEN=xxxx   # para validar firma X-Twilio-Signature (dejar vacío para saltar)
ANTHROPIC_API_KEY=xxxx   # ya presente
```

**Configurar en Twilio Console:**
- Messaging → Senders → +34960165101 → "When a message comes in"
- URL: `http://178.104.155.156/whatsapp` | Method: POST

**Widget WordPress:**
- Archivo: `tools/whatsapp_widget.js`
- Pegar en WordPress → "Insert Headers and Footers" → Footer, envuelto en `<script>...</script>`
- El botón abre `https://wa.me/34960165101?text=Hola...` directamente en WhatsApp

**Datos que el cliente debe rellenar:**
- `data/3dtone/productos.json` — catálogo real con links e imágenes de 3dtone.com
- `data/3dtone/faqs.json` — FAQs reales del negocio
- Después de editar los JSON, reiniciar el servicio: `sudo systemctl restart edison-tek`

**Nota importante — datos cacheados:** Los JSON se cargan en memoria al arrancar `tools_3dtone.py`.
Si se editan los archivos en el servidor, hay que reiniciar el servicio para que los cambios surtan efecto.

**Nota nginx — validación de firma Twilio:** Si nginx no reenvía el Host header correcto, la validación
de firma fallará. Verificar que nginx tiene `proxy_set_header Host $http_host`. Si falla, dejar `TWILIO_AUTH_TOKEN` vacío temporalmente.

---

### Agente 4 — Chatbot Web Anguila

| Field | Value |
|---|---|
| **Service** | `edison-tek.service` — mismo servicio, endpoint REST |
| **Webhook** | `POST /anguila/chat` — recibe mensajes del widget web |
| **Handler** | `tools/chatbot_anguila.py` → `handle_message()` |
| **Conocimiento** | `tools/skills_anguila.py` — CORE_PROMPT + WEBSITE_INFO |
| **Modelo** | `claude-haiku-4-5-20251001` |
| **Cliente** | Anguila (web pendiente de URL definitiva) |
| **Widget** | `tools/chat_widget_anguila.js` — embebible en la web |

**Arquitectura (REST, sin polling):**
- No tiene thread propio. El widget JS del frontend hace POST a `/anguila/chat` con `{session_id, message}`.
- `webhook_server.py` llama a `handle_message(session_id, message)` y devuelve `{reply}`.
- CORS habilitado — configurar `ANGUILA_ORIGINS` en `.env` con el dominio real de la web.
- Sesiones en memoria RAM — se pierden al reiniciar el servicio.

**Variables `.env` requeridas:**
```
ANTHROPIC_API_KEY=xxxx        # ya presente
ANGUILA_ORIGINS=https://anguila.es,https://www.anguila.es  # ajustar al dominio real
```

**Instalación del widget en la web:**
```html
<script>
  window.ANGUILA_CHAT_API = "http://178.104.155.156/anguila/chat";
</script>
<script src="/ruta/chat_widget_anguila.js" defer></script>
```

**Contenido pendiente:**
- `tools/skills_anguila.py` → bloque `WEBSITE_INFO` está vacío ([PENDIENTE]).
- El cliente debe proporcionar: descripción del negocio, servicios/productos, contacto, FAQ.
- Tras rellenar `skills_anguila.py`, reiniciar: `sudo systemctl restart edison-tek`

---

## Context

`Flujos/` is a sub-project under EDISON_TEK that operates inside the **WAT framework** (Workflows, Agents, Tools). The WAT framework separates concerns: probabilistic AI handles reasoning and orchestration, deterministic Python scripts handle execution.

## WAT Architecture

**Layer 1 — Workflows (`workflows/`)**
Markdown SOPs. Each file defines the objective, required inputs, which tools to call, expected outputs, and edge-case handling. These are the instructions you follow.

**Layer 2 — Agent (you)**
Intelligent coordination. Read the relevant workflow, run tools in the correct sequence, handle failures, ask clarifying questions when needed. Do not attempt to execute tasks directly that a tool should handle.

**Layer 3 — Tools (`tools/`)**
Python scripts for deterministic execution: API calls, data transformations, file operations. Credentials live in `.env`.

## Operating Rules

1. **Never run agents or pipelines locally.** All execution happens on the production server (`178.104.155.156`). Use SSH to run, test, and debug.
2. **Check `tools/` before building anything.** Only create new scripts when nothing exists for the task.
3. **Deliverables go to cloud services** (Google Sheets, Drive, etc.), not local files.
4. **`.tmp/` is disposable.** Use it for intermediate/processing files only.
5. **On errors:** Read the full trace, fix the script, retest. If the fix requires paid API calls, confirm with the user before re-running.
6. **Keep workflows current.** Update them when you discover better methods, constraints, or recurring issues. Do not create or overwrite workflows without asking unless explicitly told to.
7. **Update this file** when you learn something non-obvious about the system. See Self-Documentation Rule above.

## Expected Directory Layout

```
CLAUDE.md           # This file
.env                # API keys (never store secrets elsewhere)
.gitignore          # Excludes .env, credentials, .tmp/, __pycache__
tools/              # Python scripts for deterministic execution
workflows/          # Markdown SOPs
.tmp/               # Temporary/intermediate files (regenerated as needed)
```

## Self-Improvement Loop

Every failure is a chance to strengthen the system:
1. Identify what broke
2. Fix the tool
3. Verify the fix works
4. Update the workflow with the new approach
