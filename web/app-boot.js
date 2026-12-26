/* RedDrop web app, last part: the router for the gate, the donor site and the staff console.
   Two rules hold whatever the browser brings us: a visitor with old or broken storage, an unknown
   address, or a failing request must still land on a real page, and the content area must never be
   an empty grey box while it waits. */
(function () {
  'use strict';
  function foot(mount) {
    var f = document.createElement('footer');
    f.className = 'appfoot no-print';
    var a = document.createElement('a');
    a.href = '/';
    a.textContent = 'RedDrop';
    f.appendChild(a);
    f.appendChild(document.createTextNode(' \u00B7 ' + new Date().getFullYear()));
    mount.appendChild(f);
    if (window.MutationObserver) {
      new MutationObserver(function () {
        if (f.parentNode === mount && mount.lastChild !== f) mount.appendChild(f);
      }).observe(mount, {childList: true});
    }
  }

  var RD = window.RD, shellMode = '', seq = 0;
  function root() { return document.getElementById('root'); }
  function parts() { return (location.hash || '').replace(/^#\/?/, '').split('/'); }
  function table(mode) { return mode === 's' ? RD.S : RD.D; }
  function homeOf(mode) { return mode === 's' ? 'dashboard' : 'home'; }

  function notice(mount, text, retry) {
    K.clear(mount);
    mount.appendChild(K.card(RD.T(text), K.h('div', {class: 'stack'},
      retry ? K.btn(RD.T('Try again'), 'primary', function () { K.refresh(); }) : null,
      K.h('a', {class: 'btn ghost', href: '#/gate', onclick: function () { localStorage.removeItem('rd_mode'); }}, RD.T('Back to the start')))));
  }

  function ensureMount(r, mode) {
    var mount = document.getElementById('content');
    if (mount) return mount;
    shellMode = ''; RD.mode = mode;
    if (mode === 's') RD.shellS(r); else RD.shellD(r);
    return document.getElementById('content');
  }

  function render() {
    var p = parts(), r = root();
    if (!r) return;
    var first = p[0] || '';
    if (first === 'gate' || (!first && !localStorage.getItem('rd_mode'))) { shellMode = ''; RD.gate(r); return; }
    if (!first) { location.hash = '#/' + (localStorage.getItem('rd_mode') === 'd' ? 'd/home' : 's/dashboard'); return; }
    if (first !== 's' && first !== 'd') { location.hash = '#/d/home'; return; }
    var mode = first;
    if (shellMode !== mode) { shellMode = mode; RD.mode = mode; if (mode === 's') RD.shellS(r); else RD.shellD(r); }
    var mount = ensureMount(r, mode);
    if (!mount) { shellMode = ''; RD.gate(r); return; }
    var name = p[1] || homeOf(mode), t = table(mode);
    if (!t || typeof (t[name] || t[homeOf(mode)]) !== 'function') { location.hash = '#/' + mode + '/' + homeOf(mode); return; }
    var fn = t[name] || t[homeOf(mode)], cur = t[name] ? name : homeOf(mode);
    /* Every route paints into its own container. If the visitor moves on while a page is still
       fetching, the late callback writes into this detached node and never into the new page. */
    K.clear(mount);
    var view = K.h('div', {class: 'view'});
    mount.appendChild(view);
    view.classList.remove('enter'); void view.offsetWidth; view.classList.add('enter');
    var mine = ++seq;
    try { fn(view); } catch (e) { K.fail(e); notice(view, 'This page could not be shown. Please try again.', true); }
    foot(view);
    setTimeout(function () {
      if (mine === seq && view.isConnected && !view.children.length) notice(view, 'This page is taking too long to load. Please try again.', true);
    }, 12000);
    if (mode === 's') RD.markS(cur); else RD.markD(cur);
    window.scrollTo(0, 0);
    if (window.I18N) I18N.apply();
  }

  function route() {
    try { render(); } catch (e) {
      K.fail(e);
      var r = root();
      if (r && !r.children.length) { try { shellMode = ''; RD.gate(r); } catch (e2) { r.textContent = 'RedDrop'; } }
    }
  }
  /* A script error must never leave a blank page either. */
  window.addEventListener('error', function () {
    var r = root();
    if (r && !r.children.length) { try { shellMode = ''; RD.gate(r); } catch (e) {} }
  });
  window.addEventListener('unhandledrejection', function (e) { if (e && e.reason) K.fail(e.reason); });
  window.addEventListener('hashchange', function () { route(); brand(); });
  K.refresh = route;
  /* The console shows the bank's own name, from its settings, not a literal in the shell. */
  var brandName = null;
  function brand() {
    function paint(name) {
      K.$$('.brandrow, .obar b, .appfoot a').forEach(function (el) {
        var n = el.lastChild;
        if (n && n.nodeType === 3) n.nodeValue = ' ' + name;
      });
    }
    if (brandName) { paint(brandName); return; }
    RD.get('settings').then(function (s) {
      if (!s || !s.bank) return;
      brandName = s.bank;
      paint(brandName);
    }).catch(function () {});
  }
  function start() { route(); brand(); if (window.I18N) I18N.apply(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
