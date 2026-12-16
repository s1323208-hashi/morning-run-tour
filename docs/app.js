// 朝ランツアー Web 版（スマホのアプリ風）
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
const AREA_NAMES = [["皇居", 35.6845, 139.7535, "#6aa884"], ["隅田川", 35.6905, 139.7905, "#6f9fd0"], ["東京湾", 35.6555, 139.7775, "#6f9fd0"]];

const START_TARGET_KM = 17, TARGET_MIN = 2, TARGET_MAX = 30, JUST_KM = 1.0;
const WEIGHT_KG = 60, START_PACE = 390, FASTEST = 180, SLOWEST = 600, PACE_STEP = 15;
// パステルカラー（線や字は少し濃いめにして、見やすさも残す）
const C = { blue: "#5b8ef0", greedy: "#ff9466", purple: "#b083e6", green: "#4fbf92", lime: "#fff1a6", dark: "#5a4e78",
            gray: "#b9b1c9", red: "#f27e96", judge: { good: "#a6e8cb", short: "#b9ddfa", over: "#ffbcc8" } };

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
  const result = fn();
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

function finding(r, pace) {
  const dp = r["2"], gr = r["1"], diff = gr.km - dp.km;
  const head = diff < 0.05 ? "この名所だと、どっちも同じ長さのコースになった"
    : `bitDP のほうが ${diff.toFixed(1)}km（${runMinutes(diff, pace).toFixed(0)}分）短かった`;
  return [head, `でも計算は貪欲法のほうが速い（bitDP ${ms(dp.sec)}、貪欲法 ${ms(gr.sec)}）`];
}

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
  const longer = rows.reduce((s, r) => s + (r["1"][0] - r["2"][0]) / r["1"][0], 0) / rows.length * 100;
  const last = rows[rows.length - 1];
  const slow = rows.find(r => r["2"][1] > 10);
  return [`貪欲法のコースは、bitDP より平均で ${longer.toFixed(0)}% 長かった（bitDP より短くなることはなかった）`,
    slow ? `bitDP は ${slow.n}か所くらいから計算が10ミリ秒をこえて、${last.n}か所だと約${last["2"][1].toFixed(0)}ミリ秒かかった。貪欲法はずっと一瞬`
         : `この端末だと、どの数でも bitDP は10ミリ秒かからなかった`];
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
function ms(sec) { const m = sec * 1000; return m < 0.1 ? `${(m * 1000).toFixed(0)}µs` : m < 10 ? `${m.toFixed(2)}ms` : `${m.toFixed(0)}ms`; }
function timeText(sec) {
  if (sec < 1) return sec < 0.0001 ? `${(sec * 1e6).toFixed(0)}マイクロ秒` : sec < 0.01 ? `${(sec * 1000).toFixed(2)}ミリ秒` : `${(sec * 1000).toFixed(0)}ミリ秒`;
  if (sec < 60) return `${sec.toFixed(1)}秒`;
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

// ---------- 画面 ----------
const st = { name: "", chosen: new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]), pace: START_PACE, target: START_TARGET_KM,
             page: 0, sub: 0, rows: null, scale: null, results: null };
st.results = compare(chosenSpots(st.chosen));
let mapData = null;
fetch("tokyo_map.json").then(r => r.json()).then(d => { mapData = d; mapCache = null; drawMap(); }).catch(() => {});

const TABS = [
  ["コース", "コースを作る", '<path d="M12 22s7-7.2 7-12a7 7 0 1 0-14 0c0 4.8 7 12 7 12z" fill="currentColor"/><circle cx="12" cy="10" r="2.6" fill="#fff"/>'],
  ["比べる", "2つを比べる", '<path d="M3 8h15m0 0-4-4m4 4-4 4M21 16H6m0 0 4-4m-4 4 4 4" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>'],
  ["グラフ", "名所の数で比べる", '<rect x="3" y="13" width="4" height="8" rx="1" fill="currentColor"/><rect x="10" y="8" width="4" height="13" rx="1" fill="currentColor"/><rect x="17" y="3" width="4" height="18" rx="1" fill="currentColor"/>'],
  ["2倍3倍", "2倍・3倍にすると", '<text x="12" y="17" text-anchor="middle" font-size="13" font-weight="700" fill="currentColor">×3</text>'],
  ["説明", "アルゴリズムの説明", '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2.2"/><circle cx="12" cy="7.5" r="1.4" fill="currentColor"/><path d="M12 11v6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>'],
];
const $ = id => document.getElementById(id);

