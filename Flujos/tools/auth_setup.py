"""
auth_setup.py — Configuración OAuth2 (ejecutar una sola vez)

Abre el navegador para autorizar acceso a Gmail y Google Drive.
Guarda el token en Flujos/token.json para uso posterior.

Uso:
    python tools/auth_setup.py
"""

import os
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/drive.file",
]

BASE_DIR = Path(__file__).parent.parent
CREDENTIALS_PATH = BASE_DIR.parent / "OutreachED" / "credentials.json"
TOKEN_PATH = BASE_DIR / "token.json"


def main():
    if not CREDENTIALS_PATH.exists():
        print(f"ERROR: No se encontró credentials.json en {CREDENTIALS_PATH}")
        print("Descárgalo desde Google Cloud Console y colócalo en OutreachED/")
        return

    print("Iniciando flujo de autorización OAuth2...")
    print(f"Scopes solicitados:")
    for s in SCOPES:
        print(f"  - {s}")
    print()

    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
    creds = flow.run_local_server(port=0)

    TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    print(f"\nToken guardado en: {TOKEN_PATH}")
    print("Autorización completada. Ya puedes ejecutar run_pipeline.py")


if __name__ == "__main__":
    main()
