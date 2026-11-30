/* RedDrop web app, last part: the router for the gate, the donor site and the staff console. */
(function () {
  'use strict';
  var RD = window.RD, shellMode = '';
  function root() { return document.getElementById('root'); }
  function parts() { return (location.hash || '').replace(/^#\/?/, '').split('/'); }
  function route() {
    var p = parts(), r = root();
    if (p[0] === 'gate' || (!p[0] && !localStorage.getItem('rd_mode'))) { shellMode = ''; RD.gate(r); return; }
    if (!p[0]) { location.hash = '#/' + (localStorage.getItem('rd_mode') === 'd' ? 'd/home' : 's/dashboard'); return; }
    var mode = p[0] === 's' ? 's' : 'd';
    if (shellMode !== mode) { shellMode = mode; RD.mode = mode; if (mode === 's') RD.shellS(r); else RD.shellD(r); }
    var mount = document.getElementById('content');
    if (!mount) return;
    K.clear(mount); mount.classList.remove('enter'); void mount.offsetWidth; mount.classList.add('enter');
    var table = mode === 's' ? RD.S : RD.D, name = p[1] || (mode === 's' ? 'dashboard' : 'home');
    var fn = table[name] || (mode === 's' ? table.dashboard : table.home);
    try { fn(mount); } catch (e) { K.fail(e); }
    var cur = table[name] ? name : (mode === 's' ? 'dashboard' : 'home');
    if (mode === 's') RD.markS(cur); else RD.markD(cur);
    window.scrollTo(0, 0);
    if (window.I18N) I18N.apply();
  }
  window.addEventListener('hashchange', route);
  K.refresh = route;
  function start() { route(); if (window.I18N) I18N.apply(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
