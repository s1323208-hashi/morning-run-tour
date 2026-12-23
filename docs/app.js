// 朝ランツアー Web 版（パソコンでは横長、スマホではたて長）
// 授業で作った Python 版（game.py / pygame）と同じアルゴリズムを、ブラウザで動くように JavaScript で書き直したもの。
//   貪欲法（第9回）・bitDP（第10回）・全探索（第8回、確かめ用）
"use strict";

// ---------- 名所のデータ（Python 版と同じ） ----------
const PLACES = [
  ["東京駅", 35.6812, 139.7671], ["皇居 二重橋", 35.6797, 139.7530], ["日比谷公園", 35.6736, 139.7560],
  ["東京タワー", 35.6586, 139.7454], ["築地本願寺", 35.6665, 139.7720], ["日本橋", 35.6840, 139.7745],
  ["両国国技館", 35.6969, 139.7934], ["神田明神", 35.7020, 139.7679], ["銀座四丁目", 35.6717, 139.7650],
  ["国会議事堂", 35.6759, 139.7449], ["浜離宮恩賜庭園", 35.6600, 139.7633], ["隅田川 清洲橋", 35.6818, 139.7905],
  ["秋葉原", 35.6984, 139.7731], ["北の丸公園", 35.6915, 139.7500], ["月島もんじゃ通り", 35.6633, 139.7826],
];
const KM_PER_UNIT = 0.4, LAT0 = 35.7055, LON0 = 139.7225, KM_PER_LAT = 111.0;
const KM_PER_LON = 111.32 * Math.cos(35.68 * Math.PI / 180);
const fromLatLon = (lat, lon) => [(lon - LON0) * KM_PER_LON / KM_PER_UNIT, (LAT0 - lat) * KM_PER_LAT / KM_PER_UNIT];
const SPOTS = PLACES.map(([name, lat, lon]) => [name, ...fromLatLon(lat, lon)]);
const AREA_NAMES = [["皇居", 35.6845, 139.7535, "#7f8c5c"], ["隅田川", 35.6905, 139.7976, "#6f8fa0"], ["東京湾", 35.6555, 139.7775, "#6f8fa0"]];

const START_TARGET_KM = 17, TARGET_MIN = 2, TARGET_MAX = 30, JUST_KM = 1.0;
const WEIGHT_KG = 60, START_PACE = 390, FASTEST = 180, SLOWEST = 600, PACE_STEP = 15;
// カフェの色: クリーム・エスプレッソ・デニム・テラコッタ・オリーブ
const C = { blue: "#5b82b8", greedy: "#d0784c", purple: "#9a9b6c", green: "#c9a55c", lime: "#f6e3b4", dark: "#463a33", blueInk: "#365f96", greedyInk: "#ad5228", purpleInk: "#62663f", greenInk: "#846521",
            gray: "#b3a695", red: "#c8683c", judge: { good: "#d5dcb4", short: "#cbd9e8", over: "#f0c6ad" } };

// ---------- アルゴリズム ----------
const distance = (a, b) => Math.hypot(a[1] - b[1], a[2] - b[2]);
const routeLength = (spots, route) => route.slice(1).reduce((s, j, k) => s + distance(spots[route[k]], spots[j]), 0);

function greedy(spots) {          // 貪欲法: いまいる地点からいちばん近い、まだ行っていない地点へ進む
  const route = [0], left = new Set(spots.map((_, i) => i).slice(1));
  while (left.size) {
    const here = spots[route[route.length - 1]];
    let nearest = -1;
    for (const j of left) if (nearest < 0 || distance(here, spots[j]) < distance(here, spots[nearest])) nearest = j;
    route.push(nearest); left.delete(nearest);
  }
  return [...route, 0];
}

function bitDP(spots) {           // bitDP: 回った地点の集合といまいる地点ごとに、いちばん短い長さだけを表に残す
  const n = spots.length, full = (1 << n) - 1;
  const table = Array.from({ length: 1 << n }, () => new Float64Array(n).fill(Infinity));
  const cameFrom = Array.from({ length: 1 << n }, () => new Int8Array(n).fill(-1));
  table[1][0] = 0;
  for (let visited = 0; visited < 1 << n; visited++)
    for (let here = 0; here < n; here++) {
      const now = table[visited][here];
      if (now === Infinity) continue;
      for (let next = 0; next < n; next++) {
        if (visited & (1 << next)) continue;
        const after = visited | (1 << next), d = now + distance(spots[here], spots[next]);
        if (d < table[after][next]) { table[after][next] = d; cameFrom[after][next] = here; }
      }
    }
  let last = 0;
  for (let j = 0; j < n; j++)
    if (table[full][j] + distance(spots[j], spots[0]) < table[full][last] + distance(spots[last], spots[0])) last = j;
  const route = [];                // cameFrom を最後の地点から逆にたどる
  let visited = full, here = last;
  while (here !== -1) { route.push(here); const before = cameFrom[visited][here]; visited &= ~(1 << here); here = before; }
  return [...route.reverse(), 0];
}

function checkAllOrders(spots) {  // 全探索: 0番以外の並べ方を全部ためす（確かめ用）
  const rest = spots.map((_, i) => i).slice(1);
  let best = Infinity;
  const used = new Array(spots.length).fill(false), order = [0];
  (function go(len) {
    if (order.length === spots.length) { best = Math.min(best, len + distance(spots[order[order.length - 1]], spots[0])); return; }
    for (const j of rest) if (!used[j]) {
      used[j] = true; const add = distance(spots[order[order.length - 1]], spots[j]); order.push(j);
      go(len + add); order.pop(); used[j] = false;
    }
  })(0);
  return best;
}

const ALGORITHMS = { "1": ["貪欲法", greedy], "2": ["bitDP", bitDP] };

function timeIt(fn) {             // ブラウザの時計は粗いので、速いものは何回もやって平均する
  const begin = performance.now(), result = fn(), first = performance.now() - begin;
  if (first >= 8) return [result, first / 1000];           // 時間がかかるものは、1回だけで測る（待ち時間を短くする）
  for (let reps = 1; ; reps *= 4) {
    const t0 = performance.now();
    for (let k = 0; k < reps; k++) fn();
    const dt = performance.now() - t0;
    if (dt >= 8 || reps >= 65536) return [result, dt / reps / 1000];
  }
}

