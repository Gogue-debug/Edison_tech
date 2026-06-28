# DEPLOY_LINUX.md — Prompt de despliegue para Claude Code en servidor Linux

> **Instrucción de mantenimiento**
> Cada vez que se cree un nuevo agente en este proyecto (nueva carpeta en `workflows/`,
> nuevas entradas en `managedAgents.json`, nuevo script en `tools/`) se debe actualizar
> este archivo: añadir el agente en la sección [Agentes registrados](#agentes-registrados),
> actualizar las variables de entorno requeridas si el agente las necesita, y revisar si
> el servicio systemd necesita cambios.

---

## Estado actual del servidor (Hetzner, IP: 178.104.155.156)

| Componente | Estado |
|---|---|
| **SO** | Ubuntu 24.04 LTS ARM64 |
| **Python** | 3.12.3 (venv en `/opt/edison-tek-flujos/.venv`) |
| **Proyecto** | `/opt/edison-tek-flujos/` |
| **Servicio** | `edison-tek.service` — activo y habilitado en arranque |
| **nginx** | Puerto 80 → localhost:8000 (proxy inverso) |
| **SSL/HTTPS** | Pendiente — necesita dominio para Let's Encrypt + Gmail Pub/Sub |
| **Gmail Pub/Sub** | Pendiente — requiere HTTPS con dominio válido |
| **Firewall** | UFW activo — puertos 22 y 80 abiertos |
| **WEBHOOK_SECRET** | Generado y en `.env` del servidor |
| **GOOGLE_CLOUD_PROJECT_ID** | Configurado en `.env` (`edisonautomat`) |
| **PUBSUB_TOPIC_NAME** | Configurado en `.env` |

**Pendiente para activar Pub/Sub (solo falta el dominio):**
1. Apuntar un dominio a `178.104.155.156`
2. Actualizar nginx: cambiar `server_name _;` por `server_name tudominio.com;`
3. Obtener SSL: `certbot --nginx -d tudominio.com`
4. Abrir puerto 443: `ufw allow 443/tcp`
5. Crear suscripción push en GCP apuntando a `https://tudominio.com/gmail/push?token=<WEBHOOK_SECRET>` (ver Paso 7b)
6. Ejecutar: `cd /opt/edison-tek-flujos && .venv/bin/python tools/gmail_watch.py`
7. Reiniciar servicio: `systemctl restart edison-tek`

---

## Prompt para Claude Code

Copia y pega esto en Claude Code al conectarte al servidor Linux:

---

```
Eres el agente de despliegue del proyecto EDISON TECH / Flujos.
Tu trabajo es dejar este servidor listo para ejecutar todos los agentes
registrados en este documento de forma autónoma y continua (24/7).

Lee este documento completo antes de ejecutar ningún comando.
Sigue los pasos en orden. Si algo falla, lee el traceback completo,
corrige la causa raíz y reintenta — no saltes pasos.

Contexto del proyecto:
- Framework WAT: Workflows (markdown SOPs) → Agent (Claude) → Tools (Python scripts)
- Punto de entrada único: main.py (arranca bot Telegram + scheduler + webhook en paralelo)
- Puerto interno del webhook: 8000 (expuesto públicamente a través de nginx + HTTPS)
- Scheduler: pipeline de correos cada 10 minutos (fallback) + renovación Gmail watch cada 6 días
- Gmail Pub/Sub: notificaciones en tiempo real → endpoint POST /gmail/push
- Python requerido: 3.10+

Ejecuta los pasos en el orden exacto que se describe abajo.
```

---

## Paso 0 — Verificar el entorno del servidor

```bash
python3 --version        # debe ser >= 3.10
pip3 --version
git --version
systemctl --version      # para crear el servicio
```

Si Python < 3.10, instala una versión compatible antes de continuar:

```bash
sudo apt update && sudo apt install -y python3.12 python3.12-venv python3.12-pip
```

---

## Paso 1 — Transferir el proyecto al servidor

**Opción A — desde Git (recomendado):**

```bash
cd /opt
sudo git clone <URL_DEL_REPO> edison-tek-flujos
sudo chown -R $USER:$USER /opt/edison-tek-flujos
cd /opt/edison-tek-flujos/Flujos
```

**Opción B — copia manual con SCP (si no hay repo remoto):**

```bash
# Desde la máquina local (Windows):
scp -r "C:/Users/jorge/OneDrive/Escritorio/EDISON_TEK/Flujos" usuario@ip_servidor:/opt/edison-tek-flujos
```

Directorio de trabajo en el servidor: `/opt/edison-tek-flujos`

---

## Paso 2 — Crear entorno virtual e instalar dependencias

```bash
cd /opt/edison-tek-flujos
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Verifica que todo instaló correctamente:

```bash
python -c "import anthropic, fastapi, uvicorn, apscheduler; print('OK')"
```

---

## Paso 3 — Crear el archivo `.env`

```bash
nano /opt/edison-tek-flujos/.env
```

Pega y rellena con los valores reales:

```env
# === API Keys ===
ANTHROPIC_API_KEY=sk-ant-XXXXXXXXXXXXXXXXXXXXXXXX

# === Telegram ===
TELEGRAM_BOT_TOKEN=XXXXXXXXXX:XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
TELEGRAM_CHAT_ID=XXXXXXXXXX

# === Google Drive (opcional) ===
# ID de la carpeta Drive donde crear "Correos Ayuntamiento"
# Dejar vacío = raíz de Mi unidad
DRIVE_PARENT_FOLDER_ID=

# === Webhook — OBLIGATORIO con Pub/Sub ===
# Token para proteger /pipeline/run y /gmail/push
# Generar con: python3 -c "import secrets; print(secrets.token_urlsafe(32))"
WEBHOOK_SECRET=cambia_esto_por_un_secreto_largo

# === Gmail Pub/Sub ===
GOOGLE_CLOUD_PROJECT_ID=nombre-de-tu-proyecto-gcp
PUBSUB_TOPIC_NAME=gmail-push-notifications
```

Permisos seguros:

```bash
chmod 600 /opt/edison-tek-flujos/.env
```

---

## Paso 4 — Colocar credenciales de Google

Necesitas dos archivos. **`credentials.json`** se obtiene de Google Cloud Console
(una sola vez) y **`token.json`** se genera con OAuth2.

### 4a. Obtener `credentials.json`

1. Ir a [https://console.cloud.google.com](https://console.cloud.google.com)
2. Seleccionar o crear el proyecto
3. Activar **Gmail API** y **Google Drive API** en `APIs & Services > Library`
4. Ir a `APIs & Services > Credentials`
5. Crear: `OAuth 2.0 Client ID > Desktop App`
6. Descargar JSON → renombrar a `credentials.json`
7. Copiar al servidor:
   ```bash
   scp credentials.json usuario@ip_servidor:/opt/edison-tek-flujos/
   ```

### 4b. Generar `token.json` (requiere navegador — hacer localmente)

**Importante:** El flujo OAuth2 necesita un navegador. Hazlo en tu máquina local
con el proyecto clonado, luego transfiere el `token.json` resultante:

```bash
# En tu máquina local (Windows), dentro del proyecto:
cd C:\Users\jorge\OneDrive\Escritorio\EDISON_TEK\Flujos
python tools/auth_setup.py
# → se abre el navegador → acepta los permisos
# → se crea token.json en la raíz del proyecto

# Luego copia el token al servidor:
scp token.json usuario@ip_servidor:/opt/edison-tek-flujos/
```

**Scopes autorizados por `auth_setup.py`:**
- `https://www.googleapis.com/auth/gmail.modify`
- `https://www.googleapis.com/auth/drive.file`

Permisos seguros:

```bash
chmod 600 /opt/edison-tek-flujos/token.json
chmod 600 /opt/edison-tek-flujos/credentials.json
```

---

## Paso 5 — Prueba de ejecución manual

Antes de crear el servicio, verifica que todo funciona:

```bash
cd /opt/edison-tek-flujos
source .venv/bin/activate

# Test rápido del pipeline
python tools/run_pipeline.py
```

Deberías ver:
```
==================================================
CLASIFICADOR DE CORREOS - AYUNTAMIENTO
==================================================
[1/3] Obteniendo correos de Gmail...
...
```

Si el pipeline pasa sin error, continúa. Si falla, revisa la sección
[Errores comunes](#errores-comunes) al final de este documento.

---

## Paso 6 — Crear servicio systemd (ejecución 24/7)

```bash
sudo nano /etc/systemd/system/edison-tek.service
```

Contenido del servicio:

```ini
[Unit]
Description=EDISON TEK Agent — Clasificador de correos + Telegram + Webhook
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/edison-tek-flujos
ExecStart=/opt/edison-tek-flujos/.venv/bin/python main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=edison-tek

# Reinicio automático si el proceso muere
KillMode=mixed
TimeoutStopSec=15

[Install]
WantedBy=multi-user.target
```

> Si el servidor no usa el usuario `www-data`, cambia `User=` al usuario que
> tiene permisos de lectura sobre `/opt/edison-tek-flujos`.

Activar y arrancar:

```bash
sudo systemctl daemon-reload
sudo systemctl enable edison-tek
sudo systemctl start edison-tek
```

Verificar estado:

```bash
sudo systemctl status edison-tek
sudo journalctl -u edison-tek -f    # logs en tiempo real
```

---

## Paso 7 — nginx como reverse proxy

nginx hace de proxy entre internet y el webhook FastAPI (localhost:8000).

```bash
sudo apt install -y nginx certbot python3-certbot-nginx
```

Crea el site de nginx:

```bash
sudo nano /etc/nginx/sites-available/edison-tek
```

### Opción A — Solo IP (HTTP, sin Pub/Sub) — instalado actualmente

```nginx
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass         http://127.0.0.1:8000;
        proxy_set_header   Host $host;
        proxy_set_header   X-Real-IP $remote_addr;
        proxy_read_timeout 60s;
    }
}
```

### Opción B — Con dominio + SSL (necesario para Gmail Pub/Sub)

Misma config pero con `server_name tudominio.com;`, luego:

```bash
sudo certbot --nginx -d tudominio.com
# certbot edita el nginx config automáticamente y añade HTTPS
sudo certbot renew --dry-run   # verificar renovación automática
```

Activar y abrir puertos:

```bash
sudo ln -sf /etc/nginx/sites-available/edison-tek /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

sudo ufw allow 80/tcp
sudo ufw allow 22/tcp
# Si tienes SSL:
sudo ufw allow 443/tcp
sudo ufw --force enable
sudo ufw status
```

> El puerto 8000 **no** debe estar expuesto directamente.

---

## Paso 7b — Configurar Google Cloud Pub/Sub

Este paso conecta Gmail con el endpoint `/gmail/push` del servidor.
Necesitas tener `gcloud` CLI instalado, o hacerlo desde la consola web.

### Opción A — gcloud CLI

```bash
# Instalar gcloud si no está
curl https://sdk.cloud.google.com | bash
exec -l $SHELL
gcloud auth login
gcloud config set project <GOOGLE_CLOUD_PROJECT_ID>

# 1. Crear el topic
gcloud pubsub topics create gmail-push-notifications

# 2. Dar permiso a Gmail para publicar en el topic
gcloud pubsub topics add-iam-policy-binding gmail-push-notifications \
    --member="serviceAccount:gmail-api-push@system.gserviceaccount.com" \
    --role="roles/pubsub.publisher"

# 3. Crear la suscripción push apuntando al endpoint
#    Sustituye tudominio.com y TU_WEBHOOK_SECRET
gcloud pubsub subscriptions create gmail-push-sub \
    --topic=gmail-push-notifications \
    --push-endpoint="https://tudominio.com/gmail/push?token=TU_WEBHOOK_SECRET" \
    --ack-deadline=30 \
    --message-retention-duration=600s
```

### Opción B — Google Cloud Console (web)

1. Ir a **Pub/Sub > Topics** → crear topic `gmail-push-notifications`
2. En el topic, ir a **Permisos** → añadir `gmail-api-push@system.gserviceaccount.com`
   con rol `Pub/Sub Publisher`
3. Ir a **Pub/Sub > Subscriptions** → crear suscripción:
   - Tipo: **Push**
   - Endpoint URL: `https://tudominio.com/gmail/push?token=TU_WEBHOOK_SECRET`
   - Acknowledgement deadline: 30 s
   - Message retention: 10 min

### Activar el watch en el buzón

Una vez que el servicio esté arrancado (Paso 8), activa el watch:

```bash
cd /opt/edison-tek-flujos
source .venv/bin/activate
python tools/gmail_watch.py
```

Deberías ver:
```
Gmail watch activo. Topic: projects/<PROJECT>/topics/gmail-push-notifications
Expira: 2026-05-04T12:00:00+00:00
```

El watch se renueva automáticamente cada 6 días desde el scheduler de `main.py`.

---

## Paso 8 — Verificar que todo está activo

```bash
# Estado del servicio
sudo systemctl status edison-tek

# Últimas líneas de log
sudo journalctl -u edison-tek --since "5 minutes ago"

# Confirmar que nginx escucha en 443
ss -tlnp | grep ':443'
```

Deberías ver en los logs:
```
EDISON TEK AGENT — Iniciando...
Activando Gmail watch (Pub/Sub)...
Gmail watch activo. Topic: projects/.../topics/gmail-push-notifications
Ejecutando pipeline inicial...
Telegram bot iniciado en thread.
Scheduler iniciado — pipeline cada 10 min, watch renewal cada 6 días.
Webhook server iniciado en :8000
Todos los servicios activos.
```

Test del webhook desde fuera:

```bash
# Health check HTTPS
curl https://tudominio.com/health
# → {"status":"ok"}

# Simular notificación Pub/Sub (dispara pipeline manualmente)
curl -X POST "https://tudominio.com/gmail/push?token=TU_WEBHOOK_SECRET" \
     -H "Content-Type: application/json" \
     -d '{"message": {"data": ""}}'
# → {"status":"started","message":"Pipeline iniciado por Gmail Pub/Sub"}
```

---

## Agentes registrados

> Actualiza esta sección cada vez que añadas un nuevo agente al proyecto.
> Sin esta lista, el próximo despliegue no sabrá qué instalar ni configurar.

### Agente 1 — Clasificador de correos del Ayuntamiento

| Campo | Valor |
|---|---|
| **Nombre** | `clasificador-correos-ayuntamiento` |
| **Workflow** | `workflows/AGENTE_CLASIFICADOR_CORREOS.md` |
| **Definición** | `workflows/managedAgents.json` |
| **Punto de entrada** | `main.py` (integrado en el proceso principal) |
| **Pipeline** | `tools/run_pipeline.py` |
| **Frecuencia** | Cada 10 minutos (fallback scheduler) + tiempo real (Gmail Pub/Sub) |
| **APIs usadas** | Anthropic Claude API, Gmail API v1, Drive API v3, Google Cloud Pub/Sub |
| **Variables `.env` requeridas** | `ANTHROPIC_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `WEBHOOK_SECRET`, `GOOGLE_CLOUD_PROJECT_ID`, `PUBSUB_TOPIC_NAME` |
| **Variables `.env` opcionales** | `DRIVE_PARENT_FOLDER_ID` |
| **Archivos de credencial** | `credentials.json`, `token.json` |
| **Modelo Claude** | `claude-sonnet-4-6` |

**Qué hace:**
1. `gmail_fetch.py` — Lee correos nuevos del INBOX de Gmail (via historyId incremental)
2. `classify_email.py` — Claude clasifica cada correo: ALTA / MEDIA / BAJA prioridad
3. `drive_save.py` — Guarda resumen en Google Drive, marca correo como leído, notifica por Telegram
4. `gmail_watch.py` — Activa el watch de Gmail Pub/Sub al arrancar y lo renueva cada 6 días

**Bot de Telegram:**
- `tools/telegram_bot.py` corre en thread daemon
- Comandos: `/ultimos`, `/alta`, `/media`, `/baja`, `/stats`, `/ayuda`
- Texto libre → Claude responde usando el historial de correos como contexto

### Agente 3 — Chatbot WhatsApp 3dtone

| Campo | Valor |
|---|---|
| **Nombre** | `chatbot-whatsapp-3dtone` |
| **Workflow** | *(pendiente — sin workflow markdown aún)* |
| **Punto de entrada** | `webhook_server.py` → `POST /whatsapp` |
| **Handler** | `tools/chatbot_3dtone.py` → `handle_message()` |
| **Tools** | `tools/tools_3dtone.py` |
| **Datos** | `data/3dtone/productos.json`, `data/3dtone/faqs.json` |
| **APIs usadas** | Anthropic Claude API, Twilio WhatsApp API (webhook entrante) |
| **Variables `.env` requeridas** | `ANTHROPIC_API_KEY` (ya presente), `TWILIO_AUTH_TOKEN`, `TWILIO_AC_SID` |
| **Modelo Claude** | `claude-haiku-4-5-20251001` |
| **Número Twilio** | +34960165101 |
| **Cliente** | 3dtone.com — accesorios para músicos |

**Qué hace:**
- Recibe mensajes de WhatsApp via webhook Twilio (`POST /whatsapp`)
- Claude procesa el mensaje con tool_use: busca productos, FAQs, lista catálogo
- Responde con TwiML XML (texto plano o con imagen `<Media>` si el producto tiene `imagen_url`)
- Sesiones en memoria por número de teléfono (sin base de datos)
- No tiene thread propio — webhook síncrono dentro del FastAPI existente

**Configurar en Twilio Console:**
- Messaging → Senders → +34960165101 → "A Message Comes In"
- URL: `http://178.104.155.156/whatsapp` | Method: `POST`
- Una vez con dominio+SSL: `https://tudominio.com/whatsapp`

**Widget WordPress:**
- Archivo: `tools/whatsapp_widget.js`
- Instalar plugin WPCode → Header & Footer → Footer → pegar `<script>` con el contenido del archivo
- Botón abre: `https://wa.me/34960165101?text=Hola...`

**Actualizar datos del catálogo:**
1. Editar `data/3dtone/productos.json` o `data/3dtone/faqs.json` en el servidor
2. `sudo systemctl restart edison-tek` (los JSON se cachean en memoria al arrancar)

**Nota nginx:** Si la validación de firma Twilio falla, verificar que nginx reenvía el host correcto:
`proxy_set_header Host $http_host;` en `/etc/nginx/sites-available/edison-tek`

---

## Plantilla para registrar un nuevo agente

Cuando crees un nuevo agente, añade una sección como esta antes de
[Errores comunes](#errores-comunes) y actualiza el `.env` si corresponde:

```markdown
### Agente N — <Nombre del agente>

| Campo | Valor |
|---|---|
| **Nombre** | `nombre-identificador` |
| **Workflow** | `workflows/NOMBRE_WORKFLOW.md` |
| **Definición** | `workflows/managedAgents.json` (o nuevo archivo JSON) |
| **Punto de entrada** | `main.py` / `tools/nuevo_script.py` |
| **Frecuencia** | Cada X minutos / evento / manual |
| **APIs usadas** | ... |
| **Variables `.env` requeridas** | `NUEVA_API_KEY`, ... |
| **Variables `.env` opcionales** | ... |
| **Archivos de credencial** | ... |
| **Modelo Claude** | `claude-sonnet-4-6` |

**Qué hace:**
- Descripción del flujo paso a paso

**Cambios en `main.py`:**
- Si el agente necesita un nuevo thread/scheduler, documenta el cambio aquí

**Cambios en `requirements.txt`:**
- Lista las nuevas dependencias añadidas
```

Después de añadir el agente a esta sección:
1. Actualiza `.env` con las nuevas variables
2. Reinicia el servicio: `sudo systemctl restart edison-tek`
3. Verifica los logs: `sudo journalctl -u edison-tek -f`

---

## Comandos de operación habitual

```bash
# Ver logs en tiempo real
sudo journalctl -u edison-tek -f

# Reiniciar el agente (tras cambios en código o .env)
sudo systemctl restart edison-tek

# Detener
sudo systemctl stop edison-tek

# Estado
sudo systemctl status edison-tek

# Health check HTTPS
curl https://tudominio.com/health

# Disparar pipeline manualmente (token en header)
curl -X POST https://tudominio.com/pipeline/run \
     -H "X-Webhook-Token: <WEBHOOK_SECRET>"

# Simular notificación Pub/Sub
curl -X POST "https://tudominio.com/gmail/push?token=<WEBHOOK_SECRET>" \
     -H "Content-Type: application/json" \
     -d '{"message": {"data": ""}}'

# Renovar Gmail watch manualmente (si algo falla)
cd /opt/edison-tek-flujos && source .venv/bin/activate && python tools/gmail_watch.py

# Ver expiración actual del watch
cat /opt/edison-tek-flujos/.tmp/watch_expiry.json

# Ver historial de correos procesados
cat /opt/edison-tek-flujos/.tmp/emails_history.json | python3 -m json.tool | head -100
```

---

## Actualizar el código

```bash
cd /opt/edison-tek-flujos
git pull origin main
source .venv/bin/activate
pip install -r requirements.txt   # solo si requirements.txt cambió
sudo systemctl restart edison-tek
sudo journalctl -u edison-tek -f
```

---

## Renovar token OAuth2 (si expira)

El `token.json` se renueva automáticamente mientras el `refresh_token` sea válido.
Si `gmail_fetch.py` lanza `invalid_grant` o `RefreshError`, el token fue revocado
y hay que regenerarlo:

```bash
# En tu máquina local:
cd C:\Users\jorge\OneDrive\Escritorio\EDISON_TEK\Flujos
del token.json
python tools/auth_setup.py       # abre navegador, acepta permisos

# Copia el nuevo token al servidor:
scp token.json usuario@ip_servidor:/opt/edison-tek-flujos/
chmod 600 /opt/edison-tek-flujos/token.json

# Reinicia el servicio:
sudo systemctl restart edison-tek
```

---

## Errores comunes

| Error | Causa | Solución |
|---|---|---|
| `token.json not found` | No se ejecutó `auth_setup.py` | Generar localmente y copiar al servidor |
| `invalid_grant` / `RefreshError` | Token revocado o expirado | Ver sección "Renovar token OAuth2" |
| `ANTHROPIC_API_KEY no definida` | Falta en `.env` | Añadir la key y `systemctl restart` |
| `credentials.json not found` | No está en la raíz | Descargar de Google Cloud Console |
| `403 insufficient permissions` | Scopes insuficientes | Borrar `token.json` y regenerar |
| `Gmail API / Drive API not enabled` | APIs no activadas | Activar en console.cloud.google.com |
| `TELEGRAM_BOT_TOKEN inválido` | Token incorrecto | Verificar con @BotFather |
| `Address already in use :8000` | Puerto ocupado | `sudo fuser -k 8000/tcp` y reiniciar |
| `ModuleNotFoundError` | Dependencia no instalada | `pip install -r requirements.txt` |
| Bot thread caído (se reinicia solo) | Excepción en el loop de Telegram | Ver logs: `journalctl -u edison-tek -n 50` |
| `GOOGLE_CLOUD_PROJECT_ID no definida` | Falta en `.env` | Añadir la variable y `systemctl restart` |
| `404 subscription not found` | Suscripción Pub/Sub no creada | Ejecutar paso 7b (crear suscripción push) |
| Gmail watch no se activa al arrancar | Pub/Sub API no habilitada o topic incorrecto | `python tools/gmail_watch.py` para ver el error exacto |
| Pub/Sub no llega al endpoint | nginx mal configurado o firewall | `curl https://tudominio.com/health` y revisar logs de nginx: `tail /var/log/nginx/error.log` |
| Certificado SSL caducado | certbot no renovó automáticamente | `sudo certbot renew` y `sudo systemctl reload nginx` |

---

## Estructura de directorios en el servidor

```
/opt/edison-tek-flujos/
  .env                        ← secretos (chmod 600) — incluye WEBHOOK_SECRET, PUBSUB vars
  credentials.json            ← OAuth2 client secrets (chmod 600)
  token.json                  ← OAuth2 token (chmod 600, auto-renovado)
  main.py                     ← punto de entrada 24/7
  webhook_server.py           ← FastAPI :8000
  requirements.txt
  CLAUDE.md
  DEPLOY_LINUX.md             ← este archivo
  .venv/                      ← entorno virtual Python
  tools/
    auth_setup.py
    gmail_fetch.py
    gmail_watch.py              ← watch Pub/Sub (nuevo)
    classify_email.py
    drive_save.py
    run_pipeline.py
    telegram_bot.py
    telegram_notify.py
  workflows/
    AGENTE_CLASIFICADOR_CORREOS.md
    clasificador_correos_ayuntamiento.md
    managedAgents.json
  .tmp/                       ← archivos intermedios (regenerables)
    emails_raw.json
    emails_classified.json
    emails_history.json
    processed_ids.json
    last_history_id.json
    watch_expiry.json           ← expiración del Gmail watch (nuevo)
    bot.log
/etc/nginx/sites-available/
  edison-tek                  ← config nginx (creado en paso 7)
/etc/systemd/system/
  edison-tek.service          ← servicio systemd (creado en paso 6)
```
