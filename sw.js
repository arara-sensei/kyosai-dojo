// 教員採用試験アプリ〜あらら先生：オフライン対応
// 画面（index.html など）はキャッシュを先に使い、裏で新しい版を取りに行く。
// 問題データ（questions.json）は端末に保存した版の ETag で「変わったか」だけを問い合わせ、
// 変わっていなければ（304）保存した版を使う。問題が更新された週だけ本体をダウンロードする。
// つながらないときも保存した版を使う。
const VER = "dojo-v8";
const DATA = "dojo-data"; // 問題データ用（画面の版を上げても消さない）
const SHELL = ["./", "./index.html", "./manifest.webmanifest",
  "./icons/icon-192.png", "./icons/icon-512.png", "./icons/apple-touch-icon.png", "./icons/favicon-32.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VER).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VER && k !== DATA).map(k => caches.delete(k))))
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
    e.respondWith((async () => {
      const key = url.origin + url.pathname;
      const c = await caches.open(DATA);
      const hit = await c.match(key);
      const h = {};
      if (hit) {
        const et = hit.headers.get("ETag"), lm = hit.headers.get("Last-Modified");
        if (et) h["If-None-Match"] = et; else if (lm) h["If-Modified-Since"] = lm;
      }
      try {
        const r = await fetch(key, { headers: h, cache: "no-store" });
        if (r.status === 304 && hit) return hit;
        if (r.ok) { await c.put(key, r.clone()); return r; }
        return hit || r;
      } catch (err) {
        return hit || (await caches.match(req, { ignoreSearch: true })) || Response.error();
      }
    })());
    return;
  }
  // 画面・アイコン・フォント：キャッシュを先に返し、裏で更新
  e.respondWith(caches.match(req, { ignoreSearch: req.mode === "navigate" }).then(hit => {
    const net = fetch(req).then(r => put(req, r)).catch(() => hit);
    return hit || net;
  }));
});
