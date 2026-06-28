"""
chatbot_godella.py — Chatbot ciudadano para el Ayuntamiento de Godella

Bot de Telegram con arquitectura SKILL INJECTION.
El CORE se carga siempre. La SKILL se inyecta según el intent detectado en el mensaje.
No usa tool_use ni archivos JSON: toda la información está en skills_godella.py.

Configuración requerida en .env:
  ANTHROPIC_API_KEY      — clave de Anthropic
  TELEGRAM_GODELLA_TOKEN — token del bot creado en @BotFather para Godella

Arranque (standalone):
  python tools/chatbot_godella.py

Comandos del bot:
  /start    — bienvenida y presentación
  /ayuda    — qué puede hacer el bot
  /contacto — datos de contacto del ayuntamiento
  /reset    — borrar historial de la sesión actual
"""

import os
import sys
import time
import traceback
from pathlib import Path
from collections import defaultdict

import anthropic
import requests
from dotenv import load_dotenv

# Skill injection — no tool_use
sys.path.insert(0, str(Path(__file__).parent))
from skills_godella import build_system_prompt

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

TOKEN         = os.getenv("TELEGRAM_GODELLA_TOKEN", "")
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")

MODEL        = "claude-haiku-4-5-20251001"
MAX_TOKENS   = 600
POLL_TIMEOUT = 20
MAX_HISTORY  = 10   # turnos de conversación por sesión (usuario + asistente)

TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"

# ---------------------------------------------------------------------------
# Sesiones (historial por chat_id, en memoria)
# ---------------------------------------------------------------------------

sessions: dict[int, list[dict]] = defaultdict(list)


def get_history(chat_id: int) -> list[dict]:
    return sessions[chat_id]


def add_turn(chat_id: int, role: str, content: str):
    sessions[chat_id].append({"role": role, "content": content})
    if len(sessions[chat_id]) > MAX_HISTORY * 2:
        sessions[chat_id] = sessions[chat_id][-(MAX_HISTORY * 2):]


def reset_session(chat_id: int):
    sessions[chat_id] = []


# ---------------------------------------------------------------------------
# Telegram helpers
# ---------------------------------------------------------------------------

def tg(method: str, req_timeout: int = 15, **kwargs) -> dict:
    resp = requests.post(
        TELEGRAM_API.format(token=TOKEN, method=method),
        json=kwargs,
        timeout=req_timeout,
    )
    return resp.json()


def send(chat_id: int, text: str):
    if len(text) > 4000:
        text = text[:3997] + "..."
    result = tg("sendMessage", chat_id=chat_id, text=text)
    if not result.get("ok"):
        print(f"[SEND ERROR] chat_id={chat_id} error={result.get('description')} text_preview={text[:80]}")


def send_typing(chat_id: int):
    tg("sendChatAction", chat_id=chat_id, action="typing")


def get_updates(offset: int) -> list:
    result = tg(
        "getUpdates",
        req_timeout=POLL_TIMEOUT + 5,
        offset=offset,
        timeout=POLL_TIMEOUT,
        allowed_updates=["message"],
    )
    if not result.get("ok"):
        raise RuntimeError(f"getUpdates error {result.get('error_code')}: {result.get('description')}")
    return result.get("result", [])


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------

MSG_START = (
    "Bienvenido/a a Godella Assist, el asistente virtual oficial del "
    "Ayuntamiento de Godella.\n\n"
    "Puedo ayudarle con tramites, padron municipal, tributos, urbanismo, "
    "servicios sociales, cita previa y mucho mas.\n\n"
    "Escribame su consulta "
    "o use /ayuda para ver que puedo hacer por usted."
)

MSG_AYUDA = (
    "En que puedo ayudarle?\n\n"
    "Puede preguntarme sobre:\n"
    "- Sede electronica y registro de instancias\n"
    "- Empadronamiento y certificados de residencia\n"
    "- IBI, IVTM, tasas y pagos municipales\n"
    "- Licencias de obras, vados y urbanismo\n"
    "- Servicios sociales, dependencia, educacion, cultura y deporte\n"
    "- Contacto por departamento y cita previa\n\n"
    "Comandos disponibles:\n"
    "/contacto - datos de contacto del ayuntamiento\n"
    "/reset - borrar historial de esta conversacion\n\n"
    "Simplemente escribame su consulta en lenguaje natural."
)

