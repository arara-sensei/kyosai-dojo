// 教員採用試験アプリ〜あらら先生：オフライン対応
// 画面（index.html など）はキャッシュを先に使い、裏で新しい版を取りに行く。
// 問題データ（questions.json）は通信を先に使い、つながらないときだけキャッシュを使う。
const VER = "dojo-v5";
const SHELL = ["./", "./index.html", "./manifest.webmanifest",
  "./icons/icon-192.png", "./icons/icon-512.png", "./icons/apple-touch-icon.png", "./icons/favicon-32.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VER).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VER).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

const put = (req, res) => { if (res && res.ok) { const c = res.clone(); caches.open(VER).then(x => x.put(req, c)); } return res; };

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const same = url.origin === location.origin;
  const font = /fonts\.(googleapis|gstatic)\.com$/.test(url.hostname);
  if (!same && !font) return; // フォーム・外部リンクは触らない

  if (same && url.pathname.endsWith("/questions.json")) {
    e.respondWith(fetch(req, { cache: "no-cache" }).then(r => put(req, r))
      .catch(() => caches.match(req, { ignoreSearch: true })));
    return;
  }
  // 画面・アイコン・フォント：キャッシュを先に返し、裏で更新
  e.respondWith(caches.match(req, { ignoreSearch: req.mode === "navigate" }).then(hit => {
    const net = fetch(req).then(r => put(req, r)).catch(() => hit);
    return hit || net;
  }));
});
