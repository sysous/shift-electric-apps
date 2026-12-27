/* UPS·정류기반·축전지 실무 점검 · 오프라인 서비스 워커 (v1.0.0)
   처음 한 번 열어 두면 이후에는 인터넷이 없어도 앱이 켜집니다. */
var VERSION = 'upsbattery-v1.0.0';
var CORE = [
  './'
  './index.html'
  './manifest.json'
  './privacy.html'
  './icons/icon-192.png'
  './icons/icon-512.png'
  './icons/icon-maskable-192.png'
  './icons/icon-maskable-512.png'
  './icons/apple-touch-icon.png'
  './photos/01-ups-overview.jpg'
  './photos/02-ups-interior.jpg'
  './photos/03-ups-lcd.jpg'
  './photos/04-rectifier-panel.jpg'
  './photos/05-vrla-battery-bank.jpg'
  './photos/06-lead-acid-bank.jpg'
  './photos/07-li-ion-rack.jpg'
  './photos/08-hydrometer-electrolyte.jpg'
  './photos/09-battery-ir-tester.jpg'
  './photos/10-thermography.jpg'
  './photos/11-dc-breaker-fuse.jpg'
  './photos/12-cooling-fan-filter.jpg'
  './photos/13-bypass-switch.jpg'
  './photos/14-terminal-corrosion.jpg'
  './photos/15-cell-voltage.jpg'
  './photos/16-battery-room.jpg'
  './ups-double-conversion-bypass.png'
  './battery-outage-restore.png'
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
