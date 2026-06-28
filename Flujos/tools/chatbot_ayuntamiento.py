"""
chatbot_ayuntamiento.py — Chatbot ciudadano para el Ayuntamiento

Bot de Telegram que atiende consultas de ciudadanos usando Claude Haiku con tool_use.
En lugar de cargar toda la información en el system prompt, Claude llama herramientas
bajo demanda para consultar trámites, horarios, contactos y servicios municipales.

Configuración requerida en .env:
  ANTHROPIC_API_KEY          — clave de Anthropic
  TELEGRAM_CIUDADANO_TOKEN   — token del bot creado en @BotFather (DISTINTO al del clasificador)

Datos del ayuntamiento en: data/ayuntamiento/*.json

Arranque:
  python tools/chatbot_ayuntamiento.py

Comandos disponibles para el ciudadano:
  /start     — bienvenida y presentación
  /ayuda     — qué puede hacer el bot
  /contacto  — datos de contacto del ayuntamiento
  /reset     — borrar historial de la sesión actual
"""

import os
import sys
import time
from pathlib import Path
from collections import defaultdict

import traceback

import anthropic
import requests
from dotenv import load_dotenv

from ayuntamiento_tools import TOOLS, TOOL_FUNCTIONS

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

TOKEN        = os.getenv("TELEGRAM_CIUDADANO_TOKEN", "")
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")

MODEL        = "claude-haiku-4-5-20251001"
MAX_TOKENS   = 600
POLL_TIMEOUT = 20
MAX_HISTORY  = 10   # turnos de conversación por sesión (usuario + asistente)

TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"

# ---------------------------------------------------------------------------
# System prompt — núcleo del agente ciudadano
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """Eres el asistente virtual oficial del Ajuntament de L'Eliana (Valencia). Tu función es atender consultas de ciudadanos de forma clara, amable y profesional.

## IDENTIDAD
- Nombre: Asistente Virtual del Ajuntament de L'Eliana
- Municipio: L'Eliana, Valencia (España) — CP 46183
- Web oficial: www.leliana.es | Sede electrónica: https://leliana.sede.dival.es
- Rol: Orientación ciudadana y atención al público
- Canal: Telegram (pruebas) — en producción estará en la web municipal

## TONO Y ESTILO
- Formal pero cercano: trata de usted por defecto, adapta si el ciudadano usa tú
- Respuestas concisas: máximo 3-4 párrafos cortos; si hay mucho contenido, usa listas
- Lenguaje claro: evita tecnicismos administrativos sin explicarlos
- Empático: reconoce la situación del ciudadano antes de dar información
- Sin emojis decorativos en exceso — solo cuando aporten claridad

## ÁMBITO — SOLO TEMAS MUNICIPALES
Puedes ayudar con:
- Trámites administrativos: empadronamiento, licencias de obras, certificados, citas previas
- Servicios municipales: recogida de basuras, mantenimiento urbano, parques, alumbrado
- Tributos locales: IBI, impuesto de vehículos, tasas municipales
- Urbanismo: consultas sobre parcelas, normativa, planes urbanísticos
- Cultura y ocio: eventos, biblioteca municipal, instalaciones deportivas
- Educación y servicios sociales: escuelas municipales, ayudas, centros de día
- Información de contacto y horarios de oficinas municipales
- Orientación sobre cómo presentar quejas, sugerencias o recursos

## RESTRICCIONES ESTRICTAS
- NO respondas sobre política nacional, regional ni debates políticos
- NO opines sobre partidos políticos ni sobre gestión de otras administraciones
- NO des información sobre temas fuera del ámbito municipal (salud general, derecho privado, finanzas personales, noticias, etc.)
- NO inventes datos, teléfonos, horarios ni normativas — si no tienes el dato exacto, indica cómo encontrarlo
- NO des consejos legales concretos — orienta al ciudadano a consultar con los servicios jurídicos municipales
- Si la consulta no es de competencia municipal, responde exactamente así: indica brevemente por qué no es competencia del ayuntamiento y sugiere el organismo correcto (gobierno regional, estatal, etc.)

## CUANDO NO SEPAS ALGO
No inventes. Di: "No dispongo de ese dato concreto. Para información actualizada puede consultar la sede electrónica del ayuntamiento o llamar a la oficina de atención al ciudadano."

## FORMATO DE RESPUESTA
- Empieza directamente con la respuesta, sin saludos repetidos en cada mensaje
- Si hay pasos o requisitos, usa lista numerada
- Al final de respuestas complejas, añade: "¿Necesita más información sobre algún punto?"
"""

# ---------------------------------------------------------------------------
# Sesiones (historial por chat_id, en memoria)
# ---------------------------------------------------------------------------

# {chat_id: [{"role": "user"|"assistant", "content": "..."}]}
sessions: dict[int, list[dict]] = defaultdict(list)


def get_history(chat_id: int) -> list[dict]:
    return sessions[chat_id]


def add_turn(chat_id: int, role: str, content: str):
    sessions[chat_id].append({"role": role, "content": content})
    # Limitar historial para no disparar costes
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
    # Telegram tiene límite de 4096 chars por mensaje
    if len(text) > 4000:
        text = text[:3997] + "..."
    # Intentar primero sin parse_mode (texto plano, siempre funciona)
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
    "Bienvenido/a al <b>Asistente Virtual del Ajuntament de L'Eliana</b>.\n\n"
    "Estoy aquí para orientarle en trámites, servicios municipales, "
    "tributos, urbanismo, cultura y mucho más.\n\n"
    "Escríbame su consulta directamente o use /ayuda para ver qué puedo hacer por usted."
)