function legend(withGreedy) {
  const items = [["line", "bitDP のコース"], ...(withGreedy ? [["dash", "貪欲法のコース"]] : []), ["km", "1kmごと"],
    ["sg", "東京駅（スタート・ゴール）"], ["pick", "選んだ名所（数字は回る順番）"], ["plus", "選んでいない名所"]];
  return `<div class="legend">${items.map(([k, t]) => `<span><i class="mk ${k}"></i>${t}</span>`).join("")}</div>`;
}
const mapCard = g => `<div class="card"><div class="map-wrap"><canvas id="map" data-greedy="${g ? 1 : ""}"></canvas></div>${legend(g)}</div>`;

function orderOf() {
  const numbers = [...st.chosen].sort((a, b) => a - b), out = {};
  st.results["2"].route.slice(0, -1).forEach((i, o) => { out[numbers[i]] = o; });
  return out;
}

function pageCourse() {
  const r = st.results, km = r["2"].km, total = Math.round(runMinutes(km, st.pace) * 60), kind = judge(km, st.target);
  const short = { good: "ちょうどいい", short: `あと ${(st.target - km).toFixed(1)}km 走れる`, over: `${(km - st.target).toFixed(1)}km オーバー` }[kind];
  const order = orderOf();
  const rows = SPOTS.map(([name], s) => {
    const on = st.chosen.has(s);
    if (s === 0) return `<div class="row"><span class="num s">S</span><span class="name on">${name}</span><span class="tiny muted">スタート・ゴール</span></div>`;
    return `<button class="row" data-act="toggle" data-v="${s}"><span class="num ${on ? "on" : ""}">${on ? order[s] ?? "" : ""}</span>
      <span class="name ${on ? "on" : ""}">${name}</span><span class="switch ${on ? "on" : ""}"></span></button>`;
  }).join("");
  return `
  <div class="card today">
    <div class="hello">おはよう、${esc(st.name)}さん</div>
    <div class="what">今日のコース（${st.chosen.size - 1}か所を回って東京駅にもどる）</div>
    <div class="km"><div><b>${km.toFixed(1)}</b><span>km</span></div><span class="chip" style="background:${C.judge[kind]}">${short}</span></div>
    <div class="stats"><div><small>予想タイム</small><b>${Math.floor(total / 3600)}:${String(Math.floor(total % 3600 / 60)).padStart(2, "0")}</b></div>
      <div><small>ペース</small><b>${paceText(st.pace)}/km</b></div><div><small>カロリー</small><b>${calories(km).toFixed(0)}kcal</b></div></div>
    <div class="bar"><i style="width:${Math.max(3, Math.min(100, km / st.target * 100))}%;background:${C.judge[kind]}"></i></div>
  </div>
  <div class="section">コースの地図<small>丸をタップで追加・外す</small></div>
  ${mapCard(false)}
  <div class="section">行きたい名所<small>数字は回る順番</small></div>
  <div class="card">${rows}</div>
  <div class="section">設定</div>
  <div class="card">
    <div class="set-row"><span>走りたい距離</span><div class="stepper"><button data-act="target" data-v="-1">−</button><b>${st.target}km</b><button data-act="target" data-v="1">＋</button></div></div>
    <div class="set-row"><span>ペース <small class="muted tiny">1kmあたり</small></span><div class="stepper"><button data-act="pace" data-v="-${PACE_STEP}">−</button><b>${paceText(st.pace)}</b><button data-act="pace" data-v="${PACE_STEP}">＋</button></div></div>
  </div>
  <button class="btn orange" data-act="auto">おまかせで選ぶ</button>
  <p class="hint">走りたい距離に合わせて、名所を選んでくれる</p>
  <button class="btn outline" data-act="clear">全部外す</button>`;
}

function pageCompare() {
  const r = st.results;
  const rows = [["距離", "km", x => x.km, v => v.toFixed(1), 0.05], ["予想タイム", "分", x => runMinutes(x.km, st.pace), v => v.toFixed(0), 0.5],
    ["計算時間", "ミリ秒", x => x.sec * 1000, v => v < 0.1 ? v.toFixed(3) : v < 10 ? v.toFixed(2) : v.toFixed(0), 1e-12]];
  const body = rows.map(([label, unit, get, fmt, tol]) => {
    const best = Math.min(get(r["1"]), get(r["2"]));
    const cell = k => `<td>${fmt(get(r[k]))}${Math.abs(get(r[k]) - best) < tol ? '<span class="best">◎</span>' : ""}</td>`;
    return `<tr><td>${label}<small>${unit}</small></td>${cell("2")}${cell("1")}</tr>`;
  }).join("");
  return `
  <p class="lead">同じ${st.chosen.size}か所を、bitDP と貪欲法の両方に渡して比べた。</p>
  ${mapCard(true)}
  <div class="section">くらべた結果<small>◎ がいいほう</small></div>
  <div class="card"><table class="cmp"><tr><th></th><th class="dp">bitDP</th><th class="gr">貪欲法</th></tr>${body}</table></div>
  <div class="section">わかったこと</div>
  <div class="card"><ul class="found">${finding(r, st.pace).map(s => `<li>${s}</li>`).join("")}</ul></div>
  <button class="btn navy" data-act="page" data-v="2">名所の数を変えても比べる　→</button>`;
}

