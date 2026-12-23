# 朝ランツアーのコースプランナー（第11回のひな形2をもとに作成）
# ホテルや旅行会社が、観光客と名所を走って回る「朝ラン」のコースを作るためのアプリ。
# 走りたい距離を決めて、行きたい名所をクリックで選ぶと、bitDP がいちばん短い回り方を出す。
# 第13回: 同じ名所を貪欲法（第9回）と bitDP（第10回）の両方に渡し、2つのコースを左右に並べて比べる。
#         名所の数を変えて何回も比べたグラフも出せる。
#
# 画面はパソコン向けの横長。ニックネームでログイン → 左のメニューでページを切り替える。
# 使い方（窓の中）
#   名所の丸・ボタン    : 行きたい名所に入れる / 外す（東京駅は出発点なので外れない）
#   左のメニュー / 1〜5 : コース・比べる・グラフ・2倍3倍・説明 を切り替える
#   −／＋（← →）       : 走りたい距離を 1km ずつ    −／＋（↑ ↓）: ペースを15秒ずつ
#   おまかせ（A）       : 目標の距離に収まるように、名所を自動で選ぶ    全部外す（C）
#   走らせる（スペース）: 比べるページで、2人が2つのコースを同じ速さで走る    R : 最初に戻す    T : チュートリアル    Esc を2回 : 終わる
import ctypes
import glob
import json
import math
import os
import random
import sys
import time
from itertools import permutations

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")   # pygame のあいさつ文を出さない
import pygame  # noqa: E402
import pygame.freetype  # noqa: E402
import pygame.gfxdraw  # noqa: E402

# ★ 窓のいちばん上に出る題名
TITLE = "朝ランツアーのコースプランナー"

# ★ 選べる名所 (名前, 緯度, 経度)。0番が出発して最後に戻る場所
#   緯度・経度は地図アプリで調べた、おおよその値（入口や広場のあたり）
PLACES = [
    ("東京駅", 35.6812, 139.7671),
    ("皇居 二重橋", 35.6797, 139.7530),
    ("日比谷公園", 35.6736, 139.7560),
    ("東京タワー", 35.6586, 139.7454),
    ("築地本願寺", 35.6665, 139.7720),
    ("日本橋", 35.6840, 139.7745),
    ("両国国技館", 35.6969, 139.7934),
    ("神田明神", 35.7020, 139.7679),
    # 第12回で足した名所（朝ランで人気の場所）
    ("銀座四丁目", 35.6717, 139.7650),
    ("国会議事堂", 35.6759, 139.7449),
    ("浜離宮恩賜庭園", 35.6600, 139.7633),
    ("隅田川 清洲橋", 35.6818, 139.7905),
    # 展示で選べるように足した名所
    ("秋葉原", 35.6984, 139.7731),
    ("北の丸公園", 35.6915, 139.7500),
    ("月島もんじゃ通り", 35.6633, 139.7826),
]

# 緯度・経度を、地図の目もり (x, y) に直すための値（1目もり = KM_PER_UNIT km）
KM_PER_UNIT = 0.4            # ★ 地図の1目もりは何kmか
LAT0, LON0 = 35.7055, 139.7225   # 地図の左上（x=0, y=0）の緯度・経度
KM_PER_LAT = 111.0               # 緯度1度 ≒ 111km
KM_PER_LON = 111.32 * math.cos(math.radians(35.68))   # 東京では経度1度 ≒ 90km


def from_latlon(lat, lon):
    """緯度・経度 → 地図の目もり (x, y)。x は東へ、y は南へいくほど大きい。"""
    return (round((lon - LON0) * KM_PER_LON / KM_PER_UNIT, 3), round((LAT0 - lat) * KM_PER_LAT / KM_PER_UNIT, 3))


# 計算に使う形 (名前, x, y) にそろえる。アルゴリズムの関数は第11回のまま使える
SPOTS = [(name, *from_latlon(lat, lon)) for name, lat, lon in PLACES]

START_CHOSEN = range(12)   # ★ 窓を開いたときに選んである名所（番号）。ここでは第12回の12か所
START_TARGET_KM = 17       # ★ 最初の「走りたい距離」（km）
TARGET_MIN, TARGET_MAX = 2, 30
JUST_KM = 1.0              # ★ 目標との差がこれ以内なら「ぴったり」

WEIGHT_KG = 60      # ★ 消費カロリーの計算に使う体重（kg）。だれか1人ではなく、目安の値
START_PACE = 390    # ★ 最初のペース（1kmを何秒で走るか）。390秒 = 6分30秒
FASTEST, SLOWEST, PACE_STEP = 180, 600, 15   # ペースの範囲（3分〜10分）と、1回で変わる秒数

MAX_SPOTS = 16      # bitDP の表が大きくなりすぎないように、地点はここまで


def distance(a, b):
    """2つの地点の間のまっすぐな距離。地点は (名前, x, y) なので、[1:3] が (x, y)。"""
    return math.dist(a[1:3], b[1:3])


def route_length(spots, route):
    """route（地点の番号の並び。最後は0番に戻る）の長さの合計。"""
    return sum(distance(spots[route[i]], spots[route[i + 1]]) for i in range(len(route) - 1))


def greedy(spots):
    """貪欲法（第9回）: いまいる地点からいちばん近い、まだ行っていない地点へ進む。"""
    route = [0]
    left = set(range(1, len(spots)))
    while left:
        here = spots[route[-1]]
        nearest = min(left, key=lambda j: distance(here, spots[j]))
        route.append(nearest)
        left.remove(nearest)
    return route + [0]


def bit_dp(spots):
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
    return trace_back(came_from, full, last) + [0]


def trace_back(came_from, visited, here):
    """came_from を最後の地点から逆にたどって、0番から始まる順番にする。"""
    route = []
    while here != -1:
        route.append(here)
        before = came_from[visited][here]     # here の1つ前にいた地点
        visited = visited & ~(1 << here)      # here のけたを0にして、1つ前の状態に戻る
        here = before
    return route[::-1]


def check_all_orders(spots):
    """全探索（第8回）: 0番以外の並べ方を全部ためして、いちばん短いルートの長さを返す。
    bit_dp の答えが本当に最短かを確かめるためだけに使う（8か所くらいまでにしないと時間がかかる）。"""
    best = math.inf
    for order in permutations(range(1, len(spots))):
        best = min(best, route_length(spots, [0, *order, 0]))
    return best


def verify(spots, size=8):
    """先頭の size か所だけを使い、bit_dp の長さと全探索の長さが同じかをターミナルに出す。"""
    small = spots[:size]
    dp_km = route_length(small, bit_dp(small)) * KM_PER_UNIT
    all_km = check_all_orders(small) * KM_PER_UNIT
    mark = "一致（bitDP は最短）" if abs(dp_km - all_km) < 1e-9 else "ちがう！ bit_dp を見直す"
    print(f"確かめ: 先頭{len(small)}か所で bitDP {dp_km:.2f}km / 全探索 {all_km:.2f}km → {mark}")


ALGORITHMS = {"1": ("貪欲法", greedy), "2": ("bitDP", bit_dp)}


def solve(spots, key):
    """key のアルゴリズムで解き、ルート・距離(km)・計算にかかった時間をまとめて返す。
    第13回: 2つのやり方を比べるときの「同じものさし」。どちらもこの関数で測る。"""
    name, func = ALGORITHMS[key]
    if len(spots) < 2:
        return {"name": name, "route": [0, 0], "km": 0.0, "sec": 0.0}
    begin = time.perf_counter()
    route = func(spots)
    sec = time.perf_counter() - begin
    return {"name": name, "route": route, "km": route_length(spots, route) * KM_PER_UNIT, "sec": sec}


def run_minutes(km, pace):
    """km を pace（1kmあたりの秒数）で走ったときの、予想タイム（分）。"""
    return km * pace / 60


def calories(km):
    """走って消費するカロリーの目安（kcal）。「体重kg × 距離km」の簡単な式を使う。"""
    return WEIGHT_KG * km


def pace_text(pace):
    """390 → 「6分30秒」のように、ペースを読みやすくする。"""
    return f"{pace // 60}分{pace % 60:02d}秒"


def compare(spots):
    """第13回: 同じ名所を貪欲法と bitDP の両方に渡し、同じものさし（solve）で測った結果を返す。"""
    return {key: solve(spots, key) for key in ALGORITHMS}


def report_compare(spots, results, pace):
    """ターミナルに、2つのやり方の結果を表にして出す。"""
    print(f"--- {len(spots)}か所で比べる ---")
    for key in ALGORITHMS:
        r = results[key]
        names = " → ".join(spots[i][0] for i in r["route"])
        print(f"{r['name']:<4} 距離 {r['km']:5.1f}km  予想タイム {run_minutes(r['km'], pace):4.0f}分"
              f"  計算時間 {r['sec'] * 1000:8.2f}ミリ秒   {names}")
    print("→ " + finding(results, pace))


def minutes_gap(results, pace):
    """予想タイムの差（分）。画面に出す「113分」「118分」と合うように、丸めてから引く。"""
    return round(run_minutes(results["1"]["km"], pace)) - round(run_minutes(results["2"]["km"], pace))


def km_gap(results):
    """コースの長さの差（km）。画面に出す「10.2km」「12.1km」と合うように、丸めてから引く。"""
    return round(results["1"]["km"], 1) - round(results["2"]["km"], 1)


def finding(results, pace):
    """比べた数から、分かったことを1文にする。"""
    dp, gr = results["2"], results["1"]
    diff = km_gap(results)
    if diff < 0.05:
        head = "この名所だと、どっちも同じ長さのコースになった"
    else:
        head = f"bitDP のほうが {diff:.1f}km（{minutes_gap(results, pace)}分）短かった"
    return head + f"。でも計算は貪欲法のほうが速い（bitDP {dp['sec'] * 1000:.1f}ms、貪欲法 {gr['sec'] * 1000:.2f}ms）"


