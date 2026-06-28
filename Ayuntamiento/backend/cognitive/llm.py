"""
LLM wrapper — genera el borrador de resolución usando Claude claude-sonnet-4-6.

El borrador incluye:
  - Encabezado oficial (simulado)
  - Referencia a las ordenanzas relevantes recuperadas por RAG
  - Propuesta de resolución redactada en lenguaje administrativo
  - Aviso legal de que es un borrador de asistencia (Ley 40/2015)
"""

import anthropic

from backend.config import get_settings
from backend.db.models import SolicitudCuarentena

SYSTEM_PROMPT = """Eres un Técnico Virtual Asistente al servicio de un Ayuntamiento español.
Tu función es redactar borradores de resolución administrativa en nombre del funcionario competente.
Actúas bajo la Ley 39/2015 (procedimiento administrativo) y Ley 40/2015 (régimen jurídico).
NUNCA firmas ni decides: el borrador siempre requiere revisión y firma humana.
Redacta en castellano formal administrativo. Sé preciso y conciso."""


def generar_borrador(
    solicitud: SolicitudCuarentena,
    ordenanzas: list[dict],
) -> str:
    """
    Llama a Claude para generar el borrador de resolución.

    Args:
        solicitud: objeto SolicitudCuarentena aprobado.
        ordenanzas: fragmentos de ordenanzas recuperados por RAG.

    Returns:
        str — texto completo del borrador.
    """
    settings = get_settings()
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    contexto_ordenanzas = "\n\n".join(
        f"[Ordenanza: {o['titulo']}]\n{o['contenido']}" for o in ordenanzas
    ) if ordenanzas else "No se encontraron ordenanzas específicas aplicables."

    ciudadano_info = (
        f"Nombre: {solicitud.nombre_ciudadano or 'No indicado'}\n"
        f"DNI: {solicitud.dni or 'No indicado'}\n"
        f"Trámite solicitado: {solicitud.tramite or 'No clasificado'}\n"
        f"Descripción: {solicitud.descripcion_raw or ''}"
    )

    user_message = f"""Genera un borrador de resolución para la siguiente solicitud ciudadana.

--- DATOS DEL CIUDADANO ---
{ciudadano_info}

--- NORMATIVA APLICABLE (RAG) ---
{contexto_ordenanzas}

--- INSTRUCCIONES ---
1. Encabezado con referencia de expediente ficticia (ej. EXP-2025-XXXX), fecha, y órgano competente.
2. Antecedentes: resume la solicitud.
3. Fundamentos jurídicos: cita la normativa recuperada y la legislación estatal aplicable.
4. Parte dispositiva: propuesta de resolución clara (favorable, desfavorable o con condiciones).
5. Pie: "BORRADOR — Pendiente de revisión y firma del funcionario competente. Generado por Técnico Virtual Asistente (Ley 40/2015, art. 41)."

Redacta el borrador completo ahora."""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    return message.content[0].text
