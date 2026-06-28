"""
main.py — Punto de entrada único para despliegue 24/7

Arranca en paralelo:
  - Telegram bot clasificador (thread daemon, long-polling) — Agente 1
  - Telegram bot ciudadano (thread daemon, long-polling)   — Agente 2
  - Pipeline de correos (APScheduler, cada 10 minutos)
  - Webhook server FastAPI (pipeline trigger + webhook WhatsApp 3dtone) — Agente 3

Uso:
    python main.py
"""

import sys
import threading
import time
import logging
from pathlib import Path

# Asegurar que tools/ está en el path
sys.path.insert(0, str(Path(__file__).parent / "tools"))
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)

from apscheduler.schedulers.background import BackgroundScheduler
import uvicorn

from tools.telegram_bot import run as run_bot
from tools.chatbot_ayuntamiento import main as run_ciudadano_bot
from tools.chatbot_godella import run_godella_bot
from tools.run_pipeline import run as run_pipeline
from tools.gmail_watch import renew_watch
import tools.chatbot_3dtone  # noqa: F401 — inicializa sesiones del chatbot WhatsApp 3dtone
from webhook_server import app as webhook_app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("main")

PIPELINE_INTERVAL_MINUTES = 10
WATCH_RENEWAL_DAYS = 6  # Gmail watch expira a los 7 días


def start_bot_thread():
    t = threading.Thread(target=run_bot, name="telegram-bot", daemon=True)
    t.start()
    log.info("Telegram bot (clasificador) iniciado en thread.")
    return t


def start_ciudadano_bot_thread():
    t = threading.Thread(target=run_ciudadano_bot, name="telegram-ciudadano", daemon=True)
    t.start()
    log.info("Telegram bot (ciudadano) iniciado en thread.")
    return t


def start_godella_bot_thread():
    t = threading.Thread(target=run_godella_bot, name="telegram-godella", daemon=True)
    t.start()
    log.info("Telegram bot (Godella Assist) iniciado en thread.")
    return t


def start_scheduler():
    scheduler = BackgroundScheduler(timezone="Europe/Madrid")
    scheduler.add_job(
        run_pipeline,
        trigger="interval",
        minutes=PIPELINE_INTERVAL_MINUTES,
        id="email_pipeline",
        name="Clasificador de correos",
        misfire_grace_time=60,
    )
    scheduler.add_job(
        renew_watch,
        trigger="interval",
        days=WATCH_RENEWAL_DAYS,
        id="gmail_watch_renewal",
        name="Renovación Gmail watch",
        misfire_grace_time=3600,
    )
    scheduler.start()
    log.info(f"Scheduler iniciado — pipeline cada {PIPELINE_INTERVAL_MINUTES} min, watch renewal cada {WATCH_RENEWAL_DAYS} días.")
    return scheduler


def start_webhook_server():
    t = threading.Thread(
        target=uvicorn.run,
        kwargs={"app": webhook_app, "host": "0.0.0.0", "port": 8000, "log_level": "warning"},
        name="webhook-server",
        daemon=True,
    )
    t.start()
    log.info("Webhook server iniciado en :8000")
    return t


if __name__ == "__main__":
    log.info("=" * 50)
    log.info("EDISON TEK AGENT — Iniciando...")
    log.info("=" * 50)

    # Activar/renovar Gmail watch al arrancar
    log.info("Activando Gmail watch (Pub/Sub)...")
    try:
        renew_watch()
    except Exception as e:
        log.warning(f"Gmail watch no activado (continuando sin Pub/Sub): {e}")

    # Ejecutar pipeline una vez al arrancar para no esperar 10 min
    log.info("Ejecutando pipeline inicial...")
    try:
        run_pipeline()
    except Exception as e:
        log.warning(f"Pipeline inicial falló (continuando): {e}")

    # Arrancar componentes
    bot_thread = start_bot_thread()
    ciudadano_thread = start_ciudadano_bot_thread()
    godella_thread = start_godella_bot_thread()
    scheduler = start_scheduler()
    webhook_thread = start_webhook_server()

    log.info("Chatbot WhatsApp 3dtone activo (webhook en POST /whatsapp)")
    log.info("Chatbot Godella Assist activo (long-polling)")
    log.info("Todos los servicios activos. Ctrl+C para detener.")

    try:
        while True:
            time.sleep(60)
            if not bot_thread.is_alive():
                log.warning("Bot clasificador caído — reiniciando...")
                bot_thread = start_bot_thread()
            if not ciudadano_thread.is_alive():
                log.warning("Bot ciudadano caído — reiniciando...")
                ciudadano_thread = start_ciudadano_bot_thread()
            if not godella_thread.is_alive():
                log.warning("Bot Godella caído — reiniciando...")
                godella_thread = start_godella_bot_thread()
    except (KeyboardInterrupt, SystemExit):
        log.info("Deteniendo servicios...")
        scheduler.shutdown(wait=False)
        log.info("Agente detenido.")
