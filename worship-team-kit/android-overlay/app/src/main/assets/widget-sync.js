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

    var K = 'wt.';
    var PARTS = ['인도', '보컬', '일렉', '어쿠스틱', '건반', '베이스', '드럼', '음향·자막'];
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
    function validDate(s) { return /^\d{4}-\d{2}-\d{2}$/.test(s || ''); }
    function parseDk(dk) { var p = String(dk).split('-'); return new Date(+p[0], +p[1] - 1, +p[2], 12); }
    function days(a, b) { return Math.round((parseDk(b) - parseDk(a)) / 86400000); }
    function dday(dk) {
      var n = days(today, dk);
      if (n === 0) return '오늘';
      if (n > 0) return 'D-' + n;
      return 'D+' + (-n);
    }

    var services = getJSON('services', []);
    if (!Array.isArray(services)) services = [];
    var upcoming = services.filter(function (s) { return s && typeof s === 'object' && validDate(s.date) && s.date >= today; })
      .sort(function (a, b) { return a.date < b.date ? -1 : a.date > b.date ? 1 : 0; });
    var ns = upcoming[0] || null;

    var roster = getJSON('roster', []);
    if (!Array.isArray(roster)) roster = [];

    var payload = {
      v: 1, ts: new Date().toISOString(), today: today, dateLabel: dateLabel,
      hasService: !!ns,
      svcKind: ns ? String(ns.kind || '') : '',
      svcTitle: ns ? String(ns.title || '') : '',
      svcDate: ns ? ns.date : '',
      svcTime: ns ? String(ns.time || '') : '',
      svcDday: ns ? dday(ns.date) : '',
      songs: [], songCount: 0, totalMinutes: 0,
      rehAt: ns && ns.rehearsal ? String(ns.rehearsal.at || '') : '',
      rehChecked: 0, rehTotal: PARTS.length,
      rosterCount: 0, rosterLine: ''
    };

    if (ns) {
      var items = Array.isArray(ns.items) ? ns.items : [];
      payload.songCount = 0;
      for (var i = 0; i < items.length; i++) {
        var it = items[i] || {};
        payload.totalMinutes += (parseInt(it.minutes, 10) || 0);
        if (it.type === '찬양') {
          payload.songCount++;
          if (payload.songs.length < 4) {
            payload.songs.push({ t: String(it.title || ''), k: String(it.key || ''), b: parseInt(it.bpm, 10) || 0 });
          }
        }
      }
      if (ns.rehearsal && ns.rehearsal.checks) {
        for (var j = 0; j < PARTS.length; j++) if (ns.rehearsal.checks[PARTS[j]]) payload.rehChecked++;
      }
      var rs = roster.filter(function (r) { return r && r.date === ns.date && r.kind === ns.kind; });
      payload.rosterCount = rs.length;
      payload.rosterLine = rs.slice(0, 4).map(function (r) { return String(r.role || '') + ' ' + String(r.name || ''); }).join(' · ');
    }

    try { localStorage.setItem(K + 'widgetPayload', JSON.stringify(payload)); } catch (e) {}
    var json = JSON.stringify(payload);
    if (C.Plugins && C.Plugins.WorshipBridge && typeof C.Plugins.WorshipBridge.syncWidget === 'function') {
      var r = C.Plugins.WorshipBridge.syncWidget({ payload: json });
      if (r && typeof r.catch === 'function') r.catch(function () {});
    } else if (typeof C.nativePromise === 'function') {
      C.nativePromise('WorshipBridge', 'syncWidget', { payload: json }).catch(function () {});
    }
  } catch (e) {}
})();