function barChart(rows, index, title) {
  const top = Math.max(...rows.flatMap(r => [r["1"][index], r["2"][index]])) * 1.15;
  const grid = [0, 1, 2, 3, 4].map(i => `<div class="grid" style="bottom:${i * 25}%"><span>${(top * i / 4).toFixed(index ? 1 : 0)}</span></div>`).join("");
  const groups = rows.map(r => {
    const h = k => Math.max(0.5, r[k][index] / top * 100);
    const label = index === 1 && r["2"][1] >= top * 0.12 ? `<em style="bottom:${h("2") + 1}%">${r["2"][1].toFixed(1)}</em>` : "";
    return `<div><i style="height:${h("2")}%;background:${C.blue}"></i><i style="height:${h("1")}%;background:${C.greedy}"></i>${label}</div>`;
  }).join("");
  return `<div class="card chart"><h3>${title}</h3><div class="plot">${grid}<div class="groups">${groups}</div></div>
    <div class="xs">${rows.map(r => `<span>${r.n}</span>`).join("")}</div><div class="xlabel">名所の数（東京駅をふくむ）</div></div>`;
}

function pageGraph() {
  if (!st.rows) return "";
  return `
  <p class="lead">東京駅＋ランダムに選んだ名所で、4〜15か所をそれぞれ3回ずつ計算した平均（毎回同じ組み合わせになるようにしてある）。</p>
  <div class="keys"><span><i style="background:${C.blue}"></i>bitDP</span><span><i style="background:${C.greedy}"></i>貪欲法</span></div>
  ${barChart(st.rows, 0, "コースの長さ（km）")}
  ${barChart(st.rows, 1, "計算時間（ミリ秒）")}
  <div class="section">わかったこと</div>
  <div class="card"><ul class="found">${sizesFinding(st.rows).map(s => `<li>${s}</li>`).join("")}</ul></div>`;
}

function pageScale() {
  const rows = st.scale;
  if (!rows) return "";
  const colors = { "貪欲法": C.greedy, "bitDP": C.blue, "全探索": C.purple };
  const rule = { "貪欲法": "n × n 回くらい", "bitDP": "n × n × 2ⁿ 回くらい", "全探索": "(n−1)! 通りためす" };
  const logs = rows.flatMap(r => Object.keys(colors).map(k => Math.log10(Math.max(r[k][1], 1e-7))));
  const low = Math.min(...logs), high = Math.max(...logs);
  const cards = Object.entries(colors).map(([name, color]) => `
    <div class="card"><div class="algo-head" style="border-color:${color}"><b style="color:${color}">${name}</b><small>${rule[name]}</small></div>
    ${rows.map((r, i) => {
      const [count, sec] = r[name], k = (Math.log10(Math.max(sec, 1e-7)) - low) / (high - low || 1);
      return `<div class="srow"><div class="n">${r.n}か所<small>（${i + 1}倍）</small></div>
        <div class="t">${timeText(sec)}${name === "全探索" && r.guess ? "（目安）" : ""}<small>計算 ${countText(count)}回</small></div>
        <div class="lb"><i style="width:${Math.max(4, k * 100)}%;background:${color}"></i></div></div>`;
    }).join("")}</div>`).join("");
  const [g, d, a] = ["貪欲法", "bitDP", "全探索"].map(k => rows.map(r => r[k][1]));
  const d20 = d[2] * 2 ** 5 * (20 / 15) ** 2, d30 = d[2] * 2 ** 15 * (30 / 15) ** 2;
  const found = [["貪欲法", `名所が2倍で約${(g[1] / g[0]).toFixed(0)}倍、3倍で約${(g[2] / g[0]).toFixed(0)}倍。増えてもずっと一瞬で終わる。`],
    ["bitDP", `1か所増えるごとに約2倍。2倍（10か所）で約${(d[1] / d[0]).toFixed(0)}倍、3倍（15か所）で約${(d[2] / d[0]).toLocaleString(undefined, { maximumFractionDigits: 0 })}倍。このまま増やすと、20か所で${timeText(d20)}、30か所で${timeText(d30)}くらいになる見こみ。`],
    ["全探索", `2倍（10か所）でもう${timeText(a[1])}。3倍（15か所）だと${timeText(a[2])}かかるので使えない。`]];
  const why = [["貪欲法", "毎回「残りの中で一番近い所」をさがすだけなので、n か所なら n × n 回くらいで終わる。"],
    ["bitDP", "「どの名所を回ったか」の組み合わせが 2ⁿ 通りあるので、1か所増えると表が2倍になる。"],
    ["全探索", "並べ方が (n−1)! 通りあるので、1か所増えるたびに何倍にもなる（10か所→11か所で10倍）。"]];
  const block = list => `<div class="card explain">${list.map(([n, t]) => `<p><b style="color:${colors[n]}">${n}</b>${t}</p>`).join("")}</div>`;
  return `<p class="lead">同じ名所（一覧の上から5・10・15か所）で、3つのやり方の計算時間を測った。数字は動かすたびに少し変わる。</p>
  ${cards}<p class="lead tiny">棒の長さは時間の「桁」（10倍ごとに同じだけのびる）</p>
  <div class="section">わかったこと</div>${block(found)}<div class="section">どうしてこうなるか</div>${block(why)}`;
}

