"""
Sync Pipeline — Sincroniza datos del pipeline de prospección a Google Sheets.

Uso:
    python tools/sync_pipeline.py [opciones]

Opciones:
    --companies FILE      JSON de empresas (.tmp/companies_raw.json)
    --contacts FILE       JSON de contactos (.tmp/contacts_enriched.json)
    --messages FILE       JSON de mensajes (.tmp/outreach_messages.json)
    --outreach-log FILE   JSON de log de envíos (.tmp/outreach_log.json)
    --all                 Sincronizar todos los archivos disponibles en .tmp/
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sheets_helper import (
    authenticate,
    get_spreadsheet_id,
    ensure_sheet_exists,
    upsert_rows,
    format_header,
)

TMP_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp")


def load_json(filepath):
    """Carga un archivo JSON si existe."""
    if not filepath or not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def sync_companies(service, spreadsheet_id, data):
    """Sincroniza empresas a la hoja 'Companies'."""
    if not data:
        print("  Sin datos de empresas para sincronizar.")
        return

    headers = [
        "domain", "name", "industry", "employee_count", "location",
        "linkedin_url", "description", "founded_year", "annual_revenue",
    ]
    rows = []
    for c in data:
        rows.append([
            c.get("domain", ""),
            c.get("name", ""),
            c.get("industry", ""),
            str(c.get("employee_count", "")),
            c.get("location", ""),
            c.get("linkedin_url", ""),
            c.get("description", "")[:200],
            str(c.get("founded_year", "")),
            c.get("annual_revenue", ""),
        ])

    sheet_id = ensure_sheet_exists(service, spreadsheet_id, "Companies")
    upsert_rows(service, spreadsheet_id, "Companies", "domain", headers, rows)
    format_header(service, spreadsheet_id, sheet_id)
    print(f"  Companies: {len(rows)} filas sincronizadas.")


def sync_contacts(service, spreadsheet_id, data):
    """Sincroniza contactos a la hoja 'Contacts'."""
    if not data:
        print("  Sin datos de contactos para sincronizar.")
        return

    headers = [
        "email", "first_name", "last_name", "title", "company_name",
        "company_domain", "linkedin_url", "phone", "location",
        "seniority", "email_status",
    ]
    rows = []
    for c in data:
        rows.append([
            c.get("email", ""),
            c.get("first_name", ""),
            c.get("last_name", ""),
            c.get("title", ""),
            c.get("company_name", ""),
            c.get("company_domain", ""),
            c.get("linkedin_url", ""),
            c.get("phone", ""),
            c.get("location", ""),
            c.get("seniority", ""),
            c.get("email_status", ""),
        ])

    sheet_id = ensure_sheet_exists(service, spreadsheet_id, "Contacts")
    upsert_rows(service, spreadsheet_id, "Contacts", "email", headers, rows)
    format_header(service, spreadsheet_id, sheet_id)
    print(f"  Contacts: {len(rows)} filas sincronizadas.")


def sync_outreach(service, spreadsheet_id, messages, outreach_log):
    """Sincroniza mensajes y estado de envío a la hoja 'Outreach'."""
    if not messages:
        print("  Sin datos de outreach para sincronizar.")
        return

    # Crear mapa de log de envíos
    log_map = {}
    for entry in (outreach_log or []):
        log_map[entry.get("email", "")] = entry

    headers = [
        "email", "contact_name", "company_name", "email_subject",
        "email_body", "linkedin_message", "status", "sent_at", "notes",
    ]
    rows = []
    for m in messages:
        email = m.get("email", "")
        log = log_map.get(email, {})
        rows.append([
            email,
            m.get("contact_name", ""),
            m.get("company_name", ""),
            m.get("email_subject", ""),
            m.get("email_body", "")[:500],
            m.get("linkedin_message", ""),
            log.get("status", m.get("status", "draft")),
            log.get("sent_at", ""),
            log.get("error", ""),
        ])

    sheet_id = ensure_sheet_exists(service, spreadsheet_id, "Outreach")
    upsert_rows(service, spreadsheet_id, "Outreach", "email", headers, rows)
    format_header(service, spreadsheet_id, sheet_id)
    print(f"  Outreach: {len(rows)} filas sincronizadas.")


def sync_pipeline(service, spreadsheet_id, contacts, messages, outreach_log):
    """Sincroniza vista de pipeline a la hoja 'Pipeline'."""
    if not contacts:
        print("  Sin datos para pipeline.")
        return

    # Mapas para enriquecer
    msg_map = {m.get("email", ""): m for m in (messages or [])}
    log_map = {e.get("email", ""): e for e in (outreach_log or [])}

    headers = [
        "company", "contact", "title", "email", "status",
        "last_action", "next_step", "notes",
    ]
    rows = []
    for c in contacts:
        email = c.get("email", "")
        msg = msg_map.get(email, {})
        log = log_map.get(email, {})

        if log.get("status") == "sent":
            status = "Contacted"
            last_action = f"Email enviado {log.get('sent_at', '')}"
            next_step = "Follow up en 7 días"
        elif msg.get("status") == "draft":
            status = "Message Ready"
            last_action = "Mensaje generado"
            next_step = "Revisar y enviar"
        else:
            status = "New Lead"
            last_action = "Contacto encontrado"
            next_step = "Generar mensaje"

        rows.append([
            c.get("company_name", ""),
            f"{c.get('first_name', '')} {c.get('last_name', '')}",
            c.get("title", ""),
            email,
            status,
            last_action,
            next_step,
            "",
        ])

    sheet_id = ensure_sheet_exists(service, spreadsheet_id, "Pipeline")
    upsert_rows(service, spreadsheet_id, "Pipeline", "email", headers, rows)
    format_header(service, spreadsheet_id, sheet_id)
    print(f"  Pipeline: {len(rows)} filas sincronizadas.")


def main():
    parser = argparse.ArgumentParser(description="Sincronizar pipeline a Google Sheets")
    parser.add_argument("--companies", help="JSON de empresas")
    parser.add_argument("--contacts", help="JSON de contactos")
    parser.add_argument("--messages", help="JSON de mensajes")
    parser.add_argument("--outreach-log", help="JSON de log de envíos")
    parser.add_argument("--all", action="store_true", help="Sincronizar todos los .tmp/ disponibles")
    args = parser.parse_args()

    if args.all:
        args.companies = args.companies or os.path.join(TMP_DIR, "companies_raw.json")
        args.contacts = args.contacts or os.path.join(TMP_DIR, "contacts_enriched.json")
        args.messages = args.messages or os.path.join(TMP_DIR, "outreach_messages.json")
        args.outreach_log = args.outreach_log or os.path.join(TMP_DIR, "outreach_log.json")

    if not any([args.companies, args.contacts, args.messages, args.outreach_log]):
        parser.print_help()
        print("\nError: Especifica al menos un archivo o usa --all")
        sys.exit(1)

    print("Conectando a Google Sheets...")
    service = authenticate()
    spreadsheet_id = get_spreadsheet_id()

    companies = load_json(args.companies)
    contacts = load_json(args.contacts)
    messages = load_json(args.messages)
    outreach_log = load_json(args.outreach_log)

    print("Sincronizando...")
    if companies:
        sync_companies(service, spreadsheet_id, companies)
    if contacts:
        sync_contacts(service, spreadsheet_id, contacts)
    if messages or outreach_log:
        sync_outreach(service, spreadsheet_id, messages, outreach_log)
    if contacts:
        sync_pipeline(service, spreadsheet_id, contacts, messages, outreach_log)

    print("Sincronización completada.")


if __name__ == "__main__":
    main()
