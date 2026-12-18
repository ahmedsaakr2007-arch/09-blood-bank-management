/* RedDrop web app, part 4: lab testing, inventory, stock levels, hospital requests and the cold chain. */
(function () {
  'use strict';
  var h = K.h, RD = window.RD, T = function (t) { return RD.T(t); };
  var TESTS = ['HIV', 'HBV', 'HCV', 'Syphilis', 'Malaria'];
  function dleft(u) { return u.days_left === undefined ? '' : u.days_left < 0 ? T('Expired') : u.days_left + ' ' + T('days'); }

  /* ---------------------------------------------------------- lab testing */
  RD.S.tests = function (root) {
    root.appendChild(RD.title(T('Lab testing'), T('Every bag is tested before its units are released.')));
    RD.get('tests/pending').then(function (list) {
      if (!list.length) { root.appendChild(K.card(null, RD.empty('flask', T('Nothing waiting'), T('All collected bags are tested.')))); return; }
      root.appendChild(h('div', {class: 'alert info'}, K.icon('flask', 18), list.length + ' ' + T('bags are waiting in quarantine.')));
      root.appendChild(K.card(null, K.table({pageSize: 12, rows: list, cols: [
        {key: 'code', label: T('Bag')}, {key: 'donor', label: T('Donor')}, {key: 'blood_type', label: T('Type'), render: function (r) { return RD.bt(r.blood_type); }}, {key: 'kind', label: T('Donation'), render: function (r) { return RD.comp(r.kind); }},
        {key: 'at', label: T('Collected'), render: function (r) { return RD.stamp(r.at); }}, {key: 'center', label: T('Centre')}, {key: 'units', label: T('Units')},
        {key: 'go', label: '', noSort: true, render: function (r) { return K.btn(T('Enter results'), 'primary sm', function () { testModal(r); }, 'flask'); }}]})));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };
  function testModal(r) {
    var sels = {};
    var rows = TESTS.map(function (t) { sels[t] = K.select([['negative', T('Negative')], ['reactive', T('Reactive')]], 'negative'); return h('div', {class: 'qrow'}, h('div', {class: 'grow'}, t), sels[t]); });
    var m = K.modal(T('Test results') + ' \u00B7 ' + r.code, h('div', null, h('p', {class: 'muted'}, r.donor + ' \u00B7 ' + '\u2066' + r.blood_type + '\u2069'), rows, h('p', {class: 'muted', style: {marginTop: '10px'}}, T('A reactive result discards every unit of this bag and defers the donor for life.'))), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Save and release'), 'primary', function () {
      var res = {}; TESTS.forEach(function (t) { res[t] = sels[t].value; });
      RD.post('tests/record', {id: r.id, results: res}).then(function (x) { m.close(); if (x.cleared) K.toast(T('Cleared. Units are now in stock.')); else K.toast(T('Reactive result. Units discarded.'), 'error'); K.refresh(); RD.loadWhoS(); }).catch(K.fail);
    })]);
  }

  /* ---------------------------------------------------------- inventory */
  RD.S.inventory = function (root) {
    var st = {component: '', blood_type: '', status: 'available', q: ''}, box = h('div');
    function load() {
      RD.get('units', st).then(function (list) {
        K.clear(box);
        box.appendChild(K.card(null, K.table({pageSize: 14, rows: list, empty: T('No units match'), cols: [
          {key: 'code', label: T('Unit')}, {key: 'component', label: T('Component'), render: function (r) { return RD.comp(r.component); }}, {key: 'blood_type', label: T('Type'), render: function (r) { return RD.bt(r.blood_type); }}, {key: 'volume_ml', label: 'ml'},
          {key: 'expires_at', label: T('Expires'), render: function (r) { return RD.dmy(r.expires_at) + ' (' + dleft(r) + ')'; }}, {key: 'fridge', label: T('Storage')}, {key: 'center', label: T('Centre')}, {key: 'status', label: T('Status'), render: function (r) { return RD.stateBadge(r.status); }},
          {key: 'go', label: '', noSort: true, render: function (r) {
            if (r.status === 'available' || r.status === 'quarantine') return h('span', {class: 'row'}, K.btn(T('Move'), 'ghost sm', function () { transferModal(r); }), K.btn(T('Discard'), 'ghost sm', function () { discardModal(r); }));
            if (r.status === 'reserved' || r.status === 'issued') return K.btn(T('Receive back'), 'ghost sm', function () { receiveModal(r); });
            return ''; }}]})));
        if (window.I18N) I18N.apply();
      }).catch(K.fail);
    }
    var q = K.input({type: 'search', placeholder: T('Unit code'), oninput: function () { st.q = q.value; clearTimeout(RD._t); RD._t = setTimeout(load, 250); }});
    root.appendChild(RD.title(T('Inventory'), T('Every unit with its expiry and storage.')));
    root.appendChild(h('div', {class: 'row', style: {marginBottom: '14px'}}, q,
      K.select([['', T('All components')], ['RBC', T('Red cells')], ['PLASMA', T('Plasma')], ['PLATELETS', T('Platelets')]], '', {onchange: function (e) { st.component = e.target.value; load(); }}),
      K.select([['', T('All types')]].concat(RD.TYPES.map(function (t) { return [t, t]; })), '', {onchange: function (e) { st.blood_type = e.target.value; load(); }}),
      K.select([['available', T('Available')], ['quarantine', T('Quarantine')], ['reserved', T('Reserved')], ['issued', T('Issued')], ['expired', T('Expired')], ['discarded', T('Discarded')], ['', T('Any status')]], 'available', {onchange: function (e) { st.status = e.target.value; load(); }})));
    root.appendChild(box); load();
  };
  function discardModal(u) {
    var why = K.select([['Damaged bag', T('Damaged bag')], ['Clotted', T('Clotted')], ['Lipemic', T('Lipemic plasma')], ['Temperature excursion', T('Temperature excursion')], ['Other', T('Other')]], 'Damaged bag');
    var m = K.modal(T('Discard unit') + ' ' + u.code, K.field(T('Reason'), why), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Discard'), 'danger', function () { RD.post('unit/discard', {id: u.id, reason: why.value}).then(function () { m.close(); RD.done(T('Unit discarded')); }).catch(K.fail); })]);
  }
  function receiveModal(u) {
    var why = K.select([['Returned from the ward', T('Returned from the ward')], ['Request cancelled', T('Request cancelled')], ['Wrong unit sent', T('Wrong unit sent')], ['Other', T('Other')]], 'Returned from the ward');
    var m = K.modal(T('Receive unit back') + ' ' + u.code, K.field(T('Reason'), why), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Receive'), 'primary', function () { RD.post('unit/receive', {id: u.id, reason: why.value}).then(function () { m.close(); RD.done(T('Unit is back in stock')); }).catch(K.fail); })]);
  }
  function issueModal(id) {
    var why = K.input({value: T('Routine request')});
    var m = K.modal(T('Issue units to the hospital'), K.field(T('Reason'), why), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Issue'), 'primary', function () { RD.post('request/issue', {id: id, reason: why.value}).then(function () { m.close(); RD.done(T('Issued. On the way.')); K.refresh(); }).catch(K.fail); })]);
  }
  function transferModal(u) {
    RD.lookups().then(function (L) {
      var to = K.select(L.centers.filter(function (c) { return c.id !== u.center_id; }).map(function (c) { return [c.id, c.name]; }), '');
      var m = K.modal(T('Transfer unit') + ' ' + u.code, K.field(T('Send to'), to), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Transfer'), 'primary', function () { RD.post('unit/transfer', {id: u.id, to_center: parseInt(to.value, 10)}).then(function () { m.close(); RD.done(T('Unit transferred')); }).catch(K.fail); })]);
    });
  }

  /* ---------------------------------------------------------- stock levels */
  RD.S.stock = function (root) {
    root.appendChild(RD.title(T('Stock levels'), T('Red cells, plasma and platelets by blood type, against the target level.')));
    RD.get('stock').then(function (s) {
      var tot = s.totals;
      root.appendChild(h('div', {class: 'kpis'}, RD.kpi(T('Available'), tot.available, '', '#5E9A3E'), RD.kpi(T('Quarantine'), tot.quarantine, '', '#B7791F'), RD.kpi(T('Reserved'), tot.reserved, '', '#0077A8'), RD.kpi(T('Expiring in 7 days'), tot.expiring, '', '#E5A100')));
      s.alerts.forEach(function (a) { root.appendChild(h('div', {class: 'alert bad'}, K.icon('alert', 18), RD.bt(a), T('Red cell stock is critical. Call donors.'))); });
      var rows = s.types.map(function (x) {
        var pct = Math.min(100, K.pct(x.rbc, x.target));
        return h('tr', {class: x.state}, h('td', {'data-label': T('Type')}, RD.bt(x.blood_type, true)), h('td', {'data-label': T('Red cells')}, h('b', {class: 'n'}, x.rbc), h('small', {class: 'muted'}, ' / ' + x.target)), h('td', {'data-label': T('vs target')}, h('div', {class: 'lvl'}, h('i', {style: {width: pct + '%'}}))),
          h('td', {'data-label': T('Plasma')}, h('b', {class: 'n'}, x.plasma)), h('td', {'data-label': T('Platelets')}, h('b', {class: 'n'}, x.platelets)), h('td', {'data-label': T('Quarantine')}, x.quarantine), h('td', {'data-label': T('Expiring')}, x.expiring), h('td', {'data-label': T('Status')}, K.badge(RD.stateOf(x.state), x.state === 'critical' ? 'bad' : x.state === 'low' ? 'warn' : 'ok')));
      });
      root.appendChild(h('div', {class: 'tbl-scroll'}, h('table', {class: 'matrix'}, h('thead', null, h('tr', null, [T('Type'), T('Red cells'), T('vs target'), T('Plasma'), T('Platelets'), T('Quarantine'), T('Expiring'), T('Status')].map(function (x) { return h('th', null, x); }))), h('tbody', null, rows))));
      root.appendChild(h('div', {style: {height: '18px'}}));
      root.appendChild(K.card(T('Red cells by type'), K.bars(s.types.map(function (x) { return {label: x.blood_type, value: x.rbc, color: RD.stockColor(x.state)}; }))));
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- requests */
  var FLOW = ['pending', 'approved', 'issued', 'delivered'];
  RD.S.requests = function (root) {
    var id = RD.arg(2); if (id) return requestFile(root, parseInt(id, 10));
    var st = {status: ''}, box = h('div');
    function load() {
      RD.get('requests', st).then(function (list) {
        K.clear(box);
        var order = {emergency: 0, urgent: 1, routine: 2};
        list.sort(function (a, b) { var oa = a.status === 'pending' ? 0 : 1, ob = b.status === 'pending' ? 0 : 1; return oa - ob || order[a.urgency] - order[b.urgency] || (a.requested_at < b.requested_at ? 1 : -1); });
        box.appendChild(K.card(null, K.table({pageSize: 12, rows: list, onRow: function (r) { RD.go('s/requests/' + r.id); }, empty: T('No requests'), cols: [
          {key: 'code', label: T('Request')}, {key: 'hospital', label: T('Hospital')}, {key: 'patient_type', label: T('Patient'), render: function (r) { return RD.bt(r.patient_type); }}, {key: 'component', label: T('Component'), render: function (r) { return RD.comp(r.component); }}, {key: 'units_needed', label: T('Units')},
          {key: 'urgency', label: T('Urgency'), render: function (r) { return RD.urgency(r.urgency); }}, {key: 'requested_at', label: T('Asked'), render: function (r) { return RD.stamp(r.requested_at); }}, {key: 'status', label: T('Status'), render: function (r) { return RD.stateBadge(r.status); }}]})));
        if (window.I18N) I18N.apply();
      }).catch(K.fail);
    }
    root.appendChild(RD.title(T('Hospital requests'), T('Approve, crossmatch, issue and deliver blood.'), K.btn(T('New request'), 'primary', function () { newRequest(); }, 'plus')));
    root.appendChild(h('div', {style: {marginBottom: '14px'}}, RD.chips([['', T('All')], ['pending', T('Pending')], ['approved', T('Approved')], ['issued', T('Issued')], ['delivered', T('Delivered')], ['rejected', T('Rejected')]], '', function (v) { st.status = v; load(); })));
    root.appendChild(box); load();
  };
  function newRequest() {
    RD.lookups().then(function (L) {
      var f = {hos: K.select(L.hospitals.map(function (x) { return [x.id, x.name]; }), ''), pat: K.input({value: 'PT-' + Math.floor(10000 + Math.random() * 89999)}), bt: RD.pickType('O+'), comp: K.select([['RBC', T('Red cells')], ['PLASMA', T('Plasma')], ['PLATELETS', T('Platelets')]], 'RBC'), n: K.input({type: 'number', value: 2, min: 1, max: 20}), urg: K.select([['routine', T('Routine')], ['urgent', T('Urgent')], ['emergency', T('Emergency')]], 'routine'), note: K.input({value: ''})};
      var m = K.modal(T('New blood request'), h('div', {class: 'form-grid'}, K.field(T('Hospital'), f.hos), K.field(T('Patient reference'), f.pat), K.field(T('Patient blood type'), f.bt), K.field(T('Component'), f.comp), K.field(T('Units'), f.n), K.field(T('Urgency'), f.urg), K.field(T('Note'), f.note)), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Send request'), 'primary', function () {
        RD.post('request/new', {hospital_id: parseInt(f.hos.value, 10), patient_ref: f.pat.value, patient_type: f.bt.value, component: f.comp.value, units_needed: parseInt(f.n.value, 10), urgency: f.urg.value, note: f.note.value}).then(function (r) { m.close(); K.toast(T('Request sent')); RD.go('s/requests/' + (r.id || r)); RD.loadWhoS(); }).catch(K.fail);
      })], {wide: true});
    });
  }
  function requestFile(root, id) {
    RD.get('request', {id: id}).then(function (d) {
      var r = d.request, idx = FLOW.indexOf(r.status), closed = r.status === 'rejected' || r.status === 'cancelled';
      function act(path, msg, body) { return function () { RD.post(path, Object.assign({id: id}, body || {})).then(function (x) { K.toast(msg); K.refresh(); RD.loadWhoS(); return x; }).catch(K.fail); }; }
      var buttons = [];
      if (r.status === 'pending') buttons.push(K.btn(T('Approve and reserve'), 'primary', act('request/approve', T('Approved. Units reserved (first to expire first).'))), K.btn(T('Reserve what we have'), 'ghost', act('request/approve', T('Partly reserved'), {partial: true})), K.btn(T('Reject'), 'danger', act('request/cancel', T('Request rejected'), {reject: true})));
      if (r.status === 'approved') buttons.push(r.component === 'RBC' ? K.btn(T('Crossmatch'), 'primary', act('request/crossmatch', T('Crossmatch recorded'))) : null, K.btn(T('Issue to hospital'), 'primary', function () { issueModal(id); }), K.btn(T('Cancel request'), 'ghost', act('request/cancel', T('Request cancelled'))));
      if (r.status === 'issued') buttons.push(K.btn(T('Mark delivered'), 'primary', act('request/deliver', T('Delivered. Thank you donors.')), 'truck'));
      root.appendChild(RD.title(r.code + ' \u00B7 ' + RD.T(r.hospital), RD.T(r.city) + ' \u00B7 ' + RD.stamp(r.requested_at), h('a', {class: 'btn ghost', href: '#/s/requests'}, T('All requests'))));
      if (!closed) root.appendChild(h('div', {class: 'flow'}, FLOW.map(function (s, i) { return h('span', {class: i < idx ? 'done' : i === idx ? 'on' : ''}, T({pending: 'Pending', approved: 'Approved', issued: 'Issued', delivered: 'Delivered'}[s])); })));
      else root.appendChild(h('div', {class: 'alert bad'}, K.icon('alert', 18), RD.stateBadge(r.status), ' ', r.note || ''));
      root.appendChild(h('div', {class: 'kpis'}, h('div', {class: 'kpi'}, h('small', null, T('Patient') + ' ' + r.patient_ref), RD.bt(r.patient_type, true)), RD.kpi(T('Component'), RD.compName(r.component), '', r.component === 'RBC' ? '#C8102E' : r.component === 'PLASMA' ? '#B7791F' : '#0077A8'), RD.kpi(T('Units needed'), r.units_needed, d.units.length + ' ' + T('reserved'), '#0077A8'), h('div', {class: 'kpi'}, h('small', null, T('Urgency')), RD.urgency(r.urgency), h('em', null, r.requested_by || ''))));
      if (buttons.length) root.appendChild(h('div', {class: 'row no-print', style: {marginBottom: '16px'}}, buttons.filter(Boolean)));
      var left = h('div', {class: 'stack'});
      if (d.units.length) left.appendChild(K.card(T('Reserved units'), K.table({rows: d.units, pageSize: 10, cols: [{key: 'code', label: T('Unit')}, {key: 'blood_type', label: T('Type'), render: function (u) { return RD.bt(u.blood_type); }}, {key: 'expires_at', label: T('Expires'), render: function (u) { return RD.dmy(u.expires_at); }}, {key: 'crossmatch', label: T('Crossmatch'), render: function (u) { return u.crossmatch ? K.badge(u.crossmatch === 'compatible' ? T('Compatible') : T('Incompatible'), u.crossmatch === 'compatible' ? 'ok' : 'bad') : K.badge(T('Not done'), ''); }}, {key: 'status', label: T('Status'), render: function (u) { return RD.stateBadge(u.status); }}]})));
      if (r.status === 'pending') left.appendChild(K.card(T('Compatible units, first to expire first'), d.candidates.length ? K.table({rows: d.candidates, pageSize: 8, cols: [{key: 'code', label: T('Unit')}, {key: 'blood_type', label: T('Type'), render: function (u) { return RD.bt(u.blood_type); }}, {key: 'expires_at', label: T('Expires'), render: function (u) { return RD.dmy(u.expires_at); }}, {key: 'center', label: T('Centre')}]}) : h('div', {class: 'alert bad'}, K.icon('alert', 18), T('No compatible unit in stock. Consider a campaign for this type.')), h('a', {class: 'btn soft sm', href: '#/s/campaigns'}, T('Call donors'))));
      if (r.note) left.appendChild(K.card(T('Note'), h('p', null, r.note)));
      root.appendChild(left);
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  }

  /* ---------------------------------------------------------- cold chain */
  RD.S.fridges = function (root) {
    root.appendChild(RD.title(T('Cold chain'), T('Red cells 1-6 \u00B0C, plasma -40 to -18 \u00B0C, platelets 20-24 \u00B0C. 30 minutes out of range discards the contents.')));
    RD.get('fridges').then(function (list) {
      root.appendChild(h('div', {class: 'fgrid'}, list.map(function (f) {
        var bad = f.status !== 'ok', last = f.last;
        return h('div', {class: 'fridge' + (bad ? ' bad' : '')}, h('div', {class: 'row between'}, h('b', null, f.name), RD.stateBadge(bad ? 'alarm' : 'ok')), h('small', null, RD.T(f.center) + ' \u00B7 ' + RD.compName(f.kind)),
          h('div', {class: 'temp ltr-code'}, last ? last.temp_c + ' \u00B0C' : '-'), h('small', null, T('Range') + ' ', h('span', {class: 'ltr-code'}, f.min_c + ' \u2013 ' + f.max_c + ' \u00B0C'), ' \u00B7 ' + f.units + ' ' + T('units')),
          f.history.length ? K.spark(f.history.map(function (x) { return x.temp_c; }), bad ? '#C8102E' : '#5E9A3E') : null,
          h('div', {class: 'row'}, K.btn(T('Log temperature'), 'ghost sm', function () { tempModal(f); }), bad ? K.btn(T('Reset'), 'ghost sm', function () { RD.post('fridge/reset', {id: f.id}).then(function () { RD.done(T('Fridge reset')); }).catch(K.fail); }) : null));
      })));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };
  function tempModal(f) {
    var t = K.input({type: 'number', step: '0.1', value: (f.min_c + f.max_c) / 2}), n = K.input({value: ''});
    var m = K.modal(T('Log temperature') + ' \u00B7 ' + f.name, h('div', {class: 'stack'}, K.field(T('Temperature (\u00B0C)'), t, T('Allowed') + ' ' + f.min_c + ' \u2013 ' + f.max_c), K.field(T('Note'), n)), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Save'), 'primary', function () {
      RD.post('fridge/temp', {id: f.id, temp_c: parseFloat(t.value), note: n.value}).then(function () { m.close(); RD.done(T('Logged')); RD.loadWhoS(); }).catch(K.fail);
    })]);
  }
})();