function pageExplain() {
  const seg = `<div class="seg">${["アルゴリズムの選び方", "アプリの使い方"].map((t, i) =>
    `<button class="${st.sub === i ? "on" : ""}" data-act="sub" data-v="${i}">${t}</button>`).join("")}</div>`;
  if (st.sub === 0) {
    const tasks = [
      ["A　道をさがす", C.green, "スタートからゴールまでの道を見つける", "例）迷路、倉庫のロボット、避難の道",
        [["幅優先探索", "どのマスも同じ時間で通れるとき。通るマスが一番少ない道"], ["ダイクストラ法", "場所によって時間がちがうとき。一番早く着く道"]]],
      ["B　回る順番を決める", C.blue, "いくつかの場所を全部回る順番を決める", "例）配達のルート、見回り、この朝ランツアー",
        [["全探索", "場所が少ない（8か所くらいまで）。全部ためすので必ず最短"], ["bitDP", "15か所くらいまでで、必ず最短がほしいとき"], ["貪欲法", "場所がもっと多いとき、すぐ答えがほしいとき"]]],
      ["C　つながりを調べる", C.purple, "どこまでつながっているかを調べる", "例）ネットワーク、停電がどこまで広がるか",
        [["深さ優先探索", "つながっている所を全部たどりたいとき"], ["幅優先探索", "近い順に、何段目かも知りたいとき"]]]];
    return seg + `<div class="section">どんなときに、どれを使う？<small>後期の6つ</small></div>` +
      tasks.map(([title, color, what, ex, algos]) => `<div class="card pad task ${color === C.blue ? "mine" : ""}">
        ${color === C.blue ? '<span class="badge">この作品はここ</span>' : ""}<h3 style="border-color:${color}">${title}</h3>
        <div class="what">${what}</div><div class="ex">${ex}</div>
        ${algos.map(([n, w]) => `<div class="algo-item"><b style="color:${color}">${n}</b><p>${w}</p></div>`).join("")}</div>`).join("") +
      `<div class="section">この作品で bitDP を選んだ理由</div><div class="card"><ol class="reasons">
        <li>東京駅を出て、選んだ名所を全部回って戻ってくるので「回る順番を決める」タスク（B）になる。</li>
        <li>観光客といっしょに走るので、むだに遠回りしたくない。だから必ず最短になる bitDP にした。</li>
        <li>名所は多くても15か所。全探索だと約870億通りで終わらないけど、bitDP ならすぐ出せる（Python 版で約1秒）。</li>
        <li>貪欲法は、人が地図を見て「次は一番近い所」と決めるのに近いので、比べる相手にした。</li>
        <li>幅優先探索・ダイクストラ法は2つの地点の間の道を見つけるもので、順番は決められないので使っていない。</li></ol></div>`;
  }
  const ops = [["名所の丸・一覧のスイッチ", "行きたい名所を選ぶ・やめる"], ["下のタブ", "ページを変える"], ["走りたい距離の −／＋", "1km ずつ変える"],
    ["ペースの −／＋", "15秒ずつ変える"], ["おまかせ", "距離に合わせて名所を選ぶ"], ["全部外す", "東京駅だけにもどす"]];
  return seg + `<div class="section">このアプリについて</div><div class="card explain">
    <p>ホテルや旅行会社が、観光客と朝ランで東京の名所を回るコースを作るためのアプリ。</p>
    <p>行きたい名所を選ぶと、東京駅から全部回って戻る一番短いコースが出る。</p>
    <p>走りたい距離を決めておくと、そのコースがちょうどいいかも分かる。</p></div>
  <div class="section">使っているアルゴリズム</div><div class="card explain">
    <p><b style="color:${C.blue}">bitDP（第10回）</b>回った名所の組み合わせごとに、一番短い長さを表にしていく。必ず最短になるけど、名所が増えると計算に時間がかかる。</p>
    <p><b style="color:${C.greedy}">貪欲法（第9回）</b>今いる場所から一番近い名所に順番に行く。すぐ出るけど、遠回りになることがある。</p>
    <p><b style="color:${C.purple}">全探索（第8回）</b>全部の順番をためす。bitDP の答えが本当に最短かを確かめるのに使った。</p></div>
  <div class="section">地図の見かた</div><div class="card">${legend(true)}</div>
  <div class="section">操作</div><div class="card ops">${ops.map(([k, w]) => `<div><b>${k}</b><span>${w}</span></div>`).join("")}</div>
  <div class="card pad web-note">この Web 版は、授業で Python（pygame）で作ったアプリを、スマホでも開けるように JavaScript で書き直したもの。
    アルゴリズムは同じ。ブラウザのほうが計算が速いので、計算時間の数字は Python 版より小さくなる。<br>地図データ © OpenStreetMap contributors</div>
  <button class="btn danger" data-act="logout">ログアウト</button>`;
}