function solve(spots, key) {      // 2つのやり方を比べるときの「同じものさし」
  const [name, func] = ALGORITHMS[key];
  if (spots.length < 2) return { name, route: [0, 0], km: 0, sec: 0 };
  const [route, sec] = timeIt(() => func(spots));
  return { name, route, km: routeLength(spots, route) * KM_PER_UNIT, sec };
}
const compare = spots => ({ "1": solve(spots, "1"), "2": solve(spots, "2") });
const runMinutes = (km, pace) => km * pace / 60;
const calories = km => WEIGHT_KG * km;
const chosenSpots = chosen => [...chosen].sort((a, b) => a - b).map(i => SPOTS[i]);

const minutesGap = (r, pace) => Math.round(runMinutes(r["1"].km, pace)) - Math.round(runMinutes(r["2"].km, pace));   // 画面の分の数字と合うように、丸めてから引く

function mulberry32(seed) {       // 毎回同じ「でたらめ」を出す（Python 版の random.Random(13) のかわり）
  return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}

function compareSizes(trials = 3, seed = 13) {   // 名所の数を 4〜15 か所に変えて、何回も比べた平均
  const rnd = mulberry32(seed), rows = [];
  for (let n = 4; n <= SPOTS.length; n++) {
    const total = { "1": [0, 0], "2": [0, 0] };
    for (let t = 0; t < trials; t++) {
      const pool = SPOTS.map((_, i) => i).slice(1);
      for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
      const r = compare(chosenSpots(new Set([0, ...pool.slice(0, n - 1)])));
      for (const k of ["1", "2"]) { total[k][0] += r[k].km; total[k][1] += r[k].sec * 1000; }
    }
    rows.push({ n, "1": total["1"].map(v => v / trials), "2": total["2"].map(v => v / trials) });
  }
  return rows;
}

function sizesFinding(rows) {
  const longer = rows.reduce((s, r) => s + (r["1"][0] - r["2"][0]) / r["2"][0], 0) / rows.length * 100;
  const last = rows[rows.length - 1];
  return [`貪欲法は、平均で ${longer.toFixed(0)}% 遠回りになる`,
    `でも計算は速い。${last.n}か所だと、bitDP は約${(last["2"][1] / 1000).toFixed(2)}秒、貪欲法は一瞬`];
}

const SCALE_SIZES = [5, 10, 15];
function scaleTest() {            // 名所を 5 → 10 → 15か所（2倍・3倍）にしたときの計算の増え方
  const rows = [];
  for (const n of SCALE_SIZES) {
    const spots = SPOTS.slice(0, n), orders = factorial(n - 1);
    const g = timeIt(() => greedy(spots))[1], d = timeIt(() => bitDP(spots))[1];
    let all, guess = false;
    if (n <= 10) all = timeIt(() => checkAllOrders(spots))[1];
    else { const p = rows[rows.length - 1]; all = p["全探索"][1] / p.orders * orders; guess = true; }
    rows.push({ n, orders, guess, "貪欲法": [n * n, g], "bitDP": [n * n * 2 ** n, d], "全探索": [orders, all] });
  }
  return rows;
}
const factorial = n => n <= 1 ? 1 : n * factorial(n - 1);

function judge(km, target) {
  if (Math.abs(km - target) <= JUST_KM) return "good";
  return km < target ? "short" : "over";
}

function autoPick(target) {       // おまかせ: コースののびがいちばん小さい名所を1つずつ足す
  let route = [0, 0], chosen = new Set([0]);
  while (chosen.size < SPOTS.length) {
    let best = null;
    for (let c = 1; c < SPOTS.length; c++) {
      if (chosen.has(c)) continue;
      for (let k = 0; k < route.length - 1; k++) {
        const a = SPOTS[route[k]], b = SPOTS[route[k + 1]];
        const grow = distance(a, SPOTS[c]) + distance(SPOTS[c], b) - distance(a, b);
        if (!best || grow < best[0]) best = [grow, c, k];
      }
    }
    const [, c, k] = best, next = [...route.slice(0, k + 1), c, ...route.slice(k + 1)];
    if (routeLength(SPOTS, next) * KM_PER_UNIT > target) break;
    route = next; chosen = new Set([...chosen, c]);
  }
  return chosen;
}

// ---------- 文字の形 ----------
function timeText(sec) {
  if (sec < 1) return sec < 0.01 ? "一瞬" : `${sec.toFixed(2)}秒`;
  if (sec < 60) return `${sec.toFixed(1)}秒`;
  if (sec < 3600) return `約${(sec / 60).toFixed(0)}分`;
  if (sec < 86400) return `約${(sec / 3600).toFixed(1)}時間`;
  return `約${(sec / 86400).toFixed(0)}日`;
}
function countText(n) {
  if (n >= 1e8) return `約${(n / 1e8).toFixed(0)}億`;
  if (n >= 1e4) return `約${(n / 1e4).toFixed(0)}万`;
  return n.toLocaleString();
}
const paceText = p => `${Math.floor(p / 60)}'${String(p % 60).padStart(2, "0")}"`;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

// ---------- チュートリアル ----------
// 順番に出す説明 [見出し, 文]（Python 版と同じ）
const TOUR = [["コース", "これは観光客や朝ランをする人が、\n名所を全部回る一番短いコースをさがすときに使う作品です。"],
  ["コース", "地図のプラスをクリックしてみると、\n名所が増えてコースの線が変わります。"],
  ["コード（game.py の103行目）", "計算しているのは、103行目の bit_dp です。\n名所のリストを渡すと、回る順番が番号で返ります。"],
  ["比べる →「3か所の例」", "例えば近い所から回る貪欲法は12.1km、bitDP は10.2kmです。だから、近い所から順に回るだけでは、一番短くならないことがあります。"]];
