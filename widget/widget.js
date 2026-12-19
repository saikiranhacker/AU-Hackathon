/*! AU Sahayak launcher. Tiny on purpose: the chat bundle (chat.js) is only fetched when the visitor opens the chat.
 * <script src="/widget/widget.js" data-site="au-demo" data-theme="light" data-position="bottom-right" data-lang="auto" defer></script>
 */
(function () {
  var s = document.currentScript;
  if (!s || window.__auSahayak) return;
  window.__auSahayak = true;
  var d = s.dataset, src = new URL(s.src, location.href);
  var opts = {
    site: d.site || 'au-demo', theme: d.theme === 'dark' ? 'dark' : 'light',
    position: d.position === 'bottom-left' ? 'bottom-left' : 'bottom-right',
    lang: /^(en|hi|hinglish)$/.test(d.lang || '') ? d.lang : 'auto',
    api: d.api || src.origin, official: d.official || '', base: src.href.replace(/[^/]*$/, '')
  };
  var host = document.createElement('div');
  host.id = 'au-sahayak-root';
  var root = host.attachShadow({ mode: 'open' });
  var side = opts.position === 'bottom-left' ? 'left' : 'right';
  var style = document.createElement('style');
  style.textContent =
    ':host{all:initial}' +
    '.launch{position:fixed;bottom:20px;' + side + ':20px;z-index:2147483000;display:flex;align-items:center;gap:8px;' +
    'border:0;border-radius:999px;padding:10px 20px 10px 10px;background:linear-gradient(135deg,#4a2490,#2a1450);color:#fff;font:600 15px/1 system-ui,-apple-system,sans-serif;' +
    'cursor:pointer;box-shadow:0 10px 30px rgba(42,20,80,.45),0 0 0 1px rgba(255,255,255,.08) inset}' +
    '.launch:hover{background:linear-gradient(135deg,#5a2bb0,#3a1a78)}.launch:focus-visible{outline:3px solid #f26b21;outline-offset:3px}' +
    '.launch .ic{width:36px;height:36px;border-radius:50%;background:linear-gradient(135deg,#ff8a45,#f26b21);display:grid;place-items:center;flex:none}' +
    '.launch svg{width:19px;height:19px;fill:#2a1450}' +
    '@media (max-width:480px){.launch span.t{display:none}.launch{padding:10px}}' +
    '@media (prefers-reduced-motion:no-preference){.launch{transition:transform .15s,box-shadow .15s;animation:pulse 3s ease-out 1.5s 3}.launch:hover{transform:translateY(-2px)}' +
    '@keyframes pulse{0%{box-shadow:0 10px 30px rgba(42,20,80,.45),0 0 0 0 rgba(242,107,33,.55)}70%,100%{box-shadow:0 10px 30px rgba(42,20,80,.45),0 0 0 16px rgba(242,107,33,0)}}}';
  var btn = document.createElement('button');
  btn.className = 'launch';
  btn.type = 'button';
  btn.setAttribute('aria-haspopup', 'dialog');
  btn.setAttribute('aria-expanded', 'false');
  btn.setAttribute('aria-label', 'Open AU Sahayak chat assistant');
  btn.innerHTML = '<span class="ic"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3h16a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H9l-5 4v-4H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/></svg></span><span class="t">Ask AU Sahayak</span>';
  root.appendChild(style);
  root.appendChild(btn);
  document.body.appendChild(host);

  var chat = null, loading = false, pending = null;
  function sync() { btn.setAttribute('aria-expanded', chat && chat.isOpen() ? 'true' : 'false'); }
  function toggle() {
    if (chat) { chat.toggle(); sync(); return; }
    if (loading) return;
    loading = true;
    var tag = document.createElement('script');
    tag.src = opts.base + 'chat.js?v=10';
    tag.onload = function () {
      chat = window.AUSahayakChat.mount(root, opts, { launcher: btn, onToggle: sync });
      chat.open();
      sync();
      if (pending) { chat.ask(pending); pending = null; }
    };
    tag.onerror = function () { loading = false; };
    document.head.appendChild(tag);
  }
  btn.addEventListener('click', toggle);
  window.AUSahayak = {
    open: function () { if (!chat || !chat.isOpen()) toggle(); },
    ask: function (q) { if (chat) { if (!chat.isOpen()) chat.open(); sync(); chat.ask(q); } else { pending = q; toggle(); } },
    close: function () { if (chat) { chat.close(); sync(); } }
  };
})();
