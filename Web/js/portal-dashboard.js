/* ============================================================
   EDISON TECH — portal-dashboard.js
   Lógica del panel de cliente: fetch Supabase + render UI
   ============================================================ */

/* ── Estado del módulo ── */
let allProjects  = [];
let currentFilter = 'all';

document.addEventListener('DOMContentLoaded', async () => {

  /* ── 1. Verificar autenticación ── */
  const user = await requireAuth();
  if (!user) return;

  /* ── 2. Mostrar info del usuario en topbar ── */
  renderUserTopbar(user);
  initAvatarMenu(user);

  /* ── 3. Mostrar skeletons mientras carga ── */
  showSkeletons(3);

  /* ── 4. Inicializar Supabase con el token de Auth0 ── */
  const accessToken = await getAccessToken();
  if (!accessToken) return;

  const { createClient } = supabase;
  const supabaseClient = createClient(
    PORTAL_CONFIG.supabase.url,
    PORTAL_CONFIG.supabase.anonKey,
    {
      global: {
        headers: { Authorization: `Bearer ${accessToken}` },
      },
    }
  );

  /* ── 5. Fetch proyectos del cliente ── */
  try {
    const { data: projects, error } = await supabaseClient
      .from('projects')
      .select(`
        id,
        name,
        description,
        status,
        progress_pct,
        phase,
        team_note,
        updated_at,
        clients ( company_name, contact_name )
      `)
      .order('created_at', { ascending: false });

    if (error) throw error;

    /* ── 6. Renderizar dashboard ── */
    allProjects = projects;
    renderDashboard(user, projects);

  } catch (err) {
    console.error('[portal-dashboard] Error fetching projects:', err);
    renderError('No se pudieron cargar los proyectos. Por favor, recarga la página o contacta con el equipo.');
  }

  /* ── 7. Botón de cerrar sesión ── */
  const logoutBtn = document.getElementById('logoutBtn');
  if (logoutBtn) {
    logoutBtn.addEventListener('click', async () => {
      logoutBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i>';
      logoutBtn.disabled = true;
      await logout();
    });
  }
});


/* ══════════════════════════════════════════
   TOPBAR
══════════════════════════════════════════ */

function renderUserTopbar(user) {
  const avatarEl  = document.getElementById('userAvatar');
  const nameEl    = document.getElementById('userName');
  const greetEl   = document.getElementById('greetingName');

  const name     = user.name || user.email || 'Cliente';
  const initials = name.split(' ').map(n => n[0]).slice(0, 2).join('').toUpperCase();

  if (avatarEl) avatarEl.textContent = initials;
  if (nameEl)   nameEl.textContent   = name;

  const hour     = new Date().getHours();
  const greeting = hour < 13 ? 'Buenos días' : hour < 20 ? 'Buenas tardes' : 'Buenas noches';
  const firstName = name.split(' ')[0];
  if (greetEl) greetEl.textContent = `${greeting}, ${firstName}`;
}

function initAvatarMenu(user) {
  const avatarBtn    = document.getElementById('userAvatar');
  const dropdown     = document.getElementById('userDropdown');
  const dropdownName = document.getElementById('dropdownName');
  const dropdownEmail= document.getElementById('dropdownEmail');
  if (!avatarBtn || !dropdown) return;

  const name  = user.name  || 'Cliente';
  const email = user.email || '';
  if (dropdownName)  dropdownName.textContent  = name;
  if (dropdownEmail) dropdownEmail.textContent = email;

  const toggle = (e) => {
    e.stopPropagation();
    const open = dropdown.classList.toggle('open');
    avatarBtn.setAttribute('aria-expanded', open);
    dropdown.setAttribute('aria-hidden', !open);
  };

  avatarBtn.addEventListener('click', toggle);
  avatarBtn.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') toggle(e);
  });

  document.addEventListener('click', () => {
    dropdown.classList.remove('open');
    avatarBtn.setAttribute('aria-expanded', 'false');
    dropdown.setAttribute('aria-hidden', 'true');
  });
}


/* ══════════════════════════════════════════
   DASHBOARD PRINCIPAL
══════════════════════════════════════════ */

