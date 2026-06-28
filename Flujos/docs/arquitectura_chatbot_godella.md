# Arquitectura — Chatbot Godella Assist

**Fecha:** Mayo 2026  
**Servidor:** `178.104.155.156` (`/opt/edison-tek-flujos/`)  
**Servicio:** `edison-tek.service`

---

## Visión general

Godella Assist es un bot de Telegram que actúa como asistente virtual del Ayuntamiento de Godella. Responde preguntas ciudadanas sobre trámites, padrón, tributos, urbanismo y servicios sociales usando Claude como motor de lenguaje.

```
Ciudadano (Telegram)
        │
        ▼
  chatbot_godella.py          ← long-polling a la API de Telegram
        │
        ├─ detect_intent()    ← keyword matching sobre el mensaje
        │       │
        │       ▼
        │  skills_godella.py  ← selecciona SKILL_1..6 según intent
        │
        ▼
  Claude API (Haiku)          ← CORE_PROMPT + SKILL inyectada
        │
        ▼
  Telegram sendMessage()      ← respuesta al ciudadano
```

---

## Ficheros clave

| Fichero | Rol |
|---|---|
| `tools/chatbot_godella.py` | Entry point del bot. Polling de Telegram, dispatch de comandos, gestión de sesiones en memoria |
| `tools/skills_godella.py` | Todo el conocimiento del dominio: CORE_PROMPT + SKILL_1…6 + detección de intent |

---

## Arquitectura SKILL INJECTION

El sistema evita cargar todo el conocimiento en cada llamada. En su lugar:

- **CORE_PROMPT** (~1 200 tokens): identidad, tono, protocolo de atención, datos institucionales. Se incluye **siempre**.
- **SKILL_1…SKILL_6** (~500–950 tokens c/u): conocimiento específico de un área. Se inyecta **solo una** por mensaje según el intent detectado.

**Coste por consulta:** CORE + 1 SKILL ≈ 1 700–2 000 tokens (vs. ~5 500 si se cargara todo).

### Skills disponibles

| SKILL | Área |
|---|---|
| SKILL_1 | Sede electrónica y registro general |
| SKILL_2 | Padrón municipal y empadronamiento |
| SKILL_3 | Tributos, hacienda y pagos |
| SKILL_4 | Urbanismo, licencias y medio ambiente |
| SKILL_5 | Servicios sociales, educación, deportes y cultura |
| SKILL_6 | Contacto por departamento, cita previa y secretaría (fallback) |

---

## Detección de intent

`detect_intent(message)` en `skills_godella.py`:

1. Normaliza el mensaje: minúsculas, elimina acentos, guiones → espacios.
2. Tokeniza por espacios.
3. Recorre `_INTENT_MAP` — lista de `(frozenset de keywords, SKILL)`.
4. Puntúa cada skill: +1 por keyword de una palabra que aparezca en los tokens; +2 por keyword multi-palabra que aparezca como substring.
5. Devuelve la skill con mayor score. Si no hay ninguna coincidencia → `SKILL_6` (fallback).

---

## Gestión de sesiones

- Historial almacenado **en memoria RAM** (dict `sessions: dict[int, list[dict]]`).
- Clave: `chat_id` de Telegram.
- Máximo `MAX_HISTORY = 10` turnos (user + assistant) por sesión.
- Al superar el límite, se trunca por el principio (ventana deslizante).
- **Se pierde al reiniciar el servicio** — no hay persistencia en disco.

---

## Flujo de un mensaje

```
1. getUpdates()           → Telegram long-poll (timeout 20s)
2. handle_message()       → extrae chat_id y texto
3. dispatch              → comandos /start /ayuda /contacto /reset
                           o cmd_free_text() para texto libre
4. build_system_prompt()  → CORE + SKILL detectada
5. get_history()          → historial previo de la sesión
6. client.messages.create() → llamada a Claude (Haiku, max 600 tokens)
7. add_turn()             → guarda el turno en sesión
8. send()                 → sendMessage a Telegram (máx 4 000 chars)
```

---

## Configuración

### Variables `.env` requeridas

```
ANTHROPIC_API_KEY=sk-ant-...
TELEGRAM_GODELLA_TOKEN=...      # Token del bot de @BotFather
```

### Parámetros del modelo

| Parámetro | Valor |
|---|---|
| Modelo | `claude-haiku-4-5-20251001` |
| `max_tokens` | 600 |
| `poll_timeout` | 20 s |

---

## Comandos del bot

| Comando | Comportamiento |
|---|---|
| `/start` | Reset de sesión + mensaje de bienvenida |
| `/ayuda` | Lista de capacidades y comandos |
| `/contacto` | Datos de contacto del ayuntamiento |
| `/reset` | Borra el historial de la sesión actual |
| Texto libre | `cmd_free_text()` → Claude con SKILL INJECTION |

---

## Integración en el servicio principal

El bot no tiene un proceso propio. Se arranca como **daemon thread** desde `main.py`:

```python
# main.py (fragmento conceptual)
t = threading.Thread(target=run_godella_bot, daemon=True)
t.start()
```

Comparte el proceso con el clasificador de correos del Ayuntamiento y el webhook de WhatsApp (3dtone).

---

## Idioma

El bot responde **únicamente en castellano**. Si el ciudadano escribe en valenciano, responde en castellano sin mencionar el cambio de idioma. Configurado en `CORE_PROMPT` de `skills_godella.py`.

---

## Comandos operativos

```bash
# Ver logs del bot en tiempo real
ssh root@178.104.155.156 "sudo journalctl -u edison-tek -f | grep godella"

# Reiniciar tras cambios en chatbot_godella.py o skills_godella.py
ssh root@178.104.155.156 "sudo systemctl restart edison-tek"

# Desplegar cambios
scp tools/chatbot_godella.py tools/skills_godella.py root@178.104.155.156:/opt/edison-tek-flujos/tools/
ssh root@178.104.155.156 "sudo systemctl restart edison-tek"
```

---

## Limitaciones conocidas

- **Sesiones volátiles:** el historial de conversación se pierde al reiniciar el servicio. Si se necesita persistencia, habría que añadir Redis o SQLite.
- **Un solo intent por mensaje:** si el ciudadano mezcla temas (ej. padrón + tributos), solo se inyecta la skill con mayor score. La información de la otra área no estará disponible.
- **Sin autenticación:** cualquier usuario de Telegram puede hablar con el bot. No hay control de acceso ni CAPTCHA.
- **Polling, no webhook:** Telegram long-polling es suficiente para el volumen actual, pero introduce una latencia de hasta ~1–2 s. Para escalar, migrar a webhook (requiere HTTPS con dominio).
