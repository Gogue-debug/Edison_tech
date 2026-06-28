"""
run_pipeline.py - Orquestador del flujo clasificador de correos

Ejecuta las tres etapas en secuencia:
  1. gmail_fetch    -> obtiene correos no leídos
  2. classify_email -> clasifica con Claude
  3. drive_save     -> guarda en Drive y marca como leídos

Uso:
    python tools/run_pipeline.py
"""

import sys
import traceback
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

# Añadir tools/ al path para importar los módulos
sys.path.insert(0, str(Path(__file__).parent))

from gmail_fetch import fetch_emails
from classify_email import classify_all
from drive_save import save_to_drive


def run():
    print("=" * 50)
    print("CLASIFICADOR DE CORREOS - AYUNTAMIENTO")
    print("=" * 50)

    # Etapa 1: Obtener correos
    print("\n[1/3] Obteniendo correos de Gmail...")
    try:
        emails = fetch_emails()
    except Exception as e:
        print(f"ERROR en gmail_fetch: {e}")
        traceback.print_exc()
        return

    if not emails:
        print("\nNo hay correos nuevos. Pipeline finalizado.")
        return

    # Etapa 2: Clasificar
    print(f"\n[2/3] Clasificando {len(emails)} correos con Claude...")
    try:
        classified = classify_all()
    except Exception as e:
        print(f"ERROR en classify_email: {e}")
        traceback.print_exc()
        return

    # Etapa 3: Guardar en Drive
    print("\n[3/3] Guardando en Google Drive...")
    try:
        save_to_drive()
    except Exception as e:
        print(f"ERROR en drive_save: {e}")
        traceback.print_exc()
        return

    print("\n" + "=" * 50)
    print("Pipeline completado con éxito.")
    print("=" * 50)


if __name__ == "__main__":
    run()
