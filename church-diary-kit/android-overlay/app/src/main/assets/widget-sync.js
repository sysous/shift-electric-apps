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

    var K = 'cd.';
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
        dday = '2027 D-' + Math.round((d1 - d0) / 86400000);
      } else if (today <= '2027-12-31') {
        var s = new Date('2027-01-01T12:00:00'), t = new Date(today + 'T12:00:00');
        dday = '2027 · ' + (Math.round((t - s) / 86400000) + 1) + '일째';
      } else dday = '2027 교회 다이어리';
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
          cat: String(x.cat || '일상'),
          imp: !!x.imp,
          date: /^\d{4}-\d{2}-\d{2}$/.test(x.date || '') ? x.date : ''
        });
      }
    }

    var qt = getJSON('qt.' + today, {}) || {};
    var read = getJSON('read', {}) || {};
    var readN = 0;
    if (read && typeof read === 'object') {
      Object.keys(read).forEach(function (k) {
        if (Array.isArray(read[k])) readN += read[k].length;
      });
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
      qtDay: today,
      qtPassage: String(qt.passage || '').trim(),
      qtMeditation: String(qt.meditation || '').trim().replace(/\s+/g, ' ').slice(0, 90),
      readPct: Math.round(readN / 1189 * 100),
      readCount: readN,
      readTotal: 1189
    });

    try { localStorage.setItem(K + 'widgetPayload', payload); } catch (e) {}

    if (C.Plugins && C.Plugins.ChurchDiaryBridge && typeof C.Plugins.ChurchDiaryBridge.syncWidget === 'function') {
      var r = C.Plugins.ChurchDiaryBridge.syncWidget({ payload: payload });
      if (r && typeof r.catch === 'function') r.catch(function () {});
    } else if (typeof C.nativePromise === 'function') {
      C.nativePromise('ChurchDiaryBridge', 'syncWidget', { payload: payload }).catch(function () {});
    }
  } catch (e) {
    /* 위젯 동기화 실패는 앱 동작에 영향을 주지 않는다 */
  }
})();
