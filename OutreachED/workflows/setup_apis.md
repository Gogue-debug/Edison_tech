# Setup de APIs — Guía de Configuración Inicial

## Objetivo
Configurar todas las APIs necesarias para el pipeline de prospección B2B.

## 1. Apollo.io (Búsqueda de Empresas)

### Obtener API Key
1. Crear cuenta gratuita en [app.apollo.io](https://app.apollo.io)
2. Ir a **Settings → Integrations → API**
3. Copiar la API key

### Límites del Free Tier
- Búsqueda de empresas ilimitada (endpoint `/organizations/search`)
- Rate limit: ~50 requests/minuto
- NOTA: La búsqueda de personas no está disponible en el plan free

### Configurar en .env
```
APOLLO_API_KEY=tu_api_key_aqui
```

### Test de conectividad
```bash
python tools/search_companies.py --industry "Technology" --limit 5
```

---

## 2. Hunter.io (Búsqueda de Contactos y Emails)

### Obtener API Key
1. Crear cuenta gratuita en [hunter.io](https://hunter.io)
2. Ir a **API** en el menú
3. Copiar la API key

### Límites del Free Tier
- 25 búsquedas/mes (domain search)
- 50 verificaciones/mes
- Incluye nombres, cargos, emails y confianza del email

### Configurar en .env
```
HUNTER_API_KEY=tu_api_key_aqui
```

---

## 3. OpenAI / GPT-4.1 Mini (Generación de Mensajes)

### Obtener API Key
1. Ir a [platform.openai.com](https://platform.openai.com)
2. Crear cuenta y añadir método de pago
3. Ir a **API Keys** → Crear nueva key

### Costes Estimados
- GPT-4.1 Mini: ~$0.40 por 1M tokens input, $1.60 por 1M tokens output
- Generar 100 mensajes personalizados ≈ $0.30-0.80

### Configurar en .env
```
OPENAI_API_KEY=tu_api_key_aqui
```

---

## 4. Gmail SMTP (Envío de Emails)

### Configurar App Password
1. Ir a [myaccount.google.com](https://myaccount.google.com)
2. Activar **Verificación en 2 pasos** si no está activa
3. Ir a **Seguridad → Contraseñas de aplicaciones**
4. Crear nueva contraseña para "Correo" en "Otro (nombre personalizado)"
5. Copiar la contraseña de 16 caracteres generada

### Configurar en .env
```
GMAIL_ADDRESS=tu_email@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
```

### Límites de Gmail
- 500 emails/día (cuentas personales)
- 2,000 emails/día (Google Workspace)
- Recomendación: empezar con 20-30/día e ir subiendo gradualmente

---

## 5. Google Sheets API (Pipeline/CRM)

### Prerrequisito
Ya debes tener `credentials.json` configurado con OAuth para Google Sheets API.

### Crear Spreadsheet
1. Crear un nuevo Google Sheets
2. Copiar el ID del spreadsheet (la parte larga de la URL entre `/d/` y `/edit`)
3. Ejemplo: `https://docs.google.com/spreadsheets/d/[ESTE_ES_EL_ID]/edit`

### Configurar en .env
```
GOOGLE_SHEETS_SPREADSHEET_ID=tu_spreadsheet_id_aqui
```

---

## 6. Verificación Final

Después de configurar todo, el .env debería tener:
```
APOLLO_API_KEY=...
HUNTER_API_KEY=...
OPENAI_API_KEY=...
GMAIL_ADDRESS=...
GMAIL_APP_PASSWORD=...
GOOGLE_SHEETS_SPREADSHEET_ID=...
```

Ejecutar cada tool con `--help` para verificar que las dependencias están instaladas:
```bash
pip install -r requirements.txt
python tools/search_companies.py --help
python tools/enrich_contacts.py --help
python tools/generate_messages.py --help
python tools/send_emails.py --help
python tools/sync_pipeline.py --help
```