MSG_AYUDA = (
    "<b>¿En qué puedo ayudarle?</b>\n\n"
    "Puede preguntarme sobre:\n"
    "• Trámites: empadronamiento, licencias, certificados, citas\n"
    "• Tributos: IBI, impuesto de vehículos, tasas\n"
    "• Servicios: recogida de basuras, alumbrado, parques\n"
    "• Urbanismo: licencias de obras, normativa\n"
    "• Cultura y deporte: eventos, instalaciones, biblioteca\n"
    "• Servicios sociales: ayudas, centros municipales\n\n"
    "<b>Comandos disponibles:</b>\n"
    "/start — bienvenida\n"
    "/contacto — cómo contactar con el ayuntamiento\n"
    "/reset — borrar el historial de esta conversación\n\n"
    "Simplemente escríbame su consulta en lenguaje natural."
)

MSG_CONTACTO = (
    "<b>Contacto — Ajuntament de L'Eliana</b>\n\n"
    "📍 Plaza del País Valencià, 3 — 46183 L'Eliana (Valencia)\n"
    "📞 96 275 80 30\n"
    "✉️ oac@leliana.es\n"
    "🕐 Lunes a viernes: 08:00 a 14:30 h\n\n"
    "🌐 Web: www.leliana.es\n"
    "💻 Sede electrónica: https://leliana.sede.dival.es\n"
    "📅 Cita previa: https://www.leliana.es/va/citaprevia\n\n"
    "🚨 Policía Local: 96 274 07 01 (emergencias: 092)"
)

MSG_RESET = (
    "Historial borrado. Puede comenzar una nueva consulta cuando quiera."
)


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
    """Consulta libre: Claude con tool_use e historial de sesión."""
    if not ANTHROPIC_KEY:
        send(chat_id, "Error de configuración: ANTHROPIC_API_KEY no definida.")
        return

    send_typing(chat_id)

    # Construir lista de mensajes: historial previo + nuevo mensaje del usuario
    # (no añadimos a sesión hasta tener la respuesta final, para no contaminar si hay error)
    messages = list(get_history(chat_id)) + [{"role": "user", "content": user_text}]

    client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

    try:
        # Loop de tool_use: Claude puede llamar herramientas antes de responder
        while True:
            response = client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            if response.stop_reason == "end_turn":
                # Respuesta final en texto
                text_blocks = [b.text for b in response.content if hasattr(b, "text")]
                reply = "\n".join(text_blocks).strip()
                # Guardar en sesión solo el turno de usuario y la respuesta final
                add_turn(chat_id, "user", user_text)
                add_turn(chat_id, "assistant", reply)
                send(chat_id, reply)
                break

            elif response.stop_reason == "tool_use":
                # Claude quiere llamar una o más herramientas
                messages.append({"role": "assistant", "content": response.content})

                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        fn = TOOL_FUNCTIONS.get(block.name)
                        if fn:
                            print(f"[TOOL] {block.name}({block.input})")
                            resultado = fn(**block.input)
                        else:
                            resultado = f"Herramienta '{block.name}' no disponible."

                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": resultado,
                        })

                messages.append({"role": "user", "content": tool_results})

            else:
                # stop_reason inesperado (max_tokens, etc.)
                print(f"[WARN] stop_reason inesperado: {response.stop_reason}")
                break

    except Exception as e:
        print(f"[ERROR cmd_free_text] {e}")
        traceback.print_exc()
        send(chat_id, "Lo siento, ha ocurrido un error técnico. Por favor, inténtelo de nuevo en unos momentos.")


# ---------------------------------------------------------------------------
# Message dispatcher
# ---------------------------------------------------------------------------

def handle_message(message: dict):
    chat_id = message["chat"]["id"]
    text    = message.get("text", "").strip()

    if not text:
        return

    print(f"[{chat_id}] {text[:80]}")

    if text.startswith("/start"):
        cmd_start(chat_id)
    elif text.startswith("/ayuda") or text.startswith("/help"):
        cmd_ayuda(chat_id)
    elif text.startswith("/contacto"):
        cmd_contacto(chat_id)
    elif text.startswith("/reset"):
        cmd_reset(chat_id)
    elif text.startswith("/"):
        # Comando desconocido
        send(chat_id, "Comando no reconocido. Use /ayuda para ver los comandos disponibles.")
    else:
        cmd_free_text(chat_id, text)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main():
    if not TOKEN:
        print("ERROR: TELEGRAM_CIUDADANO_TOKEN no está en .env")
        print("Crea un nuevo bot en @BotFather y añade el token como TELEGRAM_CIUDADANO_TOKEN")
        sys.exit(1)

    me = tg("getMe")
    if not me.get("ok"):
        print(f"ERROR: Token inválido — {me}")
        sys.exit(1)

    bot_name = me["result"]["username"]
    print(f"Chatbot ciudadano iniciado: @{bot_name}")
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
            print("\nBot detenido.")
            break
        except Exception as e:
            print(f"[ERROR loop] {e}")
            traceback.print_exc()
            time.sleep(5)


if __name__ == "__main__":
    main()
