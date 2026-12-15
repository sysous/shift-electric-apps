/*
  위젯 데이터 안전망 — MainActivity 가 앱이 앞으로 나올 때마다 이 스크립트를 웹뷰에 넣어 실행한다.

  왜 필요한가:
  앱을 업데이트하면 서비스 워커(sw.js) 캐시 때문에 첫 실행에서 예전 index.html 이 한 번 열릴 수 있다.
  그 화면에는 위젯으로 값을 보내는 코드가 없어서 위젯이 비어 보인다.
  이 스크립트는 화면(HTML)과 무관하게 localStorage 만 읽어서 같은 값을 네이티브로 보내므로,
  어떤 화면이 떠 있든 위젯이 채워진다. (index.html 의 widgetPayload() 와 같은 내용)
*/
(function () {
  'use strict';
  try {
    var C = window.Capacitor;
    if (!C || typeof C.isNativePlatform !== 'function' || !C.isNativePlatform()) return;

    var pad = function (n) { return (n < 10 ? '0' : '') + n; };
    var key = function (dt) { return dt.getFullYear() + '-' + pad(dt.getMonth() + 1) + '-' + pad(dt.getDate()); };

    var now = new Date();
    var today = key(now);
    var from = key(new Date(now.getTime() - 400 * 86400000));
    var to = key(new Date(now.getTime() + 400 * 86400000));

    var overrides = {};
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (!k || k.indexOf('sc.d.') !== 0) continue;
        var day = k.slice(5);
        if (day.length !== 10 || day < from || day > to) continue;
        var v = localStorage.getItem(k);
        if (v) overrides[day] = v;
      }
    } catch (e) {}

    var memo = {};
    try {
      var mv = localStorage.getItem('sc.m.' + today);
      if (mv) memo[today] = mv;
    } catch (e) {}

    var cfg = null;
    try { cfg = JSON.parse(localStorage.getItem('sc.cfg') || 'null'); } catch (e) { cfg = null; }

    /* 근무 색 — 앱(설정 → 근무 색)이 저장한 sc.colors 를 그대로 넘긴다.
       네이티브(ShiftColors)가 글자색 대비까지 계산하므로 색 하나만 보내도 된다. */
    var colors = null;
    try { colors = JSON.parse(localStorage.getItem('sc.colors') || 'null'); } catch (e) { colors = null; }

    var payload = JSON.stringify({
      v: 3,
      cycle: cfg && cfg.cycle ? String(cfg.cycle) : '',
      start: cfg && cfg.start ? String(cfg.start) : '',
      offset: cfg ? (cfg.offset | 0) : 0,
      colors: colors || undefined,
      overrides: overrides,
      memo: memo
    });

    if (C.Plugins && C.Plugins.ShiftWidget && C.Plugins.ShiftWidget.sync) {
      C.Plugins.ShiftWidget.sync({ payload: payload });
    } else if (typeof C.nativePromise === 'function') {
      C.nativePromise('ShiftWidget', 'sync', { payload: payload }).catch(function () {});
    }
  } catch (e) {
    /* 위젯 동기화 실패는 앱 동작에 영향을 주지 않는다 */
  }
})();
