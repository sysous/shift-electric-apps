/*
  위젯 데이터 안전망 — MainActivity 가 앱이 앞으로 나올 때마다 이 스크립트를 웹뷰에 넣어 실행한다.

  왜 필요한가:
  앱을 업데이트하면 서비스 워커(sw.js) 캐시 때문에 첫 실행에서 예전 index.html 이 한 번 열릴 수 있다.
  그 화면에는 위젯으로 값을 보내는 코드가 없어서 위젯이 비어 보인다.
  이 스크립트는 화면(HTML)과 무관하게 localStorage 만 읽어서 같은 값을 네이티브로 보내므로,
  어떤 화면이 떠 있든 위젯이 채워진다. (index.html 의 widgetPayload() 와 같은 내용)

  계산은 index.html 의 widgetPayload() 와 같게 맞춘다 — 위젯과 앱 숫자가 어긋나면 안 된다.
*/
(function () {
  'use strict';
  try {
    var C = window.Capacitor;
    if (!C || typeof C.isNativePlatform !== 'function' || !C.isNativePlatform()) return;

    var K = 'pm.';
    function pad(n) { return n < 10 ? '0' + n : '' + n; }
    var now = new Date();
    var today = now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());
    var WD = ['일', '월', '화', '수', '목', '금', '토'];
    var dateLabel = (now.getMonth() + 1) + '월 ' + now.getDate() + '일 ' + WD[now.getDay()];

    function getJSON(k, def) {
      try {
        var raw = localStorage.getItem(K + k);
        if (raw == null) return def;
        var v = JSON.parse(raw);
        return v == null ? def : v;
      } catch (e) { return def; }
    }

    var events = '';
    var dday = '';
    var cached = getJSON('widgetPayload', null);
    if (cached && cached.today === today) {
      events = cached.event || '';
      dday = cached.dday || '';
      if (cached.dateLabel) dateLabel = cached.dateLabel;
    }
    if (!dday) {
      if (today < '2027-01-01') {
        var d0 = new Date(today + 'T12:00:00'), d1 = new Date('2027-01-01T12:00:00');
        dday = '2027년 새해까지 D-' + Math.round((d1 - d0) / 86400000);
      } else if (today <= '2027-12-31') {
        var s = new Date('2027-01-01T12:00:00'), t = new Date(today + 'T12:00:00');
        dday = '2027년 · ' + (Math.round((t - s) / 86400000) + 1) + '일째 / 365일';
      } else dday = '2027 사역 다이어리';
    }

    var todosRaw = getJSON('todos', []);
    var open = [];
    if (Array.isArray(todosRaw)) {
      for (var i = 0; i < todosRaw.length && open.length < 60; i++) {
        var x = todosRaw[i];
        if (!x || typeof x !== 'object' || x.done) continue;
        var txt = String(x.text || '').trim();
        if (!txt) continue;
        open.push({
          text: txt,
          cat: String(x.cat || '행정'),
          imp: !!x.imp,
          due: /^\d{4}-\d{2}-\d{2}$/.test(x.due || '') ? x.due : ''
        });
      }
    }

    /* 다가오는 심방 (후속 방문일 기준, 가장 가까운 한 건) */
    var visitsRaw = getJSON('visits', []);
    var nextName = '', nextType = '', nextDate = '', nextDday = '', visitCount = 0;
    if (Array.isArray(visitsRaw)) {
      var ups = [];
      for (var v = 0; v < visitsRaw.length; v++) {
        var vv = visitsRaw[v];
        if (!vv || typeof vv !== 'object' || vv.followDone) continue;
        if (!/^\d{4}-\d{2}-\d{2}$/.test(vv.followUp || '')) continue;
        if (!String(vv.name || '').trim()) continue;
        ups.push(vv);
      }
      ups.sort(function (a, b) { return a.followUp < b.followUp ? -1 : a.followUp > b.followUp ? 1 : 0; });
      visitCount = ups.length;
      if (ups.length) {
        var pick = ups[0];
        for (var u = 0; u < ups.length; u++) { if (ups[u].followUp >= today) { pick = ups[u]; break; } }
        nextName = String(pick.name || '').trim();
        nextType = String(pick.type || '');
        nextDate = pick.followUp;
        var diff = Math.round((new Date(nextDate + 'T12:00:00') - new Date(today + 'T12:00:00')) / 86400000);
        nextDday = diff === 0 ? '오늘' : (diff > 0 ? 'D-' + diff : 'D+' + (-diff));
      }
    }

    var prayersRaw = getJSON('prayers', []);
    var openP = 0, ansP = 0;
    if (Array.isArray(prayersRaw)) {
      for (var p = 0; p < prayersRaw.length; p++) {
        var pr = prayersRaw[p];
        if (!pr || typeof pr !== 'object' || !String(pr.text || '').trim()) continue;
        if (pr.answered) ansP++; else openP++;
      }
    }

    var disciplesRaw = getJSON('disciples', []);
    var growthActive = 0;
    if (Array.isArray(disciplesRaw)) {
      for (var d = 0; d < disciplesRaw.length; d++) {
        var dd = disciplesRaw[d];
        if (!dd || typeof dd !== 'object' || !String(dd.name || '').trim()) continue;
        var steps = Array.isArray(dd.steps) ? dd.steps : [];
        var total = Math.max(1, Math.min(20, parseInt(dd.total || 8, 10) || 8));
        var done = 0;
        for (var si = 0; si < steps.length && si < total; si++) { if (steps[si] && steps[si].done) done++; }
        if (done < total) growthActive++;
      }
    }

    var groupsRaw = getJSON('groups', []);
    var cellName = '', cellMeet = '', cellMembers = 0;
    if (Array.isArray(groupsRaw) && groupsRaw.length) {
      var g0 = groupsRaw[0];
      if (g0 && typeof g0 === 'object' && String(g0.name || '').trim()) {
        cellName = String(g0.name).trim();
        cellMeet = String(g0.meet || '');
        cellMembers = Array.isArray(g0.members) ? g0.members.length : 0;
      }
    }

    var payload = JSON.stringify({
      v: 1,
      ts: new Date().toISOString(),
      today: today,
      dateLabel: dateLabel,
      event: events,
      dday: dday,
      todos: open,
      todoOpen: open.length,
      todayTodoOpen: open.filter(function (t) { return !t.due || t.due === today; }).length,
      visitName: nextName, visitType: nextType, visitDate: nextDate, visitDday: nextDday, visitCount: visitCount,
      prayerOpen: openP, prayerAnswered: ansP, growthActive: growthActive,
      cellName: cellName, cellMeet: cellMeet, cellMembers: cellMembers
    });

    try { localStorage.setItem(K + 'widgetPayload', payload); } catch (e) {}

    if (C.Plugins && C.Plugins.MinistryBridge && typeof C.Plugins.MinistryBridge.syncWidget === 'function') {
      var r = C.Plugins.MinistryBridge.syncWidget({ payload: payload });
      if (r && typeof r.catch === 'function') r.catch(function () {});
    } else if (typeof C.nativePromise === 'function') {
      C.nativePromise('MinistryBridge', 'syncWidget', { payload: payload }).catch(function () {});
    }
  } catch (e) {
    /* 위젯 동기화 실패는 앱 동작에 영향을 주지 않는다 */
  }
})();
