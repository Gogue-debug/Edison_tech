# Workflow: Clasificador de Correos — Ayuntamiento

## Objetivo

Leer la bandeja de entrada del Gmail municipal, clasificar cada correo por nivel de importancia usando Claude, y guardar un resumen + enlace en la carpeta de Google Drive correspondiente. Marca cada correo como leído tras procesarlo.

## Inputs requeridos

| Requisito | Dónde configurar |
|---|---|
| `ANTHROPIC_API_KEY` | `Flujos/.env` |
| `../OutreachED/credentials.json` | Debe existir (OAuth2 client secrets) |
| `Flujos/token.json` | Generado por `auth_setup.py` (una sola vez) |
| Gmail API habilitada | Google Cloud Console del proyecto |
| Drive API habilitada | Google Cloud Console del proyecto |

## Estructura de salida en Google Drive

```
Correos Ayuntamiento/
  Alta Importancia/        ← reforms, sanidad, empresas colaboradoras, urgencias
  Importancia Media/       ← peticiones y consultas generales
  Prioridad Baja/          ← quejas menores, spam, empresas prospectando
```

Cada archivo tiene el formato:
```
[YYYY-MM-DD] [Asunto] - [remitente@email.com].txt
```

Contenido del archivo:
- Cabecera con asunto, remitente, fecha y prioridad
- Resumen en español de 3-5 frases
- Motivo de la clasificación
- Enlace directo al correo original en Gmail

## Pasos de ejecución

### Configuración inicial (solo una vez)

```bash
# 1. Rellenar la API key en .env
#    ANTHROPIC_API_KEY=sk-ant-...

# 2. Autorizar Gmail + Drive
python tools/auth_setup.py
# → Abre el navegador, acepta los permisos, cierra la ventana
# → Crea Flujos/token.json
```

### Ejecución normal

```bash
python tools/run_pipeline.py
```

O por etapas si necesitas depurar:

```bash
python tools/gmail_fetch.py      # → .tmp/emails_raw.json
python tools/classify_email.py   # → .tmp/emails_classified.json
python tools/drive_save.py       # → archivos en Drive, correos marcados leídos
```

## Criterios de clasificación

### ALTA importancia
- Solicitudes de licencias de obras, reformas o trámites urbanísticos
- Trámites administrativos urgentes o de alta relevancia (empadronamiento, herencias)
- Asuntos de sanidad, salud o servicios médicos municipales
- Comunicaciones de empresas o entidades **ya** colaboradoras con el ayuntamiento
- Urgencias ciudadanas o situaciones de respuesta inmediata
- Requerimientos legales, judiciales o de otras administraciones

### MEDIA importancia
- Consultas generales de ciudadanos sobre servicios municipales
- Peticiones de información sobre trámites no urgentes
- Sugerencias o propuestas fundamentadas
- Solicitudes de cita o reunión sobre asuntos de interés moderado
- Reclamaciones formales que requieren seguimiento

### BAJA importancia
- Quejas menores o comentarios de escasa relevancia operativa
- Peticiones de información de baja prioridad
- Empresas que se presentan por primera vez buscando contratos o colaboraciones
- Correos promocionales u ofertas de servicios no solicitados
- Newsletters, suscripciones, spam

## Manejo de errores

| Error | Causa probable | Solución |
|---|---|---|
| `token.json not found` | No se ha ejecutado `auth_setup.py` | Ejecutar `python tools/auth_setup.py` |
| `invalid_grant` en token | Token expirado o revocado | Volver a ejecutar `auth_setup.py` |
| `ANTHROPIC_API_KEY no definida` | Falta en `.env` | Añadir la key en `Flujos/.env` |
| `credentials.json not found` | No existe en OutreachED/ | Descargar desde Google Cloud Console |
| `403 insufficient permissions` | Scopes insuficientes en token | Borrar `token.json` y re-ejecutar `auth_setup.py` |
| Gmail API / Drive API not enabled | APIs no activadas en Cloud Console | Activar en console.cloud.google.com |

## Anti-duplicados

Los IDs de mensajes ya procesados se guardan en `.tmp/processed_ids.json`.
El pipeline los salta automáticamente en ejecuciones posteriores.
`.tmp/` está en `.gitignore` — no subir al repositorio.

## Automatización opcional

Para ejecutar el pipeline de forma periódica (ej. cada hora):

**Windows Task Scheduler:**
```
Programa: python
Argumentos: C:\...\EDISON_TEK\Flujos\tools\run_pipeline.py
Inicio en: C:\...\EDISON_TEK\Flujos
```

**Cron (Linux/Mac):**
```cron
0 * * * * cd /ruta/EDISON_TEK/Flujos && python tools/run_pipeline.py
```