const CODE_LINE = 103;               // game.py の bit_dp をそのまま写したもの（行番号も同じ）
const CODE = `def bit_dp(spots):
    """bitDP（第10回）: 回った地点の集合といまいる地点ごとに、いちばん短い長さだけを表に残す。"""
    n = len(spots)
    full = (1 << n) - 1
    table = [[math.inf] * n for _ in range(1 << n)]
    came_from = [[-1] * n for _ in range(1 << n)]
    table[1][0] = 0
    for visited in range(1 << n):
        for here in range(n):
            if table[visited][here] == math.inf:
                continue
            for nxt in range(n):
                if visited & (1 << nxt):
                    continue
                new = table[visited][here] + distance(spots[here], spots[nxt])
                after = visited | (1 << nxt)
                if new < table[after][nxt]:
                    table[after][nxt] = new
                    came_from[after][nxt] = here
    last = min(range(n), key=lambda j: table[full][j] + distance(spots[j], spots[0]))
    return trace_back(came_from, full, last) + [0]`;

function tourPanel() {
  const n = st.tour, last = n === TOUR.length - 1;
  return `<div class="tour-text"><small>${n + 1} / ${TOUR.length}　${TOUR[n][0]}</small><p>${TOUR[n][1]}</p></div>
    <div class="tour-btns">${last ? "" : '<button class="quit" data-act="tour" data-v="-1">やめる（Esc）</button>'}
      ${n ? `<button class="back" data-act="tour" data-v="${n - 1}">戻る</button>` : ""}<button class="next" data-act="tour" data-v="${last ? -1 : n + 1}">${last ? "おわり" : "次へ"}</button></div>`;
}

function pageCode() {
  const lines = CODE.split("\n");
  return `<div class="code-page"><div class="card code">${lines.map((l, i) =>
    `<div class="${i === 0 || i === lines.length - 1 ? "hot" : ""}"><i>${CODE_LINE + i}</i><span>${esc(l)}</span></div>`).join("")}</div>
    <div><div class="card pad"><b class="bd">渡すもの：名所のリスト</b><ol start="0">${chosenSpots(st.chosen).map(s => `<li>${s[0]}</li>`).join("")}</ol></div>
    <div class="card pad"><b class="bd">返るもの：回る順番の番号</b><p>${st.results["2"].route.join(" → ")}</p></div></div></div>`;
}

// ---------- 画面 ----------
const EXAMPLE = [0, 3, 4, 11];     // 説明用の3か所: 東京タワー・築地本願寺・清洲橋（貪欲法だと遠回りになる）
const firstState = () => ({ name: "", chosen: new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]), pace: START_PACE, target: START_TARGET_KM,
             page: 0, sub: 0, why: 0, race: null, tour: null, results: startResults });
const startResults = compare(chosenSpots(new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])));
const st = { ...firstState(), rows: null, scale: null };
let mapData = null;
fetch("tokyo_map.json").then(r => r.json()).then(d => { mapData = d; mapCache = {}; drawMap(); }).catch(() => {});

// [メニューの名前, 題名, 何をする画面か, 操作, 絵]
const TABS = [
  ["コース", "一番短い朝ランコースを作る", "東京駅を出て、選んだ名所を全部回って、東京駅にもどる", "行きたい名所を押してみてください", '<path d="M12 22s7-7.2 7-12a7 7 0 1 0-14 0c0 4.8 7 12 7 12z" fill="currentColor"/><circle class="hole" cx="12" cy="10" r="2.6"/>'],
  ["比べる", "2つの回り方を比べる", "近い所から順に回っても、一番短いとは限らない", "", '<path d="M3 8h15m0 0-4-4m4 4-4 4M21 16H6m0 0 4-4m-4 4 4 4" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>'],
  ["グラフ", "名所が増えるとどうなる？", "4〜15か所で3回ずつ比べた平均", "", '<rect x="3" y="13" width="4" height="8" rx="1" fill="currentColor"/><rect x="10" y="8" width="4" height="13" rx="1" fill="currentColor"/><rect x="17" y="3" width="4" height="18" rx="1" fill="currentColor"/>'],
  ["2倍3倍", "名所が2倍・3倍になると", "計算にかかる時間は、やり方で全然ちがう", "「どうして？」で理由が出る", '<text x="12" y="17" text-anchor="middle" font-size="14" font-weight="700" fill="currentColor">×3</text>'],
  ["説明", "この作品のしくみ", "コースの決め方と、アプリの使い方", "", '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2.2"/><circle cx="12" cy="7.5" r="1.4" fill="currentColor"/><path d="M12 11v6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>'],
];
const $ = id => document.getElementById(id);

function legend(kinds) {
  const all = { line: "bitDP のコース", dash: "貪欲法のコース", km: "1kmごと", sg: "東京駅（スタート・ゴール）", pick: "選んだ名所（数字は回る順番）", plus: "選んでいない名所" };
  return `<div class="legend">${kinds.map(k => `<span><i class="mk ${k}"></i>${all[k]}</span>`).join("")}</div>`;
}

function orderOf(key = "2") {
  const numbers = [...st.chosen].sort((a, b) => a - b), out = {};
  st.results[key].route.slice(0, -1).forEach((i, o) => { out[numbers[i]] = o; });
  return out;
}

