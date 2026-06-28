// ── Estado ──────────────────────────────────────────────────────────────────
let chartInstance = null;
let currentStatus = null; // 'active' | 'inactive'

// ── Datos de demo (se usan cuando el webhook no está configurado) ─────────────
const DEMO_DATA = {
  messages_this_month: 247,
  active_days: 18,
  avg_per_day: 13.7,
  top_questions: [
    { question: "¿Cuál es el horario de atención?", count: 34 },
    { question: "¿Tienen WhatsApp?", count: 28 },
    { question: "¿Cómo hago una reserva?", count: 21 },
    { question: "¿Cuáles son los precios?", count: 17 },
    { question: "¿Dónde están ubicados?", count: 14 },
    { question: "¿Aceptan tarjeta de crédito?", count: 9 },
  ],
  daily_counts: Array.from({ length: 28 }, (_, i) => ({
    date: `2026-03-${String(i + 1).padStart(2, "0")}`,
    count: Math.floor(Math.random() * 20) + 3,
  })),
  status: "active",
};

// ── Inicialización ───────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("client-name").textContent = CONFIG.CLIENT_NAME;
  document.getElementById("refresh-btn").addEventListener("click", fetchStats);
  document.getElementById("toggle-btn").addEventListener("click", toggleChatbot);
  document.getElementById("toggle-btn-mobile").addEventListener("click", toggleChatbot);

  fetchStats();

  if (CONFIG.REFRESH_INTERVAL > 0) {
    setInterval(fetchStats, CONFIG.REFRESH_INTERVAL);
  }
});

// ── Fetch estadísticas ───────────────────────────────────────────────────────
async function fetchStats() {
  const refreshBtn = document.getElementById("refresh-btn");
  refreshBtn.textContent = "↺ Cargando...";
  refreshBtn.disabled = true;

  const isConfigured = CONFIG.STATS_WEBHOOK && !CONFIG.STATS_WEBHOOK.includes("tu-n8n.com");

  try {
    let data;
    if (isConfigured) {
      const res = await fetch(CONFIG.STATS_WEBHOOK);
      if (!res.ok) throw new Error(`Error ${res.status}`);
      data = await res.json();
    } else {
      // Modo demo: simula latencia de red
      await new Promise((r) => setTimeout(r, 600));
      data = DEMO_DATA;
      console.info("[Dashboard] Usando datos de demo. Configura STATS_WEBHOOK en config.js");
    }

    renderStats(data);
    renderQuestions(data.top_questions);
    renderChart(data.daily_counts);
    updateStatus(data.status);
  } catch (err) {
    showError(err.message);
  } finally {
    refreshBtn.textContent = "↺ Actualizar";
    refreshBtn.disabled = false;
  }
}

// ── Renderizado: tarjetas de stats ───────────────────────────────────────────
function renderStats(data) {
  document.getElementById("stat-messages").textContent =
    data.messages_this_month.toLocaleString("es-ES");
  document.getElementById("stat-days").textContent =
    data.active_days;
  document.getElementById("stat-avg").textContent =
    Number(data.avg_per_day).toFixed(1);
}

// ── Renderizado: preguntas frecuentes ────────────────────────────────────────
function renderQuestions(questions) {
  const container = document.getElementById("questions-list");

  if (!questions || questions.length === 0) {
    container.innerHTML = '<p class="empty-state">No hay preguntas registradas este mes.</p>';
    return;
  }

  const maxCount = questions[0].count;

  container.innerHTML = questions
    .map((q, i) => {
      const pct = Math.round((q.count / maxCount) * 100);
      return `
      <div class="question-item">
        <span class="question-rank">#${i + 1}</span>
        <span class="question-text">${escapeHtml(q.question)}</span>
        <div class="question-bar-wrap">
          <div class="question-bar" style="width:${pct}%"></div>
        </div>
        <span class="question-count">${q.count}×</span>
        <button class="add-memory-btn" data-question="${escapeHtml(q.question)}">
          + Memoria
        </button>
      </div>`;
    })
    .join("");

  container.querySelectorAll(".add-memory-btn").forEach((btn) => {
    btn.addEventListener("click", () => addToMemory(btn));
  });
}

