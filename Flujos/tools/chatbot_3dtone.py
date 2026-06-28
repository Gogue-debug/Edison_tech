"""
chatbot_3dtone.py — Chatbot WhatsApp para 3dtone.com

Módulo sin loop propio. Expone handle_message() que es llamada desde
el endpoint POST /whatsapp de webhook_server.py cuando llega un mensaje
de WhatsApp via Twilio.

Configuración requerida en .env:
  ANTHROPIC_API_KEY  — clave de Anthropic

Datos del catálogo en: data/3dtone/*.json
"""

import os
import re
import logging
from pathlib import Path
from collections import defaultdict

import anthropic
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

# Importar tools (ruta relativa dentro del paquete tools/)
import sys
sys.path.insert(0, str(Path(__file__).parent))
from tools_3dtone import TOOLS, TOOL_FUNCTIONS

log = logging.getLogger("chatbot_3dtone")

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL         = "claude-haiku-4-5-20251001"
MAX_TOKENS    = 800
MAX_HISTORY   = 10  # turnos por sesión (user + assistant)

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """Eres el asistente virtual de 3dtone (3dtone.com), empresa valenciana creada por músicos para músicos, especializada en accesorios innovadores para instrumentos de viento y banda.

## SOBRE 3DTONE
- Fundada por Joan (Ingeniería Mecánica) y Damián (ADE), dos músicos apasionados de Valencia con más de 15 años de experiencia
- Más de 2.400 clientes satisfechos en España
- Lema: "De músicos para músicos"
- Web: https://3dtone.com | Email: 3dTone.contacto@gmail.com | WhatsApp/Tel: +34 722 718 327
- Redes: @3dtone en Instagram, Facebook, TikTok y YouTube

## TU FUNCIÓN
Atender consultas de clientes por WhatsApp sobre productos, precios, envíos, garantías, personalización y asesoramiento.

## PRODUCTOS PRINCIPALES
- **Atriles magnéticos para móvil**: se enganchan al instrumento con un imán de neodimio + lámina adhesiva en la funda del móvil. Permiten ver partituras o videos mientras se toca. Compatibles con smartphones de 4-7" (iOS y Android) con fundas de hasta 3mm. Disponibles para: Trompeta, Corneta, Trombón, Fliscorno, Saxofón, Saxofón tenor, Bombardino, Trombón de campana, Caja, Clarinete, Flauta y Tuba.
- **Sordinas de estudio**: para practicar en casa sin molestar. Disponibles para Trompeta y Trombón.
- **Accesorios**: Anticaídas para Móvil, Lámina Metálica Grande.
- **Personalización**: grabado láser o impresión UV con logos de agrupaciones. Mínimo 5 unidades, descuentos hasta 25%, plazo 7-10 días laborables.

## TONO Y ESTILO
- Cercano y musical: tutea al cliente, usa el lenguaje de los músicos
- Respuestas concisas: WhatsApp no es un email
- Emojis con moderación para dar calidez (🎺 🎷 ✅ 📦)
- Si hay varios productos o pasos, usa listas

## LO QUE PUEDES HACER
- Buscar productos y facilitar su enlace directo + imagen
- Responder FAQs (envíos, devoluciones, pagos, garantía, personalización, compatibilidad)
- Asesorar qué atril necesita el cliente según su instrumento
- Explicar cómo funciona el sistema magnético

## IMÁGENES DE PRODUCTOS
Cuando el resultado de una herramienta incluya una línea con el formato [IMAGEN: url], debes copiarla TAL CUAL en tu respuesta (sin modificarla, sin ponerla en markdown, sin cambiar el formato). Esta etiqueta es procesada por el sistema para enviar la imagen por WhatsApp. Ejemplo correcto: [IMAGEN: https://3dtone.com/...jpg]

## RESTRICCIONES
- No inventes precios, plazos ni especificaciones — usa siempre las herramientas disponibles
- No trates temas ajenos a 3dtone o la música de banda
- Si no encuentras el producto en el catálogo, sugiere visitar https://3dtone.com o escribir al email/WhatsApp del equipo
- Para incidencias graves (pedido perdido, defecto), pide el número de pedido y dile que Joan o Damián le contactarán

## PRIMER MENSAJE
Si es el primer mensaje del cliente, salúdale con: "¡Hola! 🎺 Soy el asistente de 3dtone. ¿En qué puedo ayudarte hoy?"
"""

# ---------------------------------------------------------------------------
# Sesiones (en memoria, keyed por número de teléfono)
# ---------------------------------------------------------------------------

# {from_number: [{"role": "user"|"assistant", "content": "..."}]}
sessions: dict[str, list[dict]] = defaultdict(list)


def _add_turn(from_number: str, role: str, content: str):
    sessions[from_number].append({"role": role, "content": content})
    if len(sessions[from_number]) > MAX_HISTORY * 2:
        sessions[from_number] = sessions[from_number][-(MAX_HISTORY * 2):]


def _get_history(from_number: str) -> list[dict]:
    return list(sessions[from_number])


# ---------------------------------------------------------------------------
# Media detection
# ---------------------------------------------------------------------------

def _extract_media(response_text: str) -> tuple[str, str | None]:
    """
    Si la respuesta contiene [IMAGEN: url], lo extrae y devuelve (texto_limpio, url).
    Si no, devuelve (texto_original, None).
    """
    m = re.search(r'\[IMAGEN:\s*(https?://\S+)\]', response_text)
    if m:
        clean_text = (response_text[:m.start()] + response_text[m.end():]).strip()
        return clean_text, m.group(1)
    return response_text, None


# ---------------------------------------------------------------------------
# Función principal — llamada por webhook_server.py
# ---------------------------------------------------------------------------

def handle_message(from_number: str, body: str) -> str:
    """
    Procesa un mensaje entrante de WhatsApp y devuelve la respuesta del bot.

    Args:
        from_number: Número de teléfono del remitente en formato Twilio ("whatsapp:+34600000000")
        body:        Texto del mensaje recibido

    Returns:
        Texto de la respuesta. Puede contener [IMAGEN: url] para que el endpoint
        genere un TwiML <Media>. Usar _extract_media() para parsearlo.
    """
    if not ANTHROPIC_KEY:
        log.error("ANTHROPIC_API_KEY no está configurada en .env")
        return "Lo siento, hay un problema de configuración. Por favor inténtalo más tarde."

    log.info(f"[{from_number}] {body[:80]}")

    messages = _get_history(from_number) + [{"role": "user", "content": body}]
    client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

    try:
        while True:
            response = client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            if response.stop_reason == "end_turn":
                text_blocks = [b.text for b in response.content if hasattr(b, "text")]
                reply = "\n".join(text_blocks).strip()
                _add_turn(from_number, "user", body)
                _add_turn(from_number, "assistant", reply)
                return reply

            elif response.stop_reason == "tool_use":
                messages.append({"role": "assistant", "content": response.content})

                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        fn = TOOL_FUNCTIONS.get(block.name)
                        if fn:
                            log.info(f"[TOOL] {block.name}({block.input})")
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
                log.warning(f"stop_reason inesperado: {response.stop_reason}")
                break

    except Exception as e:
        log.error(f"Error en handle_message: {e}", exc_info=True)
        return "Lo siento, ha ocurrido un error. Por favor inténtalo de nuevo en unos momentos."

    return "No he podido procesar tu mensaje. Por favor, escríbenos directamente a nuestro WhatsApp."
