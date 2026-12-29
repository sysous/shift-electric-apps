/* 접지·피뢰·SPD 실무 점검 · 오프라인 서비스 워커 (v1.0.0)
   처음 한 번 열어 두면 이후에는 인터넷이 없어도 앱이 켜집니다. */
var VERSION = 'grounding-spd-v1.0.0';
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
  './photos/01-grounding-overview.jpg',
  './photos/02-ground-electrode.jpg',
  './photos/03-ground-resistance-3pole.jpg',
  './photos/04-clamp-ground-tester.jpg',
  './photos/05-equipotential-bonding-bar.jpg',
  './photos/06-bonding-lug.jpg',
  './photos/07-lightning-rod.jpg',
  './photos/08-down-conductor.jpg',
  './photos/09-test-joint.jpg',
  './photos/10-earth-test-terminal.jpg',
  './photos/11-spd-type1.jpg',
  './photos/12-spd-type2.jpg',
  './photos/13-spd-wiring.jpg',
  './photos/14-spd-status.jpg',
  './photos/15-lightning-counter.jpg',
  './photos/16-corrosion-damage.jpg',
  './grounding-system-singleline.png',
  './grounding-resistance-3pole.png',
  './lightning-protection-system.png',
  './spd-installation-levels.png'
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
