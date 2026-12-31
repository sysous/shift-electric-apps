/*
  위젯 데이터 안전망 — MainActivity 가 앱이 앞으로 나올 때마다 이 스크립트를 웹뷰에 넣어 실행한다.

  왜 필요한가:
  앱을 업데이트하면 서비스 워커(sw.js) 캐시 때문에 첫 실행에서 예전 index.html 이 한 번 열릴 수 있다.
  그 화면에는 위젯으로 값을 보내는 코드가 없어서 위젯이 비어 보인다.
  이 스크립트는 화면(HTML)과 무관하게 localStorage 만 읽어서 같은 값을 네이티브로 보내므로,
  어떤 화면이 떠 있든 위젯이 채워진다. (index.html 의 widgetPayload() 와 같은 내용)

  v1.2.0 — 저장 구조가 바뀌었다.
   · v1.1.0: 할 일 cd.todos 배열, 기도 cd.prayers 배열, 통독 cd.read 객체 하나
   · v1.2.0: 할 일 cd.todo.<id>, 기도 cd.prayer.<id>, 통독 cd.read.<책번호>
  두 구조를 모두 읽도록 아래에서 처리한다. 계산은 index.html 의 widgetPayload() 와 같게 맞춘다.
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
        dday = '2027년 새해까지 D-' + Math.round((d1 - d0) / 86400000);
      } else if (today <= '2027-12-31') {
        var s = new Date('2027-01-01T12:00:00'), t = new Date(today + 'T12:00:00');
        dday = '2027년 · ' + (Math.round((t - s) / 86400000) + 1) + '일째 / 365일';
      } else dday = '2027 교회 다이어리';
    }

    function todoItem(x) {
      if (!x || typeof x !== 'object' || x.done) return null;
      var txt = String(x.text || '').trim();
      if (!txt) return null;
      return {
        text: txt,
        cat: String(x.cat || '일상'),
        imp: !!x.imp,
        date: /^\d{4}-\d{2}-\d{2}$/.test(x.date || '') ? x.date : '',
        created: String(x.createdAt || '')
      };
    }
    var open = [];
    /* v1.2.0 — 항목별 키 cd.todo.<id> */
    try {
      var tpre = K + 'todo.';
      for (var li = 0; li < localStorage.length && open.length < 60; li++) {
        var lk = localStorage.key(li);
        if (!lk || lk.indexOf(tpre) !== 0) continue;
        var tx = null;
        try { tx = JSON.parse(localStorage.getItem(lk)); } catch (e2) { tx = null; }
        var it = todoItem(tx);
        if (it) open.push(it);
      }
    } catch (e) {}
    /* v1.1.0 이하 — cd.todos 배열 */
    if (!open.length) {
      var todosRaw = getJSON('todos', []);
      if (Array.isArray(todosRaw)) {
        for (var i = 0; i < todosRaw.length && open.length < 60; i++) {
          var it2 = todoItem(todosRaw[i]);
          if (it2) open.push(it2);
        }
      }
    }
    /* index.html 의 sortTodos 와 같은 순서: 중요 → 날짜 빠른 순 → 최근 작성 */
    open.sort(function (a, b) {
      if (!!a.imp !== !!b.imp) return a.imp ? -1 : 1;
      if (a.date !== b.date) { if (!a.date) return 1; if (!b.date) return -1; return a.date < b.date ? -1 : 1; }
      return String(b.created || '').localeCompare(String(a.created || ''));
    });
    open = open.slice(0, 60).map(function (x) { return { text: x.text, cat: x.cat, imp: x.imp, date: x.date }; });

    var qt = getJSON('qt.' + today, {}) || {};
    var read = getJSON('read', {}) || {};
    var readN = 0;
    if (read && typeof read === 'object') {
      Object.keys(read).forEach(function (k) {
        if (Array.isArray(read[k])) readN += read[k].length;
      });
    }
    /* v1.2.0 — 책별 키 cd.read.<책번호> */
    if (!readN) {
      try {
        var rpre = K + 'read.';
        for (var ri = 0; ri < localStorage.length; ri++) {
          var rk = localStorage.key(ri);
          if (!rk || rk.indexOf(rpre) !== 0) continue;
          var rv = null;
          try { rv = JSON.parse(localStorage.getItem(rk)); } catch (e3) { rv = null; }
          if (Array.isArray(rv)) readN += rv.length;
        }
      } catch (e) {}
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
      /* v1.5.0: 홈의 「오늘의 한 줄 기도 · 감사」(qt.line)를 위젯 QT 줄에 보여 준다 */
      qtPassage: '',
      qtMeditation: String(qt.line || '').trim().replace(/\s+/g, ' ').slice(0, 90),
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
