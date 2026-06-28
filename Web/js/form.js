/* ============================================================
   EDISON TECH — form.js
   Formspree AJAX submission with UX feedback
   ============================================================ */

document.addEventListener('DOMContentLoaded', () => {

  const form       = document.getElementById('contactForm');
  const submitBtn  = document.getElementById('submitBtn');
  const formCard   = form ? form.closest('.form-card') : null;
  const successEl  = document.getElementById('formSuccess');

  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    // Loading state
    const originalHTML = submitBtn.innerHTML;
    submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> <span>Enviando...</span>';
    submitBtn.classList.add('loading');

    const data = new FormData(form);

    try {
      const response = await fetch(form.action, {
        method: 'POST',
        body: data,
        headers: { 'Accept': 'application/json' }
      });

      if (response.ok) {
        // Hide form, show success
        form.style.display = 'none';
        if (successEl) {
          successEl.classList.add('visible');
        }
      } else {
        // Server error
        submitBtn.innerHTML = originalHTML;
        submitBtn.classList.remove('loading');
        showFormError('Hubo un problema al enviar el formulario. Inténtalo de nuevo o escríbenos directamente.');
      }

    } catch (err) {
      // Network error
      submitBtn.innerHTML = originalHTML;
      submitBtn.classList.remove('loading');
      showFormError('No se pudo conectar. Comprueba tu conexión a internet e inténtalo de nuevo.');
    }
  });

  function showFormError(message) {
    // Remove any existing error
    const existing = document.querySelector('.form-error-msg');
    if (existing) existing.remove();

    const el = document.createElement('div');
    el.className = 'form-error-msg';
    el.style.cssText = `
      background: #fee2e2;
      border: 1px solid #fca5a5;
      color: #b91c1c;
      border-radius: 8px;
      padding: 0.8rem 1rem;
      font-size: 0.88rem;
      margin-top: 0.8rem;
      display: flex;
      align-items: center;
      gap: 0.5rem;
    `;
    el.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> ${message}`;
    form.appendChild(el);

    // Auto-remove after 6s
    setTimeout(() => el.remove(), 6000);
  }


  /* ── Floating label effect ── */
  document.querySelectorAll('.input-wrap input, .input-wrap textarea').forEach(input => {
    input.addEventListener('focus', () => {
      input.closest('.form-group').classList.add('focused');
    });
    input.addEventListener('blur', () => {
      if (!input.value) {
        input.closest('.form-group').classList.remove('focused');
      }
    });
  });

});
