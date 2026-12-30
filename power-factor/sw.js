/* 역률 개선·진상용 콘덴서 실무 점검 · 오프라인 서비스 워커 (v1.0.0)
   처음 한 번 열어 두면 이후에는 인터넷이 없어도 앱이 켜집니다. */
var VERSION = 'power-factor-v1.0.0';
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
  './photos/01-power-factor-overview.jpg',
  './photos/02-capacitor-bank-panel.jpg',
  './photos/03-capacitor-unit.jpg',
  './photos/04-capacitor-nameplate.jpg',
  './photos/05-capacitor-bushing-terminal.jpg',
  './photos/06-capacitor-protection-switch.jpg',
  './photos/07-series-reactor.jpg',
  './photos/08-series-reactor-nameplate.jpg',
  './photos/09-capacitor-contactor.jpg',
  './photos/10-apfc-controller.jpg',
  './photos/11-ct-pt.jpg',
  './photos/12-discharge-coil.jpg',
  './photos/13-capacitor-swelling-fault.jpg',
  './photos/14-capacitor-overheating-fault.jpg',
  './photos/15-reactor-contactor-fault.jpg',
  './photos/16-power-meter-pf.jpg',
  './power-factor-triangle.png',
  './capacitor-bank-singleline.png',
  './series-reactor-harmonic.png',
  './capacitor-safety-discharge.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(VERSION).then(function (cache) {
      return cache.addAll(CORE).catch(function () {});
    }).then(function () { return self.skipWaiting(); })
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
