# Pipeline de Prospección B2B

## Objetivo
Encontrar empresas objetivo, identificar decision-makers, generar mensajes personalizados, enviar emails y trackear todo en Google Sheets.

## Prerrequisitos
- API keys configuradas en `.env` (ver `workflows/setup_apis.md`)
- Google Sheets spreadsheet creado con su ID en `.env`
- `credentials.json` presente para Google OAuth
- Dependencias instaladas: `pip install -r requirements.txt`

## Parámetros de Entrada
| Parámetro | Descripción | Ejemplo |
|-----------|-------------|---------|
| industry | Industria objetivo | "Marketing and Advertising" |
| employee_min | Mín. empleados | 20 |
| employee_max | Máx. empleados | 200 |
| location | Ubicación | "United States", "Spain" |
| keywords | Palabras clave | "ecommerce,digital marketing" |
| titles | Cargos objetivo | "CEO,CTO,Founder" |
| limit | Número de empresas | 50 |
| language | Idioma mensajes | "es" o "en" |

## Pasos de Ejecución

### Paso 1: Buscar Empresas
```bash
python tools/search_companies.py \
  --industry "{industry}" \
  --employee-min {employee_min} \
  --employee-max {employee_max} \
  --location "{location}" \
  --keywords "{keywords}" \
  --limit {limit}
```
**Output:** `.tmp/companies_raw.json`
**Verificar:** Abrir el JSON y confirmar que las empresas son relevantes.

### Paso 2: Encontrar Contactos
```bash
python tools/enrich_contacts.py \
  --input .tmp/companies_raw.json \
  --titles "{titles}" \
  --limit-per-company 2
```
**Output:** `.tmp/contacts_enriched.json`
**Verificar:** Revisar cuántos contactos tienen email verificado.

### Paso 3: Generar Mensajes
```bash
python tools/generate_messages.py \
  --input .tmp/contacts_enriched.json \
  --language {language}
```
**Output:** `.tmp/outreach_messages.json`
**Verificar:** SIEMPRE presentar los mensajes draft al usuario para revisión antes de enviar.

### Paso 4: Enviar Emails
**IMPORTANTE: Solo ejecutar después de que el usuario apruebe los mensajes.**
```bash
python tools/send_emails.py \
  --input .tmp/outreach_messages.json \
  --daily-limit 20
```
**Output:** `.tmp/outreach_log.json`

Usar `--dry-run` primero para simular:
```bash
python tools/send_emails.py --input .tmp/outreach_messages.json --dry-run
```

### Paso 5: Sincronizar a Google Sheets
```bash
python tools/sync_pipeline.py --all
```
**Output:** Google Sheets actualizado con hojas Companies, Contacts, Outreach, Pipeline.

## Manejo de Errores

| Error | Causa | Solución |
|-------|-------|----------|
| 429 Rate Limit (Apollo) | Demasiadas peticiones | Los tools ya implementan backoff. Si persiste, esperar 1 hora |
| APOLLO_API_KEY inválida | Key incorrecta o expirada | Verificar en app.apollo.io → Settings → API |
| SMTP Auth Error | Gmail password incorrecta | Regenerar app password en myaccount.google.com |
| Bounced emails > 5% | Lista de contactos de baja calidad | Pausar envíos, verificar emails antes de continuar |
| Google Sheets auth expired | Token expirado | Eliminar `token.json` y re-ejecutar para regenerar |

## Frecuencia Recomendada
- **Semanal**: Ejecutar pipeline completo con nuevos criterios de búsqueda
- **Diario**: Enviar batch de emails pendientes (`send_emails.py`)
- **Diario**: Revisar Google Sheets para follow-ups manuales

## Notas
- Los mensajes de LinkedIn se generan pero NO se envían automáticamente. Copiarlos y enviarlos manualmente.
- Empezar con volumen bajo (20 empresas, 20 emails/día) e ir escalando.
- Si un template no genera buenas respuestas, editar `workflows/templates/outreach_email.md` y regenerar.
- Todo en `.tmp/` es desechable y se puede regenerar ejecutando el pipeline de nuevo.