const PAGES = [pageCourse, pageCompare, pageGraph, pageScale, pageExplain];

function render(keepScroll = true) {
  $("login-target").textContent = `${st.target} km`;
  if ($("main").hidden) return;
  const content = $("content"), y = content.scrollTop;
  $("page-title").textContent = TABS[st.page][1];
  $("avatar").textContent = st.name.slice(0, 1);
  content.innerHTML = PAGES[st.page]();
  $("tabs").innerHTML = TABS.map(([label, , icon], i) =>
    `<button class="${i === st.page ? "on" : ""}" data-act="page" data-v="${i}"><span class="icon"><svg viewBox="0 0 24 24">${icon}</svg></span>${label}</button>`).join("");
  content.scrollTop = keepScroll ? y : 0;
  drawMap();
}

// ---------- 地図（canvas） ----------
let mapCache = null;
function mapBox() {               // 名所のまわりだけを切りぬく（地図の目もり）
  const xs = SPOTS.map(s => s[1]), ys = SPOTS.map(s => s[2]);
  const left = Math.min(...xs) - 0.9, top = Math.min(...ys) - 0.9;
  return { left, top, w: Math.max(...xs) + 3 - left, h: Math.max(...ys) + 1.65 - top };
}

function drawBackground(w, h, dpr) {
  const box = mapBox(), s = w / box.w;
  const cv = document.createElement("canvas");
  cv.width = w * dpr; cv.height = h * dpr;
  const g = cv.getContext("2d");
  g.scale(dpr, dpr);
  g.fillStyle = "#f8f4f1"; g.fillRect(0, 0, w, h);
  if (!mapData) return cv;
  const P = ([x, y]) => [(x - box.left) * s, (y - box.top) * s];
  const path = (pts, close) => { g.beginPath(); pts.forEach((p, i) => { const [x, y] = P(p); i ? g.lineTo(x, y) : g.moveTo(x, y); }); if (close) g.closePath(); };
  const k = s / 40;                // Python 版の線の太さ（1目もり=40px）に合わせる
  g.lineJoin = g.lineCap = "round";
  g.fillStyle = "#d4efd8"; mapData.parks.forEach(p => { if (p.length > 2) { path(p, true); g.fill(); } });
  g.fillStyle = "#c7e3f8"; mapData.water.forEach(p => { if (p.length > 2) { path(p, true); g.fill(); } });
  g.strokeStyle = "#c7e3f8"; g.lineWidth = 3 * k; mapData.rivers.forEach(l => { path(l); g.stroke(); });
  g.strokeStyle = "#d8d2e2"; g.lineWidth = 2 * k; mapData.rail.forEach(l => { path(l); g.stroke(); });
  const roads = [["#ffd8c2", 6], ["#ffe6d6", 5], ["#fff", 3], ["#fff", 2]];
  for (const level of [3, 2, 1, 0]) {
    g.strokeStyle = roads[level][0]; g.lineWidth = roads[level][1] * k;
    mapData.roads[level].forEach(l => { path(l); g.stroke(); });
  }
  g.font = "600 11px sans-serif"; g.textAlign = "center";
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

function drawMap() {
  const cv = $("map");
  if (!cv) return;
  const greedyToo = !!cv.dataset.greedy, box = mapBox();
  const w = cv.clientWidth, h = Math.round(w * box.h / box.w), dpr = window.devicePixelRatio || 1;
  cv.style.height = h + "px"; cv.width = w * dpr; cv.height = h * dpr;
  if (!mapCache || mapCache.w !== w || mapCache.dpr !== dpr) mapCache = { w, dpr, img: drawBackground(w, h, dpr) };
  const g = cv.getContext("2d");
  g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(mapCache.img, 0, 0); g.scale(dpr, dpr);
  const s = w / box.w, P = sp => [(sp[1] - box.left) * s, (sp[2] - box.top) * s];
  const numbers = [...st.chosen].sort((a, b) => a - b), r = st.results;
  g.lineJoin = g.lineCap = "round";
  const line = (pts, color, width, dash) => { g.setLineDash(dash || []); g.strokeStyle = color; g.lineWidth = width; g.beginPath();
    pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); g.setLineDash([]); };
  if (numbers.length >= 2) {
    if (greedyToo) { const pts = r["1"].route.map(i => P(SPOTS[numbers[i]])); line(pts, "#fff", 7, [10, 6]); line(pts, C.greedy, 4, [10, 6]); }
    const pts = r["2"].route.map(i => P(SPOTS[numbers[i]]));
    line(pts, "#fff", 8); line(pts, C.blue, 5);
    g.strokeStyle = "#fff"; g.lineWidth = 2;
    walk(pts, 46).forEach(([x, y, a]) => { g.beginPath(); g.moveTo(x + 5 * Math.cos(a + 2.5), y + 5 * Math.sin(a + 2.5));
      g.lineTo(x + 4 * Math.cos(a), y + 4 * Math.sin(a)); g.lineTo(x + 5 * Math.cos(a - 2.5), y + 5 * Math.sin(a - 2.5)); g.stroke(); });
    g.font = "700 9px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
    walk(pts, s / KM_PER_UNIT).forEach(([x, y], i) => { g.fillStyle = C.dark; g.beginPath(); g.arc(x, y, 8, 0, 7); g.fill();
      g.strokeStyle = C.lime; g.lineWidth = 2; g.stroke(); g.fillStyle = C.lime; g.fillText(i + 1, x, y + 0.5); });
  }
  const order = orderOf();
  g.textBaseline = "middle";
  SPOTS.forEach((sp, i) => {
    const [x, y] = P(sp), on = st.chosen.has(i);
    g.beginPath(); g.arc(x, y, i === 0 ? 13 : on ? 11 : 9, 0, 7); g.fillStyle = "#fff"; g.fill();
    g.beginPath(); g.arc(x, y, i === 0 ? 11 : 9, 0, 7);
    if (i === 0) { g.fillStyle = C.dark; g.fill(); } else if (on) { g.fillStyle = C.blue; g.fill(); }
    else { g.strokeStyle = C.gray; g.lineWidth = 2; g.stroke(); }
    g.font = "700 10px sans-serif"; g.textAlign = "center";
    g.fillStyle = i === 0 ? C.lime : on ? "#fff" : C.gray;
    g.fillText(i === 0 ? "S" : on ? order[i] ?? "" : "+", x, y + 0.5);
    g.font = "600 9px sans-serif"; g.textAlign = "left";
    const tw = g.measureText(sp[0]).width;
    g.fillStyle = on ? C.dark : "#fff"; roundRect(g, x + 12, y - 8, tw + 8, 15, 5); g.fill();
    g.fillStyle = on ? "#fff" : C.dark; g.fillText(sp[0], x + 16, y);
  });
  const km = s / KM_PER_UNIT;     // 縮尺・方位・クレジット
  g.fillStyle = "#fff"; roundRect(g, 10, h - 30, km + 16, 22, 7); g.fill();
  g.strokeStyle = C.dark; g.lineWidth = 3; g.beginPath(); g.moveTo(18, h - 14); g.lineTo(18 + km, h - 14); g.stroke();
  g.fillStyle = C.dark; g.font = "600 9px sans-serif"; g.textAlign = "center"; g.fillText("1 km", 18 + km / 2, h - 23);
  g.fillStyle = "#fff"; g.beginPath(); g.arc(w - 22, 22, 14, 0, 7); g.fill();
  g.fillStyle = C.red; g.beginPath(); g.moveTo(w - 22, 10); g.lineTo(w - 27, 22); g.lineTo(w - 17, 22); g.fill();
  g.fillStyle = C.dark; g.fillText("N", w - 22, 28);
  const credit = "地図データ © OpenStreetMap contributors";
  g.textAlign = "left"; const cw = g.measureText(credit).width;
  g.fillStyle = "#fff"; roundRect(g, w - cw - 14, h - 20, cw + 8, 15, 4); g.fill();
  g.fillStyle = C.dark; g.fillText(credit, w - cw - 10, h - 12);
}
function roundRect(g, x, y, w, h, r) { g.beginPath(); g.roundRect ? g.roundRect(x, y, w, h, r) : g.rect(x, y, w, h); }

