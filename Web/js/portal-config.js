/* ============================================================
   EDISON TECH — Portal de Clientes
   Configuración de Auth0 + Supabase

   ╔══════════════════════════════════════════════════════════╗
   ║  INSTRUCCIONES DE CONFIGURACIÓN                         ║
   ║                                                          ║
   ║  1. AUTH0 (gratis en auth0.com)                         ║
   ║     a. Crea una cuenta en https://auth0.com              ║
   ║     b. Dashboard → Applications → Create Application     ║
   ║     c. Nombre: "Edison Tech Portal", tipo: SPA           ║
   ║     d. Settings → Allowed Callback URLs:                 ║
   ║        http://localhost/portal/dashboard.html,           ║
   ║        https://tudominio.com/portal/dashboard.html       ║
   ║     e. Settings → Allowed Logout URLs:                   ║
   ║        http://localhost/portal/index.html,               ║
   ║        https://tudominio.com/portal/index.html           ║
   ║     f. Allowed Web Origins: mismas URLs sin /portal/...  ║
   ║     g. Copia Domain y Client ID → pégalos abajo         ║
   ║                                                          ║
   ║  2. SUPABASE (gratis en supabase.com)                   ║
   ║     a. Crea un proyecto nuevo                            ║
   ║     b. Settings → Auth → Third-Party Auth               ║
   ║        → Add Provider → Auth0                            ║
   ║        → Pega tu Auth0 Domain                           ║
   ║     c. SQL Editor → pega y ejecuta el schema de          ║
   ║        CLAUDE.md (sección Portal / Schema Supabase)      ║
   ║     d. Settings → API → copia Project URL y Anon Key    ║
   ║        → pégalos abajo                                   ║
   ║                                                          ║
   ║  3. Para añadir el primer cliente:                       ║
   ║     - Haz que el cliente haga login una vez              ║
   ║     - En Auth0 Dashboard → Users → copia el "user_id"   ║
   ║       (empieza por "auth0|...")                          ║
   ║     - En Supabase → Table Editor → clients              ║
   ║       → Insert Row: pega el user_id en "auth0_sub"      ║
   ║       y rellena company_name, contact_name, email        ║
   ║                                                          ║
   ╚══════════════════════════════════════════════════════════╝
   ============================================================ */

const PORTAL_CONFIG = {

  /* ── Auth0 ── */
  auth0: {
    domain:      'TU_TENANT.us.auth0.com',   // ← Reemplaza con tu Auth0 Domain
    clientId:    'TU_CLIENT_ID',              // ← Reemplaza con tu Auth0 Client ID
    redirectUri: window.location.origin + '/portal/dashboard.html',
    // scope: qué información pedimos al usuario
    scope: 'openid profile email',
    // cacheLocation: 'localstorage' mantiene la sesión entre recargas
    cacheLocation: 'localstorage',
  },

  /* ── Supabase ── */
  supabase: {
    url:     'https://TU_PROYECTO.supabase.co', // ← Reemplaza con tu Project URL
    anonKey: 'TU_ANON_KEY',                      // ← Reemplaza con tu Anon Key
  },

  /* ── Rutas (relativas desde portal/) ── */
  routes: {
    loginPage:     'index.html',
    dashboardPage: 'dashboard.html',
    mainSite:      '../index.html',
  },

  /* ── Textos de estado de proyecto ── */
  statusLabels: {
    in_progress: 'En progreso',
    testing:     'En pruebas',
    active:      'Activo',
    paused:      'Pausado',
    completed:   'Completado',
  },

  /* ── Textos de fases ── */
  phaseLabels: {
    diagnosis:      'Diagnóstico',
    design:         'Diseño',
    implementation: 'Implementación',
    optimization:   'Optimización',
  },

  /* ── Orden de fases ── */
  phaseOrder: ['diagnosis', 'design', 'implementation', 'optimization'],

};
