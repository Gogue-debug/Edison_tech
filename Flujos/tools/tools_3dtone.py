"""
tools_3dtone.py — Herramientas de consulta para el chatbot WhatsApp de 3dtone

Expone funciones que Claude puede llamar via tool_use para acceder al catálogo
de productos y FAQs sin cargarlos en el system prompt.

Datos en: data/3dtone/*.json
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "3dtone"

# ---------------------------------------------------------------------------
# Carga de datos (cacheados en memoria al importar)
# ---------------------------------------------------------------------------

def _load(filename: str) -> list[dict]:
    path = DATA_DIR / filename
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


_PRODUCTOS = _load("productos.json")
_FAQS      = _load("faqs.json")


# ---------------------------------------------------------------------------
# Búsqueda genérica (mismo algoritmo que ayuntamiento_tools.py)
# ---------------------------------------------------------------------------

def _buscar(dataset: list[dict], consulta: str, max_resultados: int = 3) -> list[dict]:
    """Busca entradas cuyas palabras_clave o nombre contengan la consulta."""
    consulta_lower = consulta.lower()
    terminos = consulta_lower.split()

    scored = []
    for entry in dataset:
        score = 0
        nombre = entry.get("nombre", "").lower()
        palabras_clave = [k.lower() for k in entry.get("palabras_clave", [])]
        texto_completo = json.dumps(entry, ensure_ascii=False).lower()

        for termino in terminos:
            if termino in nombre:
                score += 3
            for kw in palabras_clave:
                if termino in kw or kw in termino:
                    score += 2
            if termino in texto_completo:
                score += 1

        if score > 0:
            scored.append((score, entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [entry for _, entry in scored[:max_resultados]]


def _formatear_producto(entry: dict) -> str:
    """Formatea un producto para Claude. Incluye marcador [IMAGEN: url] si existe."""
    lines = []
    lines.append(f"nombre: {entry.get('nombre', '')}")
    lines.append(f"categoria: {entry.get('categoria', '')}")
    lines.append(f"descripcion: {entry.get('descripcion', '')}")
    lines.append(f"precio: {entry.get('precio', 'Consultar')}")
    lines.append(f"link: {entry.get('link', '')}")
    if entry.get("imagen_url"):
        lines.append(f"[IMAGEN: {entry['imagen_url']}]")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Funciones de herramienta (llamadas por Claude via tool_use)
# ---------------------------------------------------------------------------

def buscar_producto(nombre_o_categoria: str) -> str:
    """Busca productos en el catálogo por nombre o categoría."""
    resultados = _buscar(_PRODUCTOS, nombre_o_categoria)
    if not resultados:
        return (
            f"No se encontró ningún producto para '{nombre_o_categoria}'. "
            "Sugiere al cliente que visite https://3dtone.com para ver el catálogo completo "
            "o que describa mejor lo que busca."
        )
    partes = [_formatear_producto(r) for r in resultados]
    return "\n\n---\n\n".join(partes)


def buscar_faq(pregunta: str) -> str:
    """Busca la respuesta a una pregunta frecuente sobre envíos, garantías, pagos, etc."""
    resultados = _buscar(_FAQS, pregunta)
    if not resultados:
        return (
            f"No se encontró una FAQ para '{pregunta}'. "
            "Indica al cliente que puede contactarnos directamente por WhatsApp o "
            "visitar la sección de preguntas frecuentes en 3dtone.com."
        )
    partes = []
    for r in resultados:
        partes.append(f"Pregunta: {r.get('pregunta', '')}\nRespuesta: {r.get('respuesta', '')}")
    return "\n\n---\n\n".join(partes)


def listar_categorias() -> str:
    """Devuelve las categorías disponibles en el catálogo de productos."""
    if not _PRODUCTOS:
        return "El catálogo no está disponible en este momento. Visita https://3dtone.com"
    categorias = sorted(set(p.get("categoria", "") for p in _PRODUCTOS if p.get("categoria")))
    nombres_por_cat = {}
    for p in _PRODUCTOS:
        cat = p.get("categoria", "")
        if cat:
            nombres_por_cat.setdefault(cat, []).append(p.get("nombre", ""))
    lines = ["Categorías disponibles en el catálogo de 3dtone:\n"]
    for cat in categorias:
        productos_en_cat = nombres_por_cat.get(cat, [])
        lines.append(f"• {cat.capitalize()}: {', '.join(productos_en_cat)}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Definición de tools para la API de Anthropic
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "buscar_producto",
        "description": (
            "Busca productos en el catálogo de 3dtone por nombre o categoría. "
            "Devuelve nombre, descripción, precio, enlace directo al producto y, si existe, "
            "una imagen. Úsala cuando el cliente pregunte por un producto concreto, "
            "una categoría (impresoras, materiales, accesorios, escáneres) o pida recomendaciones."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "nombre_o_categoria": {
                    "type": "string",
                    "description": "Nombre del producto, categoría o descripción de lo que busca el cliente"
                }
            },
            "required": ["nombre_o_categoria"]
        }
    },
    {
        "name": "buscar_faq",
        "description": (
            "Busca la respuesta a preguntas frecuentes sobre 3dtone: envíos, devoluciones, "
            "garantía, métodos de pago, facturación, soporte técnico, recogida en tienda, etc. "
            "Úsala cuando el cliente haga preguntas sobre el funcionamiento de la tienda que "
            "no sean sobre productos específicos."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "pregunta": {
                    "type": "string",
                    "description": "La pregunta o duda del cliente"
                }
            },
            "required": ["pregunta"]
        }
    },
    {
        "name": "listar_categorias",
        "description": (
            "Devuelve todas las categorías y productos disponibles en el catálogo de 3dtone. "
            "Úsala cuando el cliente pregunte qué productos tenéis, qué vendéis, o quiera "
            "ver todo el catálogo sin un producto específico en mente."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
]

# Mapa nombre → función para el loop de tool_use
TOOL_FUNCTIONS = {
    "buscar_producto":   buscar_producto,
    "buscar_faq":        buscar_faq,
    "listar_categorias": listar_categorias,
}
