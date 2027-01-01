/* 수변전설비 실무 점검 · 오프라인 서비스 워커 (v1.0.3)
   처음 한 번 열어 두면 이후에는 인터넷이 없어도 앱이 켜집니다. */
var VERSION = 'substation-v1.0.3';
var CORE = [
  './',
  './index.html',
  './manifest.json',
  './privacy.html',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-maskable-192.png',
  './icons/icon-maskable-512.png',
  './icons/apple-touch-icon.png',
  './photos/01-substation-overview.jpg',
  './photos/02-la-lbs.jpg',
  './photos/03-mof-metering.jpg',
  './photos/04-vcb.jpg',
  './photos/05-oil-transformer.jpg',
  './photos/06-mold-transformer.jpg',
  './photos/07-bushing-gauge.jpg',
  './photos/08-ct-pt.jpg',
  './photos/09-relays.jpg',
  './photos/10-ds.jpg',
  './photos/11-cable-head.jpg',
  './photos/12-lv-panel-acb.jpg',
  './photos/13-safety-gear.jpg',
  './photos/14-grounding-box.jpg',
  './photos/15-kwh-meter.jpg',
  './photos/16-cubicle-open.jpg',
  './photos/17-breather.jpg',
  './photos/18-thermography.jpg',
  './photos/19-capacitor-bank.jpg',
  './photos/20-acb.jpg',
  './photos/21-insulating-oil.jpg',
  './photos/22-vent-fan.jpg',
  './photos/23-earth-resistance.jpg',
  './photos/24-insulation-resistance.jpg',
  './flow-shutdown-restore.png'
];

/* 파일별로 캐시한다(addAll 처럼 하나 실패에 전체가 무너지지 않게). HTTP 캐시를 건너뛰고 원본을 받는다. */
function precacheOne(cache, url) {
  return fetch(new Request(url, { cache: 'reload' })).then(function (res) {
    if (!res || !res.ok) throw new Error('HTTP ' + (res ? res.status : '?'));
    return cache.put(url, res);
  });
}

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(VERSION).then(function (cache) {
      var failed = [];
      return CORE.reduce(function (chain, url) {
        return chain.then(function () {
          return precacheOne(cache, url).catch(function (err) {
            failed.push(url);
            console.warn('[sw] 캐시 실패: ' + url + ' — ' + (err && err.message ? err.message : err));
          });
        });
      }, Promise.resolve()).then(function () {
        if (failed.indexOf('./index.html') !== -1) {
          /* 앱 본체를 받지 못했으면 옛 캐시를 지우지 않고 교체를 미룬다(기존 버전으로 계속 동작, 다음 방문 때 재시도). */
          console.warn('[sw] index.html 캐시 실패 — 옛 캐시 유지, 새 버전 적용 보류');
          return;
        }
        /* 새 캐시가 준비된 뒤에만 옛 캐시를 지우고 skipWaiting 한다. */
        return caches.keys().then(function (keys) {
          return Promise.all(keys.map(function (k) {
            return k === VERSION ? null : caches.delete(k);
          }));
        }).then(function () { return self.skipWaiting(); });
      });
    })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        return k === VERSION ? null : caches.delete(k);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  event.respondWith(
    caches.match(req, { ignoreSearch: true }).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        if (res && res.ok && res.type === 'basic') {
          var copy = res.clone();
          caches.open(VERSION).then(function (c) { c.put(req, copy); });
        }
        return res;
      }).catch(function () {
        if (req.mode === 'navigate') return caches.match('./index.html');
        return new Response('', { status: 504, statusText: 'offline' });
      });
    })
  );
});