function renderDashboard(user, projects) {
  const grid       = document.getElementById('projectsGrid');
  const greetingEl = document.getElementById('greetingSubtitle');

  if (!grid) return;

  if (greetingEl) {
    if (projects.length === 0) {
      greetingEl.textContent = 'Pronto verás aquí el estado de tus proyectos.';
    } else {
      const plural = projects.length === 1 ? 'proyecto' : 'proyectos';
      greetingEl.textContent = `Tienes ${projects.length} ${plural} con Edison Tech.`;
    }
  }

  grid.innerHTML = '';

  if (projects.length === 0) {
    grid.innerHTML = renderEmptyState();
    return;
  }

  projects.forEach((project, idx) => {
    grid.insertAdjacentHTML('beforeend', renderProjectCard(project, idx));
  });

  /* Animar barras de progreso */
  requestAnimationFrame(() => {
    document.querySelectorAll('.progress-bar-fill').forEach(bar => {
      bar.style.width = `${bar.dataset.target}%`;
    });
  });

  /* Inicializar funcionalidades */
  initStats(projects);
  initFilterTabs();
  initCardClicks();
  initModal();
  renderAgentsSection();
}


/* ══════════════════════════════════════════
   STATS BANNER
══════════════════════════════════════════ */

function initStats(projects) {
  const bar = document.getElementById('statsBar');
  if (!bar) return;

  const total  = projects.length;
  const active = projects.filter(p => p.status === 'in_progress' || p.status === 'testing').length;
  const done   = projects.filter(p => p.status === 'completed').length;

  animateNumber('statTotal',  total);
  animateNumber('statActive', active);
  animateNumber('statDone',   done);

  bar.removeAttribute('aria-hidden');
}

function animateNumber(id, target) {
  const el = document.getElementById(id);
  if (!el) return;
  let current = 0;
  const step = Math.ceil(target / 20) || 1;
  const tick = () => {
    current = Math.min(current + step, target);
    el.textContent = current;
    if (current < target) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}


/* ══════════════════════════════════════════
   FILTROS
══════════════════════════════════════════ */

function initFilterTabs() {
  const tabs = document.querySelectorAll('.filter-tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => {
        t.classList.remove('active');
        t.setAttribute('aria-selected', 'false');
      });
      tab.classList.add('active');
      tab.setAttribute('aria-selected', 'true');
      currentFilter = tab.dataset.filter;
      applyFilter(currentFilter);
    });
  });
}

function applyFilter(status) {
  const cards    = document.querySelectorAll('.project-card');
  const emptyMsg = document.getElementById('filterEmpty');
  let visible    = 0;

  cards.forEach(card => {
    const match = status === 'all' || card.dataset.status === status;
    card.style.display = match ? '' : 'none';
    if (match) visible++;
  });

  if (emptyMsg) emptyMsg.style.display = visible === 0 ? 'flex' : 'none';
}


/* ══════════════════════════════════════════
   PROJECT CARDS
══════════════════════════════════════════ */

function renderProjectCard(p, idx) {
  const statusLabel    = PORTAL_CONFIG.statusLabels[p.status] || p.status;
  const statusClass    = `status-${p.status}`;
  const phaseOrder     = PORTAL_CONFIG.phaseOrder;
  const phaseLabels    = PORTAL_CONFIG.phaseLabels;
  const currentPhaseIdx = phaseOrder.indexOf(p.phase);

  const phasesHtml = phaseOrder.map((ph, i) => {
    let cls  = '';
    let icon = '';
    if (i < currentPhaseIdx)  { cls = 'done';   icon = '<i class="fa-solid fa-check"></i>'; }
    if (i === currentPhaseIdx) { cls = 'active'; }
    return `
      <div class="phase-step ${cls}">
        <div class="phase-step-dot">${icon}</div>
        <div class="phase-step-label">${phaseLabels[ph]}</div>
      </div>`;
  }).join('');

  const updatedDate = p.updated_at
    ? new Date(p.updated_at).toLocaleDateString('es-ES', { day: 'numeric', month: 'long', year: 'numeric' })
    : '—';

  const noteHtml = p.team_note ? `
    <div class="card-note">
      <i class="fa-solid fa-comment-dots"></i>
      <span>${escapeHtml(p.team_note)}</span>
    </div>` : '';

  return `
    <div class="project-card" data-idx="${idx}" data-status="${p.status}" role="button" tabindex="0" aria-label="Ver detalle: ${escapeHtml(p.name)}">
      <div class="card-header">
        <div class="card-project-name">${escapeHtml(p.name)}</div>
        <span class="status-badge ${statusClass}">${statusLabel}</span>
      </div>

      <div class="card-progress-wrap">
        <div class="card-progress-header">
          <span class="card-progress-label">Progreso general</span>
          <span class="card-progress-pct">${p.progress_pct}%</span>
        </div>
        <div class="progress-bar-track">
          <div class="progress-bar-fill" data-target="${p.progress_pct}" style="width:0%"></div>
        </div>
      </div>

      <div class="card-phases">
        ${phasesHtml}
      </div>

      ${noteHtml}

      <div class="card-footer">
        <span class="card-updated">
          <i class="fa-regular fa-clock"></i>
          Actualizado el ${updatedDate}
        </span>
        <span class="card-detail-hint">
          Ver detalle <i class="fa-solid fa-arrow-right"></i>
        </span>
      </div>
    </div>`;
}

