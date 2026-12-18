/* RedDrop web app, part 5: blood drives, campaigns, reports, activity and settings. */
(function () {
  'use strict';
  var h = K.h, RD = window.RD, T = function (t) { return RD.T(t); };
  var PAL = ['#C8102E', '#0077A8', '#5E9A3E', '#B7791F', '#8A0A1F', '#6F767D', '#9E4EC6', '#2A7F8E'];

  /* ---------------------------------------------------------- drives */
  RD.S.drives = function (root) {
    root.appendChild(RD.title(T('Blood drives'), T('Pop-up collection events with their own beds and goal.'), K.btn(T('Plan a drive'), 'primary', function () { driveForm(null); }, 'plus')));
    RD.get('drives').then(function (list) {
      root.appendChild(K.card(null, K.table({pageSize: 10, rows: list, empty: T('No drives'), cols: [
        {key: 'name', label: T('Drive'), render: function (v) { return h('span', null, h('b', null, v.name), h('small', {class: 'muted', style: {display: 'block'}}, v.host + ' \u00B7 ' + v.city)); }},
        {key: 'day', label: T('Day'), render: function (v) { return RD.day(v.day) + ' ' + v.start_hour + ':00-' + v.end_hour + ':00'; }}, {key: 'beds', label: T('Beds')},
        {key: 'booked', label: T('Booked'), render: function (v) { return v.booked + ' / ' + v.capacity; }}, {key: 'collected', label: T('Collected'), render: function (v) { return v.collected + ' / ' + v.goal; }},
        {key: 'status', label: T('Status'), render: function (v) { return RD.stateBadge(v.status); }},
        {key: 'go', label: '', noSort: true, render: function (v) { return v.status === 'scheduled' ? h('span', {class: 'row'}, K.btn(T('Edit'), 'ghost sm', function () { driveForm(v); }), K.btn(T('Cancel'), 'ghost sm', function () { K.confirm(T('Cancel drive'), T('Booked donors will be told.'), T('Cancel drive'), function () { RD.post('drive/cancel', {id: v.id}).then(function () { RD.done(T('Drive cancelled')); }).catch(K.fail); }, true); })) : ''; }}]})));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };
  function driveForm(v) {
    RD.lookups().then(function (L) {
      v = v || {day: K.addDays(K.today(), 7), start_hour: 9, end_hour: 15, beds: 5, goal: 50, center_id: L.centers[0].id};
      var f = {name: K.input({value: v.name || ''}), host: K.input({value: v.host || ''}), city: K.input({value: v.city || ''}), address: K.input({value: v.address || ''}), day: K.input({type: 'date', value: v.day}), s: K.input({type: 'number', value: v.start_hour}), e: K.input({type: 'number', value: v.end_hour}), beds: K.input({type: 'number', value: v.beds}), goal: K.input({type: 'number', value: v.goal}), c: K.select(L.centers.map(function (c) { return [c.id, c.name]; }), v.center_id)};
      var m = K.modal(v.id ? T('Edit drive') : T('Plan a drive'), h('div', {class: 'form-grid'}, K.field(T('Name'), f.name), K.field(T('Host'), f.host), K.field(T('City'), f.city), K.field(T('Address'), f.address), K.field(T('Day'), f.day), K.field(T('Opens (hour)'), f.s), K.field(T('Closes (hour)'), f.e), K.field(T('Beds'), f.beds), K.field(T('Goal (donors)'), f.goal), K.field(T('Supported by'), f.c)), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Save'), 'primary', function () {
        RD.post('drive/save', {id: v.id || 0, name: f.name.value, host: f.host.value, city: f.city.value, address: f.address.value, day: f.day.value, start_hour: parseInt(f.s.value, 10), end_hour: parseInt(f.e.value, 10), beds: parseInt(f.beds.value, 10), goal: parseInt(f.goal.value, 10), center_id: parseInt(f.c.value, 10)}).then(function () { m.close(); RD.done(T('Drive saved')); }).catch(K.fail);
      })], {wide: true});
    });
  }

  /* ---------------------------------------------------------- campaigns */
  RD.S.campaigns = function (root) {
    root.appendChild(RD.title(T('Campaigns'), T('Call donors by blood type when stock runs low.'), K.btn(T('New campaign'), 'primary', function () { campaignForm(); }, 'megaphone')));
    Promise.all([RD.get('campaigns'), RD.get('stock')]).then(function (r) {
      var low = r[1].types.filter(function (x) { return x.state !== 'ok'; });
      if (low.length) root.appendChild(h('div', {class: 'alert warn'}, K.icon('alert', 18), T('Needs donors') + ': ' + low.map(function (x) { return '\u2066' + x.blood_type + '\u2069'; }).join(', ')));
      root.appendChild(h('div', {class: 'list'}, r[0].map(function (c) { return h('div', {class: 'item'}, K.icon('megaphone', 22), h('div', {class: 'grow'}, h('b', null, c.title), h('small', null, c.body + ' \u00B7 ' + RD.stamp(c.posted_at))), c.blood_type ? RD.bt(c.blood_type) : K.badge(T('Everyone'), 'info')); })));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };
  function campaignForm() {
    var t = K.input({value: ''}), b = K.input({value: ''}), bt = K.select([['', T('Everyone')]].concat(RD.TYPES.map(function (x) { return [x, x]; })), '');
    var m = K.modal(T('New campaign'), h('div', {class: 'stack'}, K.field(T('Title'), t), K.field(T('Message'), b), K.field(T('Blood type'), bt, T('Matching donors get a notification'))), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Send'), 'primary', function () {
      RD.post('campaign/post', {title: t.value, body: b.value, blood_type: bt.value}).then(function () { m.close(); RD.done(T('Campaign posted')); }).catch(K.fail);
    })]);
  }

  /* ---------------------------------------------------------- reports */
  RD.S.reports = function (root) {
    var st = {start: K.addDays(K.today(), -29), end: K.today()}, box = h('div');
    function load() {
      RD.get('reports', st).then(function (r) {
        K.clear(box);
        var t = r.totals;
        box.appendChild(h('div', {class: 'kpis'}, RD.kpi(T('Donations'), t.donations, '', '#C8102E'), RD.kpi(T('Litres collected'), RD.n(t.liters, 1), '', '#0077A8'), RD.kpi(T('New donors'), t.new_donors, '', '#5E9A3E'), RD.kpi(T('Deferral rate'), t.deferral_rate + '%', '', '#B7791F'), RD.kpi(T('Wastage'), t.wastage + '%', T('Expired or discarded units'), '#8A0A1F'), RD.kpi(T('Requests'), t.requests, '', '#6F767D')));
        box.appendChild(h('div', {class: 'grid cols-2'},
          K.card(T('Donations per day'), K.line(r.daily.map(function (x) { return {label: x.day.slice(5), value: x.n}; }))),
          K.card(T('By blood type'), h('div', null, K.donut(r.by_type.map(function (x, i) { return {label: x.name, value: x.n, color: PAL[i % 8]}; }), {center: t.donations}), K.legend(r.by_type.map(function (x, i) { return {label: x.name, value: x.n, color: PAL[i % 8]}; })))),
          K.card(T('By centre'), RD.barRows(r.by_center.map(function (x) { return {label: x.name, value: x.n}; }))),
          K.card(T('By donation type'), RD.barRows(r.by_kind.map(function (x, i) { return {label: RD.compName(x.name), value: x.n, color: PAL[i]}; }))),
          K.card(T('Why donors were deferred'), r.deferrals.length ? RD.barRows(r.deferrals.map(function (x) { return {label: x.name, value: x.n, color: '#B7791F'}; })) : h('p', {class: 'muted'}, T('None'))),
          K.card(T('Unit outcomes'), RD.barRows(r.units.map(function (x, i) { return {label: RD.T(x.name), value: x.n, color: PAL[i % 8]}; }))),
          K.card(T('Hospitals served'), K.table({rows: r.hospitals, pageSize: 6, cols: [{key: 'name', label: T('Hospital')}, {key: 'requests', label: T('Requests')}, {key: 'units', label: T('Units')}]})),
          K.card(T('Top donors'), K.table({rows: r.top_donors, pageSize: 6, cols: [{key: 'name', label: T('Donor')}, {key: 'blood_type', label: T('Type'), render: function (x) { return RD.bt(x.blood_type); }}, {key: 'n', label: T('Donations')}]}))));
        if (window.I18N) I18N.apply();
      }).catch(K.fail);
    }
    var s = K.input({type: 'date', value: st.start, onchange: function () { st.start = s.value; load(); }}), e = K.input({type: 'date', value: st.end, onchange: function () { st.end = e.value; load(); }});
    root.appendChild(RD.title(T('Reports'), T('Collection, testing, stock and hospital supply.'), h('div', {class: 'row no-print'}, K.btn(T('Print'), 'ghost', function () { window.print(); }, 'print'))));
    root.appendChild(h('div', {class: 'row', style: {marginBottom: '14px'}}, K.field(T('From'), s), K.field(T('To'), e)));
    root.appendChild(box); load();
  };

  /* ---------------------------------------------------------- activity */
  RD.S.activity = function (root) {
    root.appendChild(RD.title(T('Activity'), T('Who did what, newest first.')));
    RD.get('activity').then(function (list) {
      root.appendChild(K.card(null, K.table({pageSize: 15, rows: list, cols: [{key: 'at', label: T('When'), render: function (r) { return RD.stamp(r.at); }}, {key: 'actor', label: T('Who')}, {key: 'action', label: T('Action'), render: function (r) { return T(r.action); }}, {key: 'detail', label: T('Detail')}]})));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- settings */
  RD.S.settings = function (root) {
    root.appendChild(RD.title(T('Settings'), T('Stock levels, donation rules and staff.')));
    Promise.all([RD.get('settings'), RD.get('staff')]).then(function (r) {
      var s = r[0], R = s.rules;
      root.appendChild(h('div', {class: 'grid cols-2'},
        K.card(T('Stock levels'), K.table({rows: s.levels, pageSize: 8, cols: [{key: 'blood_type', label: T('Type'), render: function (x) { return RD.bt(x.blood_type); }}, {key: 'target', label: T('Target')}, {key: 'critical', label: T('Critical')},
          {key: 'go', label: '', noSort: true, render: function (x) { return K.btn(T('Edit'), 'ghost sm', function () { levelForm(x); }); }}]})),
        K.card(T('Donation rules'), h('div', {class: 'stack'},
          h('div', {class: 'sumrow'}, h('span', null, T('Age')), h('b', null, R.min_age + ' - ' + R.max_age)), h('div', {class: 'sumrow'}, h('span', null, T('Minimum weight')), h('b', null, R.min_weight + ' kg')),
          h('div', {class: 'sumrow'}, h('span', null, T('Whole blood every')), h('b', null, R.whole_days + ' ' + T('days'))), h('div', {class: 'sumrow'}, h('span', null, T('Plasma every')), h('b', null, R.plasma_days + ' ' + T('days'))), h('div', {class: 'sumrow'}, h('span', null, T('Platelets every')), h('b', null, R.platelet_days + ' ' + T('days'))),
          h('div', {class: 'sumrow'}, h('span', null, T('Hemoglobin')), h('b', null, R.hb_f + ' (F) / ' + R.hb_m + ' (M)')), h('div', {class: 'sumrow'}, h('span', null, T('Shelf life')), h('b', null, R.shelf.RBC + ' / ' + R.shelf.PLATELETS + ' / ' + R.shelf.PLASMA + ' ' + T('days'))), h('div', {class: 'sumrow'}, h('span', null, T('Cold chain alarm')), h('b', null, R.cold_chain_min + ' min')))),
        K.card(T('Staff'), h('div', {class: 'list'}, r[1].map(function (x) { return h('div', {class: 'item'}, K.avatar(x.name, 32), h('div', {class: 'grow'}, h('b', null, x.name), h('small', null, T(x.role) + ' \u00B7 ' + x.center)), x.active ? K.badge(T('Active'), 'ok') : K.badge(T('Inactive'), '')); })))));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };
  function levelForm(x) {
    var t = K.input({type: 'number', value: x.target}), c = K.input({type: 'number', value: x.critical});
    var m = K.modal(T('Stock levels') + ' ' + x.blood_type, h('div', {class: 'form-grid'}, K.field(T('Target'), t), K.field(T('Critical'), c, T('Must be below the target'))), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Save'), 'primary', function () {
      RD.post('level/save', {blood_type: x.blood_type, target: parseInt(t.value, 10), critical: parseInt(c.value, 10)}).then(function () { m.close(); RD.done(T('Saved')); }).catch(K.fail);
    })]);
  }
})();
