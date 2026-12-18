/*
  위젯 데이터 안전망 — MainActivity 가 앱이 앞으로 나올 때마다 이 스크립트를 웹뷰에 넣어 실행한다.

  왜 필요한가:
  앱을 업데이트하면 서비스 워커(sw.js) 캐시 때문에 첫 실행에서 예전 index.html 이 한 번 열릴 수 있다.
  그 화면에는 위젯으로 값을 보내는 코드가 없어서 위젯이 비어 보인다.
  이 스크립트는 화면(HTML)과 무관하게 localStorage 만 읽어서 같은 값을 네이티브로 보내므로,
  어떤 화면이 떠 있든 위젯이 채워진다. (index.html 의 widgetPayload() 와 같은 내용)

  계산은 index.html 의 calc() 와 같게 맞춘다 — 위젯과 앱 숫자가 어긋나면 안 된다.
*/
(function () {
  'use strict';
  try {
    var C = window.Capacitor;
    if (!C || typeof C.isNativePlatform !== 'function' || !C.isNativePlatform()) return;

    var raw = null;
    try {
      raw = localStorage.getItem('grad.v1');
    } catch (e) { return; }
    if (!raw) return;

    var S;
    try { S = JSON.parse(raw) || {}; } catch (e) { return; }

    var SCALE = { '4.5': 4.5, '4.3': 4.3, '4.0': 4.0 };
    var scale = String(S.scale || '4.5');
    var maxV = SCALE[scale] || 4.5;

    var MAPS = {
      '4.5': {'A+':4.5, 'A0':4.0, 'B+':3.5, 'B0':3.0, 'C+':2.5, 'C0':2.0, 'D+':1.5, 'D0':1.0, 'F':0, 'P':null, 'NP':null},
      '4.3': {'A+':4.3, 'A0':4.0, 'A-':3.7, 'B+':3.3, 'B0':3.0, 'B-':2.7, 'C+':2.3, 'C0':2.0, 'C-':1.7, 'D+':1.3, 'D0':1.0, 'D-':0.7, 'F':0, 'P':null, 'NP':null},
      '4.0': {'A+':4.0, 'A0':4.0, 'A-':3.7, 'B+':3.3, 'B0':3.0, 'B-':2.7, 'C+':2.3, 'C0':2.0, 'C-':1.7, 'D+':1.3, 'D0':1.0, 'D-':0.7, 'F':0, 'P':null, 'NP':null}
    };
    var map = MAPS[scale] || MAPS['4.5'];

    var cats = Array.isArray(S.cats) ? S.cats : [];
    var courses = Array.isArray(S.courses) ? S.courses : [];
    var catById = {};
    for (var i = 0; i < cats.length; i++) catById[cats[i].id] = cats[i];

    var isMajor = function (cat) {
      if (!cat) return false;
      return /전공/.test(cat.name || '') || /^major/.test(cat.id || '');
    };

    var earned = 0, gpaCred = 0, gpaPts = 0, majorCred = 0, majorPts = 0, passed = 0;
    var catEarn = {};

    for (var k = 0; k < courses.length; k++) {
      var c = courses[k] || {};
      var credit = Number(c.credit) || 0;
      var p = map[c.grade];
      var ok = (c.grade !== 'F' && c.grade !== 'NP');
      if (ok && !c.exclude) {
        earned += credit;
        catEarn[c.cat] = (catEarn[c.cat] || 0) + credit;
        passed++;
      }
      if (p !== null && p !== undefined && !c.exclude) {
        gpaCred += credit;
        gpaPts += p * credit;
        if (isMajor(catById[c.cat])) { majorCred += credit; majorPts += p * credit; }
      }
    }

    var gpa = gpaCred ? gpaPts / gpaCred : 0;
    var majorGpa = majorCred ? majorPts / majorCred : null;
    var reqTotal = Number(S.reqTotal) || 0;
    var remaining = Math.max(0, reqTotal - earned);
    var pct = reqTotal ? Math.min(100, earned / reqTotal * 100) : 0;
    pct = Math.round(pct * 10) / 10;

    /* 요건은 필요한 학점이 큰 항목 3개까지 — 위젯 대시보드와 같은 순서 */
    var reqCats = [];
    for (var j = 0; j < cats.length; j++) {
      var need = Number(cats[j].need) || 0;
      if (need <= 0) continue;
      var got = catEarn[cats[j].id] || 0;
      reqCats.push({
        name: String(cats[j].name || ''),
        got: got,
        need: need,
        left: Math.max(0, need - got),
        pct: Math.min(100, got / need * 100)
      });
    }
    reqCats.sort(function (a, b) { return b.need - a.need; });
    reqCats = reqCats.slice(0, 3);

    var perSem = Math.max(1, Number((S.plan || {}).perSem) || 15);
    var semCount = 0;
    var seen = {};
    for (var m = 0; m < courses.length; m++) {
      var sem = String(courses[m].sem || '');
      if (/^\d{4}-\d$/.test(sem) && !seen[sem]) { seen[sem] = 1; semCount++; }
    }

    var payload = JSON.stringify({
      v: 1,
      ts: new Date().toISOString(),
      school: (S.profile || {}).school || '',
      major: (S.profile || {}).major || '',
      scale: scale,
      gpa: Math.round(gpa * 100) / 100,
      majorGpa: majorGpa === null ? null : Math.round(majorGpa * 100) / 100,
      earned: earned,
      reqTotal: reqTotal,
      pct: pct,
      remaining: remaining,
      semsLeft: null,
      needSems: remaining ? Math.ceil(remaining / perSem) : 0,
      perSem: perSem,
      gradDate: (S.profile || {}).gradDate || '',
      dday: null,
      cats: reqCats,
      semCount: semCount,
      courseCount: courses.length
    });

    if (C.Plugins && C.Plugins.GradWidget && typeof C.Plugins.GradWidget.sync === 'function') {
      C.Plugins.GradWidget.sync({ payload: payload });
    } else if (typeof C.nativePromise === 'function') {
      C.nativePromise('GradWidget', 'sync', { payload: payload }).catch(function () {});
    }
  } catch (e) {
    /* 위젯 동기화 실패는 앱 동작에 영향을 주지 않는다 */
  }
})();
