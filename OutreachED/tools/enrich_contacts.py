"""
Enrich Contacts — Encuentra emails de decision-makers usando Hunter.io.

Usa la API de Hunter.io (domain search) para encontrar contactos asociados
a cada dominio de empresa. Filtra por títulos/seniority.

Uso:
    python tools/enrich_contacts.py --input .tmp/companies_raw.json --limit-per-company 2

Opciones:
    --input FILE              JSON de empresas (output de search_companies.py)
    --limit-per-company INT   Máximo contactos por empresa (default: 2)
    --output FILE             Archivo de salida (default: .tmp/contacts_enriched.json)
"""

import argparse
import json
import os
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv()

HUNTER_API_KEY = os.getenv("HUNTER_API_KEY")
HUNTER_BASE_URL = "https://api.hunter.io/v2"
TMP_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp")

# Títulos de seniority alta que nos interesan
SENIORITY_TARGETS = {"senior", "executive", "c-level", "founder", "owner", "director", "vp"}
TITLE_KEYWORDS = [
    "ceo", "cto", "coo", "cfo", "founder", "co-founder", "owner",
    "director", "vp", "vice president", "head of", "managing director",
    "general manager", "chief",
]


def load_companies(filepath):
    """Carga empresas desde JSON."""
    if not os.path.exists(filepath):
        print(f"Error: Archivo no encontrado: {filepath}")
        sys.exit(1)
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def is_decision_maker(email_entry):
    """Determina si un contacto es decision-maker basándose en su cargo/seniority."""
    seniority = (email_entry.get("seniority") or "").lower()
    position = (email_entry.get("position") or "").lower()

    if seniority in SENIORITY_TARGETS:
        return True

    for keyword in TITLE_KEYWORDS:
        if keyword in position:
            return True

    return False


def search_contacts(company, limit_per_company):
    """Busca contactos de una empresa en Hunter.io via domain search."""
    domain = company.get("domain", "")
    if not domain:
        return []

    params = {
        "domain": domain,
        "api_key": HUNTER_API_KEY,
        "limit": 10,  # Pedir más para filtrar después
    }

    try:
        resp = requests.get(
            f"{HUNTER_BASE_URL}/domain-search",
            params=params,
            timeout=30,
        )

        if resp.status_code == 429:
            print("    Rate limit. Esperando 60s...")
            time.sleep(60)
            resp = requests.get(
                f"{HUNTER_BASE_URL}/domain-search",
                params=params,
                timeout=30,
            )

        if resp.status_code == 402:
            print("    Sin créditos Hunter.io disponibles.")
            return []

        resp.raise_for_status()
        data = resp.json().get("data", {})

    except requests.exceptions.RequestException as e:
        print(f"    Error: {e}")
        return []

    emails = data.get("emails", [])
    contacts = []

    # Primero filtrar decision-makers
    decision_makers = [e for e in emails if is_decision_maker(e)]

    # Si no hay decision-makers, tomar los primeros con email
    if not decision_makers:
        decision_makers = [e for e in emails if e.get("value")]

    for entry in decision_makers[:limit_per_company]:
        email = entry.get("value", "")
        if not email:
            continue

        confidence = entry.get("confidence", 0)
        if confidence >= 80:
            email_status = "verified"
        elif confidence >= 50:
            email_status = "guessed"
        else:
            email_status = "low_confidence"

        contact = {
            "first_name": entry.get("first_name", ""),
            "last_name": entry.get("last_name", ""),
            "title": entry.get("position", ""),
            "company_name": company.get("name", ""),
            "company_domain": domain,
            "email": email,
            "email_status": email_status,
            "email_confidence": confidence,
            "linkedin_url": entry.get("linkedin", ""),
            "phone": entry.get("phone_number") or "",
            "location": company.get("location", ""),
            "seniority": entry.get("seniority", ""),
        }
        contacts.append(contact)

    return contacts


def enrich_all(companies, limit_per_company):
    """Enriquece todas las empresas con contactos de Hunter.io."""
    all_contacts = []
    total = len(companies)

    print(f"Buscando contactos para {total} empresas con Hunter.io...")
    print(f"  Máx. por empresa: {limit_per_company}")

    for i, company in enumerate(companies, 1):
        name = company.get("name", "Unknown")
        domain = company.get("domain", "")
        print(f"  [{i}/{total}] {name} ({domain})...", end=" ")

        contacts = search_contacts(company, limit_per_company)
        all_contacts.extend(contacts)

        emails_found = len(contacts)
        print(f"{emails_found} contactos encontrados")

        # Respetar rate limits (Hunter free: ~15 req/s)
        time.sleep(2)

    # Stats finales
    total_contacts = len(all_contacts)
    verified = sum(1 for c in all_contacts if c["email_status"] == "verified")
    guessed = sum(1 for c in all_contacts if c["email_status"] == "guessed")

    print(f"\nResumen:")
    print(f"  Total contactos: {total_contacts}")
    print(f"  Emails verificados (>80% confidence): {verified}")
    print(f"  Emails probables (50-80% confidence): {guessed}")
    print(f"  Baja confianza: {total_contacts - verified - guessed}")

    return all_contacts


def save_results(contacts, output_path):
    """Guarda contactos en JSON."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(contacts, f, ensure_ascii=False, indent=2)
    print(f"Resultados guardados en: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Enriquecer empresas con contactos de Hunter.io")
    parser.add_argument("--input", required=True, help="JSON de empresas")
    parser.add_argument("--limit-per-company", type=int, default=2,
                        help="Máx contactos por empresa (default: 2)")
    parser.add_argument("--output", default=os.path.join(TMP_DIR, "contacts_enriched.json"),
                        help="Archivo de salida")
    args = parser.parse_args()

    if not HUNTER_API_KEY:
        print("Error: HUNTER_API_KEY no configurada en .env")
        print("Regístrate en https://hunter.io y añade tu API key al .env")
        sys.exit(1)

    companies = load_companies(args.input)
    contacts = enrich_all(companies, args.limit_per_company)

    if contacts:
        save_results(contacts, args.output)
    else:
        print("No se encontraron contactos.")


if __name__ == "__main__":
    main()
