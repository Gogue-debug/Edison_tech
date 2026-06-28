"""
ayuntamiento_tools.py — Herramientas de consulta para el chatbot ciudadano

Expone funciones Python que Claude puede llamar via tool_use para acceder
a la información específica del ayuntamiento sin cargarla en el system prompt.

Datos en: data/ayuntamiento/*.json
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "ayuntamiento"

# ---------------------------------------------------------------------------
# Carga de datos (cacheados en memoria al importar)
# ---------------------------------------------------------------------------

def _load(filename: str) -> list[dict]:
    path = DATA_DIR / filename
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


_TRAMITES  = _load("tramites.json")
_HORARIOS  = _load("horarios.json")
_CONTACTOS = _load("contactos.json")
_SERVICIOS = _load("servicios.json")


# ---------------------------------------------------------------------------
# Búsqueda genérica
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


def _formatear_resultado(entry: dict, excluir_campos: list[str] = None) -> str:
    """Convierte una entrada de datos a texto limpio para Claude."""
    excluir = set(excluir_campos or ["palabras_clave"])
    lines = []
    for k, v in entry.items():
        if k in excluir:
            continue
        if isinstance(v, list):
            lines.append(f"{k}: {'; '.join(str(i) for i in v)}")
        elif isinstance(v, dict):
            lines.append(f"{k}:")
            for sk, sv in v.items():
                lines.append(f"  {sk}: {sv}")
        else:
            lines.append(f"{k}: {v}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Funciones de herramienta (llamadas por Claude via tool_use)
# ---------------------------------------------------------------------------

def buscar_tramite(tramite: str) -> str:
    """Busca información sobre un trámite municipal."""
    resultados = _buscar(_TRAMITES, tramite)
    if not resultados:
        return f"No se encontró información sobre el trámite '{tramite}'. Recomiende al ciudadano que contacte con la Oficina de Atención al Ciudadano."
    partes = []
    for r in resultados:
        partes.append(_formatear_resultado(r))
    return "\n\n---\n\n".join(partes)


def consultar_horario(servicio: str) -> str:
    """Consulta horarios de una oficina o servicio municipal."""
    resultados = _buscar(_HORARIOS, servicio)
    if not resultados:
        return f"No se encontró información de horario para '{servicio}'. Recomiende consultar la web municipal o llamar al 900 XXX XXX."
    partes = []
    for r in resultados:
        partes.append(_formatear_resultado(r))
    return "\n\n---\n\n".join(partes)


def obtener_contacto(departamento: str) -> str:
    """Obtiene el contacto de un departamento municipal."""
    resultados = _buscar(_CONTACTOS, departamento)
    if not resultados:
        return f"No se encontró contacto para '{departamento}'. Recomiende llamar a la centralita: 900 XXX XXX."
    partes = []
    for r in resultados:
        partes.append(_formatear_resultado(r))
    return "\n\n---\n\n".join(partes)


def buscar_servicio(servicio: str) -> str:
    """Busca información sobre un servicio municipal."""
    resultados = _buscar(_SERVICIOS, servicio)
    if not resultados:
        return f"No se encontró información sobre el servicio '{servicio}'. Recomiende contactar con el departamento correspondiente o con la OAC."
    partes = []
    for r in resultados:
        partes.append(_formatear_resultado(r))
    return "\n\n---\n\n".join(partes)


# ---------------------------------------------------------------------------
# Definición de tools para la API de Anthropic
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "buscar_tramite",
        "description": (
            "Busca información sobre un trámite administrativo municipal: pasos, requisitos, "
            "documentos necesarios, plazos, costes. Úsala cuando el ciudadano pregunte por "
            "empadronamiento, licencias de obras, certificados, citas, declaraciones responsables, etc."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "tramite": {
                    "type": "string",
                    "description": "Nombre o descripción del trámite que busca el ciudadano"
                }
            },
            "required": ["tramite"]
        }
    },
    {
        "name": "consultar_horario",
        "description": (
            "Consulta los horarios de atención de oficinas o servicios municipales. "
            "Úsala cuando el ciudadano pregunte a qué hora abre el ayuntamiento, la biblioteca, "
            "el pabellón deportivo, el punto limpio, servicios sociales, etc."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "servicio": {
                    "type": "string",
                    "description": "Nombre del servicio u oficina cuyo horario se consulta"
                }
            },
            "required": ["servicio"]
        }
    },
    {
        "name": "obtener_contacto",
        "description": (
            "Obtiene teléfono, email, responsable y ubicación de un departamento municipal. "
            "Úsala cuando el ciudadano quiera contactar con Urbanismo, Hacienda, Servicios Sociales, "
            "Policía Local, Cultura, Deportes, Alcaldía, Secretaría, etc."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "departamento": {
                    "type": "string",
                    "description": "Nombre del departamento o área municipal"
                }
            },
            "required": ["departamento"]
        }
    },
    {
        "name": "buscar_servicio",
        "description": (
            "Busca información sobre servicios municipales operativos: recogida de basuras, "
            "punto limpio, alumbrado, agua, parques, transporte urbano, mercado, cementerio, etc. "
            "Úsala cuando el ciudadano pregunte por el funcionamiento de un servicio municipal."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "servicio": {
                    "type": "string",
                    "description": "Nombre o descripción del servicio municipal"
                }
            },
            "required": ["servicio"]
        }
    }
]

# Mapa nombre → función para ejecutar en el loop de tool_use
TOOL_FUNCTIONS = {
    "buscar_tramite":  buscar_tramite,
    "consultar_horario": consultar_horario,
    "obtener_contacto":  obtener_contacto,
    "buscar_servicio":   buscar_servicio,
}
