/**
 * chat_widget_anguila.js — Widget de chat embebible para la web de Anguila
 *
 * INSTALACIÓN EN LA WEB:
 *   1. Sube este archivo a tu servidor o CDN.
 *   2. Pega el siguiente código en el <head> o justo antes de </body>:
 *
 *      <script>
 *        window.ANGUILA_CHAT_API = "http://178.104.155.156/anguila/chat";
 *        // Opcional: cambia el color principal del widget
 *        // window.ANGUILA_CHAT_COLOR = "#1a1a2e";
 *      </script>
 *      <script src="/ruta/a/chat_widget_anguila.js" defer></script>
 *
 *   3. Cuando la web tenga dominio real, configurar en el servidor:
 *      ANGUILA_ORIGINS=https://anguila.es,https://www.anguila.es
 *      (en el archivo .env) y reiniciar el servicio.
 *
 * PERSONALIZACIÓN:
 *   - ANGUILA_CHAT_API    → URL del endpoint (ajustar si cambia IP o dominio del servidor)
 *   - ANGUILA_CHAT_COLOR  → Color principal del botón y cabecera (hex)
 *   - ANGUILA_CHAT_TITLE  → Nombre que aparece en la cabecera del chat
 */

(function () {
  "use strict";

  // ── Configuración ──────────────────────────────────────────────────────────

  const API_URL   = window.ANGUILA_CHAT_API   || "http://178.104.155.156/anguila/chat";
  const COLOR     = window.ANGUILA_CHAT_COLOR  || "#1a1a2e";
  const TITLE     = window.ANGUILA_CHAT_TITLE  || "Asistente Anguila";

  // Genera o recupera un session_id persistente en la sesión del navegador
  let sessionId = sessionStorage.getItem("anguila_session_id");
  if (!sessionId) {
    sessionId = crypto.randomUUID
      ? crypto.randomUUID()
      : Math.random().toString(36).slice(2) + Date.now().toString(36);
    sessionStorage.setItem("anguila_session_id", sessionId);
  }

  let isOpen      = false;
  let firstOpen   = true;

  // ── Estilos ────────────────────────────────────────────────────────────────

  const styles = `
    #anguila-chat-btn {
      position: fixed;
      bottom: 24px;
      right: 24px;
      width: 56px;
      height: 56px;
      border-radius: 50%;
      background: ${COLOR};
      color: #fff;
      border: none;
      cursor: pointer;
      font-size: 26px;
      box-shadow: 0 4px 16px rgba(0,0,0,0.25);
      z-index: 9998;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: transform 0.2s ease;
    }
    #anguila-chat-btn:hover { transform: scale(1.08); }

    #anguila-chat-box {
      position: fixed;
      bottom: 92px;
      right: 24px;
      width: 340px;
      max-height: 500px;
      background: #fff;
      border-radius: 16px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.18);
      display: flex;
      flex-direction: column;
      z-index: 9999;
      overflow: hidden;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 14px;
      visibility: hidden;
      opacity: 0;
      transform: translateY(12px);
      transition: opacity 0.2s ease, transform 0.2s ease, visibility 0.2s;
    }
    #anguila-chat-box.open {
      visibility: visible;
      opacity: 1;
      transform: translateY(0);
    }

    #anguila-chat-header {
      background: ${COLOR};
      color: #fff;
      padding: 14px 16px;
      font-weight: 600;
      font-size: 15px;
      letter-spacing: 0.01em;
      flex-shrink: 0;
    }

    #anguila-chat-messages {
      flex: 1;
      overflow-y: auto;
      padding: 14px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      background: #f7f7f8;
    }

    .anguila-msg {
      max-width: 82%;
      padding: 9px 13px;
      border-radius: 14px;
      line-height: 1.45;
      word-wrap: break-word;
      white-space: pre-wrap;
    }
    .anguila-msg.user {
      align-self: flex-end;
      background: ${COLOR};
      color: #fff;
      border-bottom-right-radius: 4px;
    }
    .anguila-msg.bot {
      align-self: flex-start;
      background: #fff;
      color: #222;
      border-bottom-left-radius: 4px;
      box-shadow: 0 1px 4px rgba(0,0,0,0.08);
    }
    .anguila-msg.bot.typing {
      color: #888;
      font-style: italic;
    }

    #anguila-chat-input-row {
      display: flex;
      padding: 10px 12px;
      gap: 8px;
      background: #fff;
      border-top: 1px solid #eee;
      flex-shrink: 0;
    }
    #anguila-chat-input {
      flex: 1;
      border: 1px solid #ddd;
      border-radius: 20px;
      padding: 8px 14px;
      outline: none;
      font-size: 14px;
      resize: none;
      font-family: inherit;
      line-height: 1.4;
      max-height: 80px;
      overflow-y: auto;
    }
    #anguila-chat-input:focus { border-color: ${COLOR}; }

    #anguila-chat-send {
      background: ${COLOR};
      color: #fff;
      border: none;
      border-radius: 50%;
      width: 36px;
      height: 36px;
      cursor: pointer;
      font-size: 16px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      align-self: flex-end;
      transition: opacity 0.15s;
    }
    #anguila-chat-send:disabled { opacity: 0.5; cursor: default; }

    @media (max-width: 400px) {
      #anguila-chat-box { width: calc(100vw - 24px); right: 12px; bottom: 84px; }
      #anguila-chat-btn { right: 12px; bottom: 12px; }
    }
  `;

  // ── DOM ────────────────────────────────────────────────────────────────────

  function injectStyles() {
    const tag = document.createElement("style");
    tag.textContent = styles;
    document.head.appendChild(tag);
  }

  function buildWidget() {
    // Botón flotante
    const btn = document.createElement("button");
    btn.id = "anguila-chat-btn";
    btn.title = "Abrir chat";
    btn.innerHTML = "💬";

    // Caja del chat
    const box = document.createElement("div");
    box.id = "anguila-chat-box";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", "Chat de Anguila");

    const header = document.createElement("div");
    header.id = "anguila-chat-header";
    header.textContent = TITLE;

    const messages = document.createElement("div");
    messages.id = "anguila-chat-messages";

    const inputRow = document.createElement("div");
    inputRow.id = "anguila-chat-input-row";

    const input = document.createElement("textarea");
    input.id = "anguila-chat-input";
    input.placeholder = "Escribe tu mensaje…";
    input.rows = 1;
    input.setAttribute("aria-label", "Mensaje");

    const sendBtn = document.createElement("button");
    sendBtn.id = "anguila-chat-send";
    sendBtn.title = "Enviar";
    sendBtn.innerHTML = "➤";

    inputRow.appendChild(input);
    inputRow.appendChild(sendBtn);
    box.appendChild(header);
    box.appendChild(messages);
    box.appendChild(inputRow);

    document.body.appendChild(btn);
    document.body.appendChild(box);

    return { btn, box, messages, input, sendBtn };
  }

  // ── Lógica ─────────────────────────────────────────────────────────────────

  function appendMessage(container, text, role) {
    const div = document.createElement("div");
    div.className = `anguila-msg ${role}`;
    div.textContent = text;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
    return div;
  }

  function autoResizeTextarea(el) {
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 80) + "px";
  }

  async function sendMessage(messagesEl, input, sendBtn) {
    const text = input.value.trim();
    if (!text) return;

    input.value = "";
    input.style.height = "auto";
    sendBtn.disabled = true;

    appendMessage(messagesEl, text, "user");

    const typingEl = appendMessage(messagesEl, "Escribiendo…", "bot typing");

    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, message: text }),
      });

      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      typingEl.textContent = data.reply || "—";
      typingEl.classList.remove("typing");
    } catch (err) {
      typingEl.textContent = "Error al conectar. Por favor inténtalo de nuevo.";
      typingEl.classList.remove("typing");
      console.error("[Anguila chat]", err);
    } finally {
      sendBtn.disabled = false;
      input.focus();
    }
  }

  // ── Init ───────────────────────────────────────────────────────────────────

  function init() {
    injectStyles();
    const { btn, box, messages, input, sendBtn } = buildWidget();

    // Abrir/cerrar el chat
    btn.addEventListener("click", async () => {
      isOpen = !isOpen;
      box.classList.toggle("open", isOpen);
      btn.innerHTML = isOpen ? "✕" : "💬";

      if (isOpen) {
        input.focus();

        // Saludo automático solo la primera vez que se abre
        if (firstOpen) {
          firstOpen = false;
          sendBtn.disabled = true;
          const typingEl = appendMessage(messages, "Escribiendo…", "bot typing");
          try {
            const res = await fetch(API_URL, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ session_id: sessionId, message: "hola" }),
            });
            const data = await res.json();
            typingEl.textContent = data.reply || "¡Hola! ¿En qué te puedo ayudar?";
            typingEl.classList.remove("typing");
          } catch {
            typingEl.textContent = "¡Hola! ¿En qué te puedo ayudar?";
            typingEl.classList.remove("typing");
          } finally {
            sendBtn.disabled = false;
          }
        }
      }
    });

    // Enviar con botón
    sendBtn.addEventListener("click", () => sendMessage(messages, input, sendBtn));

    // Enviar con Enter (Shift+Enter para nueva línea)
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage(messages, input, sendBtn);
      }
    });

    // Auto-resize del textarea
    input.addEventListener("input", () => autoResizeTextarea(input));
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
