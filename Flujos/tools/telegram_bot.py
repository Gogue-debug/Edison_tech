"""
telegram_bot.py — Bot de Telegram para consultar el historial de correos

Mantén este script corriendo continuamente (python tools/telegram_bot.py).
Responde a mensajes en lenguaje natural usando Claude como motor.

Comandos directos (sin coste de API):
  /ultimos [N]  — últimos N correos procesados (defecto: 5)
  /alta         — correos de Alta Importancia
  /media        — correos de Importancia Media
  /baja         — correos de Prioridad Baja
  /stats        — resumen estadístico
  /chatid       — muestra tu chat_id (para configurar .env)
  /ayuda        — lista de comandos

Cualquier otro texto → Claude lo interpreta con el historial como contexto.
"""

import json
import os
import sys
import time
from pathlib import Path

import anthropic
import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)

HISTORY_PATH = BASE_DIR / ".tmp" / "emails_history.json"
TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")

PRIORITY_LABELS = {
    "ALTA":  "Alta Importancia",
    "MEDIA": "Importancia Media",
    "BAJA":  "Prioridad Baja",
}
PRIORITY_ICONS = {"ALTA": "🔴", "MEDIA": "🟡", "BAJA": "🟢"}


# ---------------------------------------------------------------------------
# Telegram helpers
# ---------------------------------------------------------------------------

POLL_TIMEOUT = 20  # segundos que Telegram espera antes de responder vacío


def tg(method: str, req_timeout: int = 15, **kwargs) -> dict:
    resp = requests.post(
        TELEGRAM_API.format(token=TOKEN, method=method),
        json=kwargs,
        timeout=req_timeout,
    )
    return resp.json()


def send(chat_id: int, text: str):
    tg("sendMessage", chat_id=chat_id, text=text, parse_mode="HTML")


def get_updates(offset: int) -> list:
    # req_timeout debe ser mayor que el timeout de Telegram
    result = tg(
        "getUpdates",
        req_timeout=POLL_TIMEOUT + 5,
        offset=offset,
        timeout=POLL_TIMEOUT,
        allowed_updates=["message"],
    )
    return result.get("result", [])


# ---------------------------------------------------------------------------
# History helpers
# ---------------------------------------------------------------------------

def load_history() -> list[dict]:
    if not HISTORY_PATH.exists():
        return []
    return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))


def history_to_context(history: list[dict], max_entries: int = 30) -> str:
    if not history:
        return "No hay correos procesados todavía."
    lines = []
    for i, e in enumerate(history[:max_entries], 1):
        priority = e.get("priority", "?")
        icon     = PRIORITY_ICONS.get(priority, "⚪")
        folder   = PRIORITY_LABELS.get(priority, priority)
        lines.append(
            f"{i}. {icon} [{folder}] {e.get('subject','')[:60]}\n"
            f"   De: {e.get('sender','')[:50]}\n"
            f"   Fecha: {e.get('processed_at','')[:16]}\n"
            f"   Resumen: {e.get('summary','')[:120]}"
        )
    return "\n\n".join(lines)


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------

def cmd_ultimos(chat_id: int, args: str):
    try:
        n = int(args.strip()) if args.strip() else 5
        n = min(max(n, 1), 20)
    except ValueError:
        n = 5

    history = load_history()
    if not history:
        send(chat_id, "No hay correos procesados todavía.")
        return

    entries = history[:n]
    lines = [f"<b>Últimos {len(entries)} correos procesados:</b>\n"]
    for i, e in enumerate(entries, 1):
        priority = e.get("priority", "?")
        icon     = PRIORITY_ICONS.get(priority, "⚪")
        folder   = PRIORITY_LABELS.get(priority, priority)
        subject  = e.get("subject", "(Sin asunto)")[:60]
        sender   = e.get("sender", "")[:40]
        date     = e.get("processed_at", "")[:16]
        link     = e.get("link", "")
        lines.append(
            f'{i}. {icon} <b>{subject}</b>\n'
            f'   De: {sender}\n'
            f'   Carpeta: {folder}\n'
            f'   Fecha: {date}\n'
            f'   <a href="{link}">Ver en Gmail</a>'
        )
    send(chat_id, "\n\n".join(lines))


def cmd_filtrar(chat_id: int, priority: str):
    history = load_history()
    filtered = [e for e in history if e.get("priority") == priority]
    folder   = PRIORITY_LABELS.get(priority, priority)
    icon     = PRIORITY_ICONS.get(priority, "⚪")

    if not filtered:
        send(chat_id, f"No hay correos en {folder} todavía.")
        return

    lines = [f"<b>{icon} {folder} ({len(filtered)} correos):</b>\n"]
    for i, e in enumerate(filtered[:15], 1):
        subject = e.get("subject", "(Sin asunto)")[:60]
        sender  = e.get("sender", "")[:40]
        date    = e.get("processed_at", "")[:16]
        link    = e.get("link", "")
        lines.append(
            f'{i}. <b>{subject}</b>\n'
            f'   De: {sender} | {date}\n'
            f'   <a href="{link}">Ver en Gmail</a>'
        )
    if len(filtered) > 15:
        lines.append(f"\n... y {len(filtered) - 15} más.")
    send(chat_id, "\n\n".join(lines))