function pageCourse() {
  const r = st.results, km = r["2"].km, total = Math.round(runMinutes(km, st.pace)), kind = judge(km, st.target);
  const short = { good: "ちょうどいい", short: `あと ${(st.target - km).toFixed(1)}km 走れる`, over: `${(km - st.target).toFixed(1)}km オーバー` }[kind];
  const order = orderOf();
  const spots = SPOTS.map(([name], s) => { if (!s) return ""; const on = st.chosen.has(s);
    return `<button class="spot ${on ? "on" : ""}" data-act="toggle" data-v="${s}" aria-pressed="${on}"><span class="num ${on ? "on" : ""}">${on ? order[s] : "+"}</span>${name}</button>`; }).join("");
  return `<div class="course">
    <div class="card"><div class="map-wrap"><canvas class="map" data-mode="course"></canvas></div>${legend(["line", "km", "sg", "pick"])}</div>
    <div class="side">
      <div class="card today">
        <small>${esc(st.name)}さんの今日のコース</small>
        <div class="km"><div><b>${km.toFixed(1)}</b><span>km</span></div><span class="chip" style="background:${C.judge[kind]}">${short}</span></div>
        <div class="stats"><div><small>予想タイム</small><b>${Math.floor(total / 60)}時間${String(total % 60).padStart(2, "0")}分</b></div>
          <div><small>名所</small><b>${st.chosen.size - 1}か所</b></div><div><small>カロリー</small><b>${calories(km).toFixed(0)}kcal</b></div></div>
      </div>
      <div class="spots">${spots}</div>
      <div class="sets">
        <div class="card"><small>走りたい距離</small><div class="stepper"><button data-act="target" data-v="-1" aria-label="1km へらす">−</button><b>${st.target}km</b><button data-act="target" data-v="1" aria-label="1km ふやす">＋</button></div></div>
        <div class="card"><small>1kmのペース</small><div class="stepper"><button data-act="pace" data-v="-${PACE_STEP}" aria-label="速くする">−</button><b>${paceText(st.pace)}</b><button data-act="pace" data-v="${PACE_STEP}" aria-label="ゆっくりにする">＋</button></div></div>
      </div>
      <div class="two"><button class="btn main" data-act="auto">おまかせで選ぶ</button><button class="btn" data-act="clear">全部外す</button></div>
    </div></div>`;
}

function pageCompare() {
  const r = st.results, diff = r["1"].km.toFixed(1) - r["2"].km.toFixed(1);      // 画面の数と合うように、丸めてから引く
  const head = st.chosen.size < 2 ? "名所を選ぶと比べられる" : diff < 0.05 ? "この名所だと、どっちも同じ長さ"
    : `bitDP のほうが <em>${diff.toFixed(1)}km</em>（${minutesGap(r, st.pace)}分）短い`;
  const rows = [["コースの長さ", "km", x => x.km, v => v.toFixed(1), 0.05], ["予想タイム", "分", x => runMinutes(x.km, st.pace), v => v.toFixed(0), 0.5],
    ["計算にかかる時間", "秒", x => x.sec, v => v < 0.01 ? "一瞬" : v.toFixed(2), 0.005]];
  const meters = rows.map(([label, unit, get, fmt, tol]) => {
    const best = Math.min(get(r["1"]), get(r["2"])), top = Math.max(get(r["1"]), get(r["2"])) || 1;
    const line = (k, name, cls, color) => `<div class="r"><span class="${cls}">${name}</span><span><b>${fmt(get(r[k]))}</b><small>${fmt(get(r[k])) === "一瞬" ? "" : unit}</small></span>
      <span class="best">${Math.abs(get(r[k]) - best) < tol ? "◎" : ""}</span><i style="width:${Math.max(2, get(r[k]) / top * 100)}%;background:${color}"></i></div>`;
    return `<div class="card meter"><small>${label}</small>${line("2", "bitDP", "bd", C.blue)}${line("1", "貪欲法", "gr", C.greedy)}</div>`;
  }).join("");
  const map = (k, name, cls) => `<div class="card"><div class="vs-head ${k === "1" ? "g" : ""}"><b class="${cls}">${name}</b><small id="race${k}">${k === "2" ? "全部の回り方から一番短く" : "いつも一番近い所へ"}</small></div>
    <div class="map-wrap"><canvas class="map" data-mode="${k}"></canvas></div></div>`;
  return `<div class="answer"><b>${head}</b><button class="btn" data-act="example">3か所の例</button><button class="btn main" data-act="race" ${st.chosen.size < 2 ? "disabled" : ""}>▶ 走らせる</button></div>
    <div class="versus">${map("2", "bitDP", "bd")}${map("1", "貪欲法", "gr")}<div class="meters">${meters}</div></div>
    ${legend(["sg", "pick"]).replace("</div>", '<span><b class="best">◎</b>いいほう</span></div>')}`;
}

