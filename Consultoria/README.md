# Dashboard Chatbot — Guía de configuración n8n

## 1. Configurar el dashboard

Edita `config.js` con los datos del cliente:

```js
const CONFIG = {
  CLIENT_NAME: "Nombre del cliente",
  STATS_WEBHOOK: "https://TU-N8N.com/webhook/dashboard/stats",
  TOGGLE_WEBHOOK: "https://TU-N8N.com/webhook/dashboard/toggle",
  REFRESH_INTERVAL: 300000
};
```

> Si las URLs contienen `tu-n8n.com`, el dashboard funcionará en **modo demo** con datos ficticios.

---

## 2. Configurar n8n

### A) Logging de mensajes

En el workflow del chatbot, añade un nodo **Google Sheets → Append Row** al final del flujo con estas columnas:

| Columna | Valor en n8n |
|---|---|
| `timestamp` | `{{ $now.toISO() }}` |
| `user_message` | `{{ $json.message }}` (o el campo que use tu chatbot) |
| `bot_response` | `{{ $json.response }}` |
| `session_id` | `{{ $json.sessionId }}` |

---

### B) Webhook de estadísticas

Crea un **nuevo workflow** en n8n con este flujo:

```
Webhook (GET /webhook/dashboard/stats)
  → Google Sheets (Read Rows)
  → Code (filtrar mes actual + agrupar preguntas)
  → Respond to Webhook
```

El nodo **Code** debe devolver este JSON:

```json
{
  "messages_this_month": 247,
  "active_days": 18,
  "avg_per_day": 13.7,
  "top_questions": [
    { "question": "¿Cuál es el horario?", "count": 34 },
    { "question": "¿Tienen WhatsApp?", "count": 28 }
  ],
  "daily_counts": [
    { "date": "2026-03-01", "count": 12 },
    { "date": "2026-03-02", "count": 8 }
  ],
  "status": "active"
}
```

Código de ejemplo para el nodo Code:

```js
const rows = $input.all().map(r => r.json);
const now = new Date();
const thisMonth = rows.filter(r => {
  const d = new Date(r.timestamp);
  return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
});

// Contar preguntas frecuentes
const freq = {};
thisMonth.forEach(r => {
  const q = r.user_message?.trim();
  if (q) freq[q] = (freq[q] || 0) + 1;
});

const top_questions = Object.entries(freq)
  .sort((a, b) => b[1] - a[1])
  .slice(0, 10)
  .map(([question, count]) => ({ question, count }));

// Contar por día
const byDay = {};
thisMonth.forEach(r => {
  const day = r.timestamp?.slice(0, 10);
  if (day) byDay[day] = (byDay[day] || 0) + 1;
});

const daily_counts = Object.entries(byDay)
  .sort()
  .map(([date, count]) => ({ date, count }));

const active_days = daily_counts.length;
const messages_this_month = thisMonth.length;
const avg_per_day = active_days > 0 ? +(messages_this_month / active_days).toFixed(1) : 0;

return [{
  json: {
    messages_this_month,
    active_days,
    avg_per_day,
    top_questions,
    daily_counts,
    status: "active" // cambiar a "inactive" si el bot está apagado
  }
}];
```

---

### C) Webhook de toggle (activar/desactivar)

Crea otro workflow:

```
Webhook (POST /webhook/dashboard/toggle)
  → Code (leer action del body)
  → HTTP Request (llamar API n8n para activar/desactivar)
  → Respond to Webhook
```

El nodo **HTTP Request** debe llamar a la API de n8n:

- **Activar:**   `PATCH https://TU-N8N.com/api/v1/workflows/ID_WORKFLOW/activate`
- **Desactivar:** `PATCH https://TU-N8N.com/api/v1/workflows/ID_WORKFLOW/deactivate`

Con header: `X-N8N-API-KEY: TU_API_KEY`

Respuesta esperada:
```json
{ "status": "active" }
```

---

## 3. Abrir el dashboard

Abre `index.html` directamente en el navegador. No necesita servidor.

Para probar sin n8n, deja las URLs con `tu-n8n.com` — el dashboard cargará datos de demo automáticamente.
