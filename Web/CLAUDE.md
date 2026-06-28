# CLAUDE.md — Edison Tech Web
> Instrucciones para agentes Claude que trabajen en este proyecto.
> Lee este archivo completo antes de hacer cualquier cambio.

---

## 1. Qué es este proyecto

Sitio web estático de **Edison Tech**, una agencia de automatización de procesos empresariales mediante Inteligencia Artificial. Tagline: *"Illuminating Business Processes"*.

**Tecnología:** HTML5 + CSS3 + Vanilla JS puro. Sin frameworks, sin build tools, sin dependencias locales. Solo CDNs (Google Fonts, Font Awesome 6.5).

**Alojamiento objetivo:** cualquier hosting estático (GitHub Pages, Netlify, Vercel). Abrir `index.html` en el navegador funciona directamente sin servidor.

---

## 2. Estructura de archivos

```
Web/
├── CLAUDE.md                  ← ESTE ARCHIVO
├── Logo completo.png          ← Logo oficial (500×500px, RGBA PNG). NO modificar ni renombrar.
│
├── index.html                 ← Inicio (página principal)
├── quienes-somos.html         ← ¿Quiénes somos? (equipo + historia)
├── trabaja-con-nosotros.html  ← Formulario de contacto
│
├── portal/                    ← Portal privado de clientes (Auth0 + Supabase)
│   ├── index.html             ← Página de acceso (login con Auth0)
│   └── dashboard.html         ← Panel del cliente (protegido, muestra proyectos)
│
├── css/
│   ├── styles.css             ← Variables CSS, reset, navbar, footer, utilidades globales
│   ├── index.css              ← Estilos específicos de index.html (hero, services, steps, CTA)
│   ├── intro-hscroll.css      ← Animación intro logo + sección de scroll horizontal
│   ├── quienes-somos.css      ← Estilos específicos de quienes-somos.html
│   ├── trabaja.css            ← Estilos del formulario y sección "next steps"
│   └── portal.css             ← Estilos del portal de clientes (login + dashboard)
│
├── js/
│   ├── main.js                ← Navbar, hamburger, scroll reveal, contadores, partículas,
│   │                             initLogoIntro(), initHorizontalScroll()
│   ├── form.js                ← AJAX submit Formspree, feedback de error/éxito (solo trabaja page)
│   ├── portal-config.js       ← Configuración Auth0 + Supabase (el usuario rellena sus keys)
│   ├── portal-auth.js         ← Auth0 SPA SDK: login, logout, guard de sesión
│   └── portal-dashboard.js    ← Fetch proyectos de Supabase + render de tarjetas
│
└── assets/                    ← Carpeta para fotos del equipo (actualmente vacía)
    ├── foto-ceo.jpg           ← (POR SUBIR) CEO & CTO
    └── foto-socio.jpg         ← (POR SUBIR) Director de Ventas y Marketing
```

**Regla de CSS:** cada página HTML carga `styles.css` (global) + su CSS específico. NO añadir estilos de una página en el CSS de otra.

---

## 3. Sistema de diseño

### Paleta de colores (variables CSS en `styles.css`)

| Variable CSS       | Hex       | Uso principal                          |
|--------------------|-----------|----------------------------------------|
| `--navy`           | `#19385C` | Texto principal, navbar, fondo hero    |
| `--navy-dark`      | `#0f2540` | Fondos más oscuros, footer             |
| `--navy-mid`       | `#1e4575` | Gradientes intermedios                 |
| `--gold`           | `#C89938` | Acentos, botones primarios, highlight  |
| `--gold-light`     | `#e0b355` | Hover gold, gradientes gold            |
| `--yellow`         | `#f9f723` | Texto hero destacado, títulos amarillos|
| `--silver`         | `#A0A0A0` | Textos secundarios, iconos formulario  |
| `--blue-light`     | `#74A7C7` | Cards, bordes activos, detalles        |
| `--white`          | `#FFFFFF` | Fondo general                          |
| `--bg-section`     | `#f5f7fa` | Fondo de secciones claras alternadas   |

### Tipografía

| Fuente       | Peso       | Uso                                    |
|--------------|------------|----------------------------------------|
| **Poppins**  | 700, 800, 900 | Títulos (h1–h4), números, counters  |
| **Montserrat** | 400, 500, 600 | Cuerpo, nav links, labels, botones |

Siempre usa `font-family: var(--font-title)` para headings y `var(--font-body)` para texto corrido.

### Botones disponibles (en `styles.css`)

```html
<a href="#" class="btn btn-primary">Botón dorado</a>      <!-- gold bg, navy text -->
<a href="#" class="btn btn-outline">Botón contorno</a>     <!-- borde blanco, fondo transparente -->
<a href="#" class="btn btn-navy">Botón navy</a>            <!-- navy bg, white text -->
```

### Animaciones de scroll

Cualquier elemento con clase `reveal` se anima al entrar en el viewport (opacity + translateY). Usa las clases de delay para escalonar:
```html
<div class="reveal">sin delay</div>
<div class="reveal reveal-delay-1">+0.1s</div>
<div class="reveal reveal-delay-2">+0.2s</div>
<div class="reveal reveal-delay-3">+0.3s</div>
<div class="reveal reveal-delay-4">+0.4s</div>
```

---

## 4. Arquitectura de cada página

### 4.1 `index.html` — Inicio

**Orden de secciones:**
1. `#logoIntro` — Animación intro (overlay fullscreen, se elimina del DOM al cerrar)
2. `<nav>` — Navbar sticky
3. `#hero` — Hero con partículas, contadores animados y CTA
4. `#que-hacemos` — 3 service cards (Automatización, Agentes IA, Integración)
5. `#industrias` — **Scroll horizontal** (5 paneles: Atención al cliente, Ventas, Operaciones, RRHH, Finanzas)
6. `#por-que` — Why Edison Tech (4 why-cards + metrics banner)
7. `#proceso` — 4 pasos metodología (timeline)
8. `.cta-section` — CTA banner dorado
9. `<footer>`

**CSS cargados:** `styles.css`, `index.css`, `intro-hscroll.css`
**JS cargados:** `main.js`

### 4.2 `quienes-somos.html` — ¿Quiénes somos?

**Orden de secciones:**
1. `<nav>`
2. `.page-hero` — Hero de página interior
3. `.section-light` — Historia + misión/visión (historia-wrap con historia-content + historia-visual)
4. `.team-section` — 2 cards de equipo (CEO/CTO + Director Ventas/Marketing)
5. `.cta-qs` — CTA oscuro con botón
6. `<footer>`

**Placeholders de fotos:** dentro de cada `.team-photo` hay un `div.photo-placeholder`. Para añadir fotos reales, reemplazar ese div por:
```html
<img src="assets/foto-ceo.jpg" alt="Nombre real" />
```

**CSS cargados:** `styles.css`, `quienes-somos.css`
**JS cargados:** `main.js`

### 4.3 `trabaja-con-nosotros.html` — Formulario

**Orden de secciones:**
1. `<nav>`
2. `.page-hero`
3. `.form-section` — Layout 2 columnas: beneficios (izq) + formulario (der)
4. `.next-steps` — 4 pasos post-contacto
5. `<footer>`

**El formulario usa Formspree.** La acción actual es:
```html
<form action="https://formspree.io/f/TU_ID_FORMSPREE" method="POST">
```
Para activarlo: registrar cuenta en formspree.io con el Gmail corporativo → crear form → reemplazar `TU_ID_FORMSPREE` por el ID real (ej: `xpzvqkrj`).

**CSS cargados:** `styles.css`, `trabaja.css`
**JS cargados:** `main.js`, `form.js`

### 4.4 Footer (repetido en las 3 páginas)

El footer es idéntico en las 3 páginas (copiar-pegar). Si se modifica en una página, actualizar en las otras dos. Los placeholders `#` en los links de redes sociales deben reemplazarse con las URLs reales:
```html
<a href="https://linkedin.com/company/edisontech">...</a>
<a href="https://instagram.com/edisontech">...</a>
<a href="https://wa.me/34XXXXXXXXX">...</a>
<a href="https://x.com/edisontech">...</a>
```

### 4.5 Portal de Clientes (`portal/`)

**Tecnología:** Auth0 (autenticación) + Supabase (base de datos con RLS).
**CDNs (cargados vía `<script src="...">`):**
- Auth0 SPA JS: `cdn.auth0.com/js/auth0-spa-js/2.1/auth0-spa-js.production.js`
- Supabase JS: `cdn.jsdelivr.net/npm/@supabase/supabase-js@2/dist/umd/supabase.min.js`

**Flujo completo:**
1. `portal/index.html` → botón "Acceder" → `loginRedirect()` → Auth0 Universal Login
2. Auth0 redirige a `portal/dashboard.html?code=xxx` tras login
3. `portal-auth.js` → `handleRedirectCallback()` → obtiene tokens
4. `portal-dashboard.js` → inicializa Supabase con el JWT de Auth0 como Bearer
5. Supabase verifica JWT via JWKS de Auth0 + aplica RLS → devuelve solo datos del cliente

**Archivos clave:**
- `js/portal-config.js` — Aquí van las keys de Auth0 y Supabase. Busca `TU_TENANT`, `TU_CLIENT_ID`, `TU_PROYECTO`, `TU_ANON_KEY`.
- `js/portal-auth.js` — Toda la lógica de Auth0. NO modificar sin entender el flujo de tokens.
- `js/portal-dashboard.js` — Fetch a Supabase + render de tarjetas. Editar aquí para cambiar la UI del panel.
- `css/portal.css` — Estilos del portal. NO mezclar con `styles.css` ni otros CSS.

**Schema de Supabase (tablas):**
```sql
clients  (id, auth0_sub, company_name, contact_name, email, created_at)
projects (id, client_id, name, description, status, progress_pct, phase, team_note, updated_at, created_at)
```
- `status`: `in_progress` | `testing` | `active` | `paused` | `completed`
- `phase`: `diagnosis` | `design` | `implementation` | `optimization`
- RLS activo: cada cliente solo ve sus propios datos (filtra por `auth0_sub = jwt.sub`)

**Para añadir un cliente:**
1. El cliente hace login por primera vez en `portal/index.html`
2. En Auth0 Dashboard → Users → copia el `user_id` (ej: `auth0|64a3f...`)
3. En Supabase → Table Editor → `clients` → Insert Row → pega el `user_id` en `auth0_sub`

**Para añadir un proyecto a un cliente:**
En Supabase → Table Editor → `projects` → Insert Row → selecciona el `client_id` correcto

---

## 5. Funcionalidades especiales (JS)

### 5.1 Intro del logo (`initLogoIntro` en `main.js`)

- Solo se muestra en `index.html` (busca `#logoIntro` en el DOM)
- Solo se muestra **una vez por sesión** (`sessionStorage.getItem('et_intro_seen')`)
- Para forzar que aparezca de nuevo en desarrollo: `sessionStorage.removeItem('et_intro_seen')` en la consola del navegador
- Auto-dismiss a los **5 segundos**
- El dismiss usa `clip-path: circle()` con animación iris (CSS keyframe `iris-close`)
- El logo tiene efecto de tilt 3D con el ratón (CSS variables `--rx`, `--ry` en `.intro-logo-wrap`)

### 5.2 Scroll horizontal (`initHorizontalScroll` en `main.js`)

- Solo activo en **desktop** (`window.innerWidth > 768`). Móvil muestra `.h-mobile-fallback`
- La sección `#industrias` recibe `height` dinámico por JS: `(numPanels - 1) * 100vh + 100vh`
- El div `.h-scroll-sticky` es `position: sticky; top: 0; height: 100vh`
- El track `#hScrollTrack` se mueve con `translateX` en función del `scrollY`
- Los `.h-panel-inner` se animan (clase `.visible`) al entrar en pantalla
- Para añadir más paneles: duplicar un `<div class="h-panel">` dentro de `#hScrollTrack` y actualizar el número. El JS cuenta los paneles automáticamente.

### 5.3 Navbar

- Se vuelve opaco + blur al hacer `scrollY > 60px` (clase `.scrolled`)
- Menú hamburguesa en móvil con overlay oscuro
- La clase `.active` en los links se gestiona por URL actual

### 5.4 Scroll Reveal

- `IntersectionObserver` en todos los elementos con `.reveal`
- Threshold: 12%, con margen inferior de 40px
- Una vez revelado, el observer deja de observar el elemento (no se re-anima)

---

## 6. Pendientes (TODO para futuros agentes)

### Contenido por rellenar (NO código, solo texto/assets)
- [ ] Nombres reales del CEO/CTO y Director de Ventas y Marketing en `quienes-somos.html`
- [ ] Fotos del equipo → subir a `assets/` y reemplazar placeholders
- [ ] Historia real de la empresa en `quienes-somos.html` (sección `.historia-content`)
- [ ] Email corporativo real → buscar `hola@edisontech.com` en los 3 HTMLs y sustituir
- [ ] URLs reales de redes sociales → buscar `href="#"` en los footers (LinkedIn, Instagram, WhatsApp, X)
- [ ] ID de Formspree → reemplazar `TU_ID_FORMSPREE` en `trabaja-con-nosotros.html`

### Mejoras técnicas posibles
- [ ] Añadir página de política de privacidad / términos de uso (links existen en footer)
- [ ] Añadir meta tags Open Graph con imagen real y URL de producción
- [ ] Añadir Google Analytics / script de tracking
- [ ] Añadir un chat widget de WhatsApp (botón flotante)
- [ ] Añadir sección de testimonios / casos de éxito en index
- [ ] Añadir blog o recursos (nueva página)
- [ ] SEO: añadir `sitemap.xml` y `robots.txt` al desplegar

---

## 7. Reglas de trabajo para agentes

### Siempre hacer antes de modificar
1. **Leer el archivo** completo que vayas a tocar antes de editarlo
2. **Verificar qué CSS carga** cada HTML (para editar el archivo correcto)
3. Si modificas el footer, **actualizarlo en los 3 HTMLs**

### Lo que NO debes hacer
- No instalar npm, webpack, ni ningún bundler — el proyecto es HTML/CSS/JS puro
- No añadir librerías JS externas sin consultar al usuario (jQuery, React, etc.)
- No modificar `Logo completo.png`
- No crear archivos CSS adicionales sin necesidad — aprovechar los existentes
- No hardcodear colores hexadecimales en HTML/CSS si existe una variable CSS para ese color
- No crear páginas nuevas sin que el usuario lo pida explícitamente

### Convenciones de código
- **CSS**: variables en `styles.css`, estilos de página en su CSS específico. Usar `clamp()` para tipografía responsive.
- **HTML**: comentarios de sección con `<!-- ══════ NOMBRE ══════ -->`. IDs en camelCase (`hScrollTrack`), clases en kebab-case (`h-scroll-track`).
- **JS**: funciones con prefijo descriptivo (`initX`). Siempre verificar si el elemento existe en el DOM antes de manipularlo (`if (!el) return`). Usar `{ passive: true }` en listeners de scroll.
- **Responsive**: Mobile-first. Breakpoint principal: `768px`. El scroll horizontal solo existe en `> 768px`.

### Cómo añadir una nueva sección a index.html
1. Añadir el HTML en el orden correcto entre las secciones existentes
2. Añadir estilos en `css/index.css` (sección claramente comentada)
3. Si necesita JS, añadir una función `initNuevaSeccion()` al final de `main.js` y llamarla dentro del `DOMContentLoaded`
4. Añadir clase `reveal` (y `reveal-delay-X`) a los elementos que deban animarse al scroll

### Cómo añadir una nueva página
1. Copiar la estructura de `quienes-somos.html` (navbar + page-hero + sections + footer)
2. Crear `css/nueva-pagina.css` para estilos específicos
3. Añadir el link en el navbar de **las 3 páginas existentes** y en el footer
4. El navbar de la nueva página debe llevar `.active` en el link correspondiente

---

## 8. Design tokens rápidos (referencia)

```css
/* Radios */
--radius:    12px;
--radius-lg: 24px;

/* Sombras */
--shadow:    0 4px 24px rgba(25, 56, 92, 0.12);
--shadow-lg: 0 12px 48px rgba(25, 56, 92, 0.22);

/* Transición estándar */
--transition: 0.35s cubic-bezier(0.4, 0, 0.2, 1);
```

```css
/* Gradiente hero/fondo oscuro estándar */
background: linear-gradient(135deg, var(--navy-dark) 0%, var(--navy) 100%);

/* Patrón de circuito (clase reutilizable: .circuit-bg) */
background-image:
  linear-gradient(rgba(116,167,199,0.06) 1px, transparent 1px),
  linear-gradient(90deg, rgba(116,167,199,0.06) 1px, transparent 1px);
background-size: 60px 60px;
```

---

*Última actualización del CLAUDE.md: sesión de creación y animaciones iniciales (marzo 2026)*