function barChart(rows, index, title) {
  const most = Math.max(...rows.flatMap(r => [r["1"][index], r["2"][index]])) * 1.08, unit = 10 ** Math.floor(Math.log10(most / 4));
  const top = 4 * unit * [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find(m => 4 * unit * m >= most);      // きりのいい目もり
  const grid = [0, 1, 2, 3, 4].map(i => `<div class="grid" style="bottom:${i * 25}%"><span>${(top * i / 4).toFixed(index ? (top < 1 ? 2 : 1) : 0)}</span></div>`).join("");
  const groups = rows.map(r => {
    const h = k => Math.max(0.5, r[k][index] / top * 100);
    const label = index === 1 && r["2"][1] >= top * 0.12 ? `<em style="bottom:${h("2") + 1}%">${r["2"][1].toFixed(top < 1 ? 2 : 1)}</em>` : "";
    return `<div><i style="height:${h("2")}%;background:${C.blue}"></i><i style="height:${h("1")}%;background:${C.greedy}"></i>${label}</div>`;
  }).join("");
  return `<div class="card chart"><h3>${title}</h3><div class="plot">${grid}<div class="groups">${groups}</div></div>
    <div class="xs">${rows.map(r => `<span>${r.n}</span>`).join("")}</div><div class="xlabel">名所の数（東京駅もふくむ）</div></div>`;
}

function pageGraph() {
  if (!st.rows) return "";
  const [a, b] = sizesFinding(st.rows);
  const rows = st.rows.map(r => ({ n: r.n, "1": [r["1"][0], r["1"][1] / 1000], "2": [r["2"][0], r["2"][1] / 1000] }));      // ミリ秒 → 秒
  return `<div class="answer" style="min-height:84px"><div><b style="font-size:19px">${a}</b><div>${b}</div></div></div>
  <div class="charts">${barChart(rows, 0, "コースの長さ（km）")}${barChart(rows, 1, "計算にかかる時間（秒）")}</div>
  <div class="keys" style="margin-top:12px"><span><i style="background:${C.blue}"></i>bitDP</span><span><i style="background:${C.greedy}"></i>貪欲法</span><small>どっちも同じ名所で比べた</small></div>`;
}

function pageScale() {
  const rows = st.scale;
  if (!rows) return "";
  const color = { "貪欲法": C.greedy, "bitDP": C.blue, "全探索": C.purple }, ink = { "貪欲法": C.greedyInk, "bitDP": C.blueInk, "全探索": C.purpleInk };
  const logs = rows.flatMap(r => Object.keys(color).map(k => Math.log10(Math.max(r[k][1], 1e-7))));
  const low = Math.min(...logs), high = Math.max(...logs);
  const d20 = rows[2]["bitDP"][1] * 2 ** 5 * (20 / 15) ** 2;
  const say = { "貪欲法": "増えてもずっと一瞬", "bitDP": "15か所くらいまでなら使える", "全探索": "3倍になると終わらない" };
  const more = {
    "貪欲法": "残りの中から、一番近い所をさがすだけ。だから、名所が増えてもすぐ終わる。",
    "bitDP": `「どこを回ったか」を全部メモするので、1か所増えるとメモが2倍になる。20か所だと${timeText(d20)}くらいの見こみ。`,
    "全探索": `全部の順番をためすので、15か所だと${countText(rows[2].orders)}通りもある。15か所の時間は、10か所の結果から計算した目安。` };
  return `<div class="three">${Object.keys(color).map(name => `<div class="card algo" style="border-top-color:${color[name]}">
    <h2 style="color:${ink[name]}">${name}</h2><p class="say">${say[name]}</p>
    ${rows.map((r, i) => { const sec = r[name][1], k = (Math.log10(Math.max(sec, 1e-7)) - low) / (high - low || 1);
      return `<div class="srow"><span>${r.n}か所<br><small>${i ? `${i + 1}倍` : "もと"}</small></span><span><b>${timeText(sec)}</b><br><small>${name === "全探索" && r.guess ? "計算した目安" : "&nbsp;"}</small></span>
        <div class="lb"><i style="width:${Math.max(4, k * 100)}%;background:${color[name]}"></i></div></div>`; }).join("")}
    <details><summary>どうして？</summary>${more[name]}</details></div>`).join("")}</div>
    <p class="foot">棒が長いほど、時間がかかる（時間が10倍になるごとに、同じだけのびる）。</p>`;
}

const WHYS = [["回る順番を決めたい", "東京駅を出て、名所を全部回って戻ってくる。その順番を決める作品だから。"],
  ["遠回りしたくない", "観光客といっしょに走るので、遠回りしたくない。bitDP なら必ず一番短い。"],
  ["多くても15か所", "全部の順番をためすと、約872億通りあって終わらない。bitDP なら約2秒。"],
  ["貪欲法と比べた理由", "「次は一番近い所へ」は、人が地図を見て決めるときのやり方に近いから。"],
  ["ほかを使わない理由", "幅優先探索とダイクストラ法は、2つの場所をつなぐ道をさがすやり方。回る順番は決められない。"]];

function pageExplain() {
  const seg = `<div class="seg">${["しくみと使い方", "やり方の選び方"].map((t, i) => `<button class="${st.sub === i ? "on" : ""}" data-act="sub" data-v="${i}">${t}</button>`).join("")}</div>`;
  if (st.sub === 1) {
    const tasks = [
      ["A　道をさがす", C.green, C.greenInk, "迷路、倉庫のロボット、避難の道", [["幅優先探索", "どのマスも同じ時間で通れるとき。マスが一番少ない道"], ["ダイクストラ法", "場所で時間がちがうとき。一番早く着く道"]]],
      ["B　回る順番を決める", C.blue, C.blueInk, "配達のルート、見回り、朝ランツアー", [["bitDP", "15か所くらいまで。必ず最短"], ["貪欲法", "もっと多いとき、すぐ答えがほしいとき"], ["全探索", "8か所くらいまで。全部ためして必ず最短"]]],
      ["C　つながりを調べる", C.purple, C.purpleInk, "ネットワーク、停電の広がり", [["深さ優先探索", "つながっている所を全部たどるとき"], ["幅優先探索", "近い順に、何段目かも知りたいとき"]]]];
    return seg + `<div class="three">${tasks.map(([title, color, ink, ex, algos]) => `<div class="card task ${color === C.blue ? "mine" : ""}" style="border-top-color:${color}">
        <h3>${title}${color === C.blue ? '<span class="badge">この作品</span>' : ""}</h3><p>${ex}</p>
        <dl>${algos.map(([n, w]) => `<dt style="color:${ink}">${n}</dt><dd>${w}</dd>`).join("")}</dl></div>`).join("")}</div>
      <h2 class="sec">bitDP を選んだ理由</h2>
      <div class="whys">${WHYS.map(([t], i) => `<button class="${st.why === i ? "on" : ""}" data-act="why" data-v="${i}">${t}</button>`).join("")}</div>
      <div class="why-text">${WHYS[st.why][1]}</div>`;
  }
  const ops = [["地図の丸・名所のボタン", "行きたい名所を選ぶ・やめる"], ["−／＋", "距離を1km、ペースを15秒ずつ変える"], ["おまかせ", "走りたい距離に合わせて名所を選ぶ"],
    ["全部外す", "東京駅だけにもどす"], ["走らせる", "2つのコースを同じ速さで走って比べる"], ["キーボード", "1〜5 でページ、← → で距離、↑ ↓ でペース、R で最初に戻す、T でチュートリアル"]];
  return seg + `<div class="card pad">観光客と朝ランで東京の名所を回るための、一番短いコースを作るアプリ。</div>
    <h2 class="sec">使っているやり方</h2><div class="three">
    <div class="card task" style="border-top-color:${C.blue}"><h3 class="bd">bitDP<small>（第10回）</small></h3>とちゅうの一番短い距離をメモして、同じ計算をくり返さない。必ず一番短い。<p class="use"><b class="bd">この作品では</b><br>地図の青いコースを作っている。</p></div>
    <div class="card task" style="border-top-color:${C.greedy}"><h3 class="gr">貪欲法<small>（第9回）</small></h3>今いる所から一番近い所へ行くのをくり返す。すぐ決まるけど、遠回りもある。<p class="use"><b class="gr">この作品では</b><br>bitDP と比べる相手。オレンジの点線。</p></div>
    <div class="card task" style="border-top-color:${C.purple}"><h3 style="color:${C.purpleInk}">全探索<small>（第8回）</small></h3>全部の順番をためす。必ず一番短いけど、数が増えると終わらない。<p class="use"><b style="color:${C.purpleInk}">この作品では</b><br>bitDP の答えが合っているか確かめた。</p></div></div>
    <h2 class="sec">操作</h2><div class="card pad ops">${ops.map(([k, w]) => `<div><b class="bd">${k}</b>${w}</div>`).join("")}</div>
    <h2 class="sec">地図の見かた</h2><div class="card pad">${legend(["line", "dash", "km", "sg", "pick", "plus"])}</div>
    <p class="foot">Python（pygame）で作ったアプリを JavaScript で書き直したもの。ブラウザのほうが計算が速い。地図データ © OpenStreetMap contributors
      <button class="link" data-act="reset">最初に戻す</button></p>`;
}

const PAGES = [pageCourse, pageCompare, pageGraph, pageScale, pageExplain];

function render(keepScroll = true) {
  $("login-target").textContent = `${st.target} km`;
  if ($("main").hidden) return;
  const content = $("content"), y = content.scrollTop, [, title, what, how] = TABS[st.page];
  const focus = document.activeElement?.dataset?.act ? [document.activeElement.dataset.act, document.activeElement.dataset.v] : null;
  $("page-title").textContent = title; $("page-what").textContent = what;
  $("page-how").textContent = how; $("page-how").hidden = !how;
  const touring = st.tour !== null, code = st.tour === 2;
  $("tour").hidden = !touring; $("page-head").hidden = touring;
  if (touring) $("tour").innerHTML = tourPanel();
  $("avatar").textContent = [...st.name][0]; $("who").textContent = st.name + "さん";
  content.innerHTML = code ? pageCode() : PAGES[st.page]();
  $("tabs").innerHTML = TABS.map(([label, , , , icon], i) =>
    `<button class="${i === st.page && !code ? "on" : ""}" ${i === st.page && !code ? 'aria-current="page"' : ""} data-act="page" data-v="${i}"><svg viewBox="0 0 24 24">${icon}</svg>${label}</button>`).join("");
  content.scrollTop = keepScroll ? y : 0;
  if (focus) document.querySelector(`#main [data-act="${focus[0]}"]${focus[1] === undefined ? "" : `[data-v="${focus[1]}"]`}`)?.focus({ preventScroll: true });   // キーボードで続けて押せるように
  drawMap();
}

// ---------- 地図（canvas） ----------
let mapCache = {};
function mapBox(w, h) {           // 名所が全部入る四角を、画面の形に合わせて広げる（地図の目もり）
  const xs = SPOTS.map(s => s[1]), ys = SPOTS.map(s => s[2]);
  let left = Math.min(...xs) - 1, right = Math.max(...xs) + 2.6, top = Math.min(...ys) - 2.1, bottom = Math.max(...ys) + 2.2;
  const need = w / h, bw = right - left, bh = bottom - top;
  if (bw / bh < need) { const more = bh * need - bw; left -= more / 2; right += more / 2; } else { const more = bw / need - bh; top -= more / 2; bottom += more / 2; }
  return { left, top, w: right - left, h: bottom - top };
}

function drawBackground(w, h, dpr) {
  const box = mapBox(w, h), s = w / box.w;
  const cv = document.createElement("canvas");
  cv.width = w * dpr; cv.height = h * dpr;
  const g = cv.getContext("2d");
  g.scale(dpr, dpr);
  g.fillStyle = "#f3ecdf"; g.fillRect(0, 0, w, h);
  if (!mapData) return cv;
  const P = ([x, y]) => [(x - box.left) * s, (y - box.top) * s];
  const path = (pts, close) => { g.beginPath(); pts.forEach((p, i) => { const [x, y] = P(p); i ? g.lineTo(x, y) : g.moveTo(x, y); }); if (close) g.closePath(); };
  const k = s / 40;                // Python 版の線の太さ（1目もり=40px）に合わせる
  g.lineJoin = g.lineCap = "round";
  g.fillStyle = "#dbe0c4"; mapData.parks.forEach(p => { if (p.length > 2) { path(p, true); g.fill(); } });
  g.fillStyle = "#c8d9dd"; mapData.water.forEach(p => { if (p.length > 2) { path(p, true); g.fill(); } });
  g.strokeStyle = "#c8d9dd"; g.lineWidth = 3 * k; mapData.rivers.forEach(l => { path(l); g.stroke(); });
  g.strokeStyle = "#d8ccbb"; g.lineWidth = 2 * k; mapData.rail.forEach(l => { path(l); g.stroke(); });
  const roads = [["#e6cfae", 6], ["#eedfc6", 5], ["#fffdf8", 3], ["#fffdf8", 2]];
  for (const level of [3, 2, 1, 0]) {
    g.strokeStyle = roads[level][0]; g.lineWidth = roads[level][1] * k;
    mapData.roads[level].forEach(l => { path(l); g.stroke(); });
  }
  g.font = "600 13px sans-serif"; g.textAlign = "center";
  AREA_NAMES.forEach(([n, lat, lon, col]) => { const [x, y] = P(fromLatLon(lat, lon)); g.fillStyle = col; g.fillText(n, x, y); });
  return cv;
}

function walk(points, every) {    // 折れ線の上を every ごとに歩いて (位置, 向き) を返す
  const out = []; let left = every;
  for (let i = 0; i + 1 < points.length; i++) {
    const [x1, y1] = points[i], [x2, y2] = points[i + 1], seg = Math.hypot(x2 - x1, y2 - y1);
    let pos = 0;
    while (seg - pos >= left) { pos += left; const t = pos / seg; out.push([x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, Math.atan2(y2 - y1, x2 - x1)]); left = every; }
    left -= seg - pos;
  }
  return out;
}

function drawMap() { document.querySelectorAll("canvas.map").forEach(drawOneMap); }

const RACE_SEC = 9;                // 長いほうのコースを走り終わるまでの秒数
function drawOneMap(cv) {
  const mode = cv.dataset.mode, w = cv.clientWidth, h = cv.clientHeight, dpr = window.devicePixelRatio || 1;
  if (!w || !h) return;
  if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
  const id = `${w}x${h}x${dpr}`, box = mapBox(w, h);
  if (!mapCache[id]) mapCache[id] = drawBackground(w, h, dpr);
  const g = cv.getContext("2d");
  g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(mapCache[id], 0, 0); g.scale(dpr, dpr);
  const s = w / box.w, P = sp => [(sp[1] - box.left) * s, (sp[2] - box.top) * s];
  const numbers = [...st.chosen].sort((a, b) => a - b), key = mode === "1" ? "1" : "2", course = mode === "course";
  const pts = st.results[key].route.map(i => P(SPOTS[numbers[i]]));
  g.lineJoin = g.lineCap = "round";
  const line = (color, width, dash) => { g.setLineDash(dash || []); g.strokeStyle = color; g.lineWidth = width; g.beginPath();
    pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); g.setLineDash([]); };
  if (numbers.length >= 2) {
    const dash = key === "1" ? [12, 9] : null;
    line("#fffdf8", 10); line(key === "1" ? C.greedy : C.blue, 6, dash);
    if (key === "2") { g.strokeStyle = "#fffdf8"; g.lineWidth = 2;     // 進む向き
      walk(pts, 52).forEach(([x, y, a]) => { g.beginPath(); g.moveTo(x + 5 * Math.cos(a + 2.5), y + 5 * Math.sin(a + 2.5));
        g.lineTo(x + 4 * Math.cos(a), y + 4 * Math.sin(a)); g.lineTo(x + 5 * Math.cos(a - 2.5), y + 5 * Math.sin(a - 2.5)); g.stroke(); }); }
    if (course) { g.font = "700 11px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
      walk(pts, s / KM_PER_UNIT).forEach(([x, y], i) => { g.fillStyle = C.dark; g.beginPath(); g.arc(x, y, 9, 0, 7); g.fill();
        g.strokeStyle = C.lime; g.lineWidth = 2; g.stroke(); g.fillStyle = C.lime; g.fillText(i + 1, x, y + 0.5); }); }
  }
  const order = orderOf(key), R0 = course ? 12 : 11, places = [];
  g.textBaseline = "middle";
  SPOTS.forEach((sp, i) => {
    const [x, y] = P(sp), on = st.chosen.has(i);
    if (!on && !course) return;
    if (!on && st.tour === 1) { g.beginPath(); g.arc(x, y, R0 + 7, 0, 7); g.fillStyle = C.greedy; g.fill(); }      // チュートリアルの2番目: 「＋」を目立たせる
    g.beginPath(); g.arc(x, y, (i === 0 ? R0 + 2 : R0) + 2, 0, 7); g.fillStyle = "#fffdf8"; g.fill();
    g.beginPath(); g.arc(x, y, i === 0 ? R0 + 2 : on ? R0 : R0 - 1, 0, 7);
    if (on) { g.fillStyle = i === 0 ? C.dark : key === "1" ? C.greedyInk : C.blueInk; g.fill(); } else { g.strokeStyle = C.gray; g.lineWidth = 2; g.stroke(); }
    g.font = "700 13px sans-serif"; g.textAlign = "center"; g.fillStyle = i === 0 ? C.lime : on ? "#fffdf8" : "#75675b";
    g.fillText(i === 0 ? "S" : on ? order[i] : "+", x, y + 0.5);
    places.push([sp[0], x, y, on]);
  });
  if (course || numbers.length <= 6) {                    // 名所の名前。丸やほかの名前と重ならない側（右・左・下・上）に置く
    g.font = "600 13px sans-serif"; g.textAlign = "left";
    const used = places.map(([, x, y]) => [x - 13, y - 13, x + 13, y + 13]);
    places.forEach(([name, x, y, on]) => {
      const tw = g.measureText(name).width + 12, cands = [[x + 16, y - 10], [x - 16 - tw, y - 10], [x - tw / 2, y + 16], [x - tw / 2, y - 36]];
      const hit = ([a, b]) => (a < 4 || a + tw > w - 4 ? 500 : 0) + used.reduce((sum, u) => sum + Math.max(0, Math.min(a + tw, u[2]) - Math.max(a, u[0])) * Math.max(0, Math.min(b + 20, u[3]) - Math.max(b, u[1])), 0);
      const [a, b] = cands.reduce((m, c) => hit(c) < hit(m) ? c : m); used.push([a, b, a + tw, b + 20]);
      g.fillStyle = on ? "rgba(70,58,51,.94)" : "rgba(255,253,248,.94)"; roundRect(g, a, b, tw, 20, 7); g.fill();
      g.fillStyle = on ? "#fffdf8" : C.dark; g.fillText(name, a + 6, b + 10.5);
    });
  }
  if (st.race && !course && numbers.length >= 2) {     // 走っている人（同じ速さなので、短いコースのほうが先に着く）
    const t = (performance.now() - st.race) / 1000, far = Math.max(st.results["1"].km, st.results["2"].km), done = Math.min(1, t / RACE_SEC * far / st.results[key].km);
    let rest = done * pts.slice(1).reduce((sum, p, i) => sum + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0), at = pts[0];
    for (let i = 0; i + 1 < pts.length; i++) { const d = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
      if (rest <= d) { const k = d ? rest / d : 0; at = [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k]; break; } rest -= d; at = pts[i + 1]; }
    g.imageSmoothingQuality = "high"; drawPerson(g, key === "2" ? "girl" : "boy", at[0], at[1] + 4, 70, done < 1 ? t : 0.1);
    const km = st.results[key].km * done;
    $("race" + key).textContent = done < 1 ? `${km.toFixed(1)}km` : `ゴール！ ${st.results[key].km.toFixed(1)}km・${runMinutes(st.results[key].km, st.pace).toFixed(0)}分`;
  }
  const km = s / KM_PER_UNIT;      // 縮尺・方位・クレジット
  g.fillStyle = "rgba(255,253,248,.92)"; roundRect(g, 10, h - 36, km + 18, 27, 8); g.fill();
  g.strokeStyle = C.dark; g.lineWidth = 3; g.beginPath(); g.moveTo(19, h - 15); g.lineTo(19 + km, h - 15); g.stroke();
  g.fillStyle = C.dark; g.font = "600 12px sans-serif"; g.textAlign = "center"; g.fillText("1 km", 19 + km / 2, h - 26);
  g.fillStyle = "#fffdf8"; g.beginPath(); g.arc(w - 24, 24, 16, 0, 7); g.fill();
  g.fillStyle = C.red; g.beginPath(); g.moveTo(w - 24, 11); g.lineTo(w - 30, 24); g.lineTo(w - 18, 24); g.fill();
  g.fillStyle = C.dark; g.fillText("N", w - 24, 31);
  const credit = "© OpenStreetMap contributors";
  g.font = "500 11px sans-serif"; g.textAlign = "left"; const cw = g.measureText(credit).width;
  g.fillStyle = "rgba(255,253,248,.85)"; roundRect(g, w - cw - 14, h - 22, cw + 9, 17, 4); g.fill(); g.fillStyle = C.dark; g.fillText(credit, w - cw - 10, h - 13);
}