def cmd_stats(chat_id: int):
    history = load_history()
    if not history:
        send(chat_id, "No hay correos procesados todavía.")
        return

    alta  = sum(1 for e in history if e.get("priority") == "ALTA")
    media = sum(1 for e in history if e.get("priority") == "MEDIA")
    baja  = sum(1 for e in history if e.get("priority") == "BAJA")
    total = len(history)

    ultimo = history[0].get("processed_at", "")[:16] if history else "-"

    text = (
        f"<b>Estadísticas del clasificador</b>\n\n"
        f"Total procesados: <b>{total}</b>\n\n"
        f"🔴 Alta Importancia:  <b>{alta}</b>\n"
        f"🟡 Importancia Media: <b>{media}</b>\n"
        f"🟢 Prioridad Baja:    <b>{baja}</b>\n\n"
        f"Último procesado: {ultimo}"
    )
    send(chat_id, text)


def cmd_ayuda(chat_id: int):
    text = (
        "<b>Comandos disponibles:</b>\n\n"
        "/ultimos [N] — últimos N correos (defecto: 5)\n"
        "/alta — correos de Alta Importancia\n"
        "/media — correos de Importancia Media\n"
        "/baja — correos de Prioridad Baja\n"
        "/stats — resumen estadístico\n"
        "/chatid — tu ID de chat\n"
        "/ayuda — este mensaje\n\n"
        "También puedes escribir en lenguaje natural, por ejemplo:\n"
        "<i>«resume los últimos 3 correos importantes»</i>"
    )
    send(chat_id, text)


def cmd_free_text(chat_id: int, text: str):
    """Consulta libre: usa Claude con el historial como contexto."""
    if not ANTHROPIC_KEY:
        send(chat_id, "ANTHROPIC_API_KEY no configurada en .env")
        return

    history = load_history()
    context = history_to_context(history, max_entries=30)

    client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=600,
        system=(
            "Eres el asistente de gestión de correos del ayuntamiento. "
            "Tienes acceso al historial de correos clasificados. "
            "Responde de forma concisa y clara. "
            "Usa el historial para responder la pregunta del usuario."
        ),
        messages=[
            {
                "role": "user",
                "content": f"HISTORIAL DE CORREOS PROCESADOS:\n\n{context}\n\n---\nPREGUNTA: {text}",
            }
        ],
    )
    send(chat_id, response.content[0].text)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def handle_message(message: dict):
    chat_id = message["chat"]["id"]
    text    = message.get("text", "").strip()

    if not text:
        return

    if text.startswith("/chatid"):
        send(chat_id, f"Tu chat_id es: <b>{chat_id}</b>\nPégalo en el .env como TELEGRAM_CHAT_ID={chat_id}")

    elif text.startswith("/ultimos"):
        args = text[len("/ultimos"):].strip()
        cmd_ultimos(chat_id, args)

    elif text.startswith("/alta"):
        cmd_filtrar(chat_id, "ALTA")

    elif text.startswith("/media"):
        cmd_filtrar(chat_id, "MEDIA")

    elif text.startswith("/baja"):
        cmd_filtrar(chat_id, "BAJA")

    elif text.startswith("/stats"):
        cmd_stats(chat_id)

    elif text.startswith("/ayuda") or text.startswith("/help") or text.startswith("/start"):
        cmd_ayuda(chat_id)

    else:
        cmd_free_text(chat_id, text)


def main():
    if not TOKEN:
        print("ERROR: TELEGRAM_BOT_TOKEN no está en .env")
        sys.exit(1)

    # Verificar conexión
    me = tg("getMe")
    if not me.get("ok"):
        print(f"ERROR: Token inválido — {me}")
        sys.exit(1)

    bot_name = me["result"]["username"]
    print(f"Bot iniciado: @{bot_name}")

    # Advertir si TELEGRAM_CHAT_ID parece ser el username del bot en lugar de un chat_id numérico
    chat_id_env = os.getenv("TELEGRAM_CHAT_ID", "")
    if chat_id_env.startswith("@") or chat_id_env == bot_name:
        print()
        print("AVISO: TELEGRAM_CHAT_ID parece ser el username del bot, no tu chat personal.")
        print("Para recibir notificaciones correctamente:")
        print(f"  1. Abre Telegram y escribe /chatid al bot @{bot_name}")
        print("  2. Copia el numero que te devuelva")
        print("  3. Ponlo en .env como TELEGRAM_CHAT_ID=<ese_numero>")
        print()

    print("Esperando mensajes... (Ctrl+C para detener)")

    offset = 0
    while True:
        try:
            updates = get_updates(offset)
            for update in updates:
                offset = update["update_id"] + 1
                if "message" in update:
                    handle_message(update["message"])
        except KeyboardInterrupt:
            print("\nBot detenido.")
            break
        except Exception as e:
            print(f"Error en el bucle: {e}")
            time.sleep(5)


run = main

if __name__ == "__main__":
    main()
