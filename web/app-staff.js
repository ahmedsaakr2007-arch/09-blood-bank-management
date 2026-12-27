/* RedDrop web app, part 3: the blood bank console (dashboard, today and check-in, donors, donor file). */
(function () {
  'use strict';
  var h = K.h, RD = window.RD, T = function (t) { return RD.T(t); };

  /* ---------------------------------------------------------- dashboard */
  RD.S.dashboard = function (root) {
    RD.get('dashboard').then(function (d) {
      var t = d.today, st = d.stock;
      root.appendChild(RD.title(T('Blood bank dashboard'), RD.dayLong(K.today()), h('div', {class: 'row'}, h('a', {class: 'btn primary', href: '#/s/queue'}, K.icon('clipboard', 16), T('Open today')), h('a', {class: 'btn ghost', href: '#/s/requests'}, K.icon('hospital', 16), T('Requests')))));
      var att = [];
      st.alerts.slice(0, 4).forEach(function (a) {
        att.push(h('div', {class: 'attrow'}, h('span', {class: 'atico bad'}, K.icon('alert', 18)), RD.bt(a),
          h('div', {class: 'grow'}, h('b', null, T('Red cell stock is critical')), h('small', null, a + ' ' + T('needs donors now'))),
          K.btn(T('Start a campaign'), 'ghost sm', function () { RD.go('s/campaigns'); })));
      });
      d.fridge_alerts.forEach(function (f) {
        att.push(h('div', {class: 'attrow'}, h('span', {class: 'atico bad'}, K.icon('snow', 18)),
          h('div', {class: 'grow'}, h('b', null, RD.T(f.name) + ' ' + T('is out of range')), h('small', {class: 'ltr-code'}, f.last ? f.last.temp_c + ' \u00B0C' : '')),
          K.btn(T('Open cold chain'), 'ghost sm', function () { RD.go('s/fridges'); })));
      });
      d.emergency.forEach(function (r) {
        att.push(h('div', {class: 'attrow'}, h('span', {class: 'atico bad'}, K.icon('hospital', 18)),
          h('div', {class: 'grow'}, h('b', null, T('Emergency request') + ' ' + r.code), h('small', null, RD.T(r.hospital) + ' \u00B7 ' + RD.compName(r.component) + ' \u00B7 ' + r.units_needed + ' ' + T('units'))),
          K.btn(T('Open request'), 'ghost sm', function () { RD.go('s/requests/' + r.id); })));
      });
      root.appendChild(K.card(T('Needs attention'), att.length ? h('div', {class: 'attlist'}, att) : h('p', {class: 'muted'}, T('Nothing needs attention right now.'))));
      function strip(label, value, note) { return h('div', {class: 'kitem'}, h('small', null, label), h('b', null, value), note ? h('em', null, note) : null); }
      root.appendChild(h('div', {class: 'kpi-strip'},
        strip(T('Appointments today'), t.appointments, t.checked_in + ' ' + T('checked in')),
        strip(T('Donated today'), t.donated, t.deferred + ' ' + T('deferred')),
        strip(T('Units available'), st.totals.available, st.totals.reserved + ' ' + T('reserved')),
        strip(T('In quarantine'), st.totals.quarantine, d.pending_tests + ' ' + T('bags awaiting tests')),
        strip(T('Expiring in 7 days'), st.totals.expiring, ''),
        strip(T('Open requests'), d.pending_requests, d.emergency.length + ' ' + T('emergency'))));
      var tiles = d.stock.types.map(function (x) {
        return h('div', {class: 'need ' + x.state}, h('b', null, x.blood_type), h('small', null, x.rbc + ' ' + T('RBC')), h('small', null, RD.stateOf(x.state)));
      });
      var left = h('div', {class: 'stack'}), right = h('div', {class: 'stack'});
      left.appendChild(K.card(T('Red cell stock by type'), h('div', {class: 'needs'}, tiles), h('a', {class: 'btn soft sm', href: '#/s/stock'}, T('Open stock'))));
      left.appendChild(K.card(T('Donations, last 14 days'), K.bars(d.donations_14d.map(function (x) { return {label: x.day.slice(8), value: x.n, color: 'var(--accent)'}; }))));
      left.appendChild(K.card(T('Hospital requests'), K.table({pageSize: 6, rows: d.recent_requests, onRow: function (r) { RD.go('s/requests/' + r.id); }, cols: [
        {key: 'code', label: T('Request')}, {key: 'hospital', label: T('Hospital')}, {key: 'patient_type', label: T('Type'), render: function (r) { return RD.bt(r.patient_type); }}, {key: 'component', label: T('Component'), render: function (r) { return RD.comp(r.component) ; }},
        {key: 'units_needed', label: T('Units')}, {key: 'urgency', label: T('Urgency'), render: function (r) { return RD.urgency(r.urgency); }}, {key: 'status', label: T('Status'), render: function (r) { return RD.stateBadge(r.status); }}]})));
      right.appendChild(K.card(T('Registered donors'), h('div', {class: 'stack'}, h('div', {class: 'sumrow'}, h('span', null, T('Donors on file')), h('b', null, d.donors_total)), h('div', {class: 'sumrow'}, h('span', null, T('Eligible to donate now')), h('div', {style: {textAlign: 'end'}}, h('b', {style: {display: 'block'}}, d.eligible_now), h('small', {class: 'muted', style: {fontSize: '14px'}}, d.eligible_whole + ' ' + T('for whole blood')))),
        K.donut(d.donors_by_type.map(function (x, i) { return {label: x.blood_type, value: x.n, color: ['#C8102E', '#E5A100', '#0077A8', '#5E9A3E', '#8A0A1F', '#6F767D', '#9E4EC6', '#2A7F8E'][i % 8]}; }), {center: d.donors_total}),
        K.legend(d.donors_by_type.map(function (x, i) { return {label: x.blood_type, value: x.n, color: ['#C8102E', '#E5A100', '#0077A8', '#5E9A3E', '#8A0A1F', '#6F767D', '#9E4EC6', '#2A7F8E'][i % 8]}; })))));
      right.appendChild(K.card(T('Upcoming blood drives'), d.drives.length ? h('div', {class: 'list'}, d.drives.slice(0, 4).map(function (v) { return h('a', {class: 'item', href: '#/s/drives'}, K.icon('pin', 18), h('div', {class: 'grow'}, h('b', null, v.name), h('small', null, RD.day(v.day) + ' \u00B7 ' + v.city)), K.badge(v.booked + '/' + v.capacity, 'info')); })) : h('p', {class: 'muted'}, T('No drives planned')) ));
      root.appendChild(h('div', {class: 'grid cols-main'}, left, right));
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- vitals + collection */
  function screenModal(a) {
    var f = {hb: K.input({type: 'number', step: '0.1', value: a.sex === 'F' ? '13.6' : '14.4'}), sys: K.input({type: 'number', value: 118}), dia: K.input({type: 'number', value: 76}), pulse: K.input({type: 'number', value: 72}), temp: K.input({type: 'number', step: '0.1', value: 36.7}), wt: K.input({type: 'number', step: '0.1', value: 72})};
    var m = K.modal(T('Health screening') + ' \u00B7 ' + a.name, h('div', {class: 'form-grid'}, K.field(T('Hemoglobin (g/dL)'), f.hb, T('Needs 12.5 (F) / 13.0 (M)')), K.field(T('Systolic'), f.sys), K.field(T('Diastolic'), f.dia, '50-100'), K.field(T('Pulse (bpm)'), f.pulse, '50-100'), K.field(T('Temperature (\u00B0C)'), f.temp, T('Up to 37.5')), K.field(T('Weight (kg)'), f.wt, T('At least 50'))),
      [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Record screening'), 'primary', function () {
        RD.post('screen', {id: a.id, hemoglobin: parseFloat(f.hb.value), systolic: parseInt(f.sys.value, 10), diastolic: parseInt(f.dia.value, 10), pulse: parseInt(f.pulse.value, 10), temp_c: parseFloat(f.temp.value), weight_kg: parseFloat(f.wt.value)}).then(function (r) {
          m.close(); if (r.passed) K.toast(T('Passed. Ready to collect.')); else K.toast(T('Deferred') + ': ' + r.problems[0], 'error'); K.refresh();
        }).catch(K.fail);
      })], {wide: true});
  }
  function collectModal(a) {
    var vol = K.select([[450, '450 ml'], [500, '500 ml'], [350, '350 ml']], a.kind === 'whole' ? 450 : 350), rea = K.select([['', T('No reaction')], ['Dizziness', T('Dizziness')], ['Bruising', T('Bruising')], ['Fainting', T('Fainting')]], '');
    var m = K.modal(T('Collect donation') + ' \u00B7 ' + a.name, h('div', {class: 'stack'}, h('p', {class: 'muted'}, RD.compName(a.kind) + ' \u00B7 ' + a.blood_type), K.field(T('Volume'), vol), K.field(T('Reaction'), rea)),
      [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Finish donation'), 'primary', function () {
        RD.post('collect', {id: a.id, volume_ml: parseInt(vol.value, 10), reaction: rea.value}).then(function (r) { m.close(); K.toast(T('Collected. Bag') + ' ' + (r.code || '') + ' ' + T('sent to the lab.')); K.refresh(); RD.loadWhoS(); }).catch(K.fail);
      })]);
  }
  function deferModal(donorId, name) {
    var why = K.input({value: ''}), until = K.input({type: 'date', value: K.addDays(K.today(), 30)}), perm = K.input({type: 'checkbox'});
    var m = K.modal(T('Defer donor') + ' \u00B7 ' + name, h('div', {class: 'stack'}, K.field(T('Reason'), why), K.field(T('Until'), until), h('label', {class: 'row'}, perm, T('Permanent deferral'))),
      [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Defer'), 'danger', function () { RD.post('donor/defer', {id: donorId, reason: why.value || 'Medical reason', until: until.value, permanent: perm.checked}).then(function () { m.close(); RD.done(T('Donor deferred')); }).catch(K.fail); })]);
  }
  RD.deferModal = deferModal;

  /* ---------------------------------------------------------- today and check-in */
  RD.S.queue = function (root) {
    var st = {day: K.today(), status: ''};
    var box = h('div');
    function load() {
      K.loading(box);
      RD.get('appointments', {day: st.day, status: st.status}).then(function (list) {
        K.clear(box);
        var open = list.filter(function (a) { return a.status === 'booked' || a.status === 'checked_in'; }).length;
        box.appendChild(h('div', {class: 'kpis'}, RD.kpi(T('Appointments'), list.length, '', '#0077A8'), RD.kpi(T('Waiting'), open, '', '#B7791F'), RD.kpi(T('Completed'), list.filter(function (a) { return a.status === 'completed'; }).length, '', '#5E9A3E'), RD.kpi(T('Deferred'), list.filter(function (a) { return a.status === 'deferred'; }).length, '', '#C8102E')));
        if (!list.length) { box.appendChild(K.card(null, RD.empty('calendar', T('No appointments this day'), ''))); return; }
        box.appendChild(h('div', {class: 'queue'}, list.map(function (a) {
          var actions = [];
          if (a.status === 'booked') actions.push(K.btn(T('Screen'), 'primary sm', function () { a.sex = a.sex || 'M'; screenModal(a); }, 'heart'), K.btn(T('Cancel'), 'ghost sm', function () { RD.post('appointment/staffcancel', {id: a.id}).then(function () { RD.done(T('Appointment cancelled')); }).catch(K.fail); }));
          if (a.status === 'checked_in') actions.push(K.btn(T('Collect'), 'primary sm', function () { collectModal(a); }, 'drop'));
          return h('div', {class: 'qcard s-' + a.status}, h('div', {class: 'time'}, a.slot), K.avatar(a.name, 36), h('div', {class: 'grow'}, h('a', {href: '#/s/donors/' + a.donor_id}, h('b', null, a.name)), h('small', {class: 'muted', style: {display: 'block'}}, a.donor_code + ' \u00B7 ' + (a.drive || a.center) + ' \u00B7 ' + RD.compName(a.kind))),
            RD.bt(a.blood_type), a.rapid_pass ? K.badge('RapidPass', 'ok') : K.badge(T('No RapidPass'), ''), RD.stateBadge(a.status), h('div', {class: 'row'}, actions));
        })));
        if (window.I18N) I18N.apply();
      }).catch(K.fail);
    }
    var day = K.input({type: 'date', value: st.day, onchange: function () { st.day = day.value; load(); }});
    root.appendChild(RD.title(T('Today and check-in'), T('Screen donors, then collect the donation.'), h('div', {class: 'row'}, K.btn(T('Walk-in booking'), 'primary', function () { walkIn(); }, 'plus'))));
    root.appendChild(h('div', {class: 'row', style: {marginBottom: '14px'}}, day, RD.chips([['', T('All')], ['booked', T('Booked')], ['checked_in', T('Checked in')], ['completed', T('Completed')], ['deferred', T('Deferred')]], '', function (v) { st.status = v; load(); })));
    root.appendChild(box); load();
    function walkIn() {
      Promise.all([RD.lookups(), RD.get('donors')]).then(function (r) {
        var L = r[0], dn = K.select(r[1].map(function (x) { return [x.id, x.name + ' (' + x.blood_type + ')']; }), r[1][0] && r[1][0].id), ce = K.select(L.centers.map(function (c) { return [c.id, c.name]; }), L.centers[0].id), kind = K.select([['whole', T('Whole blood')], ['platelets', T('Platelets')], ['plasma', T('Plasma')]], 'whole'), slot = K.input({type: 'time', value: new Date().toTimeString().slice(0, 5)});
        var m = K.modal(T('Walk-in booking'), h('div', {class: 'form-grid'}, K.field(T('Donor'), dn), K.field(T('Centre'), ce), K.field(T('Type'), kind), K.field(T('Time'), slot)), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Book'), 'primary', function () {
          RD.post('appointment/book', {donor_id: parseInt(dn.value, 10), day: K.today(), slot: slot.value, kind: kind.value, center_id: parseInt(ce.value, 10)}).then(function () { m.close(); RD.done(T('Booked')); }).catch(K.fail);
        })]);
      }).catch(K.fail);
    }
  };

  /* ---------------------------------------------------------- donors */
  RD.donorForm = function (d, done) {
    d = d || {sex: 'M', blood_type: 'O+', weight_kg: 70, city: 'Cairo', consent: 1};
    var f = {name: K.input({value: d.name || ''}), email: K.input({type: 'email', value: d.email || ''}), phone: K.input({type: 'tel', value: d.phone || ''}), birth: K.input({type: 'date', value: d.birth_date || '1998-01-01'}), sex: K.select([['M', T('Male')], ['F', T('Female')]], d.sex), wt: K.input({type: 'number', step: '0.1', value: d.weight_kg}), bt: RD.pickType(d.blood_type), city: K.input({value: d.city || ''}), notes: K.input({value: d.notes || ''})};
    var m = K.modal(d.id ? T('Edit donor') : T('Register donor'), h('div', {class: 'form-grid'}, K.field(T('Full name'), f.name), K.field(T('Email'), f.email), K.field(T('Phone'), f.phone), K.field(T('Birth date'), f.birth), K.field(T('Sex on record'), f.sex), K.field(T('Weight (kg)'), f.wt), K.field(T('Blood type'), f.bt), K.field(T('City'), f.city), K.field(T('Notes'), f.notes)),
      [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Save'), 'primary', function () {
        RD.post('donor/save', {id: d.id || 0, name: f.name.value, email: f.email.value, phone: f.phone.value, birth_date: f.birth.value, sex: f.sex.value, weight_kg: parseFloat(f.wt.value), blood_type: f.bt.value, city: f.city.value, notes: f.notes.value, consent: 1}).then(function (r) { m.close(); K.toast(T('Saved')); done(r); }).catch(K.fail);
      })], {wide: true});
  };
  RD.S.donors = function (root) {
    var id = RD.arg(2); if (id) return donorFile(root, parseInt(id, 10));
    var st = {q: '', bt: '', status: '', city: ''}, box = h('div');
    function load() {
      RD.get('donors', {q: st.q, blood_type: st.bt, status: st.status, city: st.city}).then(function (list) {
        K.clear(box);
        box.appendChild(K.card(null, K.table({pageSize: 12, rows: list, onRow: function (r) { RD.go('s/donors/' + r.id); }, empty: T('No donors match'), cols: [
          {key: 'name', label: T('Donor'), render: function (r) { return h('span', {class: 'row'}, K.avatar(r.name, 28), h('span', null, h('b', null, r.name), h('small', {class: 'muted', style: {display: 'block'}}, r.code))); }},
          {key: 'blood_type', label: T('Type'), render: function (r) { return RD.bt(r.blood_type); }}, {key: 'city', label: T('City')}, {key: 'age', label: T('Age')}, {key: 'donations_count', label: T('Donations')},
          {key: 'last_donation', label: T('Last'), render: function (r) { return r.last_donation ? RD.dmy(r.last_donation) : '-'; }},
          {key: 'eligible', label: T('Status'), render: function (r) { return r.permanent_deferral ? K.badge(T('Deferred for life'), 'bad') : r.deferred_until && r.deferred_until >= K.today() ? K.badge(T('Deferred'), 'bad') : r.eligible ? K.badge(T('Eligible'), 'ok') : K.badge(T('Eligible from') + ' ' + RD.dmy(r.next_date || K.today()), 'warn'); }}]})));
        if (window.I18N) I18N.apply();
      }).catch(K.fail);
    }
    var q = K.input({type: 'search', 'aria-label': T('Search donors by name, code or phone'), placeholder: T('Search name, code or phone'), oninput: function () { st.q = q.value; clearTimeout(RD._t); RD._t = setTimeout(load, 250); }});
    root.appendChild(RD.title(T('Donors'), T('Everyone registered with the blood bank.'), K.btn(T('Register donor'), 'primary', function () { RD.donorForm(null, function (r) { RD.go('s/donors/' + r); }); }, 'plus')));
    var city = K.input({type: 'search', 'aria-label': T('Filter donors by city'), placeholder: T('City'), oninput: function () { st.city = city.value; clearTimeout(RD._t2); RD._t2 = setTimeout(load, 250); }});
    root.appendChild(h('div', {class: 'row', style: {marginBottom: '14px'}}, q, city, K.select([['', T('All types')]].concat(RD.TYPES.map(function (t) { return [t, t]; })), '', {'aria-label': T('Filter by blood type'), onchange: function (e) { st.bt = e.target.value; load(); }}), K.select([['', T('Any status')], ['eligible', T('Eligible')], ['deferred', T('Deferred')]], '', {'aria-label': T('Filter by status'), onchange: function (e) { st.status = e.target.value; load(); }})));
    root.appendChild(box); load();
  };
  function donorFile(root, id) {
    RD.get('donor', {id: id}).then(function (p) {
      var d = p.donor, e = p.eligibility, hold = d.permanent_deferral || (d.deferred_until && d.deferred_until >= K.today());
      root.appendChild(RD.title(d.name, d.code + ' \u00B7 ' + RD.T(d.city) + ' \u00B7 ' + e.age + ' ' + T('years'), h('div', {class: 'row'}, h('a', {class: 'btn ghost', href: '#/s/donors'}, T('All donors')), K.btn(T('Edit'), 'ghost', function () { RD.donorForm(d, function () { K.refresh(); }); }, 'edit'),
        hold ? K.btn(T('Lift deferral'), 'primary', function () { RD.post('donor/lift', {id: id}).then(function () { RD.done(T('Deferral lifted')); }).catch(K.fail); }) : K.btn(T('Defer'), 'danger', function () { deferModal(id, d.name); }))));
      root.appendChild(h('div', {class: 'kpis'}, h('div', {class: 'kpi'}, h('small', null, T('Blood type')), RD.bt(d.blood_type, true)), RD.kpi(T('Donations'), d.donations_count, d.last_donation ? T('Last') + ' ' + RD.dmy(d.last_donation) : '', '#C8102E'), RD.kpi(T('Weight'), d.weight_kg + ' kg', '', '#0077A8'), RD.kpi(T('Points'), d.points, p.badges.length + ' ' + T('badges'), '#B7791F'),
        RD.kpi(T('Eligibility'), hold ? T('Deferred') : e.ok ? T('Eligible') : T('Waiting'), hold ? (d.deferral_reason || '') : e.next_date ? T('Next') + ' ' + RD.dmy(e.next_date) : '', hold ? '#C8102E' : '#5E9A3E')));
      if (!e.ok && e.reasons.length) root.appendChild(h('div', {class: 'alert warn'}, K.icon('alert', 18), e.reasons[0]));
      root.appendChild(h('div', {class: 'grid cols-2'},
        K.card(T('Donation history'), K.table({pageSize: 6, rows: p.history, empty: T('No donations yet'), cols: [{key: 'at', label: T('Day'), render: function (r) { return h('span', {style: {whiteSpace: 'nowrap'}}, RD.dmy(r.at)); }}, {key: 'kind', label: T('Type'), render: function (r) { return RD.comp(r.kind); }}, {key: 'volume_ml', label: 'ml'}, {key: 'code', label: T('Bag')}, {key: 'status', label: T('Status'), render: function (r) { return RD.stateBadge(r.status); }}]})),
        K.card(T('Screenings'), K.table({pageSize: 6, rows: p.vitals, empty: T('No screenings yet'), cols: [{key: 'at', label: T('Day'), render: function (r) { return h('span', {style: {whiteSpace: 'nowrap'}}, RD.dmy(r.at)); }}, {key: 'hemoglobin', label: 'Hb'}, {key: 'bp', label: 'BP', render: function (r) { return r.systolic + '/' + r.diastolic; }}, {key: 'pulse', label: T('Pulse')}, {key: 'passed', label: T('Result'), render: function (r) { return r.passed ? K.badge(T('Passed'), 'ok') : K.badge(T('Deferred'), 'bad'); }}]}))));
      root.appendChild(h('div', {style: {height: '18px'}}));
      root.appendChild(h('div', {class: 'grid cols-2'},
        K.card(T('Contact'), h('div', {class: 'stack'}, h('div', {class: 'sumrow'}, h('span', null, T('Email')), h('b', null, d.email)), h('div', {class: 'sumrow'}, h('span', null, T('Phone')), h('b', null, d.phone)), h('div', {class: 'sumrow'}, h('span', null, T('Joined')), h('b', null, RD.dmy(d.joined))), d.notes ? h('p', {class: 'muted'}, d.notes) : null)),
        K.card(T('Appointments'), p.appointments.length ? h('div', {class: 'list'}, p.appointments.slice(0, 5).map(function (a) { return h('div', {class: 'item'}, h('div', {class: 'grow'}, h('b', null, RD.day(a.day) + ' ' + a.slot), h('small', null, a.drive || a.center)), RD.stateBadge(a.status)); })) : h('p', {class: 'muted'}, T('No appointments'))),
        p.deferrals && p.deferrals.length ? K.card(T('Deferral history'), h('div', {class: 'list'}, p.deferrals.map(function (x) { return h('div', {class: 'item'}, h('div', {class: 'grow'}, h('b', null, x.reason), h('small', null, RD.dmy(x.start_date || x.at) + (x.until ? ' - ' + RD.dmy(x.until) : ''))), x.active ? K.badge(T('Active'), 'bad') : K.badge(T('Ended'), '')); }))) : null));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  }
})();