def compare_sizes(trials=3, seed=13):
    """第13回: 名所の数を 4〜15 か所に変えながら、でたらめに選んだ名所で何回も比べ、平均を返す。
    random.Random(seed) を使うので、毎回同じ名所の組み合わせで測れる。"""
    rng = random.Random(seed)
    rows = []
    for n in range(4, len(SPOTS) + 1):
        total = {key: [0.0, 0.0] for key in ALGORITHMS}
        for _ in range(trials):
            picked = {0} | set(rng.sample(range(1, len(SPOTS)), n - 1))
            for key, r in compare(chosen_spots(picked)).items():
                total[key][0] += r["km"]
                total[key][1] += r["sec"] * 1000
        rows.append({"n": n, **{key: (km / trials, ms / trials) for key, (km, ms) in total.items()}})
        print(f"{n:2d}か所: bitDP {rows[-1]['2'][0]:5.1f}km {rows[-1]['2'][1]:8.1f}ms ／ "
              f"貪欲法 {rows[-1]['1'][0]:5.1f}km {rows[-1]['1'][1]:6.2f}ms（{trials}回の平均）")
    return rows


def sizes_finding(rows):
    """何回も比べた表から、分かったことを2つの文にする。"""
    longer = sum((r["1"][0] - r["2"][0]) / r["2"][0] for r in rows) / len(rows) * 100
    first = f"貪欲法は、平均で {longer:.0f}% 遠回りになる"
    second = f"でも計算は速い。{rows[-1]['n']}か所だと、bitDP は約{rows[-1]['2'][1] / 1000:.0f}秒、貪欲法は一瞬"
    return first, second


SCALE_SIZES = (5, 10, 15)                       # 1倍・2倍・3倍（東京駅をふくむ名所の数）


def scale_test():
    """名所を 5 → 10 → 15か所（2倍・3倍）にしたとき、3つのやり方の計算がどう増えるかを測る。
    同じ名所（SPOTS の先頭から n か所）を使う。全探索は15か所だと終わらないので、10か所の時間から計算した目安にする。"""
    rows = []
    for n in SCALE_SIZES:
        spots = SPOTS[:n]
        begin = time.perf_counter()
        for _ in range(200):                    # 貪欲法は速すぎるので、200回やって平均する
            greedy(spots)
        greedy_sec = (time.perf_counter() - begin) / 200
        begin = time.perf_counter()
        bit_dp(spots)
        dp_sec = time.perf_counter() - begin
        orders = math.factorial(n - 1)          # 全探索がためす並べ方の数
        if n <= 10:
            begin = time.perf_counter()
            check_all_orders(spots)
            all_sec, guess = time.perf_counter() - begin, False
        else:                                   # 1通りあたりの時間 × 並べ方の数 で見つもる
            all_sec, guess = rows[-1]["全探索"][1] / rows[-1]["orders"] * orders, True
        rows.append({"n": n, "orders": orders, "guess": guess,
                     "貪欲法": (n * n, greedy_sec), "bitDP": (n * n * 2 ** n, dp_sec), "全探索": (orders, all_sec)})
    return rows


def time_text(sec):
    """秒を、一瞬・秒・分・時間・日の読みやすい形にする。"""
    if sec < 0.01:
        return "一瞬"
    if sec < 1:
        return f"{sec:.2f}秒"
    if sec < 60:
        return f"{sec:.1f}秒"
    if sec < 3600:
        return f"約{sec / 60:.0f}分"
    if sec < 86400:
        return f"約{sec / 3600:.1f}時間"
    return f"約{sec / 86400:.0f}日"


def count_text(n):
    """大きい数を「億・万」で読めるようにする。"""
    if n >= 10 ** 8:
        return f"約{n / 10 ** 8:.0f}億"
    if n >= 10 ** 4:
        return f"約{n / 10 ** 4:.0f}万"
    return f"{n:,}"


def chosen_spots(chosen):
    """選んだ名所の番号の集まりから、計算に渡す名所のリストを作る（0番の東京駅がいつも先頭）。"""
    return [SPOTS[i] for i in sorted(chosen)]


def judge(km, target):
    """コースの長さと走りたい距離を比べて、(ひとこと, 色の名前) を返す。"""
    if abs(km - target) <= JUST_KM:
        return f"目標 {target}km にぴったり！ このコースで走ろう", "good"
    if km < target:
        return f"目標 {target}km まで、あと {target - km:.1f}km 走れる（名所を足してみよう）", "short"
    return f"目標 {target}km より {km - target:.1f}km 長い（名所を減らすか、目標をのばそう）", "over"


def auto_pick(target):
    """おまかせ: 東京駅から始めて、コースののびがいちばん小さい名所を1つずつ足していく。
    足すと目標の距離をこえるところで止める。コースを作り直すたびに bitDP を使うと遅いので、
    ここでは「いまの順番のどこかに1か所はさみこむ」簡単な見積もりを使い、最後に bitDP で並べ直す。"""
    route, chosen = [0, 0], {0}
    while len(chosen) < len(SPOTS):
        best = None
        for c in range(1, len(SPOTS)):
            if c in chosen:
                continue
            for k in range(len(route) - 1):     # route[k] と route[k+1] の間にはさむ
                a, b = SPOTS[route[k]], SPOTS[route[k + 1]]
                grow = distance(a, SPOTS[c]) + distance(SPOTS[c], b) - distance(a, b)
                if best is None or grow < best[0]:
                    best = (grow, c, k)
        grow, c, k = best
        new_route = route[:k + 1] + [c] + route[k + 1:]
        if route_length(SPOTS, new_route) * KM_PER_UNIT > target:
            break                                # これ以上足すと目標をこえる
        route, chosen = new_route, chosen | {c}
    return chosen


# ------------------------------------------------------------
# ここから下は画面を描く部分
#   パソコン向けの横長の画面。左のメニューで5つのページを切り替える。
#   位置と大きさは全部「目もり」（1200 × 680）で書き、Pen が画面の細かさ（Retina なら約2倍）に合わせて描く。
#   こうすると、文字も線も画像もぼやけたりギザギザになったりしない。
# ------------------------------------------------------------
W, H = 1200, 680
SIDE = 184                                      # 左のメニューの幅
X0, Y0, PAGE_W, PAGE_H = SIDE + 24, 92, W - SIDE - 48, H - 92 - 22      # ページの中身を描く場所
FOLDER = os.path.dirname(os.path.abspath(__file__))
MAP_FILE = os.path.join(FOLDER, "tokyo_map.json")
ASSETS = os.path.join(FOLDER, "docs", "assets")     # 走る2人と背景の絵（Web 版と同じものを使う）
FONT_FILES = ["/System/Library/Fonts/ヒラギノ角ゴシック W5.ttc", "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", "C:/Windows/Fonts/meiryob.ttc", "C:/Windows/Fonts/YuGothB.ttc"]
MINCHO_FILE, MINCHO_BOLD = "/System/Library/Fonts/ヒラギノ明朝 ProN.ttc", 2      # 見出しの明朝体（2 = 太い W6）

# カフェの色: クリーム・エスプレッソ・デニム・テラコッタ・オリーブ
INK, SUB, GRAY, WHITE = (47, 39, 35), (117, 103, 91), (179, 166, 149), (255, 253, 248)
BG, SOFT, LINE, DARK, LEMON = (245, 239, 228), (235, 227, 212), (223, 213, 196), (70, 58, 51), (246, 227, 180)
CREAM, LATTE, BEIGE, SAND, RED = (246, 239, 226), (200, 185, 165), (233, 223, 204), (205, 191, 169), (200, 104, 60)
BLUE, BLUE_INK, PALE = (91, 130, 184), (54, 95, 150), (230, 237, 244)       # bitDP の色（線 / 字 / うすい）
ORANGE, ORANGE_INK = (208, 120, 76), (173, 82, 40)                          # 貪欲法の色
PURPLE, PURPLE_INK, GREEN, GREEN_INK = (154, 155, 108), (98, 102, 63), (201, 165, 92), (132, 101, 33)     # 全探索（オリーブ）/ 道さがし（からし色）
BEST = (85, 112, 47)                                                        # ◎ の色
JUDGE_COLOR = {"good": (213, 220, 180), "short": (203, 217, 232), "over": (240, 198, 173)}
LAND, WATER, PARK, RAIL = (243, 236, 223), (200, 217, 221), (219, 224, 196), (216, 204, 187)
ROAD_STYLE = [((230, 207, 174), 6), ((238, 223, 198), 5), (WHITE, 3), (WHITE, 2)]   # 太い道 → 細い道
AREA_NAMES = [("皇居", 35.6845, 139.7535, (127, 140, 92)), ("隅田川", 35.6905, 139.7976, (111, 143, 160)),
              ("東京湾", 35.6555, 139.7775, (111, 143, 160))]
# [メニューの名前, 題名, 何をする画面か, 操作]
TABS = [("コース", "一番短い朝ランコースを作る", "東京駅を出て、選んだ名所を全部回って、東京駅にもどる", "行きたい名所を押してみてください"),
        ("比べる", "2つの回り方を比べる", "近い所から順に回っても、一番短いとは限らない", ""),
        ("グラフ", "名所が増えるとどうなる？", "4〜15か所で3回ずつ比べた平均（前もって測った数）", ""),
        ("2倍3倍", "名所が2倍・3倍になると", "計算にかかる時間は、やり方で全然ちがう", "「どうして？」で理由が出る"),
        ("説明", "この作品のしくみ", "コースの決め方と、アプリの使い方", "")]


def wrap(font, text, width):
    """text を width ピクセルにおさまるように、何行かに分ける。"""
    lines, line = [], ""
    for ch in text:
        if font.size(line + ch)[0] > width and ch not in "、。）」・":   # 句読点は行の頭に来ないようにする
            cut = len(line)
            while cut > 0 and line[cut - 1].isascii() and line[cut - 1].isalnum() and ch.isascii():
                cut -= 1                            # 英数字（bitDP など）の途中では切らない
            cut = cut or len(line)
            lines.append(line[:cut])
            line = line[cut:] + ch
        else:
            line += ch
    return lines + [line]


class Mincho:
    """見出しの明朝体。pygame.font では太い字を選べないので freetype で読み、同じ使い方にそろえる。"""

    def __init__(self, px):
        self.f = pygame.freetype.Font(MINCHO_FILE, px, font_index=MINCHO_BOLD)
        self.f.origin = True
        self.up, self.down = math.ceil(self.f.get_sized_ascender()), math.ceil(-self.f.get_sized_descender())

    def size(self, text):
        return math.ceil(sum(m[4] for m in self.f.get_metrics(text) if m)), self.up + self.down

    def render(self, text, smooth, color):
        img = pygame.Surface(self.size(text), pygame.SRCALPHA)
        img.fill((*color, 0))
        self.f.render_to(img, (0, self.up), text, color)
        return img


