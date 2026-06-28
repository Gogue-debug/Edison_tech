/**
 * whatsapp_widget.js — Widget flotante de WhatsApp para WordPress
 *
 * Uso: pegar el contenido de este archivo en WordPress → Apariencia → "Insert
 * Headers and Footers" → sección Footer, envuelto en <script>...</script>.
 *
 * CONFIGURACIÓN — editar solo este bloque:
 */
(function () {
  var CONFIG = {
    phone:        "34960165101",                          // Número sin + ni espacios
    prefilledMsg: "Hola, me gustaría obtener información sobre vuestros productos",
    greeting:     "Hola \uD83D\uDC4B \u00BFEn qu\u00E9 podemos ayudarte?",
    subtext:      "Normalmente respondemos en minutos",
    showDelay:    2500,   // ms antes de que el popup aparezca automáticamente
    btnLabel:     "Abrir chat"
  };

  /* ── SVG del logo de WhatsApp ────────────────────────────────────────── */
  var WA_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="100%" height="100%">'
    + '<path fill="#fff" d="M4.868,43.303l2.694-9.835C5.9,30.59,5.026,27.324,5.027,23.979'
    + 'C5.032,13.514,13.548,5,24.014,5c5.079,0.002,9.845,1.979,13.43,5.566'
    + 'c3.584,3.588,5.558,8.356,5.556,13.428c-0.004,10.465-8.522,18.98-18.986,18.98'
    + 'c-0.001,0,0,0,0,0h-0.008c-3.177-0.001-6.3-0.798-9.073-2.311L4.868,43.303z"/>'
    + '<path fill="#fff" d="M4.868,43.803c-0.132,0-0.26-0.052-0.355-0.148'
    + 'c-0.125-0.127-0.174-0.308-0.127-0.483l2.639-9.636c-1.636-2.906-2.499-6.206-2.497-9.556'
    + 'C4.532,13.238,13.273,4.5,24.014,4.5c5.21,0.002,10.105,2.031,13.784,5.713'
    + 'c3.679,3.683,5.704,8.577,5.702,13.781c-0.004,10.741-8.746,19.48-19.486,19.48'
    + 'c-3.189-0.001-6.344-0.788-9.144-2.277l-9.875,2.589C4.953,43.798,4.911,43.803,4.868,43.803z"/>'
    + '<path fill="#cfd8dc" d="M24.014,5c5.079,0.002,9.845,1.979,13.43,5.566'
    + 'c3.584,3.588,5.558,8.356,5.556,13.428c-0.004,10.465-8.522,18.98-18.986,18.98h-0.008'
    + 'c-3.177-0.001-6.3-0.798-9.073-2.311L4.868,43.303l2.694-9.835C5.9,30.59,5.026,27.324,5.027,23.979'
    + 'C5.032,13.514,13.548,5,24.014,5 M24.014,42.974C24.014,42.974,24.014,42.974,24.014,42.974'
    + 'C24.014,42.974,24.014,42.974,24.014,42.974"/>'
    + '<path fill="#40c351" d="M35.176,12.832c-2.98-2.982-6.941-4.625-11.157-4.626'
    + 'c-8.704,0-15.783,7.076-15.787,15.774c-0.001,2.981,0.833,5.883,2.413,8.396l0.376,0.597'
    + 'l-1.595,5.821l5.973-1.566l0.577,0.342c2.422,1.438,5.2,2.198,8.032,2.199h0.006'
    + 'c8.698,0,15.777-7.077,15.78-15.776C39.795,19.778,38.156,15.814,35.176,12.832z"/>'
    + '<path fill="#fff" fill-rule="evenodd" d="M19.268,16.045c-0.355-0.79-0.729-0.806-1.068-0.82'
    + 'c-0.277-0.012-0.593-0.011-0.909-0.011c-0.316,0-0.83,0.119-1.265,0.594'
    + 'c-0.435,0.475-1.661,1.622-1.661,3.956c0,2.334,1.7,4.59,1.937,4.906'
    + 'c0.237,0.316,3.282,5.259,8.104,7.161c4.007,1.58,4.823,1.266,5.693,1.187'
    + 'c0.87-0.079,2.807-1.147,3.202-2.255c0.395-1.108,0.395-2.057,0.277-2.255'
    + 'c-0.119-0.198-0.435-0.316-0.909-0.554s-2.807-1.385-3.242-1.543'
    + 'c-0.435-0.158-0.751-0.237-1.068,0.238c-0.316,0.474-1.225,1.543-1.502,1.859'
    + 'c-0.277,0.317-0.554,0.357-1.028,0.119c-0.474-0.238-2.002-0.738-3.815-2.354'
    + 'c-1.41-1.257-2.362-2.81-2.639-3.285c-0.277-0.474-0.03-0.731,0.208-0.968'
    + 'c0.213-0.213,0.474-0.554,0.712-0.831c0.237-0.277,0.316-0.475,0.474-0.791'
    + 'c0.158-0.317,0.079-0.594-0.04-0.831C20.612,19.329,19.69,16.983,19.268,16.045z" clip-rule="evenodd"/>'
    + '</svg>';

  /* ── CSS ─────────────────────────────────────────────────────────────── */
  var css = [
    '.wa-fab{position:fixed;bottom:24px;right:24px;z-index:99999;',
      'width:58px;height:58px;border-radius:50%;background:#25D366;',
      'box-shadow:0 4px 12px rgba(0,0,0,.25);cursor:pointer;border:none;',
      'display:flex;align-items:center;justify-content:center;',
      'transition:transform .2s,box-shadow .2s;}',
    '.wa-fab:hover{transform:scale(1.08);box-shadow:0 6px 18px rgba(0,0,0,.3);}',
    '.wa-fab svg{width:32px;height:32px;}',

    '.wa-popup{position:fixed;bottom:96px;right:24px;z-index:99999;',
      'width:300px;border-radius:12px;overflow:hidden;',
      'box-shadow:0 8px 30px rgba(0,0,0,.18);',
      'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;',
      'display:none;}',
    '.wa-popup.wa-open{display:block;animation:wa-fadein .25s ease;}',
    '@keyframes wa-fadein{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}',

    '.wa-popup-header{background:#075E54;padding:14px 16px;',
      'display:flex;align-items:center;justify-content:space-between;}',
    '.wa-popup-header-left{display:flex;align-items:center;gap:10px;}',
    '.wa-popup-logo{width:36px;height:36px;background:#25D366;',
      'border-radius:50%;padding:5px;flex-shrink:0;}',
    '.wa-popup-title{color:#fff;font-weight:700;font-size:15px;line-height:1.2;}',
    '.wa-popup-subtitle{color:rgba(255,255,255,.75);font-size:11px;}',
    '.wa-popup-close{background:rgba(255,255,255,.15);border:none;cursor:pointer;',
      'width:26px;height:26px;border-radius:50%;color:#fff;font-size:16px;',
      'display:flex;align-items:center;justify-content:center;',
      'line-height:1;transition:background .15s;flex-shrink:0;}',
    '.wa-popup-close:hover{background:rgba(255,255,255,.3);}',

    '.wa-popup-body{background:#ECE5DD;padding:16px;}',
    '.wa-bubble{background:#fff;border-radius:0 8px 8px 8px;',
      'padding:10px 14px;font-size:14px;color:#303030;',
      'box-shadow:0 1px 2px rgba(0,0,0,.12);max-width:90%;',
      'position:relative;line-height:1.5;}',
    '.wa-bubble::before{content:"";position:absolute;top:0;left:-8px;',
      'border-width:0 8px 8px 0;border-style:solid;',
      'border-color:transparent #fff transparent transparent;}',
    '.wa-subtext{margin-top:8px;font-size:11px;color:#777;text-align:center;}',

    '.wa-popup-footer{background:#f0f0f0;padding:12px 16px;}',
    '.wa-open-btn{display:flex;align-items:center;justify-content:center;gap:8px;',
      'width:100%;padding:11px;border-radius:24px;background:#25D366;',
      'color:#fff;font-weight:700;font-size:14px;border:none;cursor:pointer;',
      'transition:background .15s;text-decoration:none;}',
    '.wa-open-btn:hover{background:#1ebe5d;}',
    '.wa-open-btn-icon{width:20px;height:20px;flex-shrink:0;}',
  ].join('');

  function injectCSS() {
    var s = document.createElement('style');
    s.textContent = css;
    document.head.appendChild(s);
  }

  function buildWidget() {
    var waUrl = 'https://wa.me/' + CONFIG.phone + '?text=' + encodeURIComponent(CONFIG.prefilledMsg);

    /* Popup */
    var popup = document.createElement('div');
    popup.className = 'wa-popup';
    popup.setAttribute('role', 'dialog');
    popup.setAttribute('aria-label', 'Chat WhatsApp');
    popup.innerHTML = [
      '<div class="wa-popup-header">',
        '<div class="wa-popup-header-left">',
          '<div class="wa-popup-logo">' + WA_SVG + '</div>',
          '<div><div class="wa-popup-title">3dtone</div>',
            '<div class="wa-popup-subtitle">Accesorios para m\u00fasicos \uD83C\uDFBA</div></div>',
        '</div>',
        '<button class="wa-popup-close" aria-label="Cerrar">\u00D7</button>',
      '</div>',
      '<div class="wa-popup-body">',
        '<div class="wa-bubble">' + CONFIG.greeting + '</div>',
        '<div class="wa-subtext">' + CONFIG.subtext + '</div>',
      '</div>',
      '<div class="wa-popup-footer">',
        '<a class="wa-open-btn" href="' + waUrl + '" target="_blank" rel="noopener">',
          '<span class="wa-open-btn-icon">' + WA_SVG + '</span>',
          CONFIG.btnLabel,
        '</a>',
      '</div>',
    ].join('');

    /* FAB (botón flotante) */
    var fab = document.createElement('button');
    fab.className = 'wa-fab';
    fab.setAttribute('aria-label', 'Abrir WhatsApp');
    fab.innerHTML = WA_SVG;

    /* Eventos */
    var open = false;

    function showPopup() {
      popup.classList.add('wa-open');
      open = true;
    }

    function hidePopup() {
      popup.classList.remove('wa-open');
      open = false;
    }

    fab.addEventListener('click', function () {
      open ? hidePopup() : showPopup();
    });

    popup.querySelector('.wa-popup-close').addEventListener('click', function (e) {
      e.stopPropagation();
      hidePopup();
    });

    document.body.appendChild(popup);
    document.body.appendChild(fab);

    /* Auto-mostrar popup tras showDelay ms */
    if (CONFIG.showDelay > 0) {
      setTimeout(showPopup, CONFIG.showDelay);
    }
  }

  /* ── Init ────────────────────────────────────────────────────────────── */
  function init() {
    injectCSS();
    buildWidget();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