function tapMap(ev) {
  const cv = ev.target, rect = cv.getBoundingClientRect(), box = mapBox(), s = rect.width / box.w;
  const x = ev.clientX - rect.left, y = ev.clientY - rect.top;
  let best = -1, bestD = 20;
  SPOTS.forEach((sp, i) => { const d = Math.hypot((sp[1] - box.left) * s - x, (sp[2] - box.top) * s - y); if (i && d < bestD) { best = i; bestD = d; } });
  if (best > 0) act("toggle", best);
}

// ---------- 操作 ----------
function busy(text, work) {
  $("busy").firstElementChild.textContent = text; $("busy").hidden = false;
  setTimeout(() => { work(); $("busy").hidden = true; render(); }, 30);
}

function act(kind, v) {
  if (kind === "target") st.target = Math.max(TARGET_MIN, Math.min(TARGET_MAX, st.target + v));
  else if (kind === "pace") st.pace = Math.max(FASTEST, Math.min(SLOWEST, st.pace + v));
  else if (kind === "toggle" || kind === "auto" || kind === "clear") {
    if (kind === "toggle") { st.chosen.has(v) ? st.chosen.delete(v) : st.chosen.add(v); }
    else st.chosen = kind === "auto" ? autoPick(st.target) : new Set([0]);
    st.results = compare(chosenSpots(st.chosen));
  } else if (kind === "page") {
    st.page = v; render(false);
    if (v === 2 && !st.rows) return busy("名所の数を変えて計算中…", () => { st.rows = compareSizes(); });
    if (v === 3 && !st.scale) return busy("2倍・3倍で計算中…", () => { st.scale = scaleTest(); });
    return;
  } else if (kind === "sub") { st.sub = v; return render(false); }
  else if (kind === "guest" || kind === "login") {
    st.name = kind === "login" && $("nickname").value.trim() ? $("nickname").value.trim() : "ゲスト";
    $("login").hidden = true; $("main").hidden = false; st.page = 0; return render(false);
  } else if (kind === "logout") { $("main").hidden = true; $("login").hidden = false; st.sub = 0; }
  render();
}

