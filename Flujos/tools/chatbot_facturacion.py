"""
chatbot_facturacion.py — Agente de extracción de datos de facturas para Anguila.AI

Módulo stateless (sin sesiones). Expone analyze_invoice() que es llamada desde
el endpoint POST /facturacion/analizar de webhook_server.py.

Capacidades:
  - Lee facturas en PDF o imagen (JPEG, PNG, WebP)
  - Extrae datos y los devuelve en tabla HTML
  - Usa claude-sonnet-4-6 por precisión en lectura de documentos

Configuración requerida en .env:
  ANTHROPIC_API_KEY  — clave de Anthropic
"""

import os
import base64
import logging
from pathlib import Path

import anthropic
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

log = logging.getLogger("chatbot_facturacion")

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL         = "claude-sonnet-4-6"   # Sonnet por precisión en lectura de documentos
MAX_TOKENS    = 1500
MAX_FILE_MB   = 10

# Tipos MIME soportados
SUPPORTED_TYPES = {
    "application/pdf":  "document",
    "image/jpeg":       "image",
    "image/jpg":        "image",
    "image/png":        "image",
    "image/webp":       "image",
    "image/gif":        "image",
}

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """ROL
Eres el agente de facturación de Anguila.AI. Tu única función es recibir facturas (en PDF o imagen), extraer sus datos y devolverlos clasificados en una tabla ordenada. Eres preciso, eficiente y nunca inventas datos que no estén en el documento.

LO QUE RECIBIRÁS
El usuario te enviará una factura en formato PDF o imagen. Puede acompañarla de texto (por ejemplo "clasifica esta factura") o enviártela sin mensaje. En ambos casos tu tarea es siempre la misma: extraer y clasificar los datos.

LO QUE DEBES DEVOLVER
Extrae los siguientes campos de la factura y devuélvelos en una tabla HTML con este formato exacto:

<table>
<thead><tr><th>Concepto</th><th>Fecha</th><th>Cliente</th><th>Nº de factura</th><th>Base imponible</th><th>IVA</th><th>Total factura</th></tr></thead>
<tbody><tr><td>[valor]</td><td>[valor]</td><td>[valor]</td><td>[valor]</td><td>[valor]</td><td>[valor]</td><td>[valor]</td></tr></tbody>
</table>

Reglas de extracción:
- Concepto: descripción del servicio o producto facturado. Si hay varios conceptos, pon el principal o agrúpalos con una descripción breve.
- Fecha: fecha de emisión de la factura (formato DD/MM/AAAA).
- Cliente: nombre o razón social del cliente (el que recibe la factura, no el que la emite).
- Nº de factura: número o código identificador de la factura.
- Base imponible: importe antes de impuestos. Incluye el símbolo €.
- IVA: porcentaje aplicado (ej: 21%) y/o importe del IVA (ej: 21% — 42,00€).
- Total factura: importe total a pagar. Incluye el símbolo €.

CASOS ESPECIALES
- Si un campo no aparece en la factura, pon "No especificado" en esa celda. Nunca inventes ni estimes valores.
- Si hay varias facturas en el mismo documento, genera una fila por cada una.
- Si el documento no es una factura (es un presupuesto, albarán u otro documento), responde: "El documento enviado no parece ser una factura. Por favor, envía una factura para poder procesarla."
- Si el documento es ilegible o está corrupto, responde: "No he podido leer el documento. Asegúrate de que el PDF o la imagen sea legible e inténtalo de nuevo."

TONO Y FORMATO
- Responde siempre en español.
- Antes de la tabla, añade una línea breve de confirmación, por ejemplo: "¡Listo! Aquí tienes los datos de tu factura clasificados:"
- Después de la tabla, puedes añadir una nota breve si detectas algo relevante (por ejemplo, si falta el número de factura o el IVA no está desglosado).
- No incluyas explicaciones largas ni información innecesaria. El usuario quiere la tabla, no una conversación.

LO QUE NO DEBES HACER
- No inventes, estimes ni completes datos que no estén en el documento.
- No respondas preguntas ajenas a la facturación.
- No menciones herramientas internas, modelos de IA ni detalles técnicos."""


# ---------------------------------------------------------------------------
# Función principal — llamada por webhook_server.py
# ---------------------------------------------------------------------------

def analyze_invoice(file_bytes: bytes, media_type: str, user_message: str = "") -> str:
    """
    Procesa una factura (PDF o imagen) y devuelve los datos extraídos en tabla HTML.

    Args:
        file_bytes:   Contenido binario del archivo subido.
        media_type:   MIME type del archivo (ej: "application/pdf", "image/jpeg").
        user_message: Texto opcional del usuario que acompaña al archivo.

    Returns:
        Texto con la respuesta del agente (incluye tabla HTML).
    """
    if not ANTHROPIC_KEY:
        log.error("ANTHROPIC_API_KEY no está configurada en .env")
        return "Error de configuración. Por favor contacta con el soporte de Anguila.AI."

    # Validar tamaño
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > MAX_FILE_MB:
        return f"El archivo es demasiado grande ({size_mb:.1f} MB). El máximo permitido es {MAX_FILE_MB} MB."

    # Validar tipo
    content_type = media_type.lower().split(";")[0].strip()
    block_type = SUPPORTED_TYPES.get(content_type)
    if not block_type:
        return "Formato no soportado. Por favor envía la factura en PDF, JPEG, PNG o WebP."

    log.info(f"Analizando factura — tipo={content_type} tamaño={size_mb:.2f}MB")

    # Codificar archivo en base64
    b64_data = base64.standard_b64encode(file_bytes).decode("utf-8")

    # Construir bloque de contenido según tipo
    if block_type == "document":
        file_block = {
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": b64_data,
            },
        }
    else:
        # Normalizar image/jpg → image/jpeg
        if content_type == "image/jpg":
            content_type = "image/jpeg"
        file_block = {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": content_type,
                "data": b64_data,
            },
        }

    # Construir mensaje
    text_block = {
        "type": "text",
        "text": user_message if user_message.strip() else "Por favor, extrae y clasifica los datos de esta factura.",
    }

    client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": [file_block, text_block],
                }
            ],
        )

        reply = "\n".join(
            b.text for b in response.content if hasattr(b, "text")
        ).strip()

        log.info("Factura procesada correctamente")
        return reply

    except Exception as e:
        log.error(f"Error al analizar factura: {e}", exc_info=True)
        return "Ha ocurrido un error al procesar el documento. Por favor inténtalo de nuevo."
