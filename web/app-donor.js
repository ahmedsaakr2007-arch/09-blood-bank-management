/* RedDrop web app, part 2: the donor site (home, book, visits with RapidPass, Blood Journey, health, badges, drives). */
(function () {
  'use strict';
  var h = K.h, RD = window.RD, T = function (t) { return RD.T(t); };
  var STAGES = [['collected', 'Collected'], ['testing', 'Testing'], ['processing', 'Processing'], ['stock', 'In stock'], ['hospital', 'At a hospital']];
  var BADGE_INFO = {'First Drop': ['drop', '#C8102E', 1], 'Bronze Hero': ['medal', '#9A5B2E', 3], 'Silver Hero': ['medal', '#6F767D', 5], 'Gold Hero': ['medal', '#A67C00', 10], 'Platinum Hero': ['shield', '#0077A8', 25], 'Life Saver': ['heart', '#2F6B1F', 50]};

  function tracker(stage) {
    var idx = STAGES.map(function (s) { return s[0]; }).indexOf(stage), bad = stage === 'discarded';
    return h('div', {class: 'journey' + (bad ? ' bad' : '')}, STAGES.map(function (s, i) {
      return h('div', {class: 'st' + (i <= idx ? ' done' : '') + (i === idx || (bad && i === 1) ? ' now' : '')}, h('i'), T(s[1]));
    }));
  }
  RD.tracker = tracker;

  /* ---------------------------------------------------------- home */
  RD.D.home = function (root) {
    RD.get('home').then(function (d) {
      var p = d.profile, e = p.eligibility, first = p.donor.name.split(' ')[0];
      var hold = p.donor.permanent_deferral || (p.donor.deferred_until && p.donor.deferred_until >= K.today());
      var cls = hold ? 'hero hold' : 'hero';
      var heroText = hold ? (p.donor.permanent_deferral ? T('You cannot donate right now. Please talk to our medical team.') : T('You are deferred until') + ' ' + RD.dmy(p.donor.deferred_until) + '. ' + (p.donor.deferral_reason || ''))
        : e.ok ? T('You are eligible to donate. Your type is needed.') : (e.reasons[0] || T('Not eligible yet.'));
      root.appendChild(h('div', {class: cls},
        h('div', null, h('h1', null, T('Hello') + ', ' + first), h('p', null, heroText),
          h('div', {class: 'row', style: {marginTop: '14px'}}, e.ok && !hold ? h('a', {class: 'btn white', href: '#/d/book'}, K.icon('calendar', 16), T('Book a donation')) : null, h('a', {class: 'btn line', href: '#/d/drives'}, K.icon('pin', 16), T('Find a blood drive')))),
        h('div', {class: 'big'}, h('small', null, T('Your type')), h('b', null, p.donor.blood_type), h('small', null, e.next_date && !e.ok ? T('Next donation') + ' ' + RD.dmy(e.next_date) : p.donor.donations_count + ' ' + (p.donor.donations_count === 1 ? T('donation') : T('donations'))))));
      root.appendChild(h('div', {class: 'statline'},
        h('span', null, h('b', null, p.donor.donations_count), ' ' + (p.donor.donations_count === 1 ? T('donation') : T('donations'))),
        h('span', null, h('b', null, RD.n(p.liters, 2)), ' ' + T('L given')),
        h('span', null, h('b', null, p.lives), T('lives you can help')),
        h('span', null, h('b', null, p.donor.points), T('points') + (d.rank ? ' \u00B7 ' + T('Rank') + ' ' + d.rank + '/' + d.donors_total : ''))));
      root.appendChild(h('div', {style: {height: '18px'}}));
      var left = h('div', {class: 'stack'}), right = h('div', {class: 'stack'});
      left.appendChild(K.card(T('Blood needed right now'), h('div', null, h('div', {class: 'needs'}, d.needs.map(function (n) {
        return h('div', {class: 'need ' + n.state + (n.blood_type === p.donor.blood_type ? ' mine' : '')}, h('b', null, n.blood_type), h('small', null, RD.stateOf(n.state)));
      })), h('p', {class: 'muted', style: {marginTop: '10px'}}, d.your_need && d.your_need.state !== 'ok' ? T('Your type is running') + ' ' + RD.stateOf(d.your_need.state).toLowerCase() + '. ' + T('Thank you for coming in.') : T('Your type is in good supply. Every donation still helps.')))));
      left.appendChild(K.card(T('Next appointment'), p.appointments.filter(function (a) { return a.status === 'booked' && a.day >= K.today(); }).length ? h('div', {class: 'list'}, p.appointments.filter(function (a) { return a.status === 'booked' && a.day >= K.today(); }).slice(0, 2).map(function (a) {
        return h('a', {class: 'item', href: '#/d/appointments'}, h('div', {class: 'grow'}, h('b', null, RD.day(a.day) + ' \u00B7 ' + a.slot), h('small', null, (a.drive || a.center) + ' \u00B7 ' + RD.compName(a.kind))), a.rapid_pass ? K.badge('RapidPass', 'ok') : K.badge(T('Answer RapidPass'), 'warn'));
      })) : RD.empty('calendar', T('Nothing booked'), T('Pick a time that suits you.')), h('a', {class: 'btn soft sm', href: '#/d/book'}, T('Book'))));
      left.appendChild(K.card(T('Blood drives near you'), d.drives.length ? h('div', {class: 'list'}, d.drives.slice(0, 3).map(function (v) { return h('a', {class: 'item', href: '#/d/drives'}, K.icon('pin', 20), h('div', {class: 'grow'}, h('b', null, v.name), h('small', null, RD.day(v.day) + ' \u00B7 ' + v.start_hour + ':00-' + v.end_hour + ':00 \u00B7 ' + v.city)), K.badge(v.booked + '/' + v.capacity, 'info')); })) : RD.empty('pin', T('No drives planned'), '')));
      right.appendChild(K.card(T('Announcements'), h('div', {class: 'list'}, d.campaigns.slice(0, 4).map(function (c) { return h('div', {class: 'item'}, K.icon('megaphone', 20), h('div', {class: 'grow'}, h('b', null, c.title), h('small', null, c.body)), c.blood_type ? RD.bt(c.blood_type) : null); }))));
      var notes = d.notifications.slice(0, 5);
      right.appendChild(K.card(T('Notifications'), notes.length ? h('div', {class: 'list'}, notes.map(function (n) { return h('a', {class: 'item', href: n.link || '#/d/home', style: n.seen ? {opacity: .75} : null}, h('div', {class: 'grow'}, h('b', null, T(n.text)), h('small', null, RD.stamp(n.at)))); })) : RD.empty('bell', T('All caught up'), ''),
        notes.length ? K.btn(T('Mark all as read'), 'ghost sm', function () { RD.get('notifications/seen').then(function () { RD.loadWhoD(); K.refresh(); }); }) : null));
      if (p.next_badge) right.appendChild(K.card(T('Next badge'), h('div', null, h('b', null, p.next_badge.badge), h('p', {class: 'muted'}, (p.next_badge.at - p.donor.donations_count) + ' ' + T('more donation(s) to go')), h('div', {class: 'bar-row', style: {gridTemplateColumns: '1fr'}}, h('div', {class: 'track'}, h('i', {style: {width: Math.min(100, 100 * p.donor.donations_count / p.next_badge.at) + '%', background: 'var(--accent)'}}))))));
      root.appendChild(h('div', {class: 'grid cols-main'}, left, right));
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- book */
  RD.D.book = function (root) {
    var st = {kind: 'whole', center: 0, day: K.today(), slot: '', drive: 0, step: 1};
    var dest = RD.arg(2);
    if (dest && dest.indexOf('drive-') === 0) { st.drive = parseInt(dest.slice(6), 10); st.step = 3; }
    root.appendChild(RD.title(T('Book a donation'), T('Choose what you give, where, and when.')));
    Promise.all([RD.lookups(), RD.get('me')]).then(function (r) {
      var L = r[0], me = r[1];
      if (!st.drive) st.center = L.centers[0].id;
      var drv = st.drive ? L.drives.filter(function (x) { return x.id === st.drive; })[0] : null;
      if (drv) st.day = drv.day;
      var e = me.eligibility;
      var stepsBox = h('div', {class: 'wizard-steps'});
      var body = h('div', {class: 'wizard-body'});
      var side = h('aside', {class: 'wizard-summary'});
      var labels = [T('What you give'), T('Where'), T('When')];
      var centerSel = null;

      function where() {
        if (drv) return drv.name;
        var c = L.centers.filter(function (x) { return x.id === st.center; })[0];
        return c ? RD.T(c.name) + ' (' + RD.T(c.city) + ')' : T('Not chosen');
      }
      function summaryRow(label, value) {
        return h('div', {class: 'sumline'}, h('small', null, label), h('b', null, value));
      }
      function goStep(n) { st.step = n; render(); window.scrollTo(0, 0); }

      function stepWhat() {
        var kinds = RD.chips([['whole', T('Whole blood')], ['platelets', T('Platelets')], ['plasma', T('Plasma')]], st.kind, function (v) { st.kind = v; render(); });
        return K.card(T('What would you like to give?'), h('div', {class: 'stack'}, kinds,
          h('small', {class: 'muted'}, T('Whole blood every 56 days, plasma every 28 days, platelets every 7 days.'))));
      }
      function stepWhere() {
        if (drv) {
          return K.card(T('Where?'), h('div', {class: 'item'}, K.icon('pin', 20), h('div', {class: 'grow'}, h('b', null, drv.name), h('small', null, drv.address + ' \u00B7 ' + RD.day(drv.day))), K.btn(T('Change'), 'ghost sm', function () { RD.go('d/book'); })));
        }
        centerSel = K.select(L.centers.map(function (c) { return [c.id, RD.T(c.name) + ' (' + RD.T(c.city) + ')']; }), st.center, {onchange: function () { st.center = parseInt(centerSel.value, 10); st.slot = ''; render(); }});
        return K.card(T('Where would you like to donate?'), K.field(T('Donation centre'), centerSel));
      }
      function stepWhen() {
        var slotsBox = h('div', {class: 'slots'}), daysBox = h('div', {class: 'days'});
        function loadSlots() {
          K.clear(slotsBox); slotsBox.appendChild(h('p', {class: 'muted'}, '...'));
          RD.get('slots', {day: st.day, center_id: st.center, drive_id: st.drive}).then(function (list) {
            K.clear(slotsBox);
            if (!list.length) slotsBox.appendChild(h('p', {class: 'muted'}, T('No times are offered that day.')));
            list.forEach(function (s) {
              var b = h('button', {type: 'button', class: 'slot' + (s.slot === st.slot ? ' on' : ''), disabled: s.past || !s.free, onclick: function () { st.slot = s.slot; K.$$('.slot', slotsBox).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); render(); }}, s.slot, h('small', null, s.past ? T('Passed') : s.free ? (s.booked || 0) + ' ' + T('booked') + ' \u00B7 ' + s.free + ' ' + T('free') : T('Full')));
              slotsBox.appendChild(b);
            });
          }).catch(K.fail);
        }
        for (var i = 0; i < 14; i++) (function (iso) {
          var dt = new Date(iso + 'T00:00:00');
          daysBox.appendChild(h('button', {type: 'button', class: 'daybtn' + (iso === st.day ? ' on' : ''), onclick: function () { st.day = iso; st.slot = ''; render(); }}, h('small', null, dt.toLocaleDateString(K.locale(), {weekday: 'short'})), h('b', null, dt.getDate()), h('small', null, dt.toLocaleDateString(K.locale(), {month: 'short'}))));
        })(K.addDays(K.today(), i));
        loadSlots();
        return K.card(T('When can you come?'), h('div', {class: 'stack'}, daysBox, slotsBox));
      }
      function render() {
        K.clear(stepsBox); K.clear(body); K.clear(side);
        labels.forEach(function (name, i) {
          var n = i + 1, done = st.step > n;
          stepsBox.appendChild(h('button', {class: 'wstep' + (st.step === n ? ' on' : '') + (done ? ' done' : ''), type: 'button', onclick: function () { if (n < st.step) goStep(n); }},
            h('span', {class: 'n'}, done ? '\u2713' : String(n)), h('span', null, name)));
        });
        body.appendChild(st.step === 1 ? stepWhat() : st.step === 2 ? stepWhere() : stepWhen());
        var actions = h('div', {class: 'stack'});
        if (st.step > 1) actions.appendChild(K.btn(T('Back'), 'ghost', function () { goStep(st.step - 1); }));
        if (st.step < 3) actions.appendChild(K.btn(T('Continue'), 'primary', function () { goStep(st.step + 1); }, 'chevr'));
        if (st.step === 3) {
          var btn = K.btn(T('Confirm appointment'), 'primary', function () {
            if (!st.slot) return K.toast(T('Choose a time first.'), 'error');
            btn.disabled = true;
            RD.post('book', {day: st.day, slot: st.slot, kind: st.kind, center_id: st.center, drive_id: st.drive}).then(function (a) {
              K.toast(T('Booked. Now answer the RapidPass questions.')); RD.go('d/appointments/rapid-' + (a.id || ''));
            }).catch(function (er) { btn.disabled = false; K.fail(er); });
          }, 'check');
          actions.appendChild(btn);
          actions.appendChild(h('small', {class: 'muted'}, T('This is a demonstration booking: no real appointment is made and no blood is collected.')));
        }
        side.appendChild(K.card(T('Your appointment'), h('div', {class: 'stack'},
          summaryRow(T('Donation'), RD.compName(st.kind)),
          summaryRow(T('Where'), where()),
          summaryRow(T('When'), st.slot ? RD.day(st.day) + ' \u00B7 ' + st.slot : T('Not chosen yet')),
          actions)));
        if (!e.ok) side.appendChild(h('div', {class: 'alert bad'}, K.icon('alert', 18), e.reasons[0] || T('Not eligible right now')));
        side.appendChild(K.card(T('Before you come'), h('div', {class: 'list'},
          h('div', {class: 'item'}, K.icon('drop', 18), h('div', {class: 'grow'}, T('Drink plenty of water and eat a normal meal.'))),
          h('div', {class: 'item'}, K.icon('clipboard', 18), h('div', {class: 'grow'}, T('Answer the RapidPass questions online to skip the paperwork.'))),
          h('div', {class: 'item'}, K.icon('user', 18), h('div', {class: 'grow'}, T('Bring an ID. A short health check comes first.'))))));
      }
      root.appendChild(h('div', {class: 'wizard-grid'}, h('div', {class: 'stack'}, stepsBox, body), side));
      render();
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- visits + RapidPass */
  function qr(code) {
    var s = 0; for (var i = 0; i < code.length; i++) s = (s * 31 + code.charCodeAt(i)) >>> 0;
    var box = h('div', {class: 'qr'});
    for (var j = 0; j < 121; j++) { s = (s * 1103515245 + 12345) >>> 0; var corner = (j % 11 < 3 && Math.floor(j / 11) < 3) || (j % 11 > 7 && Math.floor(j / 11) < 3) || (j % 11 < 3 && Math.floor(j / 11) > 7); box.appendChild(h('i', {class: corner || (s >> 16) % 2 ? '' : 'w'})); }
    return box;
  }
  function rapidModal(a) {
    RD.get('questions').then(function (qs) {
      var ans = {}; qs.forEach(function (q) { ans[q.key] = !q.good; });
      var rows = qs.map(function (q) {
        var yes = h('button', {type: 'button', class: q.good ? 'on' : ''}, T('Yes')), no = h('button', {type: 'button', class: q.good ? '' : 'on no'}, T('No'));
        function set(v) { ans[q.key] = v; yes.className = v ? (q.good ? 'on no' : 'on') : ''; no.className = v ? '' : (q.good ? 'on' : 'on no'); }
        yes.onclick = function () { set(true); }; no.onclick = function () { set(false); };
        ans[q.key] = q.good; yes.className = q.good ? 'on no' : ''; no.className = q.good ? '' : 'on no';
        return h('div', {class: 'qrow'}, h('div', {class: 'grow'}, T(q.text)), h('div', {class: 'yn'}, yes, no));
      });
      var m = K.modal('RapidPass', h('div', null, h('p', {class: 'muted'}, T('Answer honestly. It keeps you and the patient safe.')), rows), [K.btn(T('Later'), 'ghost', function () { m.close(); }), K.btn(T('Submit'), 'primary', function () {
        RD.post('rapidpass', {id: a.id, answers: ans}).then(function (r) { m.close(); if (r.passed) K.toast(T('RapidPass ready. See you soon.')); else K.toast(T('We cannot take your donation now.') + ' ' + r.flags[0], 'error'); K.refresh(); RD.loadWhoD(); }).catch(K.fail);
      })], {wide: true});
    }).catch(K.fail);
  }
  function passModal(a) {
    var body = h('div', {class: 'pass'}, h('b', null, 'RapidPass'), h('div', {class: 'code'}, a.code), qr(a.code), h('b', null, RD.day(a.day) + ' \u00B7 ' + a.slot), h('div', null, h('small', null, a.drive || a.center)), h('small', {style: {display: 'block', marginTop: '8px'}}, T('Demonstration booking, not a real appointment.')));
    var m = K.modal('RapidPass', body, [K.btn(T('Close'), 'primary', function () { m.close(); })]);
  }
  RD.D.appointments = function (root) {
    root.appendChild(RD.title(T('My visits'), T('Upcoming and past appointments.'), h('a', {class: 'btn primary', href: '#/d/book'}, K.icon('plus', 16), T('Book'))));
    RD.get('appointments', {donor_id: RD.donor(), staff: 1}).then(function (list) {
      var today = K.today(); var up = list.filter(function (a) { return a.status === 'booked' && a.day >= today; }).sort(function (a, b) { return (a.day + a.slot) < (b.day + b.slot) ? -1 : 1; }), past = list.filter(function (a) { return a.status !== 'booked' || a.day < today; }).reverse();
      root.appendChild(K.card(T('Upcoming'), up.length ? h('div', {class: 'queue'}, up.map(function (a) {
        return h('div', {class: 'qcard s-booked'}, h('div', {class: 'time'}, a.slot), h('div', {class: 'grow'}, h('b', null, RD.dayLong(a.day)), h('small', {class: 'muted', style: {display: 'block'}}, (a.drive || a.center) + ' \u00B7 ' + RD.compName(a.kind))),
          a.rapid_pass ? K.btn('RapidPass', 'soft sm', function () { passModal(a); }, 'check') : K.btn(T('Answer RapidPass'), 'primary sm', function () { rapidModal(a); }),
          K.btn(T('Cancel'), 'ghost sm', function () { K.confirm(T('Cancel appointment'), T('Free the slot for another donor?'), T('Cancel appointment'), function () { RD.post('appointment/cancel', {id: a.id}).then(function () { RD.done(T('Appointment cancelled')); }).catch(K.fail); }, true); }));
      })) : RD.empty('calendar', T('Nothing booked'), T('Pick a time that suits you.'))));
      root.appendChild(h('div', {style: {height: '16px'}}));
      root.appendChild(K.card(T('History'), K.table({pageSize: 10, rows: past, empty: T('No past visits'), cols: [
        {key: 'day', label: T('Day'), render: function (r) { return RD.day(r.day) + ' ' + r.slot; }}, {key: 'center', label: T('Where'), render: function (r) { return r.drive || r.center; }},
        {key: 'kind', label: T('Type'), render: function (r) { return RD.compName(r.kind); }}, {key: 'status', label: T('Status'), render: function (r) { return RD.stateBadge(r.status); }}]})));
      var arg = RD.arg(2);
      if (arg.indexOf('rapid-') === 0) { var ap = up.filter(function (x) { return String(x.id) === arg.slice(6); })[0] || up[0]; history.replaceState(null, '', '#/d/appointments'); if (ap) rapidModal(ap); }
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- journey */
  RD.D.journey = function (root) {
    root.appendChild(RD.title(T('Blood Journey'), T('Follow every donation from your arm to a patient.')));
    RD.get('me').then(function (p) {
      var hist = p.history;
      if (!hist.length) { root.appendChild(K.card(null, RD.empty('drop', T('No donations yet'), T('After your first donation you can follow it here.')))); return; }
      var stack = h('div', {class: 'stack'});
      hist.forEach(function (x) {
        var tl = h('div');
        var card = K.card(RD.dmy(x.at) + ' \u00B7 ' + RD.compName(x.kind), h('div', null, tracker(x.journey), h('div', {class: 'row between'}, h('small', {class: 'muted'}, RD.T(x.center) + ' \u00B7 ' + x.volume_ml + ' ml \u00B7 ' + x.code), K.btn(T('Details'), 'ghost sm', function () {
          if (tl.firstChild) { K.clear(tl); return; }
          RD.get('journey', {id: x.id}).then(function (j) {
            tl.appendChild(h('div', {class: 'timeline'}, j.events.map(function (ev) { return h('div', {class: 'ev'}, h('small', null, RD.stamp(ev.at)), h('div', null, h('b', null, T(ev.event)), h('small', null, ev.detail))); })));
            if (window.I18N) I18N.apply();
          }).catch(K.fail);
        })), tl), x.status === 'discarded' ? RD.stateBadge('discarded') : null);
        stack.appendChild(card);
      });
      root.appendChild(stack);
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- health */
  RD.D.health = function (root) {
    root.appendChild(RD.title(T('My health'), T('The mini health screening before every donation.')));
    RD.get('me').then(function (p) {
      var v = p.vitals.slice().reverse(), last = p.vitals[0];
      if (!last) { root.appendChild(K.card(null, RD.empty('heart', T('No screenings yet'), T('Your vitals appear after your first visit.')))); return; }
      root.appendChild(h('div', {class: 'tiles'},
        h('div', {class: 'tile'}, h('small', null, T('Hemoglobin')), h('b', null, last.hemoglobin + ' g/dL'), h('em', null, T('Needs') + ' ' + (p.donor.sex === 'F' ? '12.5' : '13.0') + '+')),
        h('div', {class: 'tile'}, h('small', null, T('Blood pressure')), h('b', null, last.systolic + '/' + last.diastolic), h('em', null, 'mmHg')),
        h('div', {class: 'tile'}, h('small', null, T('Pulse')), h('b', null, last.pulse), h('em', null, 'bpm')),
        h('div', {class: 'tile'}, h('small', null, T('Temperature')), h('b', {class: 'ltr-code'}, last.temp_c + ' \u00B0C'), h('em', null, last.passed ? T('Passed') : T('Deferred'))),
        h('div', {class: 'tile'}, h('small', null, T('Weight')), h('b', null, last.weight_kg + ' kg'), h('em', null, RD.dmy(last.at)))));
      root.appendChild(h('div', {style: {height: '18px'}}));
      root.appendChild(h('div', {class: 'grid cols-2'},
        K.card(T('Hemoglobin over time'), v.length > 1 ? K.line(v.map(function (x) { return {label: RD.dmy(x.at), value: x.hemoglobin}; })) : h('p', {class: 'muted'}, T('Needs two visits'))),
        K.card(T('Resting pulse'), v.length > 1 ? K.line(v.map(function (x) { return {label: RD.dmy(x.at), value: x.pulse}; })) : h('p', {class: 'muted'}, T('Needs two visits')))));
      root.appendChild(h('div', {style: {height: '18px'}}));
      root.appendChild(K.card(T('Screening history'), K.table({pageSize: 8, rows: p.vitals, cols: [
        {key: 'at', label: T('Day'), render: function (r) { return RD.stamp(r.at); }}, {key: 'hemoglobin', label: 'Hb'}, {key: 'bp', label: T('BP'), render: function (r) { return r.systolic + '/' + r.diastolic; }}, {key: 'pulse', label: T('Pulse')}, {key: 'temp_c', label: '\u00B0C'},
        {key: 'passed', label: T('Result'), render: function (r) { return r.passed ? K.badge(T('Passed'), 'ok') : K.badge(r.reason || T('Deferred'), 'bad'); }}]})));
      if (p.deferrals && p.deferrals.length) root.appendChild(h('div', {style: {marginTop: '18px'}}, K.card(T('Deferrals'), h('div', {class: 'list'}, p.deferrals.map(function (d) { return h('div', {class: 'item'}, h('div', {class: 'grow'}, h('b', null, d.reason), h('small', null, RD.dmy(d.start_date || d.at) + (d.until ? ' - ' + RD.dmy(d.until) : ''))), d.active ? K.badge(T('Active'), 'bad') : K.badge(T('Ended'), '')); })))));
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- badges */
  RD.D.badges = function (root) {
    root.appendChild(RD.title(T('Badges'), T('Earned for every milestone of giving.')));
    RD.get('me').then(function (p) {
      var have = {}; p.badges.forEach(function (b) { have[b.badge] = b; });
      root.appendChild(h('div', {class: 'badges'}, Object.keys(BADGE_INFO).map(function (n) {
        var inf = BADGE_INFO[n], got = have[n];
        return h('div', {class: 'medal' + (got ? '' : ' locked'), style: {'--mc': inf[1]}}, h('div', {class: 'disc'}, K.icon(inf[0], 30)), h('b', null, T(n)), h('small', null, got ? T('Earned') + ' ' + RD.dmy(got.earned_at) : inf[2] + ' ' + T('donation(s)')));
      })));
      root.appendChild(h('div', {style: {height: '18px'}}));
      root.appendChild(K.card(T('Your totals'), h('div', {class: 'tiles'}, h('div', {class: 'tile'}, h('small', null, T('Donations')), h('b', null, p.donor.donations_count)), h('div', {class: 'tile'}, h('small', null, T('Points')), h('b', null, p.donor.points)), h('div', {class: 'tile'}, h('small', null, T('Lives you can help')), h('b', null, p.lives)))));
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- drives */
  RD.D.drives = function (root) {
    root.appendChild(RD.title(T('Blood drives'), T('Pop-up collection events near you.')));
    RD.get('drives', {when: 'upcoming'}).then(function (list) {
      var up = list.filter(function (x) { return x.status === 'scheduled' && x.day >= K.today(); });
      root.appendChild(up.length ? h('div', {class: 'grid cols-2'}, up.map(function (v) {
        var pct = K.pct(v.booked, v.capacity);
        return K.card(v.name, h('div', {class: 'stack'}, h('div', {class: 'item'}, K.icon('pin', 18), h('div', {class: 'grow'}, h('b', null, v.host || v.city), h('small', null, v.address + ', ' + v.city))), h('div', {class: 'row between'}, h('b', null, RD.dayLong(v.day)), h('span', null, v.start_hour + ':00 - ' + v.end_hour + ':00')),
          h('div', {class: 'bar-row', style: {gridTemplateColumns: '1fr auto'}}, h('div', {class: 'track'}, h('i', {style: {width: pct + '%', background: 'var(--accent)'}})), h('b', null, v.booked + '/' + v.capacity)), h('a', {class: 'btn primary', href: '#/d/book/drive-' + v.id}, T('Book at this drive'))));
      })) : K.card(null, RD.empty('pin', T('No drives planned'), '')));
    }).catch(K.fail);
  };
})();
