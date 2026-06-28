"""
Generate Messages — Genera emails personalizados con GPT-4.1 Mini (OpenAI).

Uso:
    python tools/generate_messages.py --input .tmp/contacts_enriched.json

Opciones:
    --input FILE              JSON de contactos enriquecidos
    --template FILE           Template de email (default: workflows/templates/outreach_email.md)
    --service-description FILE  Pitch de EdisonTech (default: workflows/templates/edison_tek_pitch.md)
    --output FILE             Archivo de salida (default: .tmp/outreach_messages.json)
    --language TEXT            Idioma de los mensajes: es/en (default: es)
"""

import argparse
import json
import os
import sys
import time

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
TMP_DIR = os.path.join(BASE_DIR, ".tmp")
DEFAULT_TEMPLATE = os.path.join(BASE_DIR, "workflows", "templates", "outreach_email.md")
DEFAULT_PITCH = os.path.join(BASE_DIR, "workflows", "templates", "edison_tek_pitch.md")


def load_json(filepath):
    """Carga archivo JSON."""
    if not os.path.exists(filepath):
        print(f"Error: Archivo no encontrado: {filepath}")
        sys.exit(1)
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def load_text(filepath):
    """Carga archivo de texto."""
    if not os.path.exists(filepath):
        print(f"Error: Archivo no encontrado: {filepath}")
        sys.exit(1)
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def generate_message(client, contact, template, pitch, language):
    """Genera un email personalizado para un contacto usando GPT-4.1 Mini."""

    lang_instruction = "Escribe en español." if language == "es" else "Write in English."

    prompt = f"""Eres un experto en copywriting de emails B2B. Tu trabajo es escribir un email de outreach personalizado y un mensaje corto de LinkedIn.

## Información del contacto
- Nombre: {contact.get('first_name', '')} {contact.get('last_name', '')}
- Cargo: {contact.get('title', '')}
- Empresa: {contact.get('company_name', '')}
- Dominio: {contact.get('company_domain', '')}
- Industria: (inferir del dominio y cargo)
- Ubicación: {contact.get('location', '')}

## Template de email (sigue esta estructura)
{template}

## Servicios de EdisonTech
{pitch}

## Instrucciones
{lang_instruction}

1. Genera un **asunto de email** (máx 50 caracteres, personalizado)
2. Genera el **cuerpo del email** (máx 150 palabras, siguiendo la estructura del template)
3. Genera un **mensaje de LinkedIn** (máx 280 caracteres, para envío manual)

IMPORTANTE:
- Personaliza basándote en el cargo, empresa e industria del contacto
- Identifica un pain point relevante para su rol y tamaño de empresa
- Propón una automatización específica que podría beneficiarles
- Tono profesional pero cercano
- CTA: proponer llamada de 15 min

Responde EXACTAMENTE en este formato JSON (sin markdown, sin bloques de código):
{{"email_subject": "...", "email_body": "...", "linkedin_message": "..."}}"""

    try:
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            max_tokens=1024,
            messages=[
                {"role": "system", "content": "Eres un experto en copywriting B2B. Siempre respondes en JSON válido sin bloques de código."},
                {"role": "user", "content": prompt},
            ],
        )

        text = response.choices[0].message.content.strip()

        # Limpiar si viene envuelto en ```json ... ```
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]
        text = text.strip()

        result = json.loads(text)
        return result

    except json.JSONDecodeError as e:
        print(f"    Error parseando respuesta JSON: {e}")
        print(f"    Respuesta raw: {text[:200]}")
        return None
    except Exception as e:
        print(f"    Error API OpenAI: {e}")
        return None


def generate_all_messages(contacts, template, pitch, language):
    """Genera mensajes para todos los contactos."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY no configurada en .env")
        sys.exit(1)

    client = OpenAI(api_key=api_key)

    # Filtrar contactos sin email
    contacts_with_email = [c for c in contacts if c.get("email") and c.get("email_status") != "missing"]
    contacts_no_email = len(contacts) - len(contacts_with_email)

    if contacts_no_email > 0:
        print(f"  Omitiendo {contacts_no_email} contactos sin email.")

    print(f"Generando mensajes para {len(contacts_with_email)} contactos...")
    messages = []

    for i, contact in enumerate(contacts_with_email, 1):
        name = f"{contact.get('first_name', '')} {contact.get('last_name', '')}"
        company = contact.get("company_name", "")
        print(f"  [{i}/{len(contacts_with_email)}] {name} @ {company}...", end=" ")

        result = generate_message(client, contact, template, pitch, language)

        if result:
            message = {
                "contact_name": name,
                "company_name": company,
                "email": contact.get("email", ""),
                "linkedin_url": contact.get("linkedin_url", ""),
                "email_subject": result.get("email_subject", ""),
                "email_body": result.get("email_body", ""),
                "linkedin_message": result.get("linkedin_message", ""),
                "status": "draft",
            }
            messages.append(message)
            print("OK")
        else:
            print("ERROR")

        # Pequeño delay para no saturar la API
        time.sleep(0.5)

    print(f"\nMensajes generados: {len(messages)}/{len(contacts_with_email)}")
    return messages


def save_results(messages, output_path):
    """Guarda mensajes en JSON."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    print(f"Resultados guardados en: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Generar mensajes de outreach con GPT-4.1 Mini")
    parser.add_argument("--input", required=True, help="JSON de contactos enriquecidos")
    parser.add_argument("--template", default=DEFAULT_TEMPLATE, help="Template de email")
    parser.add_argument("--service-description", default=DEFAULT_PITCH, help="Pitch de EdisonTech")
    parser.add_argument("--output", default=os.path.join(TMP_DIR, "outreach_messages.json"),
                        help="Archivo de salida")
    parser.add_argument("--language", default="es", choices=["es", "en"],
                        help="Idioma de los mensajes (default: es)")
    args = parser.parse_args()

    contacts = load_json(args.input)
    template = load_text(args.template)
    pitch = load_text(args.service_description)

    messages = generate_all_messages(contacts, template, pitch, args.language)

    if messages:
        save_results(messages, args.output)
    else:
        print("No se generaron mensajes.")


if __name__ == "__main__":
    main()
