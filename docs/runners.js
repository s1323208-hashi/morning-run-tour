// ログイン画面で走る2人。飼育アプリの動物と同じレイマーチングで描いた「1歩ぶん24コマ」の絵（tools/render_runners.html で作った）を順番に出す。
// 背景は4枚の絵を、遠いほどゆっくり流して奥行きを出す。
"use strict";
const STEP = { w: 560, h: 800, cols: 6, n: 24, sec: 0.7 };      // 1コマの大きさ・横のコマ数・コマ数・1歩（左右）の秒数
const art = {};
for (const name of ["sky", "city", "shops", "road", "runner_girl", "runner_boy"]) {
  const im = new Image(); im.onload = () => { art[name] = im; }; im.src = `assets/${name}.webp`;
}

// (x, ground) に足もとが来るように、高さ h で1コマ描く。lag は歩調のずれ（0〜1）
function drawPerson(g, kind, x, ground, h, sec, lag = 0) {
  const im = art["runner_" + kind];
  if (!im) return;
  const i = Math.floor((sec / STEP.sec + lag) * STEP.n) % STEP.n, w = h * STEP.w / STEP.h;
  g.drawImage(im, i % STEP.cols * STEP.w, Math.floor(i / STEP.cols) * STEP.h, STEP.w, STEP.h, x - w / 2, ground - h * 0.925, w, h);
}

(function loginScene() {
  const cv = document.getElementById("runners"), calm = matchMedia("(prefers-reduced-motion: reduce)");
  function frame(now) {
    requestAnimationFrame(frame);
    const w = cv.clientWidth, h = cv.clientHeight;
    if (!w || document.getElementById("login").hidden) return;
    const dpr = window.devicePixelRatio || 1, t = calm.matches ? 0.1 : now / 1000;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    const g = cv.getContext("2d"), k = Math.max(h / 680, w / 1100);     // 680 = 背景を作ったときの高さ
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.imageSmoothingQuality = "high";
    const y = v => h - (680 - v) * k;                                  // 下をそろえる
    if (art.sky) g.drawImage(art.sky, 0, 0, w, h);
    const layer = (name, top, speed) => { const im = art[name]; if (!im) return;
      const lw = im.width / 2 * k, lh = im.height / 2 * k; for (let x = -((t * speed * k) % lw); x < w; x += lw) g.drawImage(im, x, y(top), lw + 0.6, lh); };
    layer("city", 96, 12); layer("shops", 120, 110); layer("road", 520, 210);
    const size = Math.min(430 * k, w * 0.82), mid = w / 2, gap = Math.min(size * 0.34, w * 0.23);
    drawPerson(g, "boy", mid + gap, y(592), size, t, 0.36);
    drawPerson(g, "girl", mid - gap, y(630), size * 0.98, t);
  }
  requestAnimationFrame(frame);
})();
