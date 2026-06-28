"""
Google Sheets Helper — Módulo compartido para operaciones con Google Sheets.

Funciones:
- authenticate(): Maneja OAuth flow y token refresh
- read_sheet(): Lee datos de una hoja
- write_sheet(): Escribe/appenda datos
- upsert_rows(): Actualiza existentes o añade nuevos por columna clave
- format_header(): Formatea la fila de cabecera
"""

import os
import json
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from dotenv import load_dotenv

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
CREDENTIALS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "credentials.json")
TOKEN_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "token.json")


def authenticate():
    """Autenticarse con Google Sheets API via OAuth2."""
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
    return build("sheets", "v4", credentials=creds)


def get_spreadsheet_id():
    """Obtiene el spreadsheet ID del .env."""
    sid = os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID")
    if not sid:
        raise ValueError("GOOGLE_SHEETS_SPREADSHEET_ID no configurado en .env")
    return sid


def read_sheet(service, spreadsheet_id, range_name):
    """Lee datos de una hoja. Retorna lista de listas."""
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=spreadsheet_id, range=range_name)
        .execute()
    )
    return result.get("values", [])


def write_sheet(service, spreadsheet_id, range_name, values):
    """Escribe datos en una hoja (sobreescribe el rango)."""
    body = {"values": values}
    service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range=range_name,
        valueInputOption="USER_ENTERED",
        body=body,
    ).execute()


def append_sheet(service, spreadsheet_id, range_name, values):
    """Añade filas al final de una hoja."""
    body = {"values": values}
    service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=range_name,
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body=body,
    ).execute()


def ensure_sheet_exists(service, spreadsheet_id, sheet_name):
    """Crea una hoja si no existe. Retorna el sheet ID."""
    spreadsheet = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    for sheet in spreadsheet.get("sheets", []):
        props = sheet.get("properties", {})
        if props.get("title") == sheet_name:
            return props.get("sheetId")

    body = {"requests": [{"addSheet": {"properties": {"title": sheet_name}}}]}
    resp = service.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body=body).execute()
    return resp["replies"][0]["addSheet"]["properties"]["sheetId"]


def upsert_rows(service, spreadsheet_id, sheet_name, key_column, headers, rows):
    """
    Actualiza filas existentes o añade nuevas, usando key_column como identificador único.

    Args:
        service: Google Sheets service
        spreadsheet_id: ID del spreadsheet
        sheet_name: Nombre de la hoja
        key_column: Nombre de la columna clave (ej: "email", "domain")
        headers: Lista de nombres de columnas
        rows: Lista de listas con los datos
    """
    ensure_sheet_exists(service, spreadsheet_id, sheet_name)
    range_name = f"{sheet_name}!A:Z"

    existing = read_sheet(service, spreadsheet_id, range_name)

    if not existing:
        # Hoja vacía: escribir headers + datos
        all_data = [headers] + rows
        write_sheet(service, spreadsheet_id, f"{sheet_name}!A1", all_data)
        return

    existing_headers = existing[0]
    key_idx = existing_headers.index(key_column) if key_column in existing_headers else None

    if key_idx is None:
        # Headers no coinciden, reescribir todo
        all_data = [headers] + rows
        write_sheet(service, spreadsheet_id, f"{sheet_name}!A1", all_data)
        return

    # Mapear filas existentes por key
    existing_keys = {}
    for i, row in enumerate(existing[1:], start=2):  # start=2 porque fila 1 son headers
        if len(row) > key_idx:
            existing_keys[row[key_idx]] = i

    new_key_idx = headers.index(key_column)
    rows_to_append = []

    for row in rows:
        key_value = row[new_key_idx] if len(row) > new_key_idx else None
        if key_value and key_value in existing_keys:
            # Actualizar fila existente
            row_num = existing_keys[key_value]
            write_sheet(
                service,
                spreadsheet_id,
                f"{sheet_name}!A{row_num}",
                [row],
            )
        else:
            rows_to_append.append(row)

    if rows_to_append:
        append_sheet(service, spreadsheet_id, range_name, rows_to_append)


def format_header(service, spreadsheet_id, sheet_id):
    """Formatea la fila de cabecera (negrita, fondo gris, congelar)."""
    requests = [
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": 1,
                },
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.9, "green": 0.9, "blue": 0.9},
                        "textFormat": {"bold": True},
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat)",
            }
        },
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {"frozenRowCount": 1},
                },
                "fields": "gridProperties.frozenRowCount",
            }
        },
    ]
    service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id, body={"requests": requests}
    ).execute()


if __name__ == "__main__":
    print("Sheets Helper — Testeando conexión...")
    svc = authenticate()
    sid = get_spreadsheet_id()
    print(f"Conectado al spreadsheet: {sid}")
    sheets = svc.spreadsheets().get(spreadsheetId=sid).execute()
    for s in sheets.get("sheets", []):
        print(f"  - {s['properties']['title']}")
    print("Conexión OK.")
