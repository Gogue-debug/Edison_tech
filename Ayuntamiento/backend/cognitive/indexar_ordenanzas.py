"""
Script de indexación — pobla la tabla ordenanza_chunks desde rag-data/.

Ejecutar una sola vez (o cuando se añadan nuevas ordenanzas):
  python -m backend.cognitive.indexar_ordenanzas
"""

import os
import sys

# Ensure project root is in path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from dotenv import load_dotenv
load_dotenv()

from backend.db.database import SessionLocal
from backend.db.models import OrdenanzaChunk
from backend.cognitive.rag import indexar_directorio


def main():
    rag_dir = os.path.join(os.path.dirname(__file__), "..", "..", "rag-data")
    rag_dir = os.path.abspath(rag_dir)

    if not os.path.isdir(rag_dir):
        print(f"Directorio no encontrado: {rag_dir}")
        sys.exit(1)

    with SessionLocal() as db:
        existing = db.query(OrdenanzaChunk).count()
        print(f"Chunks existentes: {existing}")
        if existing > 0:
            resp = input("¿Borrar y re-indexar? (s/N): ").strip().lower()
            if resp == "s":
                db.query(OrdenanzaChunk).delete()
                db.commit()
                print("Tabla vaciada.")
            else:
                print("Cancelado.")
                return

        indexar_directorio(rag_dir, db)
        total = db.query(OrdenanzaChunk).count()
        print(f"Indexación completada. Total chunks: {total}")


if __name__ == "__main__":
    main()
