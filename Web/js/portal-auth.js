/* ============================================================
   EDISON TECH — portal-auth.js
   Auth0 SPA SDK: inicialización, login, logout, guard de sesión
   ============================================================ */

let auth0Client = null;

/* ── Inicializar Auth0 ── */
async function initAuth0() {
  auth0Client = await auth0.createAuth0Client({
    domain:        PORTAL_CONFIG.auth0.domain,
    clientId:      PORTAL_CONFIG.auth0.clientId,
    authorizationParams: {
      redirect_uri: PORTAL_CONFIG.auth0.redirectUri,
      scope:        PORTAL_CONFIG.auth0.scope,
    },
    cacheLocation: PORTAL_CONFIG.auth0.cacheLocation,
    useRefreshTokens: true,
  });
  return auth0Client;
}

/* ── Manejar el callback de Auth0 (intercambia code por tokens) ── */
async function handleAuthCallback() {
  const query = window.location.search;
  if (query.includes('code=') && query.includes('state=')) {
    await auth0Client.handleRedirectCallback();
    // Limpiar la URL de los parámetros de Auth0
    window.history.replaceState({}, document.title, window.location.pathname);
  }
}

/* ── Comprobar si el usuario está autenticado ── */
async function isAuthenticated() {
  return await auth0Client.isAuthenticated();
}

/* ── Obtener datos del usuario autenticado ── */
async function getUser() {
  return await auth0Client.getUser();
}

/* ── Obtener el access token (para Supabase) ── */
async function getAccessToken() {
  try {
    return await auth0Client.getTokenSilently({
      authorizationParams: {
        scope: PORTAL_CONFIG.auth0.scope,
      },
    });
  } catch (err) {
    // Si el token ha expirado y no se puede refrescar, forzar re-login
    console.warn('[portal-auth] Token refresh failed, redirecting to login:', err);
    await loginWithRedirect();
    return null;
  }
}

/* ── Redirigir al login de Auth0 ── */
async function loginWithRedirect() {
  await auth0Client.loginWithPopup({
    authorizationParams: {
      redirect_uri: PORTAL_CONFIG.auth0.redirectUri,
    },
  });
}

/* ── Login con redirección (para el botón "Acceder") ── */
async function loginRedirect() {
  await auth0Client.loginWithRedirect({
    authorizationParams: {
      redirect_uri: PORTAL_CONFIG.auth0.redirectUri,
    },
  });
}

/* ── Cerrar sesión ── */
async function logout() {
  await auth0Client.logout({
    logoutParams: {
      returnTo: window.location.origin + '/portal/' + PORTAL_CONFIG.routes.loginPage,
    },
  });
}

/* ── Guard: protege páginas que requieren autenticación ──
   Llama esto en las páginas privadas (dashboard.html).
   Si no hay sesión, redirige al login. ── */
async function requireAuth() {
  await initAuth0();
  await handleAuthCallback();

  const authenticated = await isAuthenticated();
  if (!authenticated) {
    window.location.href = PORTAL_CONFIG.routes.loginPage;
    return null;
  }

  const user = await getUser();
  return user;
}

/* ── Guard para la página de login:
   Si ya hay sesión, redirige directamente al dashboard. ── */
async function redirectIfAuthenticated() {
  await initAuth0();
  await handleAuthCallback();

  const authenticated = await isAuthenticated();
  if (authenticated) {
    window.location.href = PORTAL_CONFIG.routes.dashboardPage;
  }
}