class Pen:
    """目もり（1200 × 680）で命令すると、画面の細かさに合わせてなめらかに描く道具。"""

    def __init__(self, scale):
        self.s = scale
        self.surf = pygame.Surface((round(W * scale), round(H * scale)), depth=32)
        self.fonts, self.discs, self.texts, self.pics = {}, {}, {}, {}

    def r(self, v):
        return round(v * self.s)

    def font(self, size, heavy=False):
        key = (size, heavy)
        if key not in self.fonts and heavy and os.path.exists(MINCHO_FILE):
            self.fonts[key] = Mincho(self.r(size))
        if key not in self.fonts:
            path = next((p for p in FONT_FILES if os.path.exists(p)), None)
            self.fonts[key] = (pygame.font.Font(path, self.r(size)) if path else
                               pygame.font.SysFont("hiraginosans,meiryo,yugothic,notosanscjkjp", self.r(size)))
        return self.fonts[key]

    def width(self, text, size, heavy=False):
        return self.font(size, heavy).size(text)[0] / self.s

    def text(self, x, y, text, size, color=INK, align="l", heavy=False):
        """文字。y は文字の上下のまん中。align: l=左そろえ c=中央 r=右そろえ。次に書ける x を返す。"""
        key = (text, size, color, heavy)
        if key not in self.texts:
            if len(self.texts) > 900:
                self.texts.clear()
            self.texts[key] = self.font(size, heavy).render(text, True, color)
        img = self.texts[key]
        left = self.r(x) - {"l": 0, "c": img.get_width() // 2, "r": img.get_width()}[align]
        self.surf.blit(img, (left, self.r(y) - img.get_height() // 2))
        return x + img.get_width() / self.s

    def para(self, x, y, text, size, width, color=INK, gap=None):
        """長い文を、幅におさまるように折り返して書く。y は1行目のまん中。次の行の y を返す。"""
        gap = gap or size * 1.6
        for line in wrap(self.font(size), text, self.r(width)):
            self.text(x, y, line, size, color)
            y += gap
        return y

    def disc(self, px, color):
        """半径 px ピクセルのなめらかな丸（4倍で描いて小さくする）。"""
        key = (px, color)
        if key not in self.discs:
            big = pygame.Surface((px * 8, px * 8), pygame.SRCALPHA)
            big.fill((*color[:3], 0))
            pygame.draw.circle(big, color, (px * 4, px * 4), px * 4)
            self.discs[key] = pygame.transform.smoothscale(big, (px * 2, px * 2))
        return self.discs[key]

    def circle(self, x, y, radius, color, ring=None, width=2):
        if ring:
            self.circle(x, y, radius, ring)
            radius -= width
        px = max(1, self.r(radius))
        self.surf.blit(self.disc(px, color), (self.r(x) - px, self.r(y) - px))

    def box(self, x, y, w, h, color, radius=16, border=None, width=1):
        """角の丸い四角。"""
        if border:
            self.box(x, y, w, h, border, radius)
            x, y, w, h, radius = x + width, y + width, w - width * 2, h - width * 2, radius - width
        l, t, r, b = self.r(x), self.r(y), self.r(x + w), self.r(y + h)
        q = min(self.r(radius), (r - l) // 2, (b - t) // 2)
        if q < 2:
            pygame.draw.rect(self.surf, color, (l, t, max(1, r - l), max(1, b - t)))
            return
        pygame.draw.rect(self.surf, color, (l + q, t, r - l - q * 2, b - t))
        pygame.draw.rect(self.surf, color, (l, t + q, r - l, b - t - q * 2))
        d = self.disc(q, color)
        for px, py, area in ((l, t, (0, 0, q, q)), (r - q, t, (q, 0, q, q)), (l, b - q, (0, q, q, q)), (r - q, b - q, (q, q, q, q))):
            self.surf.blit(d, (px, py), area)

    def line(self, points, width, color, dash=None):
        """太い線（はしは丸い）。dash=(線, すき間) で点線になる。"""
        half = width * self.s / 2
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            seg = math.dist((x1, y1), (x2, y2))
            if not seg:
                continue
            ux, uy, pos = (x2 - x1) / seg, (y2 - y1) / seg, 0
            while pos < seg:
                end = min(seg, pos + dash[0]) if dash else seg
                a = ((x1 + ux * pos) * self.s, (y1 + uy * pos) * self.s)
                b = ((x1 + ux * end) * self.s, (y1 + uy * end) * self.s)
                quad = [(a[0] - uy * half, a[1] + ux * half), (b[0] - uy * half, b[1] + ux * half),
                        (b[0] + uy * half, b[1] - ux * half), (a[0] + uy * half, a[1] - ux * half)]
                pygame.gfxdraw.aapolygon(self.surf, quad, color)
                pygame.gfxdraw.filled_polygon(self.surf, quad, color)
                if half > 1.5:
                    for q in (a, b):
                        self.circle(q[0] / self.s, q[1] / self.s, width / 2, color)
                pos = end + dash[1] if dash else seg

    def poly(self, points, color):
        pts = [(x * self.s, y * self.s) for x, y in points]
        pygame.gfxdraw.aapolygon(self.surf, pts, color)
        pygame.gfxdraw.filled_polygon(self.surf, pts, color)

    def card(self, x, y, w, h):
        self.box(x, y, w, h, WHITE, 10, LINE)

    def button(self, x, y, w, h, text, main=False, size=15):
        if main:
            self.box(x, y, w, h, INK, h / 2)
        else:
            self.box(x, y, w, h, WHITE, h / 2, LINE, 2)
        self.text(x + w / 2, y + h / 2, text, size, CREAM if main else INK, "c")
        return pygame.Rect(x, y, w, h)

    def stepper(self, x, y, w, value, act, size=19, fill=SOFT):
        """[−] 値 [＋]。y は上下のまん中。"""
        out = []
        for cx, mark, sign in ((x + 19, "−", -1), (x + w - 19, "＋", 1)):
            self.circle(cx, y, 18, fill)
            self.line([(cx - 6, y), (cx + 6, y)], 2.4, INK)
            if sign > 0:
                self.line([(cx, y - 6), (cx, y + 6)], 2.4, INK)
            out.append((pygame.Rect(cx - 21, y - 21, 42, 42), (act[0], act[1] * sign)))
        self.text(x + w / 2, y, value, size, INK, "c")
        return out


# ---------- 走る2人と背景 ----------
FRAME_W, FRAME_H, FRAME_COLS, FRAMES, STEP_SEC = 560, 800, 8, 48, 0.8    # 1コマの大きさ・横のコマ数・1歩のコマ数・1歩の秒数


def picture(pen, name):
    """docs/assets の絵を読む。無ければ None（絵なしで動く）。"""
    key = ("file", name)
    if key not in pen.pics:
        path = os.path.join(ASSETS, name + ".webp")
        try:
            pen.pics[key] = pygame.image.load(path)
        except (pygame.error, FileNotFoundError):
            print(f"絵が読めないので、絵なしで表示する: {path}")
            pen.pics[key] = None
    return pen.pics[key]


def person(pen, kind, x, ground, height, sec, lag=0.0):
    """走る人を1コマ描く。(x, ground) が足もと。同じ大きさの絵は作っておいて使い回す。"""
    i = int((sec / STEP_SEC + lag) * FRAMES) % FRAMES
    key = ("run", kind, height, i)
    if key not in pen.pics:
        sheet = picture(pen, "runner_" + kind)
        area = (i % FRAME_COLS * FRAME_W, i // FRAME_COLS * FRAME_H, FRAME_W, FRAME_H)
        size = (pen.r(height * FRAME_W / FRAME_H), pen.r(height))
        pen.pics[key] = sheet and pygame.transform.smoothscale(sheet.subsurface(area), size)
        if sheet:
            pen.pics[key].set_alpha(255, pygame.RLEACCEL)       # 透明な所を飛ばして描くので、とても速くなる
    if pen.pics[key]:
        pen.surf.blit(pen.pics[key], (pen.r(x) - pen.pics[key].get_width() // 2, pen.r(ground - height * 0.925)))


def warm_up(pen):
    """走る2人の絵を先に全部作っておく（動いている途中で作ると、カクッと止まって見えるため）。"""
    for kind, heights in (("girl", (420, 70)), ("boy", (430, 70))):
        for height in heights:
            for i in range(FRAMES):
                person(pen, kind, -999, 0, height, (i + 0.5) / FRAMES * STEP_SEC)
        pen.pics[("file", "runner_" + kind)] = None         # もとの大きい絵は、もう使わないので手放す


def scene(pen, w, t):
    """朝のカフェ通り。遠い絵ほどゆっくり流す。道の速さは、着地した足が動く速さと同じにして、すべって見えないようにする。"""
    pen.surf.set_clip((0, 0, pen.r(w), pen.surf.get_height()))
    for name, top, speed in (("sky", 0, 0), ("city", 96, 14), ("shops", 120, 230), ("road", 520, 538)):
        key = ("scene", name)
        if key not in pen.pics:
            img = picture(pen, name)
            size = img and ((pen.r(w), pen.r(H)) if name == "sky" else (pen.r(img.get_width() / 2), pen.r(img.get_height() / 2)))
            img = img and pygame.transform.smoothscale(img, size)
            if img and name in ("sky", "road"):     # すき間のない絵は、透明の情報を外して速くする
                flat = pygame.Surface(size, depth=32)
                flat.blit(img, (0, 0))
                img = flat
            elif img:
                img.set_alpha(255, pygame.RLEACCEL)
            pen.pics[key] = img
        img = pen.pics[key]
        if not img:
            pen.surf.fill((236, 217, 192)) if name == "sky" else None
            continue
        x = -(round(t * speed * pen.s) % img.get_width())
        while x < pen.r(w):
            pen.surf.blit(img, (x, pen.r(top)))
            x += img.get_width()
    person(pen, "boy", w / 2 + 146, 592, 430, t, 0.36)
    person(pen, "girl", w / 2 - 146, 630, 420, t)
    pen.surf.set_clip(None)


def draw_login(pen, st):
    t, left = st.get("t", 0), W - 420
    scene(pen, left, t)
    pen.text(44, 68, "朝ランツアー", 54, INK, heavy=True)
    pen.text(46, 116, "東京の名所をめぐる、朝ランのコースプランナー", 17)
    pygame.draw.rect(pen.surf, WHITE, (pen.r(left), 0, pen.surf.get_width() - pen.r(left), pen.surf.get_height()))
    x, w = left + 52, 316
    pen.text(x, 118, "MORNING RUN & COFFEE", 12, SUB)
    pen.text(x, 156, "ようこそ", 32, heavy=True)
    pen.text(x, 216, "ニックネーム", 14, SUB)
    pen.box(x, 234, w, 54, WHITE, 8, SAND, 2)
    tx = pen.text(x + 16, 261, st["name_in"], 18) if st["name_in"] else x + 16
    if st["typing"]:                            # 変換中の文字（下線つき）
        end = pen.text(tx, 261, st["typing"], 18, SUB)
        pen.line([(tx, 276), (end, 276)], 1.5, SUB)
        tx = end
    if not st["name_in"] and not st["typing"]:
        pen.text(x + 20, 261, "例）ゆうき", 18, (164, 150, 138))
    if int(t * 2) % 2 == 0:
        pen.line([(tx + 1, 249), (tx + 1, 273)], 2, ORANGE)
    pen.text(x, 318, "走りたい距離", 14, SUB)
    pen.box(x, 336, w, 54, SOFT, 27)
    buttons = pen.stepper(x + 8, 363, w - 16, f"{st['target']} km", ("target", 1), 22, WHITE)
    buttons.append((pen.button(x, 418, w, 56, "はじめる", True, 18), ("login",)))
    pen.text(x + w / 2, 502, "ゲストではじめる", 15, BLUE_INK, "c")
    buttons.append((pygame.Rect(x + 60, 486, w - 120, 32), ("guest",)))
    pen.text(x + w / 2, 546, "名前は画面に出すだけ。保存も送信もしない", 13, SUB, "c")
    return buttons


# ---------- 地図 ----------
def map_box(w, h):
    """名所が全部入る四角（地図の目もり）を、画面の形に合わせて広げて返す。(左, 上, 1目もりの大きさ)"""
    xs, ys = [s[1] for s in SPOTS], [s[2] for s in SPOTS]
    left, right, top, bottom = min(xs) - 1, max(xs) + 2.6, min(ys) - 2.1, max(ys) + 1.7
    size = min(w / (right - left), h / (bottom - top))
    return (left + right) / 2 - w / size / 2, (top + bottom) / 2 - h / size / 2, size


def map_picture(pen, w, h):
    """地図の背景（1回だけ描いて、とっておく）。2倍の大きさで描いて小さくするので、道の線がなめらかになる。"""
    key = ("map", w, h)
    if key in pen.pics:
        return pen.pics[key]
    left, top, size = map_box(w, h)
    k = size * pen.s * 2
    big = pygame.Surface((pen.r(w) * 2, pen.r(h) * 2), depth=32)
    big.fill(LAND)
    if os.path.exists(MAP_FILE):
        with open(MAP_FILE, encoding="utf-8") as f:
            data = json.load(f)

        def pts(line):
            return [((x - left) * k, (y - top) * k) for x, y in line]
        for name, color in (("parks", PARK), ("water", WATER)):
            for poly in data[name]:
                if len(poly) > 2:
                    pygame.draw.polygon(big, color, pts(poly))
        lines = [(WATER, 3, data["rivers"]), (RAIL, 2, data["rail"])]
        lines += [(*ROAD_STYLE[level], data["roads"][level]) for level in (3, 2, 1, 0)]    # 細い道から描いて、太い道を上にのせる
        for color, width, group in lines:
            px = max(1, round(width * k / 40))
            for line in group:
                pygame.draw.lines(big, color, False, pts(line), px)
                if px > 4:
                    for p in pts(line):         # 曲がり角のすき間をうめる
                        pygame.draw.circle(big, color, p, px // 2)
    img = pygame.transform.smoothscale(big, (pen.r(w), pen.r(h)))
    keep, pen.surf = pen.surf, img
    for name, lat, lon, color in AREA_NAMES:
        x, y = from_latlon(lat, lon)
        pen.text((x - left) * size, (y - top) * size, name, 13, color, "c")
    pen.surf = keep
    pen.pics[key] = img
    return img


def walk(points, every):
    """折れ線の上を歩き、every ごとに (位置, 向きの角度) を返す。矢印や1kmの印に使う。"""
    out, left = [], every
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        seg = math.dist((x1, y1), (x2, y2))
        pos = 0.0
        while seg - pos >= left:
            pos += left
            t = pos / seg
            out.append(((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t), math.atan2(y2 - y1, x2 - x1)))
            left = every
        left -= seg - pos
    return out


def order_of(st, key="2"):
    """名所の番号 → 回る順番"""
    numbers = sorted(st["chosen"])
    return {numbers[i]: o for o, i in enumerate(st["results"][key]["route"][:-1])}


def draw_map(pen, st, x, y, w, h, key, course=True, busy=False):
    """地図を1枚描く。key: "2"=bitDP "1"=貪欲法。course=True なら名前と1kmの印も出し、丸がボタンになる。"""
    pen.surf.blit(map_picture(pen, w, h), (pen.r(x), pen.r(y)))
    left, top, size = map_box(w, h)

    def at(spot):
        return x + (spot[1] - left) * size, y + (spot[2] - top) * size
    numbers, color = sorted(st["chosen"]), BLUE if key == "2" else ORANGE
    points = [] if busy else [at(SPOTS[numbers[i]]) for i in st["results"][key]["route"]]
    pen.surf.set_clip((pen.r(x), pen.r(y), pen.r(w), pen.r(h)))
    if len(numbers) >= 2 and points:
        pen.line(points, 10, WHITE)
        pen.line(points, 6, color, None if key == "2" else (12, 9))
        if key == "2":
            for (px, py), a in walk(points, 52):        # 進む向き
                pen.line([(px + 5 * math.cos(a + d), py + 5 * math.sin(a + d)) if d else (px + 4 * math.cos(a), py + 4 * math.sin(a))
                          for d in (2.5, 0, -2.5)], 1.8, WHITE)
        if course:
            for n, ((px, py), _) in enumerate(walk(points, size / KM_PER_UNIT), start=1):   # 1kmごとの印
                pen.circle(px, py, 10, DARK, LEMON)
                pen.text(px, py, str(n), 11, LEMON, "c")
    order, buttons, places = {} if busy else order_of(st, key), [], []
    for i, spot in enumerate(SPOTS):
        px, py = at(spot)
        on = i in st["chosen"]
        if not on and not course:
            continue
        radius = 13 if i == 0 else 12 if course else 11
        if not on and st["tour"] == 1:          # チュートリアルの2番目: 「＋」を目立たせる
            pen.circle(px, py, radius + 7, ORANGE, WHITE)
        if on:
            pen.circle(px, py, radius + 2, DARK if i == 0 else BLUE_INK if key == "2" else ORANGE_INK, WHITE)
        else:
            pen.circle(px, py, radius, WHITE, GRAY)
        pen.text(px, py, "S" if i == 0 else str(order.get(i, "")) if on else "+", 13,
                 LEMON if i == 0 else WHITE if on else SUB, "c")
        places.append((spot[0], px, py, on))
        if i and course:
            buttons.append((pygame.Rect(px - 17, py - 17, 34, 34), ("toggle", i)))
    if course or len(numbers) <= 6:             # 名所の名前（比べるページは、少ないときだけ）。ほかの丸や名前と重ならない側（右・左・下・上）に置く
        used = [pygame.Rect(px - 13, py - 13, 26, 26) for _, px, py, _ in places]
        for name, px, py, on in places:
            tw = pen.width(name, 13) + 12
            sides = [(px + 16, py - 10), (px - 16 - tw, py - 10), (px - tw / 2, py + 16), (px - tw / 2, py - 36)]

            def hit(p):
                r = pygame.Rect(p[0], p[1], tw, 20)
                over = [r.clip(u) for u in used]
                return sum(c.w * c.h for c in over) + (500 if p[0] < x + 4 or p[0] + tw > x + w - 4 else 0)
            lx, ly = min(sides, key=hit)
            used.append(pygame.Rect(lx, ly, tw, 20))
            pen.box(lx, ly, tw, 20, DARK if on else WHITE, 7)
            pen.text(lx + 6, ly + 10, name, 13, WHITE if on else DARK)
    km = size / KM_PER_UNIT                     # 縮尺・方位・クレジット
    pen.box(x + 10, y + h - 36, km + 18, 27, WHITE, 8)
    pen.line([(x + 19, y + h - 15), (x + 19 + km, y + h - 15)], 3, DARK)
    pen.text(x + 19 + km / 2, y + h - 26, "1 km", 12, DARK, "c")
    pen.circle(x + w - 24, y + 24, 16, WHITE)
    pen.poly([(x + w - 24, y + 11), (x + w - 30, y + 24), (x + w - 18, y + 24)], RED)
    pen.text(x + w - 24, y + 31, "N", 12, DARK, "c")
    credit = "© OpenStreetMap contributors"
    cw = pen.width(credit, 11)
    pen.box(x + w - cw - 14, y + h - 22, cw + 9, 17, WHITE, 4)
    pen.text(x + w - cw - 10, y + h - 13.5, credit, 11, DARK)
    pen.surf.set_clip(None)
    return buttons, points


def legend(pen, x, y, kinds, gap=20, short=False):
    """色と記号の説明。"""
    names = {"line": "bitDP のコース", "dash": "貪欲法のコース", "km": "1kmごと", "sg": "東京駅（スタート・ゴール）",
             "pick": "選んだ名所（数字は回る順番）", "plus": "選んでいない名所"}
    if short:
        names.update(sg="スタート・ゴール", pick="名所（数字は順番）")
    for kind in kinds:
        if kind == "line":
            pen.line([(x + 3, y), (x + 21, y)], 5, BLUE)
        elif kind == "dash":
            pen.line([(x + 3, y), (x + 21, y)], 5, ORANGE, (4, 9))
        elif kind == "km":
            pen.circle(x + 14, y, 8, DARK, LEMON)
        elif kind == "plus":
            pen.circle(x + 14, y, 8, WHITE, GRAY)
        else:
            pen.circle(x + 14, y, 8, DARK if kind == "sg" else BLUE_INK)
        x = pen.text(x + 29, y, names[kind], 13) + gap
    return x


# ---------- ページ1: コースを作る ----------
def page_course(pen, st, busy):
    results, pace, target, chosen = st["results"], st["pace"], st["target"], st["chosen"]
    side, mw = 372, PAGE_W - 372 - 18
    pen.card(X0, Y0, mw, PAGE_H)
    buttons, _ = draw_map(pen, st, X0 + 1, Y0 + 12, mw - 2, PAGE_H - 54, "2", True, busy)
    legend(pen, X0 + 12, Y0 + PAGE_H - 21, ["line", "km", "sg", "pick"], 16, True)
    x, y = X0 + mw + 18, Y0
    km = results["2"]["km"]
    total, (_, kind) = round(run_minutes(km, pace)), judge(km, target)
    pen.box(x, y, side, 142, INK, 10)      # 今日のコース
    pen.text(x + 20, y + 22, f"{st['name']}さんの今日のコース", 14, LATTE)
    end = pen.text(x + 19, y + 60, f"{km:.1f}", 46, CREAM, heavy=True)
    pen.text(end + 6, y + 70, "km", 18, CREAM)
    short = {"good": "ちょうどいい", "short": f"あと {target - km:.1f}km 走れる", "over": f"{km - target:.1f}km オーバー"}[kind]
    cw = pen.width(short, 15) + 28
    pen.box(x + side - 18 - cw, y + 46, cw, 32, JUDGE_COLOR[kind], 16)
    pen.text(x + side - 18 - cw / 2, y + 62, short, 15, INK, "c")
    for dx, label, value in ((20, "予想タイム", f"{total // 60}時間{total % 60:02d}分"), (156, "名所", f"{len(chosen) - 1}か所"),
                             (250, "カロリー", f"{calories(km):.0f}kcal")):
        pen.text(x + dx, y + 98, label, 13, LATTE)
        pen.text(x + dx, y + 120, value, 19, CREAM)
    y += 152
    order, half = {} if busy else order_of(st), (side - 8) / 2
    for i in range(1, len(SPOTS)):              # 名所のボタン（2列）
        bx, by, on = x + (i - 1) % 2 * (half + 8), y + (i - 1) // 2 * 39, i in chosen
        pen.box(bx, by, half, 34, PALE if on else WHITE, 17, (169, 191, 216) if on else LINE, 2)
        pen.circle(bx + 18, by + 17, 12, BLUE_INK if on else WHITE, None if on else GRAY)
        pen.text(bx + 18, by + 17, str(order.get(i, "")) if on else "+", 13, WHITE if on else SUB, "c")
        pen.text(bx + 37, by + 17, SPOTS[i][0], 14, INK if on else SUB)
        buttons.append((pygame.Rect(bx, by, half, 36), ("toggle", i)))
    y += (len(SPOTS) // 2) * 39 + 6
    for bx, label, value, act in ((x, "走りたい距離", f"{target}km", ("target", 1)),
                                  (x + half + 8, "1kmのペース", f"{pace // 60}'{pace % 60:02d}\"", ("pace", PACE_STEP))):
        pen.card(bx, y, half, 66)
        pen.text(bx + half / 2, y + 14, label, 13, SUB, "c")
        buttons += pen.stepper(bx + 10, y + 42, half - 20, value, act)
    y = Y0 + PAGE_H - 46
    buttons.append((pen.button(x, y, 216, 46, "おまかせで選ぶ", True, 16), ("auto",)))
    buttons.append((pen.button(x + 226, y, side - 226, 46, "全部外す"), ("clear",)))
    return buttons


# ---------- ページ2: 2つを比べる ----------
RACE_SEC = 9                                    # 長いほうのコースを走り終わるまでの秒数


def line_of(func):
    """関数が game.py の何行目にあるか（展示で、すぐに指せるように画面に出す）。"""
    return func.__code__.co_firstlineno


def page_compare(pen, st, busy):
    results, pace = st["results"], st["pace"]
    diff = km_gap(results)
    pen.box(X0, Y0, PAGE_W, 66, BEIGE, 10)
    if len(st["chosen"]) < 2:
        pen.text(X0 + 22, Y0 + 33, "名所を選ぶと比べられる", 24, heavy=True)
    elif diff < 0.05:
        pen.text(X0 + 22, Y0 + 33, "この名所だと、どっちも同じ長さ", 24, heavy=True)
    else:
        x = pen.text(X0 + 22, Y0 + 34, "bitDP のほうが ", 23, heavy=True)
        x = pen.text(x, Y0 + 32, f"{diff:.1f}km", 32, BLUE_INK, heavy=True)
        pen.text(x + 2, Y0 + 34, f"（{minutes_gap(results, pace)}分）短い", 23, heavy=True)
    r = pen.button(X0 + PAGE_W - 162, Y0 + 10, 146, 46, "　走らせる", True, 16)
    pen.poly([(r.x + 24, r.y + 15), (r.x + 24, r.y + 31), (r.x + 37, r.y + 23)], CREAM)
    buttons = [(r, ("race",)), (pen.button(X0 + PAGE_W - 318, Y0 + 10, 146, 46, "3か所の例", False, 16), ("example",))]
    top, h, mw = Y0 + 80, PAGE_H - 80 - 34, (PAGE_W - 250 - 32) / 2
    race = st.get("race")
    for i, (key, name, how, color, ink) in enumerate((("2", "bitDP", "全部の回り方から一番短く", BLUE, BLUE_INK),
                                                      ("1", "貪欲法", "いつも一番近い所へ", ORANGE, ORANGE_INK))):
        x = X0 + i * (mw + 16)
        pen.card(x, top, mw, h)
        pen.text(x + 16, top + 21, name, 19, ink, heavy=True)
        pen.line([(x + 3, top + 42), (x + mw - 3, top + 42)], 4, color, None if key == "2" else (9, 8))
        _, points = draw_map(pen, st, x + 1, top + 46, mw - 2, h - 60, key, False, busy)
        km = results[key]["km"]
        if race is not None and len(points) > 2:    # 走っている人。同じ速さなので、短いコースのほうが先に着く
            far = max(v["km"] for v in results.values())
            done = min(1.0, race / RACE_SEC * far / km)
            rest, at = done * sum(math.dist(a, b) for a, b in zip(points, points[1:])), points[0]
            for a, b in zip(points, points[1:]):
                d = math.dist(a, b)
                k = min(1.0, rest / d) if d else 0
                at = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
                if rest <= d:
                    break
                rest -= d
            person(pen, "girl" if key == "2" else "boy", at[0], at[1] + 4, 70, race if done < 1 else 0.1)
            how = f"{km * done:.1f}km" if done < 1 else f"ゴール！ {km:.1f}km・{run_minutes(km, pace):.0f}分"
        pen.text(x + mw - 16, top + 22, how, 14, SUB if race is None else INK, "r")
    x, ch = X0 + PAGE_W - 250, (h - 24) / 3
    rows = [("コースの長さ", "km", lambda r: r["km"], "{:.1f}"), ("予想タイム", "分", lambda r: run_minutes(r["km"], pace), "{:.0f}"),
            ("計算にかかる時間", "秒", lambda r: r["sec"], "{:.2f}")]
    for i, (label, unit, get, fmt) in enumerate(rows):
        y = top + i * (ch + 12)
        pen.card(x, y, 250, ch)
        pen.text(x + 16, y + 19, label, 13, SUB)
        best, most = min(get(r) for r in results.values()), max(get(r) for r in results.values()) or 1
        for j, (key, name, color, ink) in enumerate((("2", "bitDP", BLUE, BLUE_INK), ("1", "貪欲法", ORANGE, ORANGE_INK))):
            v, ry = get(results[key]), y + 45 + j * (ch - 50) / 2
            pen.text(x + 16, ry, name, 13, ink)
            shown = "一瞬" if unit == "秒" and v < 0.01 else fmt.format(v)
            end = pen.text(x + 72, ry - 1, shown, 21)
            pen.text(end + 4, ry + 2, "" if shown == "一瞬" else unit, 13, SUB)
            if fmt.format(v) == fmt.format(best):
                pen.text(x + 226, ry, "◎", 17, BEST, "c")
            pen.box(x + 16, ry + 15, max(4, 218 * v / most), 7, color, 3.5)
    end = legend(pen, X0, Y0 + PAGE_H - 9, ["sg", "pick"])
    end = pen.text(end + 6, Y0 + PAGE_H - 9, "◎", 15, BEST)
    pen.text(end + 5, Y0 + PAGE_H - 9, f"いいほう　　計算：bit_dp（{line_of(bit_dp)}行目）・greedy（{line_of(greedy)}行目）", 13)
    return buttons


# ---------- ページ3: 名所の数で比べる ----------
def bar_chart(pen, x, y, w, h, rows, index, title):
    pen.card(x, y, w, h)
    pen.text(x + 20, y + 26, title, 17)
    most = max(r[k][index] for r in rows for k in ALGORITHMS) * 1.08
    unit = 10 ** math.floor(math.log10(most / 4))       # 目もりを 5・50・300 のような、きりのいい数にする
    top = 4 * unit * next(m for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10) if 4 * unit * m >= most)
    base, height, gx = y + h - 58, h - 112, x + 62
    for i in range(5):                          # 目もり
        gy = base - height * i / 4
        pen.line([(gx, gy), (x + w - 18, gy)], 1, LINE)
        pen.text(gx - 8, gy, f"{top * i / 4:.{1 if index else 0}f}", 13, SUB, "r")
    group = (w - 80) / len(rows)
    for i, r in enumerate(rows):
        for j, (key, color) in enumerate((("2", BLUE), ("1", ORANGE))):
            bar = max(2, height * r[key][index] / top)
            pen.box(gx + i * group + group * (0.1 + 0.41 * j), base - bar, group * 0.39, bar, color, min(4, bar / 2))
        if index == 1 and r["2"][1] >= top * 0.12:
            pen.text(gx + (i + 0.3) * group, base - height * r["2"][1] / top - 11, f"{r['2'][1]:.1f}", 13, BLUE_INK, "c")
        pen.text(gx + (i + 0.5) * group, base + 15, str(r["n"]), 13, INK, "c")
    pen.text(gx + (w - 80) / 2, base + 38, "名所の数（東京駅もふくむ）", 13, SUB, "c")


def page_graph(pen, st, busy):
    rows = st["rows"]
    if not rows:
        return []
    first, second = sizes_finding(rows)
    rows = [{**r, "1": (r["1"][0], r["1"][1] / 1000), "2": (r["2"][0], r["2"][1] / 1000)} for r in rows]     # ミリ秒 → 秒
    pen.box(X0, Y0, PAGE_W, 84, BEIGE, 10)
    pen.text(X0 + 22, Y0 + 29, first, 20, heavy=True)
    pen.text(X0 + 22, Y0 + 58, second, 15)
    w, h = (PAGE_W - 18) / 2, PAGE_H - 98 - 34
    bar_chart(pen, X0, Y0 + 98, w, h, rows, 0, "コースの長さ（km）")
    bar_chart(pen, X0 + w + 18, Y0 + 98, w, h, rows, 1, "計算にかかる時間（秒）")
    x, y = X0, Y0 + PAGE_H - 9
    for name, color in (("bitDP", BLUE), ("貪欲法", ORANGE)):
        pen.box(x, y - 7, 14, 14, color, 4)
        x = pen.text(x + 21, y, name, 15) + 20
    pen.text(x, y, "どっちも同じ名所で比べた", 13, SUB)
    return []


# ---------- ページ4: 2倍・3倍にすると ----------
def page_scale(pen, st, busy):
    rows, buttons = st["scale"], []
    if not rows:
        return []
    style = {"貪欲法": (ORANGE, ORANGE_INK, "増えてもずっと一瞬"), "bitDP": (BLUE, BLUE_INK, "15か所くらいまでなら使える"),
             "全探索": (PURPLE, PURPLE_INK, "3倍になると終わらない")}
    logs = [math.log10(max(r[k][1], 1e-7)) for r in rows for k in style]
    low, high = min(logs), max(logs)
    d = [r["bitDP"][1] for r in rows]
    d20 = d[2] * 2 ** 5 * (20 / 15) ** 2
    why = {"貪欲法": "残りの中から、一番近い所をさがすだけ。だから、名所が増えてもすぐ終わる。",
           "bitDP": f"「どこを回ったか」を全部メモするので、1か所増えるとメモが2倍になる。20か所だと{time_text(d20)}くらいの見こみ。",
           "全探索": f"全部の順番をためすので、15か所だと{count_text(rows[-1]['orders'])}通りもある。15か所の時間は、10か所の結果から計算した目安。"}
    w, h = (PAGE_W - 32) / 3, PAGE_H - 34
    for i, (name, (color, ink, say)) in enumerate(style.items()):
        x = X0 + i * (w + 16)
        pen.box(x, Y0, w, 40, color, 10)
        pen.box(x, Y0 + 6, w, h - 6, WHITE, 4, LINE)
        pen.text(x + 20, Y0 + 36, name, 22, ink, heavy=True)
        pen.text(x + 20, Y0 + 66, say, 16)
        y = Y0 + 90
        for j, r in enumerate(rows):
            sec = r[name][1]
            pen.line([(x + 20, y), (x + w - 20, y)], 1, LINE)
            pen.text(x + 20, y + 23, f"{r['n']}か所", 15)
            pen.text(x + 20, y + 45, f"{j + 1}倍" if j else "もと", 13, SUB)
            pen.text(x + 98, y + 22, time_text(sec), 21)
            pen.text(x + 98, y + 46, "計算した目安" if name == "全探索" and r["guess"] else "", 13, SUB)
            k = (math.log10(max(sec, 1e-7)) - low) / (high - low or 1)
            pen.box(x + 20, y + 62, w - 40, 8, SOFT, 4)
            pen.box(x + 20, y + 62, max(8, (w - 40) * k), 8, color, 4)
            y += 84
        opened = i in st["open"]
        a = [(0, -5), (0, 5), (8, 0)] if not opened else [(-1, -3), (9, -3), (4, 5)]
        pen.poly([(x + 21 + px, y + 14 + py) for px, py in a], BLUE_INK)
        pen.text(x + 36, y + 14, "どうして？", 14, BLUE_INK)
        buttons.append((pygame.Rect(x + 14, y, 140, 30), ("open", i)))
        if opened:
            pen.para(x + 20, y + 42, why[name], 14, w - 38)
    pen.text(X0, Y0 + PAGE_H - 9, "棒が長いほど、時間がかかる（時間が10倍になるごとに、同じだけのびる）。", 13, SUB)
    return buttons


# ---------- ページ5: 説明（選び方・使い方） ----------
TASKS = [("A　道をさがす", GREEN, GREEN_INK, "迷路、倉庫のロボット、避難の道",
          [("幅優先探索", "どのマスも同じ時間で通れるとき。マスが一番少ない道"), ("ダイクストラ法", "場所で時間がちがうとき。一番早く着く道")]),
         ("B　回る順番を決める", BLUE, BLUE_INK, "配達のルート、見回り、朝ランツアー",
          [("bitDP", "15か所くらいまで。必ず最短"), ("貪欲法", "もっと多いとき、すぐ答えがほしいとき"), ("全探索", "8か所くらいまで。全部ためして必ず最短")]),
         ("C　つながりを調べる", PURPLE, PURPLE_INK, "ネットワーク、停電の広がり",
          [("深さ優先探索", "つながっている所を全部たどるとき"), ("幅優先探索", "近い順に、何段目かも知りたいとき")])]
WHYS = [("回る順番を決めたい", "東京駅を出て、名所を全部回って戻ってくる。その順番を決める作品だから。"),
        ("遠回りしたくない", "観光客といっしょに走るので、遠回りしたくない。bitDP なら必ず一番短い。"),
        ("多くても15か所", "全部の順番をためすと、約872億通りあって終わらない。bitDP なら約2秒。"),
        ("貪欲法と比べた理由", "「次は一番近い所へ」は、人が地図を見て決めるときのやり方に近いから。"),
        ("ほかを使わない理由", "幅優先探索とダイクストラ法は、2つの場所をつなぐ道をさがすやり方。回る順番は決められない。")]
OPS = [("地図の丸・名所のボタン", "行きたい名所を選ぶ・やめる"), ("−／＋（矢印キー）", "← → で距離、↑ ↓ でペース"), ("おまかせ（A キー）", "距離に合わせて名所を選ぶ"),
       ("全部外す（C キー）", "東京駅だけにもどす"), ("走らせる（スペース）", "2つのコースを同じ速さで走る"), ("1〜5 / R / T キー", "ページ / 最初に戻す / チュートリアル")]


def page_explain(pen, st, busy):
    buttons, w = [], (PAGE_W - 32) / 3
    pen.box(X0, Y0, 336, 44, SOFT, 22)
    for i, name in enumerate(("しくみと使い方", "やり方の選び方")):
        if st["sub"] == i:
            pen.box(X0 + 4 + i * 164, Y0 + 4, 164, 36, WHITE, 18)
        pen.text(X0 + 86 + i * 164, Y0 + 22, name, 15, INK if st["sub"] == i else SUB, "c")
        buttons.append((pygame.Rect(X0 + 4 + i * 164, Y0 + 2, 164, 40), ("sub", i)))
    y = Y0 + 60

    def head(x, y, h, color, fill=WHITE):       # 上に色の帯がついたカード
        pen.box(x, y, w, 40, color, 10)
        pen.box(x, y + 6, w, h - 6, fill, 4, LINE)
    if st["sub"] == 1:
        for i, (title, color, ink, example, algos) in enumerate(TASKS):
            x = X0 + i * (w + 16)
            head(x, y, 262, color, (241, 244, 246) if i == 1 else WHITE)
            end = pen.text(x + 18, y + 32, title, 18)
            if i == 1:
                pen.box(end + 8, y + 21, 62, 22, BLUE_INK, 11)
                pen.text(end + 39, y + 32, "この作品", 13, WHITE, "c")
            pen.text(x + 18, y + 58, example, 14, SUB)
            ty = y + 90
            for name, when in algos:
                pen.text(x + 18, ty, name, 15, ink)
                ty = pen.para(x + 18, ty + 23, when, 14, w - 34, gap=21) + 11
        y += 296
        pen.text(X0, y, "bitDP を選んだ理由", 19, heavy=True)
        bw = (PAGE_W - 40) / 5
        for i, (title, _) in enumerate(WHYS):
            on = st["why"] == i
            pen.box(X0 + i * (bw + 10), y + 20, bw, 46, PALE if on else WHITE, 8, BLUE if on else LINE, 2)
            pen.text(X0 + i * (bw + 10) + bw / 2, y + 43, title, 14, INK, "c")
            buttons.append((pygame.Rect(X0 + i * (bw + 10), y + 20, bw, 46), ("why", i)))
        pen.box(X0, y + 78, PAGE_W, 54, PALE, 8)
        pen.text(X0 + 20, y + 105, WHYS[st["why"]][1], 15)
        return buttons
    pen.text(X0 + 2, y + 12, "観光客と朝ランで東京の名所を回るための、一番短いコースを作るアプリ。", 16)
    y += 40
    for i, (name, lesson, color, ink, text, use) in enumerate((
            ("bitDP", "（第10回）", BLUE, BLUE_INK, "とちゅうの一番短い距離をメモして、同じ計算をくり返さない。必ず一番短い。", "地図の青いコースを作っている。"),
            ("貪欲法", "（第9回）", ORANGE, ORANGE_INK, "今いる所から一番近い所へ行くのをくり返す。すぐ決まるけど、遠回りもある。", "bitDP と比べる相手。オレンジの点線。"),
            ("全探索", "（第8回）", PURPLE, PURPLE_INK, "全部の順番をためす。必ず一番短いけど、数が増えると終わらない。", "bitDP の答えが合っているか確かめた。"))):
        x = X0 + i * (w + 16)
        head(x, y, 186, color)
        end = pen.text(x + 18, y + 32, name, 18, ink)
        pen.text(end, y + 32, lesson, 13, SUB)
        pen.para(x + 18, y + 62, text, 14, w - 34, gap=23)
        pen.text(x + 18, y + 142, "この作品では", 13, ink, heavy=True)
        pen.text(x + 18, y + 165, use, 14)
    y += 214
    pen.text(X0, y, "操作", 19, heavy=True)
    pen.card(X0, y + 18, PAGE_W, 118)
    for i, (key, what) in enumerate(OPS):
        x, oy = X0 + 20 + i % 3 * (PAGE_W / 3), y + 40 + i // 3 * 52
        pen.text(x, oy, key, 15, BLUE_INK)
        pen.text(x, oy + 22, what, 14)
    y += 164
    pen.text(X0, y, "地図の見かた", 19, heavy=True)
    pen.card(X0, y + 18, PAGE_W, 48)
    legend(pen, X0 + 14, y + 42, ["line", "dash", "km", "sg", "pick", "plus"], 16)
    return buttons


PAGE_FUNCS = [page_course, page_compare, page_graph, page_scale, page_explain]


# ---------- チュートリアル ----------
# ★ チュートリアルで順番に出す説明 (見出し, 文)。文を変えたいときは、ここを書きかえる
TOUR = [("コース", "これは観光客や朝ランをする人が、\n名所を全部回る一番短いコースをさがすときに使う作品です。"),
        ("コース", "地図のプラスをクリックしてみると、\n名所が増えてコースの線が変わります。"),
        (f"コード（game.py の{line_of(bit_dp)}行目）", f"計算しているのは、{line_of(bit_dp)}行目の bit_dp です。\n名所のリストを渡すと、回る順番が番号で返ります。"),
        ("比べる →「3か所の例」", "例えば近い所から回る貪欲法は12.1km、bitDP は10.2kmです。だから、近い所から順に回るだけでは、一番短くならないことがあります。")]


def draw_tour(pen, st):
    """題名の所に、いまの説明と「戻る・次へ・やめる」を出す。地図や表はかくさない。"""
    n = st["tour"]
    head, text = TOUR[n]
    pen.box(X0, 6, PAGE_W, 80, INK, 10)
    pen.text(X0 + 20, 21, f"{n + 1} / {len(TOUR)}　{head}", 13, LEMON)
    y = 43
    for line in text.split("\n"):
        y = pen.para(X0 + 20, y, line, 17, PAGE_W - 262, CREAM, gap=25)
    x, buttons = X0 + PAGE_W - 222, []
    if n:
        pen.box(x, 32, 72, 40, INK, 20, LATTE, 2)
        pen.text(x + 36, 52, "戻る", 15, CREAM, "c")
        buttons.append((pygame.Rect(x, 32, 72, 40), ("tour", n - 1)))
    last = n == len(TOUR) - 1
    pen.box(x + 82, 32, 126, 40, CREAM, 20)
    pen.text(x + 145, 52, "おわり" if last else "次へ", 16, INK, "c")
    buttons.append((pygame.Rect(x + 82, 32, 126, 40), ("tour", None if last else n + 1)))
    if not last:
        pen.text(X0 + PAGE_W - 14, 20, "やめる（Esc）", 13, LATTE, "r")
        buttons.append((pygame.Rect(X0 + PAGE_W - 112, 8, 106, 23), ("tour", None)))
    return buttons


def page_code(pen, st, busy):
    """チュートリアルの3番目: bit_dp の本物のコードと、いまのコースで渡すもの・返るもの。"""
    import inspect                              # 上に書くと bit_dp の行番号がずれるので、ここで読みこむ
    lines, first = inspect.getsourcelines(bit_dp)
    w, gap = 690, (PAGE_H - 24) / len(lines)
    pen.card(X0, Y0, w, PAGE_H)
    for i, line in enumerate(lines):
        y, code = Y0 + 12 + (i + 0.5) * gap, line.strip()
        if i in (0, len(lines) - 1):            # 渡す所と返す所に色をつける
            pen.box(X0 + 6, y - gap / 2, w - 12, gap, PALE, 5)
        pen.text(X0 + 42, y, str(first + i), 13, SUB, "r")
        pen.text(X0 + 56 + (len(line) - len(line.lstrip())) * 6, y, code, 12 if code.startswith('"""') else 13, SUB if code.startswith('"""') else INK)
    x, w2, spots = X0 + w + 14, PAGE_W - w - 14, chosen_spots(st["chosen"])
    h = PAGE_H - 164
    pen.card(x, Y0, w2, h)
    pen.text(x + 16, Y0 + 22, "渡すもの：名所のリスト", 15, BLUE_INK)
    for i, spot in enumerate(spots):
        y = Y0 + 50 + i * (h - 62) / MAX_SPOTS
        pen.text(x + 38, y, str(i), 13, BLUE_INK, "r")
        pen.text(x + 50, y, spot[0], 13)
    pen.card(x, Y0 + h + 14, w2, 150)
    pen.text(x + 16, Y0 + h + 36, "返るもの：回る順番の番号", 15, BLUE_INK)
    pen.para(x + 16, Y0 + h + 64, " → ".join(map(str, st["results"]["2"]["route"])), 15, w2 - 30, gap=25)
    return []


# ---------- 画面全体 ----------
def tab_icon(pen, i, x, y, ink, back):
    """メニューの小さい絵。"""
    if i == 0:
        pen.poly([(x - 6.4, y + 1), (x + 6.4, y + 1), (x, y + 10)], ink)
        pen.circle(x, y - 2, 7.5, ink)
        pen.circle(x, y - 2, 2.8, back)
    elif i == 1:
        for dy, sign in ((-4, 1), (5, -1)):
            pen.line([(x - 8, y + dy), (x + 8, y + dy)], 2.4, ink)
            pen.line([(x + 4 * sign, y + dy - 4), (x + 8 * sign, y + dy), (x + 4 * sign, y + dy + 4)], 2.4, ink)
    elif i == 2:
        for k, h in enumerate((8, 13, 18)):
            pen.box(x - 9 + k * 7, y + 9 - h, 4.5, h, ink, 1.5)
    elif i == 3:
        pen.text(x, y, "×3", 15, ink, "c")
    else:
        pen.circle(x, y, 9.5, ink)
        pen.circle(x, y, 7.4, back)
        pen.circle(x, y - 4, 1.5, ink)
        pen.line([(x, y), (x, y + 4.5)], 2.4, ink)


ESC_NOTE = "もう1回 Esc を押すと終わる"


def draw(pen, st, busy=""):
    """いまの画面を描き、クリックできる所の一覧 [(四角, やること)] を返す。"""
    if st["screen"] == "login":
        return draw_login(pen, st)
    page, tour = st["page"], st["tour"]
    code = tour == 2                            # コードを見せているとき
    pen.surf.fill(BG)
    pen.box(0, 0, SIDE, H, INK, 0)       # 左のメニュー
    pen.text(22, 38, "朝ランツアー", 21, CREAM, heavy=True)
    buttons = []
    for i, tab in enumerate(TABS):
        y = 70 + i * 54
        on = i == page and not code
        if on:
            pen.box(14, y, SIDE - 28, 48, CREAM, 8)
        ink, back = (INK, CREAM) if on else (CREAM, INK)
        tab_icon(pen, i, 39, y + 24, ink, back)
        pen.text(62, y + 24, tab[0], 16, ink)
        buttons.append((pygame.Rect(14, y, SIDE - 28, 48), ("page", i)))
    pen.box(14, 366, SIDE - 28, 46, LEMON, 23)
    pen.poly([(30, 381), (30, 397), (43, 389)], INK)
    pen.text(51, 389, "チュートリアル", 15, INK)
    buttons.append((pygame.Rect(14, 366, SIDE - 28, 46), ("tour", 0)))
    pen.circle(38, H - 62, 18, CREAM)
    pen.text(38, H - 62, st["name"][:1], 16, INK, "c")
    name = st["name"] + "さん"
    pen.text(66, H - 62, name if pen.width(name, 15) < SIDE - 74 else st["name"][:5] + "…", 15, CREAM)
    pen.text(66, H - 34, "最初に戻す（R）", 13, LATTE)
    buttons.append((pygame.Rect(58, H - 46, 118, 26), ("reset",)))
    _, title, what, how = TABS[page]
    if tour is not None:
        buttons += draw_tour(pen, st)
    else:
        pen.text(X0, 37, title, 28, heavy=True)
        pen.text(X0, 68, what, 15, SUB)
    if how and tour is None:                                     # 操作の説明
        w = pen.width(how, 14) + 28
        pen.box(W - 24 - w, 44, w, 34, SOFT, 6)
        pen.text(W - 24 - w / 2, 61, how, 14, INK, "c")
    buttons += (page_code if code else PAGE_FUNCS[page])(pen, st, "" if busy == ESC_NOTE else busy)
    if busy:                                    # 計算中のおしらせ
        pen.box(W / 2 - 60, H / 2 - 44, 330, 88, WHITE, 10, SAND, 3)
        pen.text(W / 2 + 105, H / 2, busy, 18, INK, "c")
    return buttons


class FineWindow:
    """画面の細かさ（Retina）を全部使う窓。pygame の普通の窓は Retina でも半分の細かさになり、ギザギザに見えるので、
    pygame の中で動いている SDL に直接たのんで作る。うまくいかないとき（Windows など）は普通の窓を使う。"""

    def __init__(self):
        self.sdl, desk = None, pygame.display.get_desktop_sizes()[0]
        self.k = min(1.6, (desk[0] - 24) / W, (desk[1] - 118) / H)     # 画面からはみ出さない大きさ（上のバーと Dock の分をあける）
        self.size = (int(W * self.k), int(H * self.k))
        try:
            self.open_fine()
        except (OSError, IndexError, AttributeError, RuntimeError) as e:
            print(f"普通の窓で開く（{e}）")
            self.sdl, self.pixels = None, (self.size[0] * 2, self.size[1] * 2)
            self.screen = pygame.display.set_mode(self.size)
            pygame.display.set_caption(TITLE)
        self.scale = self.pixels[0] / W

    def open_fine(self):
        if sys.platform != "darwin":
            raise RuntimeError("Mac ではない")
        files = glob.glob(os.path.join(os.path.dirname(pygame.__file__), ".dylibs", "libSDL2-2*.dylib"))
        sdl, p, i = ctypes.CDLL(files[0]), ctypes.c_void_p, ctypes.c_int
        for name, res, args in (("SDL_CreateWindow", p, [ctypes.c_char_p, i, i, i, i, ctypes.c_uint32]), ("SDL_CreateRenderer", p, [p, i, ctypes.c_uint32]),
                                ("SDL_GetRendererOutputSize", i, [p, p, p]), ("SDL_CreateTexture", p, [p, ctypes.c_uint32, i, i, i]),
                                ("SDL_UpdateTexture", i, [p, p, p, i]), ("SDL_RenderCopy", i, [p, p, p, p]), ("SDL_RenderPresent", None, [p]), ("SDL_RaiseWindow", None, [p])):
            f = getattr(sdl, name)
            f.restype, f.argtypes = res, args
        middle, fine = 0x2FFF0000, 0x2000       # 窓を画面のまん中に / 画面の細かさを全部使う
        win = sdl.SDL_CreateWindow(TITLE.encode(), middle, middle, *self.size, fine)
        self.ren = win and sdl.SDL_CreateRenderer(win, -1, 0x2 | 0x4)
        if not self.ren:
            raise RuntimeError("窓が作れない")
        a, b = i(), i()
        sdl.SDL_GetRendererOutputSize(self.ren, ctypes.addressof(a), ctypes.addressof(b))
        self.pixels = (a.value, b.value)
        self.tex = None
        sdl.SDL_RaiseWindow(win)
        self.sdl = sdl

    def show(self, surf):
        if not self.sdl:
            pygame.transform.smoothscale(surf, self.size, self.screen)
            pygame.display.flip()
            return
        if not self.tex:
            self.tex = self.sdl.SDL_CreateTexture(self.ren, 0x16362004, 1, *surf.get_size())    # 0x16362004 = 青・緑・赤・透明の順の色
        self.sdl.SDL_UpdateTexture(self.tex, None, surf._pixels_address, surf.get_pitch())
        self.sdl.SDL_RenderCopy(self.ren, self.tex, None, None)
        self.sdl.SDL_RenderPresent(self.ren)


EXAMPLE = {0, 3, 4, 11}                         # ★ 説明用の3か所: 東京タワー・築地本願寺・清洲橋（貪欲法だと遠回りになる）


def new_state():
    st = {"screen": "login", "name": "", "name_in": "", "typing": "", "chosen": set(START_CHOSEN) | {0},
          "pace": START_PACE, "target": START_TARGET_KM, "page": 0, "sub": 0, "why": 0, "open": set(), "race": None,
          "rows": None, "scale": None, "tour": None}      # tour: チュートリアルの何番目か
    st["results"] = compare(chosen_spots(st["chosen"]))
    return st


MEASURED_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "measured.json")


def measured(name, func):
    """グラフと2倍3倍の数は、測るのに時間がかかる。1回測ったらファイルに残して、次からはすぐ出す。
    名所（SPOTS）を変えたときや、測り直したくて measured.json を消したときは、もう1回測る。"""
    spots = [list(spot) for spot in SPOTS]
    try:
        with open(MEASURED_FILE, encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        saved = {}
    if saved.get("spots") != spots:
        saved = {"spots": spots}
    if name not in saved:
        saved[name] = func()
        try:
            with open(MEASURED_FILE, "w", encoding="utf-8") as f:
                json.dump(saved, f, ensure_ascii=False)
        except OSError:
            pass                                # 残せなくても、画面には出せる
    return saved[name]


def do(st, action, show):
    """クリックやキーでたのまれたことをする。show(文字) は「計算中」を出すための関数。"""
    kind = action[0]
    if kind != "race":
        st["race"] = None
    if kind in ("login", "guest"):
        st["name"] = st["name_in"].strip() if kind == "login" and st["name_in"].strip() else "ゲスト"
        st["screen"], st["typing"] = "app", ""
        pygame.key.stop_text_input()
        print(f"ログイン: {st['name']}さん")
    elif kind == "reset":                       # 最初に戻す（測ったグラフの数だけは、そのまま使う）
        st.update({key: value for key, value in new_state().items() if key not in ("rows", "scale", "t")})
        pygame.key.start_text_input()
    elif kind == "tour":                        # チュートリアル。None ならおわり
        before, st["tour"] = st["tour"], action[1]
        st["page"] = 1 if st["tour"] == 3 else 0
        chosen = set(EXAMPLE) if st["tour"] == 3 else set(START_CHOSEN) | {0}
        if st["tour"] in (0, 3, None) or before == 3:   # 台本の数字と同じになるように、名所をそろえる
            st["chosen"], st["results"] = chosen, compare(chosen_spots(chosen))
    elif kind == "page":
        st["page"], st["tour"] = action[1], None
        if st["page"] == 2 and st["rows"] is None:      # 1回目だけ測る（15か所は少し時間がかかる）
            show("名所の数を変えて計算中…")
            st["rows"] = measured("rows", compare_sizes)
            print("→ " + " / ".join(sizes_finding(st["rows"])))
        if st["page"] == 3 and st["scale"] is None:
            show("2倍・3倍で計算中…")
            st["scale"] = measured("scale", scale_test)
    elif kind in ("sub", "why"):
        st[kind] = action[1]
    elif kind == "open":
        st["open"] = st["open"] ^ {action[1]}
    elif kind == "race":
        st["race"] = 0.0 if len(st["chosen"]) > 1 else None
    elif kind == "target":                      # コースは変わらないので、計算し直さない
        st["target"] = max(TARGET_MIN, min(TARGET_MAX, st["target"] + action[1]))
    elif kind == "pace":
        st["pace"] = max(FASTEST, min(SLOWEST, st["pace"] + action[1]))
    elif kind in ("toggle", "auto", "clear", "example"):
        if kind == "toggle":
            st["chosen"] = st["chosen"] ^ {action[1]}       # 選んでいなければ入れる、選んでいれば外す
        elif kind == "auto":
            st["chosen"] = auto_pick(st["target"])
            print(f"おまかせ（目標 {st['target']}km）: {len(st['chosen'])}か所を選んだ")
        else:
            st["chosen"] = set(EXAMPLE) if kind == "example" else {0}
        if len(st["chosen"]) > 12:              # 数が多いときだけ時間がかかる
            show("コースを計算中…")
        st["results"] = compare(chosen_spots(st["chosen"]))
        report_compare(chosen_spots(st["chosen"]), st["results"], st["pace"])


def key_action(st, event):
    """キーボード → やること"""
    if st["screen"] == "login":
        if event.key == pygame.K_BACKSPACE and not st["typing"]:
            st["name_in"] = st["name_in"][:-1]
        return ("login",) if event.key == pygame.K_RETURN and not st["typing"] else None
    n = st["tour"]
    if n is not None:                           # チュートリアル中
        if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_RIGHT):
            return ("tour", n + 1 if n + 1 < len(TOUR) else None)
        if event.key in (pygame.K_LEFT, pygame.K_BACKSPACE):
            return ("tour", max(0, n - 1))
        if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_a, pygame.K_c):
            return None
    keys = {pygame.K_t: ("tour", 0), pygame.K_LEFT: ("target", -1), pygame.K_RIGHT: ("target", 1), pygame.K_UP: ("pace", -PACE_STEP), pygame.K_DOWN: ("pace", PACE_STEP),
            pygame.K_a: ("auto",), pygame.K_c: ("clear",), pygame.K_r: ("reset",), **{pygame.K_1 + i: ("page", i) for i in range(len(TABS))}}
    if event.key == pygame.K_SPACE and st["page"] == 1:
        return ("race",)
    return keys.get(event.key)


def capture(path):
    """スライド用に、画面ごとの画像を保存する（AL2_CAPTURE=保存先.png python3 game.py）。"""
    pen, st = Pen(2), new_state()
    st.update(name=os.environ.get("AL2_NAME", "ゲスト"), t=0.06)
    st["rows"], st["scale"] = measured("rows", compare_sizes), measured("scale", scale_test)

    def save(name, **change):
        st.update(change)
        draw(pen, st)
        pygame.image.save(pen.surf.convert(24), path.replace(".png", f"_{name}.png"))
    save("0_login")
    for i in range(len(TABS)):
        save(str(i + 1), screen="app", page=i)
    save("5b", sub=1)
    save("4b", page=3, open={0, 1, 2})
    save("2b_race", page=1, race=5.0)


def main():
    if len(SPOTS) > MAX_SPOTS:
        raise SystemExit(f"SPOTS は {MAX_SPOTS}か所までにしよう（いまは {len(SPOTS)}か所）")
    pygame.init()
    pygame.freetype.init()
    if os.environ.get("AL2_CAPTURE"):
        return capture(os.environ["AL2_CAPTURE"])
    st = new_state()
    report_compare(chosen_spots(st["chosen"]), st["results"], st["pace"])
    verify(SPOTS)                               # 小さいデータで、bitDP が本当に最短かを確かめる
    window = FineWindow()
    pen, clock = Pen(window.scale), pygame.time.Clock()

    warm_up(pen)

    def show(busy=""):
        buttons = draw(pen, st, busy)
        window.show(pen.surf)
        return buttons
    x, y = (W - 368) * window.k, 234 * window.k     # 日本語入力の候補を、名前のらんの近くに出す
    pygame.key.set_text_input_rect(pygame.Rect(x, y, 316 * window.k, 54 * window.k))
    pygame.key.start_text_input()
    buttons, start, hand = show(), time.perf_counter(), False
    last, esc = start, -9.0
    while True:
        moving = st["screen"] == "login" or (st["race"] is not None and st["race"] < RACE_SEC)    # 人が走っている間は描き続ける
        events, dirty = pygame.event.get() if moving else [pygame.event.wait()], moving
        for event in events:
            action = None
            if event.type == pygame.QUIT or (event.type == pygame.WINDOWCLOSE):
                pygame.quit()
                return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                if st["typing"]:                # 日本語の変換をやめる Esc
                    continue
                if st["tour"] is not None:      # チュートリアルをやめる Esc
                    do(st, ("tour", None), show)
                    buttons = show()
                    continue
                if time.perf_counter() - esc < 2:
                    pygame.quit()
                    return
                esc = time.perf_counter()       # まちがえて押しても閉じないように、2秒以内に2回で終わる
                show(ESC_NOTE)
                continue
            if event.type == pygame.KEYDOWN:
                action = key_action(st, event)
            elif event.type == pygame.TEXTINPUT and st["screen"] == "login":
                st["name_in"], st["typing"] = (st["name_in"] + event.text)[:10], ""
            elif event.type == pygame.TEXTEDITING and st["screen"] == "login":
                st["typing"] = event.text
            elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION):
                at = (event.pos[0] / window.k, event.pos[1] / window.k)
                found = next((act for rect, act in buttons if rect.collidepoint(at)), None)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    action = found
                elif (found is not None) != hand:           # 押せる所では、カーソルを手の形にする
                    hand = found is not None
                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if hand else pygame.SYSTEM_CURSOR_ARROW)
            elif event.type in (pygame.WINDOWEXPOSED, pygame.WINDOWFOCUSGAINED):
                dirty = True
            if action:
                do(st, action, show)
                dirty = True
                buttons = show()                # 続けて押されても、いまの画面のボタンで判定する
                if action[0] == "race":
                    start = time.perf_counter()
        if st["race"] is not None:
            st["race"] = time.perf_counter() - start
        if dirty:
            now = time.perf_counter()               # 時間は1/60秒きざみで進める（小さなばらつきで、がたつかないように）
            st["t"] = st.get("t", 0) + max(1, round((now - last) * 60)) / 60
            last = now
            buttons = show()
        if moving:
            clock.tick(120 if window.sdl else 60)       # きれいな窓では、画面の書きかえ（毎秒60回）に SDL が合わせてくれる


if __name__ == "__main__":
    main()
