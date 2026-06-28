"""
Send Emails — Envía emails de outreach via Gmail SMTP.

Uso:
    python tools/send_emails.py --input .tmp/outreach_messages.json --daily-limit 20

Opciones:
    --input FILE          JSON de mensajes (output de generate_messages.py)
    --daily-limit INT     Máximo emails por ejecución (default: 20)
    --delay-min INT       Delay mínimo entre envíos en segundos (default: 45)
    --delay-max INT       Delay máximo entre envíos en segundos (default: 90)
    --dry-run             Simular envío sin enviar realmente
    --output FILE         Log de envíos (default: .tmp/outreach_log.json)
"""

import argparse
import json
import os
import random
import smtplib
import sys
import time
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv

load_dotenv()

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
TMP_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp")

EMAIL_FOOTER = """
—
EdisonTech | Automatización con IA
Si no deseas recibir más emails, responde con "No gracias" y te eliminaremos de la lista.
""".strip()


def load_messages(filepath):
    """Carga mensajes desde JSON."""
    if not os.path.exists(filepath):
        print(f"Error: Archivo no encontrado: {filepath}")
        sys.exit(1)
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def load_existing_log(filepath):
    """Carga log existente para evitar re-envíos."""
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def create_email(from_addr, to_addr, subject, body):
    """Crea un email MIME con el footer incluido."""
    msg = MIMEMultipart("alternative")
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg["Subject"] = subject

    full_body = f"{body}\n\n{EMAIL_FOOTER}"

    # Versión texto plano
    msg.attach(MIMEText(full_body, "plain", "utf-8"))

    return msg


def send_single_email(smtp, from_addr, to_addr, subject, body):
    """Envía un email individual."""
    msg = create_email(from_addr, to_addr, subject, body)
    smtp.sendmail(from_addr, to_addr, msg.as_string())


def send_emails(messages, daily_limit, delay_min, delay_max, dry_run, log_path):
    """Envía emails con rate limiting y logging."""
    if not dry_run and (not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD):
        print("Error: GMAIL_ADDRESS y GMAIL_APP_PASSWORD deben estar configurados en .env")
        sys.exit(1)

    # Cargar log existente para evitar re-envíos
    existing_log = load_existing_log(log_path)
    already_sent = {entry["email"] for entry in existing_log if entry.get("status") == "sent"}

    # Filtrar mensajes ya enviados
    to_send = [m for m in messages if m.get("email") and m["email"] not in already_sent]
    skipped = len(messages) - len(to_send)

    if skipped > 0:
        print(f"  {skipped} contactos ya enviados anteriormente (omitidos).")

    to_send = to_send[:daily_limit]

    if not to_send:
        print("No hay emails pendientes de enviar.")
        return existing_log

    print(f"{'[DRY RUN] ' if dry_run else ''}Enviando {len(to_send)} emails...")

    log = list(existing_log)  # Copiar log existente
    smtp = None

    try:
        if not dry_run:
            print("  Conectando a Gmail SMTP...")
            smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465)
            smtp.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            print("  Conectado.")

        for i, msg in enumerate(to_send, 1):
            email = msg["email"]
            subject = msg.get("email_subject", "")
            body = msg.get("email_body", "")
            name = msg.get("contact_name", "")
            company = msg.get("company_name", "")

            print(f"  [{i}/{len(to_send)}] {name} @ {company} ({email})...", end=" ")

            entry = {
                "email": email,
                "contact_name": name,
                "company_name": company,
                "subject": subject,
                "sent_at": datetime.now(timezone.utc).isoformat(),
            }

            try:
                if not dry_run:
                    send_single_email(smtp, GMAIL_ADDRESS, email, subject, body)
                entry["status"] = "sent"
                print("ENVIADO" if not dry_run else "SIMULADO")
            except smtplib.SMTPRecipientsRefused:
                entry["status"] = "bounced"
                entry["error"] = "Recipient refused"
                print("REBOTADO")
            except smtplib.SMTPException as e:
                entry["status"] = "failed"
                entry["error"] = str(e)[:200]
                print(f"ERROR: {e}")

            log.append(entry)

            # Delay aleatorio entre envíos
            if i < len(to_send):
                delay = random.randint(delay_min, delay_max)
                print(f"    Esperando {delay}s...")
                time.sleep(delay)

    finally:
        if smtp:
            smtp.quit()

    # Stats
    sent = sum(1 for e in log if e.get("status") == "sent")
    failed = sum(1 for e in log if e.get("status") == "failed")
    bounced = sum(1 for e in log if e.get("status") == "bounced")

    print(f"\nResumen:")
    print(f"  Enviados: {sent}")
    print(f"  Fallidos: {failed}")
    print(f"  Rebotados: {bounced}")

    return log


def save_log(log, output_path):
    """Guarda log de envíos."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    print(f"Log guardado en: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Enviar emails de outreach via Gmail SMTP")
    parser.add_argument("--input", required=True, help="JSON de mensajes")
    parser.add_argument("--daily-limit", type=int, default=20, help="Máx emails por ejecución (default: 20)")
    parser.add_argument("--delay-min", type=int, default=45, help="Delay mín entre envíos (default: 45s)")
    parser.add_argument("--delay-max", type=int, default=90, help="Delay máx entre envíos (default: 90s)")
    parser.add_argument("--dry-run", action="store_true", help="Simular sin enviar")
    parser.add_argument("--output", default=os.path.join(TMP_DIR, "outreach_log.json"),
                        help="Log de envíos")
    args = parser.parse_args()

    messages = load_messages(args.input)
    log = send_emails(
        messages,
        daily_limit=args.daily_limit,
        delay_min=args.delay_min,
        delay_max=args.delay_max,
        dry_run=args.dry_run,
        log_path=args.output,
    )
    save_log(log, args.output)


if __name__ == "__main__":
    main()
