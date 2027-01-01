/* 기타 연습 · 서비스 워커 (v1.4.2)
   처음 한 번 열어 두면 이후에는 인터넷이 없어도 앱이 켜집니다.
   (스튜디오의 메트로놈·드럼은 박자·BPM에 맞는 유튜브 영상으로 연결해 재생합니다(인터넷 필요).
     크로메틱 동영상 강의의 미리보기 사진·영상도 유튜브에서 불러옵니다.
     리듬 게임(v1.4.1)의 백킹트랙은 곡의 키·BPM에 맞는 유튜브 임베드(youtube-nocookie)로 재생하며,
     v1.4.2 부터는 기본 반주가 ‘기본 클릭’이고(앱에 포함된 CC0 사운드로 기기 안에서만 생성),
     백킹트랙은 100% 속도에서 고르면 200px 이상 보이는 플레이어로만 재생합니다.) */
var VERSION = 'guitar-coach-v1.4.2';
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
  './sounds/kick.ogg',
  './sounds/snare.ogg',
  './sounds/sidestick.ogg',
  './sounds/hat_closed.ogg',
  './sounds/hat_open.ogg',
  './sounds/ride.ogg',
  './sounds/crash.ogg',
  './sounds/wood_hi.ogg',
  './sounds/wood_lo.ogg'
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
      /* 같은 주소(GitHub Pages 등)에 사는 다른 앱의 캐시는 건드리지 않고
         이 앱의 옛 캐시('guitar-coach-' 로 시작하는 것)만 지웁니다. */
      return Promise.all(keys.map(function (k) {
        if (k === VERSION) return null;
        if (k.indexOf('guitar-coach-') !== 0) return null;
        return caches.delete(k);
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
