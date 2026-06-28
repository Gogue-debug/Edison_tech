// ══════════════════════════════════════════════════════════
//  CONFIGURACIÓN — Cambia esta URL por la de tu webhook n8n
// ══════════════════════════════════════════════════════════
const N8N_WEBHOOK_URL = "https://n8n.srv1189716.hstgr.cloud/webhook/80b7c225-b849-4f09-9e60-186d96fd48bc/chat";

// ── Estado ──
const sessionId = crypto.randomUUID();

// ── DOM ──
const chatArea = document.getElementById("chatArea");
const chatInput = document.getElementById("chatInput");
const sendBtn = document.getElementById("sendBtn");
const quickBtns = document.querySelectorAll(".quick-btn");

// ── Markdown → HTML ──
function mdToHtml(md) {
  let html = md;
  // Bloques de código ```
  html = html.replace(/```(\w*)\n?([\s\S]*?)```/g, (_, _lang, code) =>
    `<pre><code>${code.replace(/</g, "&lt;").replace(/>/g, "&gt;").trimEnd()}</code></pre>`
  );
  // Código inline `
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
  // Encabezados
  html = html.replace(/^### (.+)$/gm, "<h3>$1</h3>");
  html = html.replace(/^## (.+)$/gm, "<h2>$1</h2>");
  html = html.replace(/^# (.+)$/gm, "<h1>$1</h1>");
  // Negrita e itálica
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/\*(.+?)\*/g, "<em>$1</em>");
  // Blockquotes
  html = html.replace(/^> (.+)$/gm, "<blockquote>$1</blockquote>");
  // Links [text](url)
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  // Listas desordenadas (- item)
  html = html.replace(/(?:^|\n)((?:[-*] .+\n?)+)/g, (_, block) => {
    const items = block.trim().split("\n").map(l => `<li>${l.replace(/^[-*] /, "")}</li>`).join("");
    return `<ul>${items}</ul>`;
  });
  // Listas ordenadas (1. item)
  html = html.replace(/(?:^|\n)((?:\d+\. .+\n?)+)/g, (_, block) => {
    const items = block.trim().split("\n").map(l => `<li>${l.replace(/^\d+\. /, "")}</li>`).join("");
    return `<ol>${items}</ol>`;
  });
  // Párrafos: doble salto de línea
  html = html.split(/\n{2,}/).map(block => {
    const trimmed = block.trim();
    if (!trimmed) return "";
    if (/^<(h[1-3]|ul|ol|pre|blockquote)/.test(trimmed)) return trimmed;
    return `<p>${trimmed}</p>`;
  }).join("");
  // Saltos de línea simples dentro de párrafos
  html = html.replace(/(<p>[\s\S]*?<\/p>)/g, (match) =>
    match.replace(/\n/g, "<br>")
  );
  return html;
}

// ── Helpers ──
function getTime() {
  return new Date().toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" });
}

function scrollToBottom() {
  chatArea.scrollTop = chatArea.scrollHeight;
}

function addMessage(text, sender) {
  const avatar = sender === "bot" ? "P" : "J";
  const content = sender === "bot" ? mdToHtml(text) : text;
  const msg = document.createElement("div");
  msg.className = `message ${sender}`;
  msg.innerHTML = `
    <div class="message-avatar">${avatar}</div>
    <div>
      <div class="message-bubble">${content}</div>
      <div class="message-time">${getTime()}</div>
    </div>`;
  chatArea.appendChild(msg);
  scrollToBottom();
  return msg;
}

function showTyping() {
  const msg = document.createElement("div");
  msg.className = "message bot";
  msg.id = "typingIndicator";
  msg.innerHTML = `
    <div class="message-avatar">P</div>
    <div>
      <div class="message-bubble">
        <div class="typing-indicator">
          <span></span><span></span><span></span>
        </div>
      </div>
    </div>`;
  chatArea.appendChild(msg);
  scrollToBottom();
}

function hideTyping() {
  const el = document.getElementById("typingIndicator");
  if (el) el.remove();
}

function setInputEnabled(enabled) {
  chatInput.disabled = !enabled;
  sendBtn.disabled = !enabled;
  sendBtn.style.opacity = enabled ? "1" : "0.5";
}

// ── Enviar mensaje a n8n ──
async function sendToN8N(userMessage) {
  showTyping();
  setInputEnabled(false);

  try {
    const res = await fetch(N8N_WEBHOOK_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "sendMessage",
        sessionId: sessionId,
        chatInput: userMessage,
      }),
    });

    if (!res.ok) {
      const errorBody = await res.text().catch(() => "");
      throw new Error(`HTTP ${res.status}: ${errorBody}`);
    }

    const data = await res.json();

    hideTyping();

    // n8n Chat Trigger devuelve el campo "output" por defecto
    const botText = data.output || data.text || data.response || data.message || JSON.stringify(data);
    addMessage(botText, "bot");
  } catch (err) {
    hideTyping();
    addMessage("Lo siento, ha ocurrido un error de conexión. Inténtalo de nuevo.", "bot");
    console.error("n8n error:", err);
  } finally {
    setInputEnabled(true);
    chatInput.focus();
  }
}

// ── Manejar envío ──
function handleSend() {
  const text = chatInput.value.trim();
  if (!text) return;

  addMessage(text, "user");
  chatInput.value = "";
  sendToN8N(text);
}

// ── Events ──
sendBtn.addEventListener("click", handleSend);

chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") handleSend();
});

quickBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    // Quitar emoji del inicio del texto del botón
    const text = btn.textContent.replace(/^\p{Emoji_Presentation}\s*/u, "").trim();
    chatInput.value = text;
    handleSend();
  });
});

// ── Mensaje de bienvenida ──
addMessage(
  '¡Hola! Bienvenido a <strong>Ultramarinos Pope</strong>. Soy tu asistente virtual. Puedo ayudarte con nuestra carta, hacer reservas o resolver cualquier duda. ¿En qué puedo ayudarte?',
  "bot"
);