MSG_CONTACTO = (
    "Ayuntamiento de Godella\n\n"
    "Direccion: C/ Major, 45 - 46110 Godella (Valencia)\n"
    "Telefono: 963 638 056\n"
    "Email general: alcaldia@godella.es\n"
    "Registro / cita previa: registre@godella.es\n"
    "Ayuda sede electronica: oficinavirtual@godella.es\n\n"
    "Web: https://www.godella.es\n"
    "Sede electronica: https://sede.godella.es\n"
    "Cita previa: https://citaprevia.godella.es\n"
    "Pagos tributarios: https://ovt.godella.es\n\n"
    "Horario de atencion presencial: lunes y jueves, 9:30-13:30 h\n"
    "(Confirme llamando, puede variar.)"
)

MSG_RESET = "Historial borrado. Puede comenzar una nueva consulta cuando quiera."


def cmd_start(chat_id: int):
    reset_session(chat_id)
    send(chat_id, MSG_START)


def cmd_ayuda(chat_id: int):
    send(chat_id, MSG_AYUDA)


def cmd_contacto(chat_id: int):
    send(chat_id, MSG_CONTACTO)


def cmd_reset(chat_id: int):
    reset_session(chat_id)
    send(chat_id, MSG_RESET)


def cmd_free_text(chat_id: int, user_text: str):
    """
    Consulta libre con SKILL INJECTION:
    1. build_system_prompt(user_text) → CORE + SKILL detectada
    2. Una sola llamada a Claude (no hay tool_use, siempre end_turn)
    """
    if not ANTHROPIC_KEY:
        send(chat_id, "Error de configuracion: ANTHROPIC_API_KEY no definida.")
        return

    send_typing(chat_id)

    system_prompt = build_system_prompt(user_text)
    messages = list(get_history(chat_id)) + [{"role": "user", "content": user_text}]

    client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system_prompt,
            messages=messages,
        )

        text_blocks = [b.text for b in response.content if hasattr(b, "text")]
        reply = "\n".join(text_blocks).strip()

        add_turn(chat_id, "user", user_text)
        add_turn(chat_id, "assistant", reply)
        send(chat_id, reply)

    except Exception as e:
        print(f"[ERROR cmd_free_text] {e}")
        traceback.print_exc()
        send(chat_id, "Lo siento, ha ocurrido un error tecnico. Por favor, intentelo de nuevo en unos momentos.")


# ---------------------------------------------------------------------------
# Message dispatcher
# ---------------------------------------------------------------------------

def handle_message(message: dict):
    chat_id = message["chat"]["id"]
    text    = message.get("text", "").strip()

    if not text:
        return

    print(f"[godella][{chat_id}] {text[:80]}")

    if text.startswith("/start"):
        cmd_start(chat_id)
    elif text.startswith("/ayuda") or text.startswith("/help"):
        cmd_ayuda(chat_id)
    elif text.startswith("/contacto"):
        cmd_contacto(chat_id)
    elif text.startswith("/reset"):
        cmd_reset(chat_id)
    elif text.startswith("/"):
        send(chat_id, "Comando no reconocido. Use /ayuda para ver los comandos disponibles.")
    else:
        cmd_free_text(chat_id, text)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def run_godella_bot():
    if not TOKEN:
        print("ERROR: TELEGRAM_GODELLA_TOKEN no esta en .env")
        print("Crea un nuevo bot en @BotFather y anade el token como TELEGRAM_GODELLA_TOKEN")
        sys.exit(1)

    me = tg("getMe")
    if not me.get("ok"):
        print(f"ERROR: Token invalido — {me}")
        sys.exit(1)

    bot_name = me["result"]["username"]
    print(f"Godella Assist iniciado: @{bot_name}")
    print(f"Modelo: {MODEL}")
    print("Esperando mensajes... (Ctrl+C para detener)\n")

    offset = 0
    while True:
        try:
            updates = get_updates(offset)
            for update in updates:
                offset = update["update_id"] + 1
                if "message" in update:
                    handle_message(update["message"])
        except KeyboardInterrupt:
            print("\nBot Godella detenido.")
            break
        except Exception as e:
            print(f"[ERROR loop godella] {e}")
            traceback.print_exc()
            time.sleep(5)


if __name__ == "__main__":
    run_godella_bot()