// ── Añadir pregunta a memoria ────────────────────────────────────────────────
function addToMemory(btn) {
  const question = btn.dataset.question;
  btn.textContent = "✓ Añadida";
  btn.classList.add("added");
  btn.disabled = true;

  // Placeholder: aquí se llamaría a un webhook de n8n en el futuro
  console.info("[Dashboard] Pregunta marcada para memoria:", question);
}

// ── Renderizado: gráfica mensual ─────────────────────────────────────────────
function renderChart(dailyCounts) {
  const ctx = document.getElementById("activity-chart").getContext("2d");

  const labels = dailyCounts.map((d) => {
    const date = new Date(d.date + "T00:00:00");
    return date.getDate(); // número del día
  });
  const values = dailyCounts.map((d) => d.count);

  if (chartInstance) {
    chartInstance.destroy();
  }

  chartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Mensajes",
          data: values,
          backgroundColor: "rgba(79, 110, 247, 0.15)",
          borderColor: "rgba(79, 110, 247, 0.8)",
          borderWidth: 1.5,
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            title: (items) => `Día ${items[0].label}`,
            label: (item) => ` ${item.raw} mensajes`,
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { font: { size: 12 } },
        },
        y: {
          beginAtZero: true,
          grid: { color: "#f0f0f5" },
          ticks: { font: { size: 12 }, precision: 0 },
        },
      },
    },
  });
}

// ── Estado del chatbot ───────────────────────────────────────────────────────
function updateStatus(status) {
  currentStatus = status;

  const isActive = status === "active";
  const badgeClass = isActive ? "badge--active" : "badge--inactive";
  const badgeText  = isActive ? "Activo" : "Inactivo";
  const btnText    = isActive ? "Desactivar" : "Activar";

  // Sidebar (desktop)
  const badge = document.getElementById("status-badge");
  badge.className = `badge ${badgeClass}`;
  badge.textContent = badgeText;

  const btn = document.getElementById("toggle-btn");
  btn.textContent = btnText;
  btn.disabled = false;

  // Topbar (móvil/tablet)
  const badgeMobile = document.getElementById("status-badge-mobile");
  badgeMobile.className = `badge ${badgeClass}`;
  badgeMobile.textContent = badgeText;

  const btnMobile = document.getElementById("toggle-btn-mobile");
  btnMobile.textContent = btnText;
  btnMobile.disabled = false;
}

// ── Toggle on/off ─────────────────────────────────────────────────────────────
async function toggleChatbot() {
  const btn = document.getElementById("toggle-btn");
  const btnMobile = document.getElementById("toggle-btn-mobile");
  btn.disabled = true;
  btnMobile.disabled = true;
  btn.textContent = "Cambiando...";
  btnMobile.textContent = "···";

  const isConfigured = CONFIG.TOGGLE_WEBHOOK && !CONFIG.TOGGLE_WEBHOOK.includes("tu-n8n.com");

  try {
    let newStatus;
    if (isConfigured) {
      const res = await fetch(CONFIG.TOGGLE_WEBHOOK, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: currentStatus === "active" ? "deactivate" : "activate" }),
      });
      if (!res.ok) throw new Error(`Error ${res.status}`);
      const data = await res.json();
      newStatus = data.status;
    } else {
      // Modo demo: alternar localmente
      await new Promise((r) => setTimeout(r, 500));
      newStatus = currentStatus === "active" ? "inactive" : "active";
      console.info("[Dashboard] Toggle simulado. Configura TOGGLE_WEBHOOK en config.js");
    }

    updateStatus(newStatus);
  } catch (err) {
    console.error("[Dashboard] Error al cambiar estado:", err.message);
    updateStatus(currentStatus); // restaurar estado anterior
  }
}

// ── Error state ───────────────────────────────────────────────────────────────
function showError(message) {
  document.getElementById("questions-list").innerHTML =
    `<p class="error-state">Error al cargar datos: ${escapeHtml(message)}</p>`;
}

// ── Utilidades ────────────────────────────────────────────────────────────────
function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
