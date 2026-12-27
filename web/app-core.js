/* RedDrop web app, part 1: helpers, the gate, the donor site header and the staff console shell. */
(function () {
  'use strict';
  var h = K.h;
  var RD = window.RD = {D: {}, S: {}};
  var I = K.registerIcon;
  I('drop', 'M12 3c4 5 7 8.500 7 12a7 7 0 01-14 0c0-3.500 3-7 7-12z');
  I('heart', 'M12 20s-7-4.500-7-10a4 4 0 017-2.500A4 4 0 0119 10c0 5.500-7 10-7 10z');
  I('shield', 'M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6z');
  I('swap', 'M7 4L3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7');
  I('grid', 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z');
  I('chevr', 'M9 6l6 6-6 6');
  I('plus', 'M12 5v14M5 12h14');
  I('flask', 'M9 3h6M10 3v6l-5 9a2 2 0 002 3h10a2 2 0 002-3l-5-9V3M8 15h8');
  I('snow', 'M12 2v20M4 6l16 12M20 6L4 18');
  I('truck', 'M3 6h11v10H3zM14 9h4l3 3v4h-7M7 19a1.500 1.500 0 100-3 1.500 1.500 0 000 3zM17 19a1.500 1.500 0 100-3 1.500 1.500 0 000 3z');
  I('hospital', 'M4 21V6l8-3 8 3v15M9 21v-5h6v5M12 8v4M10 10h4');
  I('medal', 'M12 15a6 6 0 100-12 6 6 0 000 12zM8.500 14L7 21l5-3 5 3-1.500-7');
  I('megaphone', 'M3 11v3l12 5V6L3 11zM15 8c3 0 5 1.500 5 4s-2 4-5 4');
  I('pin', 'M12 21s7-6 7-11a7 7 0 10-14 0c0 5 7 11 7 11zM12 12a2 2 0 100-4 2 2 0 000 4z');
  I('clipboard', 'M9 4h6v3H9zM7 5H5v16h14V5h-2M9 12h6M9 16h4');

  RD.donor = function () { return parseInt(localStorage.getItem('rd_donor') || '1', 10) || 1; };
  RD.staffId = function () { return parseInt(localStorage.getItem('rd_staff') || '1', 10) || 1; };
  function qs(o) { return Object.keys(o).filter(function (k) { return o[k] !== '' && o[k] !== null && o[k] !== undefined && o[k] !== false; }).map(function (k) { return k + '=' + encodeURIComponent(o[k] === true ? 1 : o[k]); }).join('&'); }
  RD.ids = function () { return {donor: RD.donor(), staff: RD.staffId()}; };
  RD.get = function (path, params) { return K.api(path + '?' + qs(Object.assign(RD.ids(), params || {}))); };
  RD.post = function (path, body) { return K.api(path + '?' + qs(RD.ids()), body || {}); };
  RD.T = function (t) { return window.I18N && I18N.t ? I18N.t(t) : t; };
  RD.arg = function (i) { return decodeURIComponent((location.hash || '').replace(/^#\/?/, '').split('/')[i === undefined ? 2 : i] || ''); };
  RD.go = function (path) { location.hash = '#/' + path; };
  RD.done = function (msg) { if (msg) K.toast(msg); K.refresh(); };
  function dd(s) { return new Date(String(s).length === 10 ? s + 'T00:00:00' : String(s).slice(0, 16)); }
  RD.day = function (s) { try { return dd(s).toLocaleDateString(K.locale(), {weekday: 'short', day: 'numeric', month: 'short'}); } catch (e) { return s; } };
  RD.dayLong = function (s) { try { return dd(s).toLocaleDateString(K.locale(), {weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'}); } catch (e) { return s; } };
  RD.dm = function (s) { try { return dd(s).toLocaleDateString(K.locale(), {day: 'numeric', month: 'short'}); } catch (e) { return s; } };
  RD.dmy = function (s) { if (!s) return '-'; try { return dd(s).toLocaleDateString(K.locale(), {day: 'numeric', month: 'short', year: 'numeric'}); } catch (e) { return s; } };
  RD.stamp = function (s) { try { return dd(s).toLocaleString(K.locale(), {day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit'}); } catch (e) { return s; } };
  RD.n = function (v, d) { return K.num(v || 0, {maximumFractionDigits: d === undefined ? 0 : d}); };
  RD.title = function (t, sub, right) { return h('div', {class: 'page-title'}, h('div', null, h('h1', null, t), sub ? h('p', null, sub) : null), right || null); };
  RD.kpi = function (label, value, note, color, cls) { return h('div', {class: 'kpi', style: {'--kc': color || 'var(--accent)'}}, h('small', null, label), h('b', null, value), note ? h('em', {class: cls || ''}, note) : null); };
  RD.empty = function (icon, title, text) { return h('div', {style: {textAlign: 'center', padding: '30px 16px'}}, h('div', {style: {color: 'var(--muted)'}}, K.icon(icon, 40)), h('h3', null, title), h('p', {class: 'muted'}, text || '')); };
  RD.bt = function (t, big) { return h('span', {class: 'bt' + (big ? ' lg' : ''), 'data-i18n-skip': '1'}, t); };
  RD.compName = function (c) { var T = RD.T; return {RBC: T('Red cells'), PLASMA: T('Plasma'), PLATELETS: T('Platelets'), whole: T('Whole blood'), plasma: T('Plasma'), platelets: T('Platelets')}[c] || c; };
  RD.comp = function (c) { return h('span', {class: 'comp c-' + c}, h('i'), RD.compName(c)); };
  RD.tabs = function (items, value, onPick) {
    var box = h('div', {class: 'tabs'});
    items.forEach(function (it) { var b = h('button', {type: 'button', class: String(it[0]) === String(value) ? 'on' : '', onclick: function () { K.$$('button', box).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(it[0]); }}, it[1]); box.appendChild(b); });
    return box;
  };
  RD.chips = function (items, value, onPick) {
    var box = h('div', {class: 'chips'});
    items.forEach(function (it) { var b = h('button', {type: 'button', class: 'chip' + (String(it[0]) === String(value) ? ' on' : ''), onclick: function () { K.$$('button', box).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(it[0]); }}, it[1]); box.appendChild(b); });
    return box;
  };
  RD.barRows = function (rows, color, fmt) {
    var max = Math.max.apply(null, rows.map(function (r) { return r.value; }).concat([1]));
    return h('div', null, rows.map(function (r) { return h('div', {class: 'bar-row'}, h('span', {title: r.label}, r.label), h('div', {class: 'track'}, h('i', {style: {width: (100 * r.value / max) + '%', background: r.color || color || 'var(--accent)'}})), h('b', null, fmt ? fmt(r.value) : RD.n(r.value))); }));
  };
  RD.stateBadge = function (s) {
    var T = RD.T, m = {booked: [T('Booked'), 'info'], checked_in: [T('Checked in'), 'warn'], completed: [T('Completed'), 'ok'], deferred: [T('Deferred'), 'bad'], cancelled: [T('Cancelled'), ''], no_show: [T('No show'), ''],
      pending: [T('Pending'), 'warn'], approved: [T('Approved'), 'info'], issued: [T('Issued'), 'info'], delivered: [T('Delivered'), 'ok'], rejected: [T('Rejected'), 'bad'],
      available: [T('Available'), 'ok'], quarantine: [T('Quarantine'), 'warn'], expired: [T('Expired'), 'bad'], discarded: [T('Discarded'), 'bad'], reserved: [T('Reserved'), 'info'],
      collected: [T('Collected'), 'info'], cleared: [T('Cleared'), 'ok'], scheduled: [T('Scheduled'), 'info'], ok: [T('In range'), 'ok'], alarm: [T('Out of range'), 'bad'], sent: [T('Sent'), 'info'], active: [T('Active'), 'ok']};
    return K.badge(m[s] ? m[s][0] : s, m[s] ? m[s][1] : '');
  };
  RD.urgency = function (u) { return h('span', {class: 'urg ' + u}, RD.T({emergency: 'Emergency', urgent: 'Urgent', routine: 'Routine'}[u] || u)); };
  RD.stateOf = function (st) { return {critical: RD.T('Critical'), low: RD.T('Low'), ok: RD.T('Healthy')}[st] || st; };
  RD.stockColor = function (st) { return st === 'critical' ? '#C8102E' : st === 'low' ? '#E5A100' : '#5E9A3E'; };
  RD.pickType = function (value) { return K.select(RD.TYPES.map(function (t) { return [t, t]; }), value || 'O+'); };
  RD.TYPES = ['O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+'];
  RD.lookups = function () { return RD.cache ? Promise.resolve(RD.cache) : RD.get('lookups').then(function (l) { RD.cache = l; return l; }); };

  /* ------------------------------------------------------------ gate */
  /* ------------------------------------------------------- demo sign-in */
  RD.signin = function (root, onOk) {
    var T = (RD.T || function (x) { return x; }), user = 'demo', pass = '', msg = h('div', {class: 'res', hidden: true});
    function submit() {
      K.api('signin', {user: user, pass: pass}).then(function () { onOk(); }).catch(function (e) {
        msg.hidden = false; msg.textContent = (e && e.message) || 'Wrong username or password.';
      });
    }
    var userIn = h('input', {class: 'input', value: user, 'aria-label': 'Username', oninput: function (e) { user = e.target.value; }});
    var passIn = h('input', {class: 'input', type: 'password', 'aria-label': 'Password', oninput: function (e) { pass = e.target.value; }, onkeydown: function (e) { if (e.key === 'Enter') submit(); }});
    K.clear(root);
    root.appendChild(h('div', {class: 'gate'}, h('div', {class: 'gate-in', style: {maxWidth: '420px'}},
      h('div', {class: 'brand'}, 'RedDrop'),
      h('h1', {style: {fontSize: '28px'}}, T('Sign in')),
      h('div', {class: 'stack'}, K.field(T('Username'), userIn), K.field(T('Password'), passIn),
        h('button', {class: 'btn primary', type: 'button', onclick: submit}, T('Sign in')), msg),
      h('p', {style: {margin: '14px 0 0', fontSize: '14px', color: 'var(--muted)'}}, 'Demo account: demo \u00b7 demo1234'),
      h('div', {class: 'row', style: {marginTop: '14px'}}, h('a', {class: 'btn ghost', href: '#/gate'}, T('Back'))))));
    if (window.I18N) I18N.apply();
    passIn.focus();
  };


  /* The landing page below the hero: every figure here comes from the running engine. */
  RD.gateLive = function (root, pick) {
    var gate = root.querySelector('.gate');
    if (!gate) return;
    var copy = root.querySelector('.gate-copy');
    var need = h('p', {class: 'gate-need', hidden: true});
    if (copy && copy.querySelector('.gate-cta')) copy.insertBefore(need, copy.querySelector('.gate-cta'));

    var rules = h('ul', {class: 'gate-list'});
    var elig = h('section', {class: 'gate-sec', id: 'eligibility'},
      h('h2', null, 'Who can give blood'),
      h('p', {class: 'gate-sec-lead'}, 'The rules below are read from the same engine that decides eligibility in the app, so this page cannot promise something the booking screen will refuse.'),
      rules);

    var search = h('input', {class: 'input gate-search', type: 'search', placeholder: 'Search by city or centre', 'aria-label': 'Search donation centres by city or centre name'});
    var results = h('div', {class: 'gate-res'});
    var driveList = h('div', {class: 'gate-res'});
    var where = h('section', {class: 'gate-sec', id: 'where'},
      h('h2', null, 'Where to give'),
      h('p', {class: 'gate-sec-lead'}, 'Every centre we run, with its address and the hours it takes donors. Search by city or name.'),
      search, results,
      h('h3', null, 'Blood drives coming up'), driveList);

    function scrollTo(id) { var el = document.getElementById(id); if (el) el.scrollIntoView({behavior: 'smooth', block: 'start'}); }
    var foot = h('footer', {class: 'gate-foot'},
      h('div', {class: 'gate-foot-in'},
        h('div', null, h('b', {class: 'brandline'}, 'RedDrop'),
          h('p', {class: 'muted'}, 'A demonstration blood bank: donor app, staff console and hospital desk, running on one rulebook.')),
        h('nav', {class: 'gate-foot-links', 'aria-label': 'Footer'},
          h('button', {class: 'linkish', type: 'button', onclick: function () { pick('d'); }}, 'Book a donation'),
          h('button', {class: 'linkish', type: 'button', onclick: function () { pick('d'); setTimeout(function () { RD.go('d/drives'); }, 0); }}, 'Find a blood drive'),
          h('button', {class: 'linkish', type: 'button', onclick: function () { scrollTo('eligibility'); }}, 'Who can give'),
          h('button', {class: 'linkish', type: 'button', onclick: function () { scrollTo('where'); }}, 'Where to give'),
          h('button', {class: 'linkish', type: 'button', onclick: function () { pick('s'); }}, 'Staff console'),
          h('button', {class: 'linkish', type: 'button', onclick: function () { pick('r'); }}, 'Hospital desk')),
        h('div', {class: 'gate-foot-side'}, K.langPicker())));

    gate.appendChild(elig); gate.appendChild(where); gate.appendChild(foot);

    RD.get('stock').then(function (s) {
      var crit = (s.types || []).filter(function (t) { return t.state === 'critical'; }).map(function (t) { return t.blood_type; });
      var low = (s.types || []).filter(function (t) { return t.state === 'low'; }).map(function (t) { return t.blood_type; });
      if (!crit.length) return;
      need.hidden = false;
      need.textContent = 'Needed right now: ' + crit.join(', ') + (low.length ? '  \u00b7  running low: ' + low.join(', ') : '');
    }).catch(function () {});

    RD.get('rules').then(function (r) {
      var rows = [
        'Between ' + r.min_age + ' and ' + r.max_age + ' years old',
        'At least ' + Math.round(r.min_weight) + ' kg',
        r.intervals.whole + ' days between whole blood donations, ' + r.intervals.plasma + ' for plasma, ' + r.intervals.platelets + ' for platelets'
      ].concat((r.questions || []).map(function (q) { return 'Wait ' + q.days + ' days after: ' + q.text.replace(/\?$/, '').toLowerCase(); }));
      rows.forEach(function (t) { rules.appendChild(h('li', null, t)); });
    }).catch(function () { elig.hidden = true; });

    RD.get('centers').then(function (list) {
      var centers = list || [];
      function draw() {
        var q = search.value.trim().toLowerCase();
        var hits = centers.filter(function (c) { return !q || (c.name + ' ' + c.city + ' ' + (c.address || '')).toLowerCase().indexOf(q) >= 0; });
        K.clear(results);
        if (!hits.length) { results.appendChild(h('p', {class: 'muted'}, 'No centre matches that. Try Cairo, Giza or Alexandria.')); return; }
        hits.slice(0, 4).forEach(function (c) {
          results.appendChild(h('div', {class: 'gate-hit'},
            h('b', null, c.name),
            h('span', null, (c.address || '') + ', ' + c.city),
            h('span', {class: 'muted'}, 'Donors taken ' + String(c.open_hour).padStart(2, '0') + ':00 to ' + String(c.close_hour).padStart(2, '0') + ':00  \u00b7  ' + (c.phone || ''))));
        });
      }
      search.addEventListener('input', draw); draw();
    }).catch(function () { results.appendChild(h('p', {class: 'muted'}, 'Centres could not be loaded.')); });

    RD.get('drives', {when: 'upcoming'}).then(function (list) {
      var rows = (list || []).slice(0, 4);
      if (!rows.length) { driveList.appendChild(h('p', {class: 'muted'}, 'No drives planned.')); return; }
      rows.forEach(function (v) {
        driveList.appendChild(h('div', {class: 'gate-hit'},
          h('b', null, v.name),
          h('span', null, RD.day(v.day) + '  \u00b7  ' + v.city),
          h('span', {class: 'muted'}, String(v.start_hour).padStart(2, '0') + ':00 to ' + String(v.end_hour).padStart(2, '0') + ':00')));
      });
    }).catch(function () {});
  };

  RD.gate = function (root) {
    K.clear(root);
    function pick(mode) {
      if (["s"].indexOf(mode) >= 0 && sessionStorage.getItem('rd_auth') !== '1') {
        return RD.signin(root, function () { sessionStorage.setItem('rd_auth', '1'); pick(mode); });
      }
 localStorage.setItem('rd_mode', mode); RD.go(mode === 's' ? 's/dashboard' : mode === 'r' ? 's/requests' : 'd/home'); }
    root.appendChild(h('div', {class: 'gate'}, h('div', {class: 'gate-in'},
      h('div', {class: 'gate-head'},
        h('div', {class: 'brand', 'data-i18n-skip': true}, h('span', {class: 'logo'}, K.icon('drop', 20)), 'RedDrop'),
        h('div', {class: 'gate-tools'}, K.langPicker(), K.themeButton())),
      h('div', {class: 'gate-hero'},
        h('div', {class: 'gate-copy'},
          h('p', {class: 'eyebrow'}, 'Blood bank management'),
          h('h1', null, 'Give blood. ', h('em', null, 'Follow it to a patient.')),
          h('p', {class: 'lead'}, 'Book a donation, answer the RapidPass questions, track every bag from the arm to the hospital, and keep the shelves full for the people who need them.'),
          h('div', {class: 'gate-cta'},
            h('button', {class: 'btn primary lg', type: 'button', onclick: function () { pick('d'); }}, K.icon('calendar', 18), 'Book a donation'),
            h('a', {class: 'btn ghost lg', href: '#/d/drives', onclick: function (e) { e.preventDefault(); pick('d'); setTimeout(function () { RD.go('d/drives'); }, 0); }}, K.icon('pin', 18), 'Find a blood drive')),
          h('div', {class: 'gate-alt'},
            h('span', {class: 'ask'}, 'Work at a blood bank?'),
            h('span', {class: 'links'},
              h('button', {class: 'linkish', type: 'button', onclick: function () { pick('s'); }}, 'Staff console'),
              h('span', {class: 'sep', 'aria-hidden': 'true'}, '\u00B7'),
              h('button', {class: 'linkish', type: 'button', onclick: function () { pick('r'); }}, 'Hospital desk')))),
        h('figure', {class: 'gate-photo'},
          h('img', {src: 'img/donation.jpg', alt: 'A gloved hand holding a unit of donated blood'}),
          h('figcaption', null, 'Photo: U.S. Air Force, public domain'))),
      h('div', {class: 'gate-facts'},
        h('div', null, h('b', null, '1 donation'), h('small', null, 'can help up to three patients')),
        h('div', null, h('b', null, '56 days'), h('small', null, 'between whole blood donations')),
        h('div', null, h('b', null, '8 types'), h('small', null, 'O negative is the universal red cell'))))));
        root.querySelector('.gate-copy').appendChild(h('p', {class: 'demo-line', style: {margin: '14px 0 0', fontSize: '14px', color: 'var(--muted)'}}, 'Demo account: demo \u00b7 demo1234'));
    RD.gateLive(root, pick);
if (window.I18N) I18N.apply();
  };

  /* ------------------------------------------------------------ donor shell */
  var DNAV = [['home', 'grid', 'Home'], ['book', 'calendar', 'Book'], ['appointments', 'clipboard', 'My visits'], ['journey', 'drop', 'Blood Journey'], ['health', 'heart', 'My health'], ['badges', 'medal', 'Badges'], ['drives', 'pin', 'Blood drives']];
  RD.shellD = function (root) {
    K.clear(root);
    var nav = h('nav', null, DNAV.map(function (n) { return h('a', {href: '#/d/' + n[0], 'data-p': n[0]}, K.icon(n[1], 18), n[2]); }));
    var who = h('button', {class: 'whoami', type: 'button', title: 'Switch donor', onclick: RD.switchDonor}, K.avatar('?', 30), h('span', {id: 'who-name'}, ''));
    var bell = h('a', {class: 'icon-btn bell', href: '#/d/home', title: 'Notifications'}, K.icon('bell', 20), h('span', {class: 'count', id: 'cnt-bell', hidden: true}));
    root.appendChild(h('header', {class: 'dhead no-print'}, h('div', {class: 'dhead-in'}, h('a', {class: 'brandrow', href: '#/d/home', 'data-i18n-skip': true}, h('span', {class: 'logo'}, K.icon('drop', 18)), 'RedDrop'), nav,
      h('div', {class: 'right'}, bell, K.langPicker(), K.themeButton(), who, h('a', {class: 'icon-btn', href: '#/gate', title: 'Switch side', 'aria-label': 'Switch side', onclick: function () { localStorage.removeItem('rd_mode'); }}, K.icon('swap', 18))))));
    root.appendChild(h('main', {class: 'dmain', id: 'content'}));
    RD.loadWhoD();
  };
  RD.loadWhoD = function () {
    RD.get('me').then(function (p) {
      RD.me = p.donor;
      var n = document.getElementById('who-name'); if (n) n.textContent = p.donor.name.split(' ')[0];
      var b = K.$('.dhead .whoami'); if (b && b.firstChild) b.replaceChild(K.avatar(p.donor.name, 30), b.firstChild);
    }).catch(function () {});
    RD.get('notifications').then(function (l) { var c = document.getElementById('cnt-bell'); var u = l.filter(function (x) { return !x.seen; }).length; if (c) { c.textContent = u > 9 ? '9+' : u; c.hidden = !u; } }).catch(function () {});
  };
  RD.switchDonor = function () {
    RD.get('who').then(function (w) {
      var list = h('div', {class: 'list', style: {maxHeight: '52vh', overflow: 'auto'}});
      var search = h('input', {type: 'search', placeholder: RD.T('Search by name or code'), 'aria-label': RD.T('Search donors')});
      var m = K.modal(RD.T('Who is donating?'), h('div', {class: 'stack'},
        h('small', {class: 'muted'}, RD.T('Preview: pick any account to look around. This preview has no sign-in.')),
        search, list));
      function row(c) {
        return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { localStorage.setItem('rd_donor', c.id); m.close(); K.toast(RD.T('Switched donor')); K.refresh(); RD.loadWhoD(); }},
          K.avatar(c.name, 34), h('div', {class: 'grow'}, h('b', null, c.name), h('small', null, c.code)), RD.bt(c.blood_type), c.id === RD.donor() ? K.badge(RD.T('Active'), 'ok') : null);
      }
      function draw(donors) {
        K.clear(list);
        if (!donors.length) { list.appendChild(h('p', {class: 'muted'}, RD.T('No donor matches that search.'))); return; }
        donors.forEach(function (c) { list.appendChild(row(c)); });
      }
      draw(w.donors || []);
      var t = null;
      search.addEventListener('input', function () {
        clearTimeout(t);
        var q = search.value.trim();
        t = setTimeout(function () {
          RD.get('who', {q: q}).then(function (r) { draw(r.donors || []); }).catch(K.fail);
        }, 250);
      });
      search.focus();
    }).catch(K.fail);
  };
  RD.markD = function (page) { K.$$('.dhead nav a').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-p') === page); }); };

  /* ------------------------------------------------------------ staff shell */
  var SNAV = [['dashboard', 'chart', 'Dashboard'], ['queue', 'clipboard', 'Today and check-in'], ['donors', 'users', 'Donors'], ['tests', 'flask', 'Lab testing'], ['inventory', 'drop', 'Inventory'], ['stock', 'chart', 'Stock levels'],
    ['requests', 'hospital', 'Hospital requests'], ['fridges', 'snow', 'Cold chain'], ['drives', 'pin', 'Blood drives'], ['campaigns', 'megaphone', 'Campaigns'], ['reports', 'list', 'Reports'], ['activity', 'bell', 'Activity'], ['settings', 'cog', 'Settings']];
  RD.shellS = function (root) {
    K.clear(root);
    var sb = h('aside', {class: 'osb no-print', id: 'osb'});
    function closeSb() { sb.classList.remove('open'); }
    sb.appendChild(h('div', {class: 'brandrow', 'data-i18n-skip': true}, h('span', {class: 'logo'}, K.icon('drop', 18)), 'RedDrop'));
    sb.appendChild(h('button', {class: 'whoami', type: 'button', onclick: RD.switchStaff}, K.avatar('?', 34), h('span', null, h('b', {id: 'who-name'}, ''), h('small', {id: 'who-role'}, ''))));
    sb.appendChild(h('h6', null, 'Blood bank console'));
    SNAV.forEach(function (n) { sb.appendChild(h('a', {class: 'nav', href: '#/s/' + n[0], 'data-p': n[0], onclick: closeSb}, K.icon(n[1], 18), n[2], h('span', {class: 'count', id: 'cnt-' + n[0], hidden: true}))); });
    sb.appendChild(h('div', {class: 'sp'}));
    sb.appendChild(h('div', {class: 'sbtools'}, K.langPicker(), K.themeButton(), h('a', {class: 'icon-btn', href: '#/gate', title: 'Switch side', 'aria-label': 'Switch side', onclick: function () { localStorage.removeItem('rd_mode'); }}, K.icon('swap', 18))));
    root.appendChild(h('div', {class: 'obar no-print'}, h('button', {class: 'icon-btn', 'aria-label': 'Menu', type: 'button', onclick: function () { sb.classList.toggle('open'); }}, K.icon('menu', 22)), h('b', {'data-i18n-skip': true}, 'RedDrop')));
    root.appendChild(h('div', {class: 'oapp'}, sb, h('main', {class: 'omain', id: 'content'})));
    RD.loadWhoS();
  };
  function setCount(id, n) { var el = document.getElementById('cnt-' + id); if (el) { el.textContent = n > 99 ? '99+' : n; el.hidden = !n; } }
  RD.loadWhoS = function () {
    RD.get('staff').then(function (l) {
      var me = l.filter(function (s) { return s.id === RD.staffId(); })[0] || l[0]; if (!me) return;
      var n = document.getElementById('who-name'); if (n) n.textContent = me.name;
      var r = document.getElementById('who-role'); if (r) r.textContent = RD.T(me.role);
      var b = K.$('.osb .whoami'); if (b && b.firstChild) b.replaceChild(K.avatar(me.name, 34), b.firstChild);
    }).catch(function () {});
    RD.get('dashboard').then(function (d) { setCount('tests', d.pending_tests); setCount('requests', d.pending_requests); setCount('queue', d.today.waiting); setCount('stock', d.stock.alerts.length); setCount('fridges', d.fridge_alerts.length); }).catch(function () {});
  };
  RD.switchStaff = function () {
    RD.get('who').then(function (w) {
      var m = K.modal(RD.T('Who is on shift?'), h('div', {class: 'list'}, w.staff.map(function (c) {
        return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { localStorage.setItem('rd_staff', c.id); m.close(); K.toast(RD.T('Switched person')); K.refresh(); RD.loadWhoS(); }},
          K.avatar(c.name, 34), h('div', {class: 'grow'}, h('b', null, c.name), h('small', null, RD.T(c.role) + ' \u00B7 ' + c.center)), c.id === RD.staffId() ? K.badge(RD.T('Active'), 'ok') : null); })));
    }).catch(K.fail);
  };
  RD.markS = function (page) { K.$$('#osb a.nav').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-p') === page); }); };
})();