document.addEventListener("click", ev => {
  if (ev.target.id === "map") return tapMap(ev);
  const b = ev.target.closest("[data-act]");
  if (b) act(b.dataset.act, b.dataset.v === undefined ? undefined : Number(b.dataset.v));
});
$("login-form").addEventListener("submit", ev => { ev.preventDefault(); act("login"); });
window.addEventListener("resize", () => drawMap());
render();

// ---------- ログイン画面の、走る2人（Python 版の draw_runner と同じ動き） ----------
const RUNNERS = {
  girl: { hair: "#9a6650", shirt: "#ffb6c9", bottom: "#cdbdf6", shoe: "#ff9fb8" },
  boy: { hair: "#6e4c3c", shirt: "#a8e4cf", bottom: "#a9cbf4", shoe: "#8fb6f3" },
};
const SKIN = "#ffe1cf", FACE = "#ffe6d6", EYE = "#4a4063", CHEEK = "#ffb6c8";

function shade(hex, k = 0.88) {   // 奥の手足は少し暗くして、前後が分かるように
  const n = parseInt(hex.slice(1), 16);
  return `rgb(${[16, 8, 0].map(b => Math.round((n >> b & 255) * k)).join(",")})`;
}

function drawRunner(g, kind, cx, ground, t, scale) {
  const c = RUNNERS[kind], rad = d => d * Math.PI / 180;
  const phase = t / 0.62 * 2 * Math.PI + (kind === "boy" ? 1.3 : 0);
  const P = ([x, y]) => [cx + x * scale, ground + y * scale];
  const toward = (p, len, a) => [p[0] + len * Math.sin(a), p[1] + len * Math.cos(a)];
  const line = (a, b, width, color) => {
    g.strokeStyle = color; g.lineWidth = width * scale; g.lineCap = "round";
    g.beginPath(); g.moveTo(...P(a)); g.lineTo(...P(b)); g.stroke();
  };
  const hip = [0, -62 - 3 * Math.cos(2 * phase)];
  const shoulder = [hip[0] + 7, hip[1] - 34], head = [shoulder[0] + 5, shoulder[1] - 15];
  const leg = (ph, near) => {
    const a = rad(32) * Math.sin(ph), k = rad(12 + 70 * (0.5 + 0.5 * Math.cos(ph)) ** 2);
    const knee = toward(hip, 31, a), ankle = toward(knee, 30, a - k), toe = [ankle[0] + 11, ankle[1] + 1.5];
    const f = col => near ? col : shade(col);
    line(knee, ankle, 7, f(SKIN)); line(hip, knee, 9, f(SKIN));
    line(hip, toward(hip, 12, a), 10, f(c.bottom)); line(ankle, toe, 6, f(c.shoe));
  };
  const arm = (ph, near) => {
    const b = rad(-38) * Math.sin(ph), elbow = toward(shoulder, 21, b), hand = toward(elbow, 18, b + rad(95));
    const f = col => near ? col : shade(col);
    line(elbow, hand, 5.5, f(SKIN)); line(shoulder, elbow, 6.5, f(SKIN)); line(shoulder, toward(shoulder, 8, b), 8, f(c.shirt));
  };
  const poly = (pts, color) => { g.fillStyle = color; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(...P(p)) : g.moveTo(...P(p))); g.fill(); };
  const circle = (p, r, color) => { g.fillStyle = color; g.beginPath(); g.arc(...P(p), r * scale, 0, 7); g.fill(); };
  g.fillStyle = "rgba(90,78,120,.14)";                       // かげ
  g.beginPath(); g.ellipse(cx + 4 * scale, ground, 20 * scale * (1 - 0.15 * Math.abs(Math.sin(phase))), 3.5 * scale, 0, 0, 7); g.fill();
  arm(phase + Math.PI, false); leg(phase + Math.PI, false);  // 奥の腕・足
  line(hip, shoulder, 16, c.shirt);                          // 体
  line([hip[0] - 1, hip[1] - 2], [hip[0] + 1, hip[1] + 3], 14, c.bottom);
  leg(phase, true);                                          // 前の足
  const [hx, hy] = head;
  line([shoulder[0] + 1, shoulder[1] - 2], [hx - 1, hy + 8], 5, SKIN);   // 首
  if (kind === "girl") {                                     // ポニーテール（走るとゆれる）
    const sway = 6 * Math.sin(phase * 2), r = [hx - 9, hy - 5];
    poly([r, [r[0] - 9, r[1] + 2 + sway * 0.4], [r[0] - 15, r[1] + 10 + sway], [r[0] - 11, r[1] + 13 + sway], [r[0] - 4, r[1] + 6]], c.hair);
    circle(r, 3, "#ff8fae");
  }
  circle(head, 11, FACE);
  poly([[hx + 10, hy - 4], [hx + 4, hy - 11], [hx - 6, hy - 10], [hx - 11, hy - 3], [hx - 10, hy + 5],
        [hx - 5, hy + (kind === "girl" ? 9 : 3)], [hx - 3, hy - 3], [hx + 6, hy - 4]], c.hair);
  if (kind === "boy") poly([[hx - 10, hy - 4], [hx - 6, hy - 12], [hx + 6, hy - 12], [hx + 10, hy - 6], [hx + 17, hy - 5], [hx + 16, hy - 3]], c.shoe);
  circle([hx - 2, hy + 1], 2.6, FACE);                       // 耳
  circle([hx + 6, hy - 1], 1.5, EYE);                        // 目
  g.fillStyle = CHEEK; g.beginPath(); g.ellipse(...P([hx + 5.2, hy + 3.8]), 2.3 * scale, 1.3 * scale, 0, 0, 7); g.fill();
  line([hx + 7, hy + 5], [hx + 9.5, hy + 4.5], 1.4, EYE);   // 口
  arm(phase, true);                                          // 前の腕
}

function animateRunners(now) {
  const cv = $("runners");
  if (cv && !window.RUNNERS_3D && !$("login").hidden) {
    const w = cv.clientWidth, h = cv.clientHeight, dpr = window.devicePixelRatio || 1;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = w * dpr; cv.height = h * dpr; }
    const g = cv.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
    const k = Math.max(w / 400, h / 380), ox = (w - 400 * k) / 2, oy = h - 380 * k;   // 背景の絵と位置をそろえる
    drawRunner(g, "girl", ox + 130 * k, oy + 358 * k, now / 1000, 1.15 * k);
    drawRunner(g, "boy", ox + 250 * k, oy + 358 * k, now / 1000, 1.2 * k);
  }
  requestAnimationFrame(animateRunners);
}
requestAnimationFrame(animateRunners);