function raceLoop() {              // 走り終わるまで描き続ける
  if (!st.race || st.page !== 1 || $("main").hidden) { st.race = null; return; }
  drawMap();
  if (performance.now() - st.race > RACE_SEC * 1000 + 100) return;      // 着いたところで止めておく
  requestAnimationFrame(raceLoop);
}
function roundRect(g, x, y, w, h, r) { g.beginPath(); g.roundRect ? g.roundRect(x, y, w, h, r) : g.rect(x, y, w, h); }

function tapMap(ev) {
  const cv = ev.target, rect = cv.getBoundingClientRect(), box = mapBox(rect.width, rect.height), s = rect.width / box.w;
  const x = ev.clientX - rect.left, y = ev.clientY - rect.top;
  let best = -1, bestD = 22;
  SPOTS.forEach((sp, i) => { const d = Math.hypot((sp[1] - box.left) * s - x, (sp[2] - box.top) * s - y); if (i && d < bestD) { best = i; bestD = d; } });
  if (best > 0) act("toggle", best);
}

// ---------- 操作 ----------
function busy(text, work) {
  $("busy").firstElementChild.textContent = text; $("busy").hidden = false;
  setTimeout(() => { work(); $("busy").hidden = true; render(); }, 30);
}

function act(kind, v) {
  if (kind !== "race") st.race = null;
  if (kind === "target") st.target = Math.max(TARGET_MIN, Math.min(TARGET_MAX, st.target + v));
  else if (kind === "pace") st.pace = Math.max(FASTEST, Math.min(SLOWEST, st.pace + v));
  else if (["toggle", "auto", "clear", "example"].includes(kind)) {
    if (kind === "toggle") { st.chosen.has(v) ? st.chosen.delete(v) : st.chosen.add(v); }
    else st.chosen = kind === "auto" ? autoPick(st.target) : new Set(kind === "example" ? EXAMPLE : [0]);
    st.results = compare(chosenSpots(st.chosen));
  } else if (kind === "tour") {      // チュートリアル。-1 ならおわり
    const before = st.tour;
    st.tour = v < 0 ? null : v; st.page = v === 3 ? 1 : 0;
    if (v <= 0 || v === 3 || before === 3) {      // 台本の数字と同じになるように、名所をそろえる
      st.chosen = v === 3 ? new Set(EXAMPLE) : firstState().chosen;
      st.results = compare(chosenSpots(st.chosen));
    }
    render(false); $("tour").querySelector(".next")?.focus({ preventScroll: true }); return;
  } else if (kind === "page") {
    st.page = v; st.tour = null; render(false);
    if (v === 2 && !st.rows) return busy("名所の数を変えて計算中…", () => { st.rows = compareSizes(); });
    if (v === 3 && !st.scale) return busy("2倍・3倍で計算中…", () => { st.scale = scaleTest(); });
    return;
  } else if (kind === "sub") { st.sub = v; return render(false); }
  else if (kind === "why") st.why = v;
  else if (kind === "race") { st.race = performance.now(); return raceLoop(); }
  else if (kind === "guest" || kind === "login") {
    st.name = kind === "login" && $("nickname").value.trim() ? $("nickname").value.trim() : "ゲスト";
    $("login").hidden = true; $("main").hidden = false; st.page = 0; return render(false);
  } else if (kind === "reset") {   // 最初に戻す（測ったグラフの数だけは、そのまま使う）
    Object.assign(st, firstState()); $("nickname").value = "";
    $("main").hidden = true; $("login").hidden = false;
  }
  render();
}