function initCardClicks() {
  const grid = document.getElementById('projectsGrid');
  if (!grid) return;

  const open = (el) => {
    const card = el.closest('.project-card');
    if (!card) return;
    const idx = parseInt(card.dataset.idx, 10);
    if (!isNaN(idx) && allProjects[idx]) openProjectModal(allProjects[idx]);
  };

  grid.addEventListener('click', (e) => open(e.target));
  grid.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') open(e.target);
  });
}


/* ══════════════════════════════════════════
   MODAL DE DETALLE
══════════════════════════════════════════ */

function initModal() {
  const overlay   = document.getElementById('projectModal');
  const closeBtn  = document.getElementById('modalClose');
  const closeBtn2 = document.getElementById('modalCloseBtn');
  if (!overlay) return;

  closeBtn?.addEventListener('click',  closeProjectModal);
  closeBtn2?.addEventListener('click', closeProjectModal);

  overlay.addEventListener('click', (e) => {
    if (e.target === overlay) closeProjectModal();
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeProjectModal();
  });
}

function openProjectModal(p) {
  const overlay   = document.getElementById('projectModal');
  const titleEl   = document.getElementById('modalProjectTitle');
  const statusEl  = document.getElementById('modalStatusBadge');
  const pctEl     = document.getElementById('modalPct');
  const bodyEl    = document.getElementById('modalBody');
  const contactEl = document.getElementById('modalContactBtn');
  if (!overlay) return;

  /* Header */
  if (titleEl) titleEl.textContent = p.name;

  if (statusEl) {
    const label = PORTAL_CONFIG.statusLabels[p.status] || p.status;
    statusEl.textContent  = label;
    statusEl.className    = `status-badge status-${p.status}`;
  }

  if (pctEl) pctEl.textContent = `${p.progress_pct}%`;

  /* Body */
  const phaseOrder     = PORTAL_CONFIG.phaseOrder;
  const phaseLabels    = PORTAL_CONFIG.phaseLabels;
  const currentPhaseIdx = phaseOrder.indexOf(p.phase);

  const phasesHtml = phaseOrder.map((ph, i) => {
    let cls  = '';
    let icon = '';
    if (i < currentPhaseIdx)  { cls = 'done';   icon = '<i class="fa-solid fa-check"></i>'; }
    if (i === currentPhaseIdx) { cls = 'active'; }
    return `
      <div class="phase-step ${cls}">
        <div class="phase-step-dot">${icon}</div>
        <div class="phase-step-label">${phaseLabels[ph]}</div>
      </div>`;
  }).join('');

  const descHtml = p.description
    ? `<div class="modal-description">
        <h4><i class="fa-solid fa-align-left"></i> Descripción del proyecto</h4>
        <p>${escapeHtml(p.description)}</p>
       </div>`
    : '';

  const noteHtml = p.team_note
    ? `<div class="modal-note">
        <i class="fa-solid fa-comment-dots"></i>
        <div>
          <strong>Nota del equipo</strong>
          <p>${escapeHtml(p.team_note)}</p>
        </div>
       </div>`
    : '';

  const updatedDate = p.updated_at
    ? new Date(p.updated_at).toLocaleDateString('es-ES', { day: 'numeric', month: 'long', year: 'numeric' })
    : '—';

  const progressBarWidth = p.progress_pct || 0;

  if (bodyEl) {
    bodyEl.innerHTML = `
      ${descHtml}

      <div class="modal-progress-section">
        <div class="modal-section-label">Progreso</div>
        <div class="progress-bar-track" style="height:10px;">
          <div class="progress-bar-fill modal-progress-fill" data-target="${progressBarWidth}" style="width:0%"></div>
        </div>
      </div>

      <div class="modal-phase-section">
        <div class="modal-section-label">Fase actual</div>
        <div class="card-phases">${phasesHtml}</div>
      </div>

      ${noteHtml}

      <div class="modal-meta">
        <i class="fa-regular fa-clock"></i>
        Última actualización: ${updatedDate}
      </div>
    `;

    /* Animar la barra del modal */
    requestAnimationFrame(() => {
      const bar = bodyEl.querySelector('.modal-progress-fill');
      if (bar) bar.style.width = `${progressBarWidth}%`;
    });
  }

  /* Botón de contacto con asunto prefijado */
  if (contactEl) {
    const subject = encodeURIComponent(`Consulta sobre proyecto: ${p.name}`);
    contactEl.href = `mailto:edisontechcontact@gmail.com?subject=${subject}`;
  }

  /* Mostrar modal */
  overlay.classList.add('open');
  document.body.style.overflow = 'hidden';
}

