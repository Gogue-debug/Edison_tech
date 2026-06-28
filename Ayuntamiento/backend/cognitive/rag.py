"""
RAG — Búsqueda semántica en ordenanzas municipales indexadas en pgvector.

Uso:
  chunks = buscar_ordenanzas("vado permanente garaje", db, top_k=3)
  # → list of dicts: {titulo, contenido, fuente, score}

Indexación inicial:
  Ejecutar backend/cognitive/indexar_ordenanzas.py para poblar la tabla
  ordenanza_chunks desde los ficheros en rag-data/.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.db.models import OrdenanzaChunk


@lru_cache(maxsize=1)
def _get_model():
    """Carga el modelo de embeddings una sola vez (384 dims)."""
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("all-MiniLM-L6-v2")


def embed(text_input: str) -> list[float]:
    model = _get_model()
    return model.encode(text_input, normalize_embeddings=True).tolist()


def buscar_ordenanzas(
    query: str,
    db: Session,
    top_k: int = 3,
) -> list[dict]:
    """
    Devuelve los top_k fragmentos de ordenanzas más relevantes para la query.
    Usa búsqueda por coseno (operador <=> de pgvector).
    """
    if not query.strip():
        return []

    query_vec = embed(query)

    # pgvector cosine distance: <=> (menor = más similar)
    # CAST syntax avoids SQLAlchemy misinterpreting :param::type
    sql = text("""
        SELECT id, titulo, contenido, fuente,
               1 - (embedding <=> CAST(:qvec AS vector)) AS score
        FROM ordenanza_chunks
        ORDER BY embedding <=> CAST(:qvec AS vector)
        LIMIT :top_k
    """)

    rows = db.execute(sql, {"qvec": str(query_vec), "top_k": top_k}).fetchall()
    return [
        {"id": r.id, "titulo": r.titulo, "contenido": r.contenido, "fuente": r.fuente, "score": float(r.score)}
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Indexación (llamar una vez para poblar la BD desde rag-data/)
# ---------------------------------------------------------------------------

def indexar_directorio(directorio: str, db: Session):
    """
    Lee todos los .txt del directorio dado y los divide en chunks de ~500 chars.
    Genera embeddings y los guarda en ordenanza_chunks.
    """
    for filename in os.listdir(directorio):
        if not filename.endswith(".txt"):
            continue
        filepath = os.path.join(directorio, filename)
        with open(filepath, encoding="utf-8") as f:
            contenido_total = f.read()

        titulo_base = filename.replace(".txt", "").replace("_", " ").title()
        chunks = _chunkar(contenido_total, chunk_size=500, overlap=50)

        for i, chunk in enumerate(chunks):
            vec = embed(chunk)
            db.add(OrdenanzaChunk(
                titulo=f"{titulo_base} — parte {i+1}",
                contenido=chunk,
                embedding=vec,
                fuente=filename,
            ))

    db.commit()
    print(f"Indexación completada: {directorio}")


def _chunkar(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks
