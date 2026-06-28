/* ============================================================
   EDISON TECH — main.js
   Navbar, Hamburger, Scroll Reveal, Counters, Particles
   ============================================================ */

document.addEventListener('DOMContentLoaded', () => {

  /* ── Navbar scroll effect ── */
  const navbar  = document.getElementById('navbar');
  const navLogo = document.getElementById('navLogo');

  function updateNavbar() {
    if (window.scrollY > 60) {
      navbar.classList.add('scrolled');
    } else {
      navbar.classList.remove('scrolled');
    }
  }

  window.addEventListener('scroll', updateNavbar, { passive: true });
  updateNavbar();


  /* ── Mobile hamburger ── */
  const hamburger = document.getElementById('hamburger');
  const navMenu   = document.getElementById('navMenu');
  const overlay   = document.getElementById('overlay');

  function openMenu() {
    hamburger.classList.add('open');
    navMenu.classList.add('open');
    overlay.classList.add('visible');
    document.body.style.overflow = 'hidden';
  }

  function closeMenu() {
    hamburger.classList.remove('open');
    navMenu.classList.remove('open');
    overlay.classList.remove('visible');
    document.body.style.overflow = '';
  }

  if (hamburger) {
    hamburger.addEventListener('click', () => {
      navMenu.classList.contains('open') ? closeMenu() : openMenu();
    });
  }

  if (overlay) {
    overlay.addEventListener('click', closeMenu);
  }

  // Close menu on nav link click
  document.querySelectorAll('.navbar-nav a').forEach(link => {
    link.addEventListener('click', closeMenu);
  });


  /* ── Scroll Reveal (Intersection Observer) ── */
  const revealEls = document.querySelectorAll('.reveal');

  if (revealEls.length > 0) {
    const revealObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            entry.target.classList.add('revealed');
            revealObserver.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: '0px 0px -40px 0px' }
    );

    revealEls.forEach(el => revealObserver.observe(el));
  }


  /* ── Animated counters ── */
  const counters = document.querySelectorAll('.stat-num[data-target]');

  if (counters.length > 0) {
    const counterObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            animateCounter(entry.target);
            counterObserver.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.5 }
    );

    counters.forEach(el => counterObserver.observe(el));
  }

  function animateCounter(el) {
    const target   = parseInt(el.dataset.target, 10);
    const duration = 2000; // ms
    const step     = 16;   // ~60fps
    const steps    = duration / step;
    const increment = target / steps;
    let current = 0;

    const timer = setInterval(() => {
      current += increment;
      if (current >= target) {
        el.textContent = target;
        clearInterval(timer);
      } else {
        el.textContent = Math.floor(current);
      }
    }, step);
  }


  /* ── Floating particles in hero ── */
  const particlesContainer = document.getElementById('particles');

  if (particlesContainer) {
    const PARTICLE_COUNT = 28;

    for (let i = 0; i < PARTICLE_COUNT; i++) {
      createParticle(particlesContainer);
    }
  }

  function createParticle(container) {
    const el = document.createElement('div');
    el.classList.add('particle');

    // Random positioning and animation
    const size     = Math.random() * 4 + 2;      // 2–6px
    const left     = Math.random() * 100;         // 0–100%
    const delay    = Math.random() * 12;          // 0–12s
    const duration = Math.random() * 10 + 8;     // 8–18s
    const opacity  = Math.random() * 0.5 + 0.2;  // 0.2–0.7

    // Alternate colors: gold or blue-light
    const color = Math.random() > 0.5
      ? 'rgba(200,153,56,0.7)'
      : 'rgba(116,167,199,0.6)';

    el.style.cssText = `
      width: ${size}px;
      height: ${size}px;
      left: ${left}%;
      bottom: -10px;
      background: ${color};
      opacity: ${opacity};
      animation-delay: ${delay}s;
      animation-duration: ${duration}s;
    `;

    container.appendChild(el);
  }


  /* ── Smooth scroll for anchor links ── */
  document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', (e) => {
      const target = document.querySelector(anchor.getAttribute('href'));
      if (target) {
        e.preventDefault();
        const offset = 80; // navbar height
        const top = target.getBoundingClientRect().top + window.pageYOffset - offset;
        window.scrollTo({ top, behavior: 'smooth' });
      }
    });
  });


  /* ── Active nav link based on current page ── */
  const currentPage = window.location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.navbar-nav a').forEach(link => {
    const href = link.getAttribute('href');
    if (href === currentPage) {
      link.classList.add('active');
    } else {
      link.classList.remove('active');
    }
  });

  /* ── Initialize new features ── */
  initLogoIntro();
  initHorizontalScroll();

});


/* ============================================================
   LOGO INTRO ANIMATION
   ============================================================ */
function initLogoIntro() {
  const intro    = document.getElementById('logoIntro');
  if (!intro) return;

  // Don't show intro twice in same session
  if (sessionStorage.getItem('et_intro_seen')) {
    intro.remove();
    return;
  }

  // Lock scroll
  document.body.classList.add('intro-active');

  const logoImg  = document.getElementById('introLogoImg');
  const typedEl  = document.getElementById('introTyped');
  const skipBtn  = document.getElementById('introSkip');
  const logoWrap = document.getElementById('introLogoWrap');

  // ── Typewriter ──
  const TAGLINE = 'ILLUMINATING BUSINESS PROCESSES';
  let charIdx = 0;
  let typeTimer;

  function typeNextChar() {
    if (charIdx < TAGLINE.length) {
      typedEl.textContent += TAGLINE[charIdx];
      charIdx++;
      typeTimer = setTimeout(typeNextChar, 60);
    }
  }

  // Start typewriter after power-on animation (~1.6s)
  setTimeout(typeNextChar, 1700);

  // Mark logo as powered to add steady glow
  setTimeout(() => logoImg.classList.add('powered'), 1700);

  // ── 3D Tilt on mouse move ──
  intro.addEventListener('mousemove', (e) => {
    const cx = window.innerWidth / 2;
    const cy = window.innerHeight / 2;
    const dx = (e.clientX - cx) / cx;  // -1 to 1
    const dy = (e.clientY - cy) / cy;  // -1 to 1
    const maxTilt = 12;
    logoWrap.style.setProperty('--rx', `${-dy * maxTilt}deg`);
    logoWrap.style.setProperty('--ry', `${dx * maxTilt}deg`);
  });

  intro.addEventListener('mouseleave', () => {
    logoWrap.style.setProperty('--rx', '0deg');
    logoWrap.style.setProperty('--ry', '0deg');
  });

  // ── Dismiss logic ──
  function dismiss() {
    clearTimeout(typeTimer);
    sessionStorage.setItem('et_intro_seen', '1');
    document.body.classList.remove('intro-active');

    intro.classList.add('dismissing');
    intro.addEventListener('animationend', () => {
      intro.remove();
    }, { once: true });
  }

  intro.addEventListener('click', (e) => {
    if (e.target !== skipBtn && !skipBtn.contains(e.target)) {
      dismiss();
    }
  });

  if (skipBtn) skipBtn.addEventListener('click', dismiss);

  // Auto-dismiss after 5s
  setTimeout(dismiss, 5000);
}


/* ============================================================
   HORIZONTAL SCROLL (desktop only)
   ============================================================ */
function initHorizontalScroll() {
  const section  = document.querySelector('.h-scroll-section');
  const sticky   = document.getElementById('hScrollSticky');
  const track    = document.getElementById('hScrollTrack');
  if (!section || !sticky || !track) return;

  // Only run on desktop
  if (window.innerWidth <= 768) return;

  const panels      = Array.from(track.querySelectorAll('.h-panel'));
  const innerEls    = Array.from(track.querySelectorAll('.h-panel-inner'));
  const progressFill = document.getElementById('hProgressFill');
  const counter     = document.getElementById('hCurrentPanel');
  const totalEl     = document.getElementById('hTotalPanels');
  const hintEl      = document.getElementById('hScrollDownHint');
  const NUM_PANELS  = panels.length;

  if (totalEl) totalEl.textContent = NUM_PANELS;

  // Set section height so scroll distance = track width minus viewport
  function setSectionHeight() {
    // Each panel is 100vw. Total track = panels * 100vw.
    // We want vertical scroll distance = (panels - 1) * 100vh to traverse the whole track.
    section.style.height = `${(NUM_PANELS - 1) * 100 + 100}vh`;
  }
  setSectionHeight();
  window.addEventListener('resize', () => {
    if (window.innerWidth > 768) setSectionHeight();
  });

  let rafId;
  let lastProgress = -1;

  function update() {
    const rect          = section.getBoundingClientRect();
    const scrollDist    = section.offsetHeight - window.innerHeight;
    const scrolled      = Math.max(0, -rect.top);
    const progress      = Math.min(1, scrolled / scrollDist);

    if (Math.abs(progress - lastProgress) < 0.0005) return;
    lastProgress = progress;

    // Translate track horizontally
    const maxTranslate = track.scrollWidth - window.innerWidth;
    track.style.transform = `translateX(${-progress * maxTranslate}px)`;

    // Progress bar
    if (progressFill) progressFill.style.width = `${progress * 100}%`;

    // Current panel number (1-indexed)
    const panelIdx = Math.min(NUM_PANELS - 1, Math.floor(progress * NUM_PANELS));
    if (counter) counter.textContent = panelIdx + 1;

    // Show/hide scroll hint (hide when > 10% scrolled)
    if (hintEl) {
      hintEl.classList.toggle('hidden', progress > 0.08);
    }

    // Animate inner content on each panel as it enters view
    innerEls.forEach((el, i) => {
      // Panel i is "active" when progress puts it on-screen
      const panelProgress = (progress * (NUM_PANELS - 1)) - i;
      // panelProgress 0 = panel just entering, 1 = panel fully past
      if (panelProgress > -0.15 && panelProgress < 1.2) {
        el.classList.add('visible');
      } else {
        el.classList.remove('visible');
      }
    });
  }

  function onScroll() {
    cancelAnimationFrame(rafId);
    rafId = requestAnimationFrame(update);
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  update(); // Initial state
}