document.addEventListener("click", ev => {
  if (ev.target.dataset.mode === "course") return tapMap(ev);
  const b = ev.target.closest("[data-act]");
  if (b) act(b.dataset.act, b.dataset.v === undefined ? undefined : Number(b.dataset.v));
});
$("login-form").addEventListener("submit", ev => { ev.preventDefault(); act("login"); });
document.addEventListener("keydown", ev => {      // キーボードの操作（Python 版と同じ）
  if ($("main").hidden || ev.metaKey || ev.ctrlKey || ev.altKey) return;
  const keys = { ArrowLeft: ["target", -1], ArrowRight: ["target", 1], ArrowUp: ["pace", -PACE_STEP], ArrowDown: ["pace", PACE_STEP], a: ["auto"], c: ["clear"], r: ["reset"], t: ["tour", 0] };
  const n = st.tour;
  if (n !== null) {                 // チュートリアル中
    if (ev.key === "Escape") return act("tour", -1);
    if (["Enter", " ", "ArrowRight"].includes(ev.key)) {
      if (ev.key !== "ArrowRight" && ev.target.closest("button")) return;       // ボタンを選んでいるときは、そのボタンを押す
      ev.preventDefault(); return act("tour", n + 1 < TOUR.length ? n + 1 : -1);
    }
    if (ev.key === "ArrowLeft") { ev.preventDefault(); return act("tour", Math.max(0, n - 1)); }
    if (["ArrowUp", "ArrowDown", "a", "c"].includes(ev.key)) return;
  }
  const todo = keys[ev.key] || (/^[1-5]$/.test(ev.key) ? ["page", Number(ev.key) - 1] : null);
  if (todo) { ev.preventDefault(); act(...todo); }
});
window.addEventListener("resize", () => { mapCache = {}; drawMap(); });
render();
