"""
chatbot_anguila.py — Chatbot web para el sitio Anguila

Módulo sin loop propio. Expone handle_message() que es llamada desde
el endpoint POST /anguila/chat de webhook_server.py cuando llega un mensaje
del widget web embebido en la página de Anguila.

Transporte: HTTP REST (JSON) — no Telegram, no WhatsApp.
Sesiones:   en memoria RAM, keyed por session_id (UUID generado por el frontend).
            Se pierden al reiniciar el servicio.

Configuración requerida en .env:
  ANTHROPIC_API_KEY  — clave de Anthropic
"""

import os
import logging
from pathlib import Path
from collections import defaultdict

import anthropic
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

import sys
sys.path.insert(0, str(Path(__file__).parent))
from skills_anguila import build_system_prompt

log = logging.getLogger("chatbot_anguila")

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL         = "claude-haiku-4-5-20251001"
MAX_TOKENS    = 600
MAX_HISTORY   = 10  # turnos por sesión (user + assistant)

# ---------------------------------------------------------------------------
# Sesiones (en memoria, keyed por session_id del frontend)
# ---------------------------------------------------------------------------

# {session_id: [{"role": "user"|"assistant", "content": "..."}]}
sessions: dict[str, list[dict]] = defaultdict(list)


def _add_turn(session_id: str, role: str, content: str):
    sessions[session_id].append({"role": role, "content": content})
    # Mantener solo los últimos MAX_HISTORY turnos
    if len(sessions[session_id]) > MAX_HISTORY * 2:
        sessions[session_id] = sessions[session_id][-(MAX_HISTORY * 2):]


def _get_history(session_id: str) -> list[dict]:
    return list(sessions[session_id])


# ---------------------------------------------------------------------------
# Función principal — llamada por webhook_server.py
# ---------------------------------------------------------------------------

def handle_message(session_id: str, message: str) -> str:
    """
    Procesa un mensaje del visitante web y devuelve la respuesta del asistente.

    Args:
        session_id: Identificador único de sesión (UUID generado por el frontend).
                    Permite mantener contexto de conversación por visitante.
        message:    Texto del mensaje enviado por el visitante.

    Returns:
        Texto de la respuesta del asistente.
    """
    if not ANTHROPIC_KEY:
        log.error("ANTHROPIC_API_KEY no está configurada en .env")
        return "Lo siento, hay un problema de configuración. Por favor contacta directamente con Anguila."

    if not message or not message.strip():
        return "No he recibido ningún mensaje. ¿En qué te puedo ayudar?"

    message = message.strip()
    log.info(f"[{session_id[:8]}...] {message[:80]}")

    system_prompt = build_system_prompt()
    messages = _get_history(session_id) + [{"role": "user", "content": message}]
    client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system_prompt,
            messages=messages,
        )

        reply = "\n".join(
            b.text for b in response.content if hasattr(b, "text")
        ).strip()

        _add_turn(session_id, "user", message)
        _add_turn(session_id, "assistant", reply)

        return reply

    except Exception as e:
        log.error(f"Error en handle_message: {e}", exc_info=True)
        return "Lo siento, ha ocurrido un error. Por favor inténtalo de nuevo o contacta directamente con Anguila."