function closeProjectModal() {
  const overlay = document.getElementById('projectModal');
  if (!overlay) return;
  overlay.classList.remove('open');
  document.body.style.overflow = '';
}


/* ══════════════════════════════════════════
   SECCIÓN AGENTES IA (placeholder)
══════════════════════════════════════════ */

const PLACEHOLDER_AGENTS = [
  {
    icon: 'fa-solid fa-robot',
    name: 'Asistente IA',
    description: 'Chatbot inteligente que atiende a tus clientes 24/7 con respuestas precisas y contextuales.',
  },
  {
    icon: 'fa-solid fa-envelope-open-text',
    name: 'Clasificador de Correos',
    description: 'Analiza y organiza automáticamente el correo entrante por prioridad y categoría.',
  },
  {
    icon: 'fa-solid fa-arrows-spin',
    name: 'Integración de Sistemas',
    description: 'Conecta y sincroniza tus herramientas de negocio en tiempo real sin intervención manual.',
  },
];

function renderAgentsSection() {
  const grid = document.getElementById('agentsGrid');
  if (!grid) return;

  grid.innerHTML = PLACEHOLDER_AGENTS.map(agent => `
    <div class="agent-card">
      <div class="agent-icon">
        <i class="${agent.icon}"></i>
      </div>
      <div class="agent-info">
        <div class="agent-name">${agent.name}</div>
        <p class="agent-desc">${agent.description}</p>
      </div>
      <span class="agent-badge">
        <span class="agent-pulse"></span>
        Activo
      </span>
    </div>
  `).join('');
}


/* ══════════════════════════════════════════
   ESTADOS: EMPTY / ERROR / SKELETON
══════════════════════════════════════════ */

function renderEmptyState() {
  return `
    <div class="portal-empty-state">
      <i class="fa-solid fa-rocket"></i>
      <h3>Tu proyecto está en camino</h3>
      <p>Aún no hay proyectos registrados en tu cuenta. En cuanto iniciemos, podrás ver todo el progreso aquí.</p>
      <a href="mailto:edisontechcontact@gmail.com" class="btn btn-primary" style="display:inline-flex;margin:0 auto;">
        <i class="fa-solid fa-envelope"></i> Contactar al equipo
      </a>
    </div>`;
}

function renderError(message) {
  const grid = document.getElementById('projectsGrid');
  if (!grid) return;
  grid.innerHTML = `
    <div class="portal-error-state">
      <i class="fa-solid fa-triangle-exclamation"></i>
      ${escapeHtml(message)}
    </div>`;
}

function showSkeletons(count) {
  const grid = document.getElementById('projectsGrid');
  if (!grid) return;
  grid.innerHTML = Array.from({ length: count }, () => `
    <div class="skeleton-card">
      <div class="skeleton skeleton-title"></div>
      <div class="skeleton skeleton-badge"></div>
      <div class="skeleton skeleton-bar"></div>
      <div class="skeleton skeleton-phases"></div>
      <div class="skeleton skeleton-footer"></div>
    </div>`).join('');
}


/* ── Utilidad: escapar HTML para prevenir XSS ── */
function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
