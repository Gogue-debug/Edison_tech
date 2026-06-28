"""
classify_email.py - Clasifica correos por prioridad usando Claude

Lee .tmp/emails_raw.json, llama a la API de Anthropic para clasificar
cada correo y escribe el resultado en .tmp/emails_classified.json.

Prioridades:
  ALTA   - trámites importantes, sanidad, empresas colaboradoras
  MEDIA  - peticiones menores, consultas generales
  BAJA   - quejas menores, spam, empresas buscando contratos nuevos
"""

import json
import os
from pathlib import Path

import anthropic
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

TMP_DIR = BASE_DIR / ".tmp"
INPUT_PATH = TMP_DIR / "emails_raw.json"
OUTPUT_PATH = TMP_DIR / "emails_classified.json"

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """Eres un asistente especializado en gestión municipal.
Clasificas correos electrónicos recibidos por un ayuntamiento según su nivel de importancia.

CRITERIOS DE CLASIFICACIÓN:

ALTA importancia:
- Solicitudes de licencias de obras, reformas o trámites urbanísticos significativos
- Trámites administrativos de alta relevancia para el ciudadano (herencias, empadronamiento urgente, etc.)
- Cualquier asunto relacionado con sanidad, salud o servicios médicos municipales
- Comunicaciones de empresas o entidades que YA trabajan con el ayuntamiento (proveedores, contratistas actuales)
- Urgencias ciudadanas o situaciones que requieren respuesta inmediata
- Asuntos legales, judiciales o requerimientos de otras administraciones

MEDIA importancia:
- Consultas generales de ciudadanos sobre servicios municipales
- Peticiones de información sobre trámites no urgentes
- Sugerencias o propuestas de mejora fundamentadas
- Solicitudes de citas o reuniones sobre asuntos de interés moderado
- Reclamaciones formales que requieren seguimiento

BAJA importancia:
- Quejas menores o comentarios de escasa relevancia operativa
- Peticiones de información de baja prioridad
- Empresas o particulares que se presentan por primera vez buscando contratos o colaboraciones comerciales con el ayuntamiento
- Correos promocionales, ofertas de servicios no solicitados
- Newsletters o suscripciones
- Spam o correos irrelevantes

Responde ÚNICAMENTE con un JSON válido con esta estructura exacta:
{
  "priority": "ALTA" | "MEDIA" | "BAJA",
  "summary": "Resumen en español de 3-5 frases del contenido y propósito del correo",
  "reason": "Una frase explicando por qué tiene esta prioridad"
}

No incluyas texto fuera del JSON."""


def classify_email(client: anthropic.Anthropic, email: dict) -> dict:
    user_content = f"""Clasifica este correo recibido por el ayuntamiento:

ASUNTO: {email['subject']}
REMITENTE: {email['sender']}
FECHA: {email['date']}

CUERPO:
{email['body'] or '(Sin cuerpo)'}"""

    message = client.messages.create(
        model=MODEL,
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    raw = message.content[0].text.strip()
    # Extraer JSON aunque haya texto alrededor (por seguridad)
    start = raw.find("{")
    end = raw.rfind("}") + 1
    return json.loads(raw[start:end])


def classify_all():
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY no está definida en .env")

    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"No se encontró {INPUT_PATH}. Ejecuta gmail_fetch.py primero.")

    emails = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    if not emails:
        print("No hay correos que clasificar.")
        return []

    client = anthropic.Anthropic(api_key=api_key)
    results = []

    for i, email in enumerate(emails, 1):
        print(f"Clasificando {i}/{len(emails)}: {email['subject'][:60]}...")
        classification = classify_email(client, email)
        results.append({**email, **classification})
        print(f"  -> {classification['priority']}: {classification['reason']}")

    TMP_DIR.mkdir(exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nClasificación completada. Resultado en {OUTPUT_PATH}")
    return results


if __name__ == "__main__":
    classify_all()
