# 朝ランツアーのコースプランナー（第11回のひな形2をもとに作成）
# ホテルや旅行会社が、観光客と名所を走って回る「朝ラン」のコースを作るためのアプリ。
# 走りたい距離を決めて、行きたい名所をクリックで選ぶと、bitDP がいちばん短い回り方を出す。
# 第13回: 同じ名所を貪欲法（第9回）と bitDP（第10回）の両方に渡し、2つのコースを1つの地図に重ねて比べる。
#         名所の数を変えて何回も比べたグラフも出せる。
#
# 画面はスマホのアプリ風。ニックネームでログイン → 下のタブでページを切り替える。
# 使い方（窓の中）
#   名所の丸・スイッチ : 行きたい名所に入れる / 外す（東京駅は出発点なので外れない）
#   下のタブ / 1〜5    : コース・比べる・グラフ・2倍3倍・説明 を切り替える
#   −／＋（← →）       : 走りたい距離を 1km ずつ    −／＋（↑ ↓）: ペースを15秒ずつ
#   おまかせ（A）       : 目標の距離に収まるように、名所を自動で選ぶ    全部外す（C）
#   スクロール          : 上下に動かして続きを見る    Esc : 終わる
import json
import math
import os
import random
import time
from itertools import permutations

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")   # pygame のあいさつ文を出さない
import pygame  # noqa: E402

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

UNIT = 40           # 地図の1目もりの大きさ（ピクセル）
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


def finding(results, pace):
    """比べた数から、分かったことを1文にする。"""
    dp, gr = results["2"], results["1"]
    diff = gr["km"] - dp["km"]
    if diff < 0.05:
        head = "この名所だと、どっちも同じ長さのコースになった"
    else:
        head = f"bitDP のほうが {diff:.1f}km（{run_minutes(diff, pace):.0f}分）短かった"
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
    longer = sum((r["1"][0] - r["2"][0]) / r["1"][0] for r in rows) / len(rows) * 100
    slow = next((r["n"] for r in rows if r["2"][1] > 100), None)
    first = f"貪欲法のコースは、bitDP より平均で {longer:.0f}% 長かった（bitDP より短くなることはなかった）"
    second = (f"bitDP は {slow}か所くらいから計算が0.1秒をこえて、{rows[-1]['n']}か所だと約{rows[-1]['2'][1] / 1000:.1f}秒かかった。"
              f"貪欲法はずっと一瞬" if slow else "どの数でも、bitDP の計算は0.1秒かからなかった")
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
    """秒を、ミリ秒・秒・時間・日の読みやすい形にする。"""
    if sec < 1:
        return f"{sec * 1000:.2f}ミリ秒" if sec < 0.01 else f"{sec * 1000:.0f}ミリ秒"
    if sec < 60:
        return f"{sec:.1f}秒"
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


def clicked_spot(pos):
    """クリックした位置にいちばん近い名所の番号を返す（遠すぎるときや0番なら None）。"""
    best = min(range(1, len(SPOTS)), key=lambda i: math.dist(to_screen(SPOTS[i]), pos))
    return best if math.dist(to_screen(SPOTS[best]), pos) <= 22 else None


# ------------------------------------------------------------
# ここから下は画面を描く部分
# ------------------------------------------------------------
FONT_FILES = ["/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
              "C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc"]
# 地図の背景を描く大きいキャンバス（スマホの画面には、ここから切りぬいて小さくして使う）
TOP, MAP_W = 118, 22 * UNIT
HEIGHT = TOP + 16 * UNIT + 6


def load_font(size):
    """日本語が出せるフォントを読む（Mac → Windows の順にさがす）。"""
    for path in FONT_FILES:
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("hiraginosans,meiryo,yugothic,notosanscjkjp", size)


def to_screen(spot):
    """地点の (x, y) を窓の中のピクセルの位置にする。"""
    return (UNIT + spot[1] * UNIT, TOP + UNIT // 2 + spot[2] * UNIT)


def at(x, y):
    """地図の目もり (x, y) → ピクセル。地図の背景を描くときに使う。"""
    return to_screen(("", x, y))


# ------------------------------------------------------------
# 見た目（スポーティーに: 紺 × ライム × オレンジ、ランニングウォッチ風の数字）
# ------------------------------------------------------------
# パステルカラー。字は黒ではなく濃いむらさき（INK）にして、どの背景でも読みやすくする
INK, DARK = (74, 64, 99), (90, 78, 120)          # 字の色 / 地図の東京駅・1km標識の色
NAVY, NAVY2, LINE = DARK, (120, 108, 150), (205, 196, 222)
WHITE, GRAY = (255, 255, 255), (185, 177, 201)
LIME, ORANGE, RED = (255, 241, 166), (255, 200, 170), (242, 126, 150)   # レモン・ピーチ・ピンク
PINK, LAV, SKY, MINT = (255, 201, 215), (217, 205, 247), (196, 227, 251), (189, 235, 216)
ROUTE = {"bitDP": (91, 142, 240), "貪欲法": (255, 148, 102)}    # bitDP = 青、貪欲法 = オレンジ（少し濃いめ）
JUDGE_COLOR = {"good": (166, 232, 203), "short": (185, 221, 250), "over": (255, 188, 200)}
LAND, WATER, PARK, RAIL = (248, 244, 241), (199, 227, 248), (212, 239, 216), (216, 210, 226)
ROAD_STYLE = [((255, 216, 194), 6), ((255, 230, 214), 5), (WHITE, 3), (WHITE, 2)]   # 太い道 → 細い道
MAP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tokyo_map.json")
AREA_NAMES = [("皇居", 35.6845, 139.7535), ("隅田川", 35.6905, 139.7905), ("東京湾", 35.6555, 139.7775)]
_map_cache = {}


def pill(screen, rect, fill, border=None, radius=12):
    """角の丸い箱（ラベル・ボタン）を描く。"""
    pygame.draw.rect(screen, fill, rect, border_radius=radius)
    if border:
        pygame.draw.rect(screen, border, rect, 2, border_radius=radius)


def button(screen, font, rect, text, fill, color, border=None):
    """文字入りの丸いボタンを描いて、クリックを調べるための四角を返す。"""
    pill(screen, rect, fill, border, radius=rect[3] // 2)
    label = font.render(text, True, color)
    screen.blit(label, label.get_rect(center=(rect[0] + rect[2] // 2, rect[1] + rect[3] // 2)))
    return pygame.Rect(rect)


def map_surface(fonts):
    """地図の背景を1回だけ描いて、とっておく（毎回描くと遅いので）。"""
    if "map" in _map_cache:
        return _map_cache["map"]
    surf = pygame.Surface((MAP_W, HEIGHT), depth=24)   # 透明の情報を持たない形（文字が四角く抜けないように）
    surf.fill(LAND)
    data = json.load(open(MAP_FILE, encoding="utf-8")) if os.path.exists(MAP_FILE) else None
    pts = lambda line: [at(x, y) for x, y in line]            # noqa: E731
    if data:
        for poly in data["parks"]:
            if len(poly) > 2:
                pygame.draw.polygon(surf, PARK, pts(poly))
        for poly in data["water"]:
            if len(poly) > 2:
                pygame.draw.polygon(surf, WATER, pts(poly))
        for line in data["rivers"]:
            pygame.draw.lines(surf, WATER, False, pts(line), 3)
        for line in data["rail"]:
            pygame.draw.lines(surf, RAIL, False, pts(line), 2)
        for level in (3, 2, 1, 0):              # 細い道から描いて、太い道を上にのせる
            color, width = ROAD_STYLE[level]
            for line in data["roads"][level]:
                pygame.draw.lines(surf, color, False, pts(line), width)
        for name, lat, lon in AREA_NAMES:
            text = fonts["small"].render(name, True, (95, 140, 190) if name != "皇居" else (90, 150, 90))
            surf.blit(text, text.get_rect(center=at(*from_latlon(lat, lon))))
    else:
        surf.blit(fonts["small"].render("tokyo_map.json がないので、地図の背景なしで表示中（make_map_data.py で作れる）",
                                        True, GRAY), (16, TOP + 10))
    bx, by = 18, HEIGHT - 58                    # 縮尺と方位
    pygame.draw.rect(surf, WHITE, (bx - 8, by - 26, int(UNIT / KM_PER_UNIT) + 16, 36), border_radius=8)
    pygame.draw.line(surf, DARK, (bx, by), (bx + int(UNIT / KM_PER_UNIT), by), 4)
    surf.blit(fonts["tiny"].render("1 km", True, INK), (bx + 34, by - 22))
    pygame.draw.circle(surf, WHITE, (MAP_W - 34, TOP + 28), 18)
    pygame.draw.polygon(surf, RED, [(MAP_W - 34, TOP + 12), (MAP_W - 41, TOP + 30), (MAP_W - 27, TOP + 30)])
    surf.blit(fonts["tiny"].render("N", True, INK), (MAP_W - 38, TOP + 30))
    credit = fonts["tiny"].render("地図データ © OpenStreetMap contributors", True, INK)
    pygame.draw.rect(surf, WHITE, (MAP_W - credit.get_width() - 16, HEIGHT - 24, credit.get_width() + 12, 18),
                     border_radius=5)
    surf.blit(credit, (MAP_W - credit.get_width() - 10, HEIGHT - 22))
    _map_cache["map"] = surf
    return surf


def walk(points, every):
    """折れ線の上を歩き、every ピクセルごとに (位置, 向きの角度) を返す。矢印やkm標識に使う。"""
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


def dashed(screen, color, points, width, dash=12, gap=8):
    """点線（貪欲法のコース用）。"""
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        seg = math.dist((x1, y1), (x2, y2))
        pos = 0.0
        while pos < seg:
            end = min(seg, pos + dash)
            a = (x1 + (x2 - x1) * pos / seg, y1 + (y2 - y1) * pos / seg)
            b = (x1 + (x2 - x1) * end / seg, y1 + (y2 - y1) * end / seg)
            pygame.draw.line(screen, color, a, b, width)
            pos += dash + gap


def draw_course(screen, fonts, points, color):
    """bitDP のコースを、白いふち・進む向きの矢印・1kmごとの標識つきで描く。"""
    pygame.draw.lines(screen, WHITE, False, points, 11)
    pygame.draw.lines(screen, color, False, points, 7)
    for p in points:
        pygame.draw.circle(screen, color, p, 3)
    for (x, y), angle in walk(points, 70):      # 進む向きの矢印（>）
        tip = (x + 6 * math.cos(angle), y + 6 * math.sin(angle))
        left = (x + 7 * math.cos(angle + 2.5), y + 7 * math.sin(angle + 2.5))
        right = (x + 7 * math.cos(angle - 2.5), y + 7 * math.sin(angle - 2.5))
        pygame.draw.lines(screen, WHITE, False, [left, tip, right], 3)
    for k, ((x, y), _) in enumerate(walk(points, UNIT / KM_PER_UNIT), start=1):   # 1kmごとの標識
        pygame.draw.circle(screen, DARK, (int(x), int(y)), 10)
        pygame.draw.circle(screen, LIME, (int(x), int(y)), 10, 2)
        t = fonts["tiny"].render(str(k), True, LIME)
        screen.blit(t, t.get_rect(center=(int(x), int(y) + 1)))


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


# ------------------------------------------------------------
# ここから下は、スマホのアプリ風の画面
#   ログイン → 下のタブ（コース・比べる・グラフ・2倍3倍・説明）で切り替える。
#   地図は、上の「地図の目もり」の絵を、名所のまわりだけ切りぬいて小さくして使う。
# ------------------------------------------------------------
PHONE_W, PHONE_H = 400, 820                     # ★ スマホの画面の大きさ（たて長）
STATUS_H, TITLE_H, NAV_H = 30, 58, 72           # 上の時計の行・ページの題名・下のタブの高さ
VIEW_TOP = STATUS_H + TITLE_H
VIEW_H = PHONE_H - VIEW_TOP - NAV_H             # スクロールして見る部分の高さ
CARD_X, CARD_W = 14, PHONE_W - 28
BG, SOFT, SUB = (255, 248, 243), (246, 239, 248), (138, 128, 158)
GREEN, PURPLE = (79, 191, 146), (176, 131, 230)
SHADOW = (240, 231, 243)
BLUE = ROUTE["bitDP"]
ALGO_COLOR = {"貪欲法": ROUTE["貪欲法"], "bitDP": BLUE, "全探索": PURPLE}
TABS = [("コース", "コースを作る", "pin"), ("比べる", "2つを比べる", "vs"), ("グラフ", "名所の数で比べる", "bars"),
        ("2倍3倍", "2倍・3倍にすると", "x3"), ("説明", "アルゴリズムの説明", "info")]
_content = {}


def card(surf, rect, fill=WHITE, radius=16):
    """かげのついた、角の丸いカード。"""
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, SHADOW, rect.move(0, 3), border_radius=radius)
    pygame.draw.rect(surf, fill, rect, border_radius=radius)
    return rect


def gradient(surf, rect, colors, radius=16, vertical=False):
    """角の丸いグラデーションの四角（パステルの帯やカード用）。colors は2〜3色。"""
    rect = pygame.Rect(rect)
    tmp = pygame.Surface(rect.size, pygame.SRCALPHA)
    n = rect.h if vertical else rect.w
    for i in range(n):
        k = i / max(1, n - 1) * (len(colors) - 1)
        a, b = colors[int(k)], colors[min(int(k) + 1, len(colors) - 1)]
        f = k - int(k)
        c = [round(a[j] + (b[j] - a[j]) * f) for j in range(3)] + [255]
        if vertical:
            pygame.draw.line(tmp, c, (0, i), (rect.w, i))
        else:
            pygame.draw.line(tmp, c, (i, 0), (i, rect.h))
    if radius:
        mask = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
        tmp.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    surf.blit(tmp, rect)
    return rect


def section(surf, fonts, y, text, note=""):
    """カードの上の小さい見出し。"""
    surf.blit(fonts["mid"].render(text, True, INK), (CARD_X + 4, y))
    if note:
        surf.blit(fonts["tiny"].render(note, True, SUB), (CARD_X + 12 + fonts["mid"].size(text)[0], y + 4))
    return y + 30


def para(surf, font, text, x, y, width, color, gap=None):
    """文を width におさまるように折り返して書き、次の行の y を返す。"""
    gap = gap or font.get_height() + 3
    for line in wrap(font, text, width):
        surf.blit(font.render(line, True, color), (x, y))
        y += gap
    return y


def wide_button(surf, fonts, rect, text, fill, color, border=None):
    return button(surf, fonts["mid"], rect, text, fill, color, border)


def stepper(surf, fonts, cx, cy, value, action):
    """[−] 値 [＋] のボタン。"""
    out = []
    for dx, mark, sign in ((-70, "−", -1), (70, "＋", 1)):
        pygame.draw.circle(surf, SOFT, (cx + dx, cy), 17)
        t = fonts["big"].render(mark, True, INK)
        surf.blit(t, t.get_rect(center=(cx + dx, cy)))
        out.append((pygame.Rect(cx + dx - 20, cy - 20, 40, 40), (action[0], action[1] * sign)))
    t = fonts["big"].render(value, True, INK)
    surf.blit(t, t.get_rect(center=(cx, cy)))
    return out


# ---------- 地図 ----------
def map_view(fonts):
    """地図の背景から、名所のまわりだけ切りぬいて、スマホの幅に小さくした絵（1回だけ作る）。"""
    if "phone" not in _map_cache:
        pts = [to_screen(s) for s in SPOTS]
        left, top = min(x for x, _ in pts) - 36, min(y for _, y in pts) - 36
        crop = pygame.Rect(left, top, max(x for x, _ in pts) + 120 - left, max(y for _, y in pts) + 66 - top)
        f = CARD_W / crop.w
        img = pygame.transform.smoothscale(map_surface(fonts).subsurface(crop), (CARD_W, round(crop.h * f)))
        img = img.convert_alpha()
        mask = pygame.Surface(img.get_size(), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=16)
        img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)     # 角を丸くする
        _map_cache["phone"] = (img, crop, f)
    return _map_cache["phone"]


def phone_course(surf, fonts, points, color, km_px):
    """bitDP のコース（白いふち・進む向きの矢印・1kmごとの標識）。"""
    pygame.draw.lines(surf, WHITE, False, points, 8)
    pygame.draw.lines(surf, color, False, points, 5)
    for (x, y), a in walk(points, 46):
        tip = (x + 4 * math.cos(a), y + 4 * math.sin(a))
        left = (x + 5 * math.cos(a + 2.5), y + 5 * math.sin(a + 2.5))
        right = (x + 5 * math.cos(a - 2.5), y + 5 * math.sin(a - 2.5))
        pygame.draw.lines(surf, WHITE, False, [left, tip, right], 2)
    for k, ((x, y), _) in enumerate(walk(points, km_px), start=1):
        pygame.draw.circle(surf, DARK, (int(x), int(y)), 8)
        pygame.draw.circle(surf, LIME, (int(x), int(y)), 8, 2)
        t = fonts["micro"].render(str(k), True, LIME)
        surf.blit(t, t.get_rect(center=(int(x), int(y) + 1)))


def legend_items(with_greedy):
    items = [("line", BLUE, "bitDP のコース")]
    if with_greedy:
        items.append(("dash", ROUTE["貪欲法"], "貪欲法のコース"))
    return items + [("km", LIME, "1kmごと"), ("sg", DARK, "東京駅（スタート・ゴール）"),
                    ("pick", BLUE, "選んだ名所（数字は回る順番）"), ("plus", GRAY, "選んでいない名所")]


def legend_mark(surf, kind, color, x, cy):
    """凡例の小さい絵（線・点線・丸）。"""
    if kind == "line":
        pygame.draw.line(surf, color, (x, cy), (x + 20, cy), 5)
    elif kind == "dash":
        dashed(surf, color, [(x, cy), (x + 22, cy)], 4, dash=7, gap=4)
    elif kind == "km":
        pygame.draw.circle(surf, DARK, (x + 9, cy), 7)
        pygame.draw.circle(surf, LIME, (x + 9, cy), 7, 2)
    elif kind in ("sg", "pick"):
        pygame.draw.circle(surf, color, (x + 9, cy), 8)
    else:
        pygame.draw.circle(surf, color, (x + 9, cy), 7, 2)


def map_card(surf, fonts, y, st, busy, with_greedy):
    """地図のカード。名所の丸は、タップで追加・外すボタンにもなる。[(四角, やること)], 高さ を返す。"""
    img, crop, f = map_view(fonts)
    chosen, results = st["chosen"], st["results"]
    tiny = fonts["tiny"]
    # 凡例の並び方を先に決めて、カードの高さを出す
    rows, line, x = [], [], 0
    for item in legend_items(with_greedy):
        w = 30 + tiny.size(item[2])[0] + 12
        if x + w > CARD_W - 24:
            rows.append(line)
            line, x = [], 0
        line.append(item)
        x += w
    rows.append(line)
    h = img.get_height() + 12 + len(rows) * 22 + 8
    card(surf, (CARD_X, y, CARD_W, h))
    surf.blit(img, (CARD_X, y))
    area = pygame.Rect(CARD_X, y, CARD_W, img.get_height())
    surf.set_clip(area)

    def P(spot):                                # 地図の目もり → このカードの中の位置
        sx, sy = to_screen(spot)
        return (CARD_X + (sx - crop.x) * f, y + (sy - crop.y) * f)

    numbers = sorted(chosen)
    if not busy and len(numbers) >= 2:
        if with_greedy:
            pts = [P(SPOTS[numbers[i]]) for i in results["1"]["route"]]
            dashed(surf, WHITE, pts, 7, dash=10, gap=6)
            dashed(surf, ROUTE["貪欲法"], pts, 4, dash=10, gap=6)
        phone_course(surf, fonts, [P(SPOTS[numbers[i]]) for i in results["2"]["route"]], BLUE,
                     UNIT / KM_PER_UNIT * f)
    order_of = {} if busy else {numbers[i]: o for o, i in enumerate(results["2"]["route"][:-1])}
    buttons = []
    for s, spot in enumerate(SPOTS):
        x, cy = P(spot)
        picked = s in chosen
        if s == 0:
            pygame.draw.circle(surf, WHITE, (x, cy), 13)
            pygame.draw.circle(surf, DARK, (x, cy), 11)
            mark, fg = "S", LIME
        elif picked:
            pygame.draw.circle(surf, WHITE, (x, cy), 11)
            pygame.draw.circle(surf, BLUE, (x, cy), 9)
            mark, fg = str(order_of.get(s, "")), WHITE
        else:
            pygame.draw.circle(surf, WHITE, (x, cy), 9)
            pygame.draw.circle(surf, GRAY, (x, cy), 9, 2)
            mark, fg = "+", GRAY
        t = fonts["micro"].render(mark, True, fg)
        surf.blit(t, t.get_rect(center=(x, cy + 1)))
        label = fonts["micro"].render(spot[0], True, WHITE if picked else DARK)
        pill(surf, (x + 12, cy - 8, label.get_width() + 8, 15), DARK if picked else WHITE, radius=5)
        surf.blit(label, (x + 16, cy - 7))
        if s:
            buttons.append((pygame.Rect(x - 14, cy - 14, 28, 28), ("toggle", s)))
    km_px = UNIT / KM_PER_UNIT * f              # 縮尺（1km）と方位
    pill(surf, (area.x + 10, area.bottom - 30, km_px + 16, 22), WHITE, radius=7)
    pygame.draw.line(surf, DARK, (area.x + 18, area.bottom - 14), (area.x + 18 + km_px, area.bottom - 14), 3)
    surf.blit(fonts["micro"].render("1 km", True, INK), (area.x + 18 + km_px / 2 - 10, area.bottom - 28))
    pygame.draw.circle(surf, WHITE, (area.right - 22, area.y + 22), 14)
    pygame.draw.polygon(surf, RED, [(area.right - 22, area.y + 10), (area.right - 27, area.y + 22),
                                    (area.right - 17, area.y + 22)])
    surf.blit(fonts["micro"].render("N", True, INK), (area.right - 25, area.y + 22))
    credit = fonts["micro"].render("地図データ © OpenStreetMap contributors", True, INK)
    pill(surf, (area.right - credit.get_width() - 14, area.bottom - 20, credit.get_width() + 8, 15), WHITE, radius=4)
    surf.blit(credit, (area.right - credit.get_width() - 10, area.bottom - 19))
    surf.set_clip(None)
    ly = area.bottom + 12
    for line in rows:                           # 凡例
        x = CARD_X + 14
        for kind, color, text in line:
            legend_mark(surf, kind, color, x, ly + 8)
            surf.blit(tiny.render(text, True, INK), (x + 26, ly))
            x += 30 + tiny.size(text)[0] + 12
        ly += 22
    return buttons, h


# ---------- ページ1: コースを作る ----------
def page_course(surf, fonts, st, busy):
    results, pace, target, chosen = st["results"], st["pace"], st["target"], st["chosen"]
    buttons, y = [], 14
    km = results["2"]["km"]
    total = round(run_minutes(km, pace) * 60)
    _, kind = judge(km, target)
    pygame.draw.rect(surf, SHADOW, (CARD_X, y + 3, CARD_W, 178), border_radius=16)   # 今日のコース（いちばん上のカード）
    gradient(surf, (CARD_X, y, CARD_W, 178), [(255, 214, 226), (220, 207, 248), (201, 230, 251)])
    x = CARD_X + 18
    surf.blit(fonts["small"].render(f"おはよう、{st['name']}さん", True, (208, 98, 138)), (x, y + 14))
    surf.blit(fonts["tiny"].render(f"今日のコース（{len(chosen) - 1}か所を回って東京駅にもどる）", True, SUB), (x, y + 34))
    v = fonts["num"].render(f"{km:.1f}", True, INK)
    surf.blit(v, (x, y + 52))
    surf.blit(fonts["mid"].render("km", True, SUB), (x + v.get_width() + 6, y + 70))
    short = {"good": "ちょうどいい", "short": f"あと {target - km:.1f}km 走れる", "over": f"{km - target:.1f}km オーバー"}[kind]
    t = fonts["small"].render(short, True, INK)
    pill(surf, (CARD_X + CARD_W - t.get_width() - 34, y + 64, t.get_width() + 20, 28), JUDGE_COLOR[kind], WHITE, radius=14)
    surf.blit(t, (CARD_X + CARD_W - t.get_width() - 24, y + 69))
    stats = [("予想タイム", f"{total // 3600}:{total % 3600 // 60:02d}"), ("ペース", f"{pace // 60}'{pace % 60:02d}\"/km"),
             ("カロリー", f"{calories(km):.0f}kcal")]
    for i, (label, value) in enumerate(stats):
        sx = x + i * 118
        surf.blit(fonts["tiny"].render(label, True, SUB), (sx, y + 108))
        surf.blit(fonts["big"].render(value, True, INK), (sx, y + 124))
    bar = pygame.Rect(x, y + 158, CARD_W - 36, 8)
    pygame.draw.rect(surf, (255, 252, 253), bar, border_radius=4)
    fill = min(1.0, km / target) if target else 0
    pygame.draw.rect(surf, JUDGE_COLOR[kind], (bar.x, bar.y, max(8, int(bar.w * fill)), 8), border_radius=4)
    y += 194

    y = section(surf, fonts, y, "コースの地図", "丸をタップで追加・外す")
    b, h = map_card(surf, fonts, y, st, busy, with_greedy=False)
    buttons += b
    y += h + 18

    y = section(surf, fonts, y, "行きたい名所", "数字は回る順番")
    numbers = sorted(chosen)
    order_of = {} if busy else {numbers[i]: o for o, i in enumerate(results["2"]["route"][:-1])}
    row_h = 44
    card(surf, (CARD_X, y, CARD_W, row_h * len(SPOTS)))
    for s, spot in enumerate(SPOTS):
        ry = y + s * row_h
        cy = ry + row_h // 2
        picked = s in chosen
        if s:
            pygame.draw.line(surf, SOFT, (CARD_X + 50, ry), (CARD_X + CARD_W - 14, ry))
        if s == 0:
            pygame.draw.circle(surf, DARK, (CARD_X + 26, cy), 12)
            mark, fg = "S", LIME
        elif picked:
            pygame.draw.circle(surf, BLUE, (CARD_X + 26, cy), 12)
            mark, fg = str(order_of.get(s, "")), WHITE
        else:
            pygame.draw.circle(surf, GRAY, (CARD_X + 26, cy), 12, 2)
            mark, fg = "", GRAY
        t = fonts["tiny"].render(mark, True, fg)
        surf.blit(t, t.get_rect(center=(CARD_X + 26, cy + 1)))
        surf.blit(fonts["mid"].render(spot[0], True, INK if picked else SUB), (CARD_X + 50, cy - 11))
        if s == 0:
            t = fonts["tiny"].render("スタート・ゴール", True, SUB)
            surf.blit(t, (CARD_X + CARD_W - t.get_width() - 16, cy - 7))
            continue
        sw = pygame.Rect(CARD_X + CARD_W - 62, cy - 13, 46, 26)          # スイッチ（オン = 青）
        pygame.draw.rect(surf, (159, 188, 246) if picked else (230, 224, 236), sw, border_radius=13)
        pygame.draw.circle(surf, WHITE, (sw.right - 13 if picked else sw.x + 13, cy), 10)
        buttons.append((pygame.Rect(CARD_X, ry, CARD_W, row_h), ("toggle", s)))
    y += row_h * len(SPOTS) + 18

    y = section(surf, fonts, y, "設定")
    card(surf, (CARD_X, y, CARD_W, 120))
    surf.blit(fonts["mid"].render("走りたい距離", True, INK), (CARD_X + 16, y + 18))
    buttons += stepper(surf, fonts, CARD_X + CARD_W - 100, y + 30, f"{target}km", ("target", 1))
    pygame.draw.line(surf, SOFT, (CARD_X + 16, y + 60), (CARD_X + CARD_W - 16, y + 60))
    surf.blit(fonts["mid"].render("ペース", True, INK), (CARD_X + 16, y + 78))
    surf.blit(fonts["tiny"].render("1kmあたり", True, SUB), (CARD_X + 70, y + 82))
    buttons += stepper(surf, fonts, CARD_X + CARD_W - 100, y + 90, f"{pace // 60}'{pace % 60:02d}\"", ("pace", PACE_STEP))
    y += 136
    buttons.append((wide_button(surf, fonts, (CARD_X, y, CARD_W, 48), "おまかせで選ぶ", ORANGE, INK), ("auto",)))
    surf.blit(fonts["tiny"].render("走りたい距離に合わせて、名所を選んでくれる", True, SUB), (CARD_X + 70, y + 54))
    y += 76
    buttons.append((wide_button(surf, fonts, (CARD_X, y, CARD_W, 44), "全部外す", WHITE, INK, SHADOW), ("clear",)))
    return buttons, y + 64


# ---------- ページ2: 2つを比べる ----------
def page_compare(surf, fonts, st, busy):
    results, pace, chosen = st["results"], st["pace"], st["chosen"]
    buttons, y = [], 14
    y = para(surf, fonts["small"], f"同じ{len(chosen)}か所を、bitDP と貪欲法の両方に渡して比べた。", CARD_X + 4, y,
             CARD_W, SUB)
    y += 6
    b, h = map_card(surf, fonts, y, st, busy, with_greedy=True)
    buttons += b
    y += h + 18
    y = section(surf, fonts, y, "くらべた結果", "◎ がいいほう")
    card(surf, (CARD_X, y, CARD_W, 210))
    cols = {"2": CARD_X + 150, "1": CARD_X + 262}
    for key, cx in cols.items():
        name = ALGORITHMS[key][0]
        surf.blit(fonts["mid"].render(name, True, ROUTE[name]), (cx, y + 16))
        if key == "2":
            pygame.draw.line(surf, BLUE, (cx, y + 42), (cx + 56, y + 42), 4)
        else:
            dashed(surf, ROUTE[name], [(cx, y + 42), (cx + 56, y + 42)], 4, dash=8, gap=5)
    rows = [("距離", "km", lambda r: r["km"], "{:.1f}"),
            ("予想タイム", "分", lambda r: run_minutes(r["km"], pace), "{:.0f}"),
            ("計算時間", "ミリ秒", lambda r: r["sec"] * 1000, "{:.2f}")]
    ry = y + 56
    for label, unit, get, fmt in rows:
        pygame.draw.line(surf, SOFT, (CARD_X + 16, ry), (CARD_X + CARD_W - 16, ry))
        surf.blit(fonts["mid"].render(label, True, INK), (CARD_X + 16, ry + 12))
        surf.blit(fonts["tiny"].render(unit, True, SUB), (CARD_X + 16, ry + 32))
        if not busy:
            best = min(get(r) for r in results.values())
            for key, cx in cols.items():
                v = get(results[key])
                text = fmt.format(v) if v < 100 else f"{v:.0f}"
                t = fonts["big"].render(text, True, INK)
                surf.blit(t, (cx, ry + 14))
                if abs(v - best) < (1e-9 if label == "計算時間" else 0.05):
                    surf.blit(fonts["small"].render("◎", True, GREEN), (cx + t.get_width() + 4, ry + 18))
        ry += 50
    y += 226
    y = section(surf, fonts, y, "わかったこと")
    lines = [] if busy else [s for s in finding(results, pace).split("。") if s]
    h = 24 + sum(len(wrap(fonts["small"], "・" + s, CARD_W - 36)) for s in lines) * 22
    card(surf, (CARD_X, y, CARD_W, h))
    ly = y + 12
    for s in lines:
        ly = para(surf, fonts["small"], "・" + s, CARD_X + 18, ly, CARD_W - 36, DARK, 22)
    y += h + 18
    buttons.append((wide_button(surf, fonts, (CARD_X, y, CARD_W, 46), "名所の数を変えても比べる　→", LAV, INK),
                    ("page", 2)))
    return buttons, y + 66


# ---------- ページ3: 名所の数で比べる ----------
def bar_chart(surf, fonts, rect, rows, index, fmt, title):
    card(surf, rect)
    surf.blit(fonts["mid"].render(title, True, INK), (rect.x + 16, rect.y + 14))
    top = max(r[k][index] for r in rows for k in ALGORITHMS) * 1.15
    base, gtop = rect.bottom - 40, rect.y + 52
    height = base - gtop
    for i in range(5):                          # 目もり
        v, yy = top * i / 4, base - height * i / 4
        pygame.draw.line(surf, SOFT, (rect.x + 46, yy), (rect.right - 14, yy))
        surf.blit(fonts["micro"].render(fmt.format(v), True, SUB), (rect.x + 12, yy - 6))
    group = (rect.w - 46 - 14) / len(rows)
    for i, r in enumerate(rows):
        gx = rect.x + 46 + i * group
        for j, key in enumerate(("2", "1")):
            v = r[key][index]
            h = max(1, height * v / top)
            pygame.draw.rect(surf, ROUTE[ALGORITHMS[key][0]], (gx + 2 + j * group * 0.42, base - h, group * 0.4, h),
                             border_radius=2)
        if index == 1 and r["2"][1] >= top * 0.12:
            t = fonts["micro"].render(fmt.format(r["2"][1]), True, BLUE)
            surf.blit(t, t.get_rect(midbottom=(gx + group * 0.25, base - height * r["2"][1] / top - 2)))
        t = fonts["micro"].render(str(r["n"]), True, INK)
        surf.blit(t, t.get_rect(center=(gx + group * 0.45, base + 10)))
    surf.blit(fonts["micro"].render("名所の数（東京駅をふくむ）", True, SUB), (rect.x + 46, base + 22))


def chart_legend(surf, fonts, x, y):
    for key in ("2", "1"):
        name = ALGORITHMS[key][0]
        pygame.draw.rect(surf, ROUTE[name], (x, y + 3, 12, 12), border_radius=2)
        surf.blit(fonts["small"].render(name, True, INK), (x + 18, y))
        x += 90


def page_graph(surf, fonts, st, busy):
    rows, y = st["rows"], 14
    y = para(surf, fonts["small"], "東京駅＋ランダムに選んだ名所で、4〜15か所をそれぞれ3回ずつ計算した平均"
                                   "（毎回同じ組み合わせになるようにしてある）。", CARD_X + 4, y, CARD_W - 8, SUB)
    if not rows:
        return [], y + 40
    y += 8
    chart_legend(surf, fonts, CARD_X + 6, y)
    y += 28
    bar_chart(surf, fonts, pygame.Rect(CARD_X, y, CARD_W, 250), rows, 0, "{:.0f}", "コースの長さ（km）")
    y += 266
    bar_chart(surf, fonts, pygame.Rect(CARD_X, y, CARD_W, 250), rows, 1, "{:.0f}", "計算時間（ミリ秒）")
    y += 270
    y = section(surf, fonts, y, "わかったこと")
    lines = sizes_finding(rows)
    h = 24 + sum(len(wrap(fonts["small"], "・" + s, CARD_W - 36)) for s in lines) * 22
    card(surf, (CARD_X, y, CARD_W, h))
    ly = y + 12
    for s in lines:
        ly = para(surf, fonts["small"], "・" + s, CARD_X + 18, ly, CARD_W - 36, DARK, 22)
    return [], y + h + 24


# ---------- ページ4: 2倍・3倍にすると ----------
def page_scale(surf, fonts, st, busy):
    rows, y = st["scale"], 14
    y = para(surf, fonts["small"], "同じ名所（一覧の上から5・10・15か所）で、3つのやり方の計算時間を測った。"
                                   "数字は動かすたびに少し変わる。", CARD_X + 4, y, CARD_W - 8, SUB)
    if not rows:
        return [], y + 40
    y += 10
    logs = [math.log10(max(r[k][1], 1e-6)) for r in rows for k in ALGO_COLOR]
    low, high = min(logs), max(logs)
    rule = {"貪欲法": "n × n 回くらい", "bitDP": "n × n × 2ⁿ 回くらい", "全探索": "(n−1)! 通りためす"}
    for name, color in ALGO_COLOR.items():
        h = 52 + 3 * 50
        card(surf, (CARD_X, y, CARD_W, h))
        pygame.draw.rect(surf, color, (CARD_X, y + 16, 5, 24), border_radius=2)
        surf.blit(fonts["big"].render(name, True, color), (CARD_X + 18, y + 14))
        surf.blit(fonts["tiny"].render(rule[name], True, SUB), (CARD_X + 30 + fonts["big"].size(name)[0], y + 20))
        ry = y + 50
        for i, r in enumerate(rows):
            count, sec = r[name]
            pygame.draw.line(surf, SOFT, (CARD_X + 16, ry), (CARD_X + CARD_W - 16, ry))
            surf.blit(fonts["small"].render(f"{r['n']}か所", True, INK), (CARD_X + 18, ry + 8))
            surf.blit(fonts["micro"].render(f"（{i + 1}倍）", True, SUB), (CARD_X + 18, ry + 28))
            text = time_text(sec) + ("（目安）" if name == "全探索" and r["guess"] else "")
            surf.blit(fonts["big"].render(text, True, INK), (CARD_X + 84, ry + 6))
            surf.blit(fonts["micro"].render(f"計算 {count_text(count)}回", True, SUB), (CARD_X + 84, ry + 30))
            bar_x, bar_w = CARD_X + 236, CARD_W - 236 - 16
            k = (math.log10(max(sec, 1e-6)) - low) / (high - low or 1)
            pygame.draw.rect(surf, SOFT, (bar_x, ry + 20, bar_w, 8), border_radius=4)
            pygame.draw.rect(surf, color, (bar_x, ry + 20, max(8, int(bar_w * k)), 8), border_radius=4)
            ry += 50
        y += h + 12
    surf.blit(fonts["micro"].render("棒の長さは時間の「桁」（10倍ごとに同じだけのびる）", True, SUB), (CARD_X + 6, y))
    y += 26
    g, d, a = ([r[k][1] for r in rows] for k in ("貪欲法", "bitDP", "全探索"))
    found = [("貪欲法", f"名所が2倍で約{g[1] / g[0]:.0f}倍、3倍で約{g[2] / g[0]:.0f}倍。増えてもずっと一瞬で終わる。"),
             ("bitDP", f"1か所増えるごとに約2倍。2倍（10か所）で約{d[1] / d[0]:.0f}倍、3倍（15か所）で約{d[2] / d[0]:,.0f}倍。"
                       f"15か所の約{d[2]:.1f}秒がこの作品の限界くらい。"),
             ("全探索", f"2倍（10か所）でもう約{a[1]:.0f}秒。3倍（15か所）だと{time_text(a[2])}かかるので使えない。")]
    why = [("貪欲法", "毎回「残りの中で一番近い所」をさがすだけなので、n か所なら n × n 回くらいで終わる。"),
           ("bitDP", "「どの名所を回ったか」の組み合わせが 2ⁿ 通りあるので、1か所増えると表が2倍になる。"),
           ("全探索", "並べ方が (n−1)! 通りあるので、1か所増えるたびに何倍にもなる（10か所→11か所で10倍）。")]
    for title, lines in (("わかったこと", found), ("どうしてこうなるか", why)):
        y = section(surf, fonts, y, title)
        h = 16 + sum(22 + len(wrap(fonts["small"], t, CARD_W - 36)) * 21 for _, t in lines)
        card(surf, (CARD_X, y, CARD_W, h))
        ly = y + 12
        for name, text in lines:
            surf.blit(fonts["small"].render(name, True, ALGO_COLOR[name]), (CARD_X + 18, ly))
            ly = para(surf, fonts["small"], text, CARD_X + 18, ly + 22, CARD_W - 36, DARK, 21)
        y += h + 18
    return [], y + 6


# ---------- ページ5: 説明（選び方・使い方） ----------
def page_explain(surf, fonts, st, busy):
    buttons, y = [], 14
    seg = pygame.Rect(CARD_X, y, CARD_W, 38)                # 上の切りかえ（選び方 / 使い方）
    pill(surf, seg, (239, 230, 245), radius=19)
    for i, name in enumerate(("アルゴリズムの選び方", "アプリの使い方")):
        r = pygame.Rect(seg.x + 4 + i * (seg.w // 2 - 4), seg.y + 4, seg.w // 2 - 4, seg.h - 8)
        if st["sub"] == i:
            card(surf, r, WHITE, radius=15)
        t = fonts["small"].render(name, True, INK if st["sub"] == i else SUB)
        surf.blit(t, t.get_rect(center=r.center))
        buttons.append((r, ("sub", i)))
    y += 54
    small, tiny = fonts["small"], fonts["tiny"]
    if st["sub"] == 0:
        tasks = [("A　道をさがす", GREEN, "スタートからゴールまでの道を見つける", "例）迷路、倉庫のロボット、避難の道",
                  [("幅優先探索", "どのマスも同じ時間で通れるとき。通るマスが一番少ない道"),
                   ("ダイクストラ法", "場所によって時間がちがうとき。一番早く着く道")]),
                 ("B　回る順番を決める", BLUE, "いくつかの場所を全部回る順番を決める", "例）配達のルート、見回り、この朝ランツアー",
                  [("全探索", "場所が少ない（8か所くらいまで）。全部ためすので必ず最短"),
                   ("bitDP", "15か所くらいまでで、必ず最短がほしいとき"),
                   ("貪欲法", "場所がもっと多いとき、すぐ答えがほしいとき")]),
                 ("C　つながりを調べる", PURPLE, "どこまでつながっているかを調べる", "例）ネットワーク、停電がどこまで広がるか",
                  [("深さ優先探索", "つながっている所を全部たどりたいとき"),
                   ("幅優先探索", "近い順に、何段目かも知りたいとき")])]
        y = section(surf, fonts, y, "どんなときに、どれを使う？", "後期の6つ")
        for title, color, what, example, algos in tasks:
            h = 86 + len(algos) * 62
            r = card(surf, (CARD_X, y, CARD_W, h))
            pygame.draw.rect(surf, color, (CARD_X, y + 16, 5, 24), border_radius=2)
            surf.blit(fonts["big"].render(title, True, INK), (CARD_X + 18, y + 14))
            if color == BLUE:
                pygame.draw.rect(surf, BLUE, r, 3, border_radius=16)
                t = tiny.render("この作品はここ", True, WHITE)
                pill(surf, (r.right - t.get_width() - 30, y + 16, t.get_width() + 16, 22), BLUE, radius=11)
                surf.blit(t, (r.right - t.get_width() - 22, y + 19))
            surf.blit(small.render(what, True, INK), (CARD_X + 18, y + 44))
            surf.blit(tiny.render(example, True, SUB), (CARD_X + 18, y + 64))
            ay = y + 88
            for name, when in algos:
                pill(surf, (CARD_X + 12, ay, CARD_W - 24, 54), SOFT, radius=10)
                surf.blit(small.render(name, True, color), (CARD_X + 24, ay + 6))
                para(surf, tiny, when, CARD_X + 24, ay + 28, CARD_W - 48, DARK, 16)
                ay += 62
            y += h + 12
        y += 6
        y = section(surf, fonts, y, "この作品で bitDP を選んだ理由")
        reasons = ["東京駅を出て、選んだ名所を全部回って戻ってくるので「回る順番を決める」タスク（B）になる。",
                   "観光客といっしょに走るので、むだに遠回りしたくない。だから必ず最短になる bitDP にした。",
                   "名所は多くても15か所。全探索だと約870億通りで終わらないけど、bitDP なら約1秒で出せる。",
                   "貪欲法は、人が地図を見て「次は一番近い所」と決めるのに近いので、比べる相手にした。",
                   "幅優先探索・ダイクストラ法は2つの地点の間の道を見つけるもので、順番は決められないので使っていない。"]
        h = 16 + sum(len(wrap(small, t, CARD_W - 64)) * 21 + 10 for t in reasons)
        card(surf, (CARD_X, y, CARD_W, h))
        ly = y + 14
        for n, text in enumerate(reasons, 1):
            pygame.draw.circle(surf, BLUE, (CARD_X + 26, ly + 9), 10)
            t = tiny.render(str(n), True, WHITE)
            surf.blit(t, t.get_rect(center=(CARD_X + 26, ly + 10)))
            ly = para(surf, small, text, CARD_X + 46, ly, CARD_W - 64, DARK, 21) + 10
        return buttons, y + h + 24

    blocks = [("このアプリについて",
               ["ホテルや旅行会社が、観光客と朝ランで東京の名所を回るコースを作るためのアプリ。",
                "行きたい名所を選ぶと、東京駅から全部回って戻る一番短いコースが出る。",
                "走りたい距離を決めておくと、そのコースがちょうどいいかも分かる。"]),
              ("使っているアルゴリズム",
               ["bitDP（第10回）… 回った名所の組み合わせごとに、一番短い長さを表にしていく。必ず最短になるけど、"
                "名所が増えると計算に時間がかかる。",
                "貪欲法（第9回）… 今いる場所から一番近い名所に順番に行く。すぐ出るけど、遠回りになることがある。",
                "全探索（第8回）… 全部の順番をためす。bitDP の答えが本当に最短かを確かめるのに使った。"])]
    for title, lines in blocks:
        y = section(surf, fonts, y, title)
        h = 14 + sum(len(wrap(small, t, CARD_W - 36)) * 21 + 6 for t in lines)
        card(surf, (CARD_X, y, CARD_W, h))
        ly = y + 12
        for t in lines:
            ly = para(surf, small, t, CARD_X + 18, ly, CARD_W - 36, DARK, 21) + 6
        y += h + 16
    y = section(surf, fonts, y, "地図の見かた")
    items = legend_items(True)
    card(surf, (CARD_X, y, CARD_W, 16 + len(items) * 30))
    ly = y + 14
    for kind, color, text in items:
        legend_mark(surf, kind, color, CARD_X + 20, ly + 9)
        surf.blit(small.render(text, True, INK), (CARD_X + 54, ly))
        ly += 30
    y += 32 + len(items) * 30
    y = section(surf, fonts, y, "操作")
    ops = [("名所の丸・一覧のスイッチ", "行きたい名所を選ぶ・やめる"), ("下のタブ", "ページを変える"),
           ("−／＋（← → キー）", "走りたい距離を 1km ずつ"), ("−／＋（↑ ↓ キー）", "ペースを15秒ずつ"),
           ("おまかせ（A キー）", "距離に合わせて名所を選ぶ"), ("全部外す（C キー）", "東京駅だけにもどす"),
           ("スクロール", "上下に動かして続きを見る"), ("Esc キー", "終わる")]
    card(surf, (CARD_X, y, CARD_W, 16 + len(ops) * 46))
    ly = y + 12
    for key, what in ops:
        surf.blit(small.render(key, True, BLUE), (CARD_X + 18, ly))
        surf.blit(tiny.render(what, True, INK), (CARD_X + 18, ly + 21))
        ly += 46
    y += 32 + len(ops) * 46
    buttons.append((wide_button(surf, fonts, (CARD_X, y, CARD_W, 44), "ログアウト", WHITE, RED, (255, 208, 218)),
                    ("logout",)))
    return buttons, y + 64


PAGE_FUNCS = [page_course, page_compare, page_graph, page_scale, page_explain]


# ---------- 上と下（時計の行・題名・タブ） ----------
def status_bar(screen, fonts, color):
    """スマホの一番上の行（時計・電波・電池）。"""
    screen.blit(fonts["small"].render("6:00", True, color), (26, 7))
    x = PHONE_W - 76
    for i in range(4):                          # 電波
        pygame.draw.rect(screen, color, (x + i * 5, 18 - i * 3, 3, 4 + i * 3), border_radius=1)
    pygame.draw.rect(screen, color, (PHONE_W - 50, 8, 26, 13), 2, border_radius=4)     # 電池
    pygame.draw.rect(screen, color, (PHONE_W - 47, 11, 17, 7), border_radius=2)
    pygame.draw.rect(screen, color, (PHONE_W - 23, 12, 3, 5), border_radius=1)


def tab_icon(screen, fonts, kind, cx, cy, color):
    """下のタブの小さい絵。"""
    if kind == "pin":
        pygame.draw.polygon(screen, color, [(cx - 7, cy - 2), (cx + 7, cy - 2), (cx, cy + 10)])
        pygame.draw.circle(screen, color, (cx, cy - 3), 8)
        pygame.draw.circle(screen, WHITE, (cx, cy - 3), 3)
    elif kind == "vs":
        pygame.draw.line(screen, color, (cx - 10, cy - 4), (cx + 8, cy - 4), 3)
        pygame.draw.polygon(screen, color, [(cx + 10, cy - 4), (cx + 4, cy - 9), (cx + 4, cy + 1)])
        pygame.draw.line(screen, color, (cx - 8, cy + 5), (cx + 10, cy + 5), 3)
        pygame.draw.polygon(screen, color, [(cx - 10, cy + 5), (cx - 4, cy), (cx - 4, cy + 10)])
    elif kind == "bars":
        for i, h in enumerate((8, 13, 19)):
            pygame.draw.rect(screen, color, (cx - 10 + i * 7, cy + 9 - h, 5, h), border_radius=1)
    elif kind == "x3":
        t = fonts["small"].render("×3", True, color)
        screen.blit(t, t.get_rect(center=(cx, cy + 1)))
    else:
        pygame.draw.circle(screen, color, (cx, cy), 10, 2)
        pygame.draw.circle(screen, color, (cx, cy - 5), 2)
        pygame.draw.line(screen, color, (cx, cy - 1), (cx, cy + 5), 3)


def nav_bar(screen, fonts, page):
    """下のタブ。[(四角, やること)] を返す。"""
    top = PHONE_H - NAV_H
    pygame.draw.rect(screen, WHITE, (0, top, PHONE_W, NAV_H))
    pygame.draw.line(screen, SHADOW, (0, top), (PHONE_W, top))
    w = PHONE_W // len(TABS)
    buttons = []
    for i, (label, _, icon) in enumerate(TABS):
        cx = i * w + w // 2
        on = i == page
        if on:                                  # 選んでいるタブは、ライムの丸い背景
            pill(screen, (cx - 26, top + 8, 52, 30), PINK, radius=15)
        tab_icon(screen, fonts, icon, cx, top + 23, INK if on else GRAY)
        t = fonts["tiny"].render(label, True, INK if on else GRAY)
        screen.blit(t, t.get_rect(center=(cx, top + 50)))
        buttons.append((pygame.Rect(i * w, top, w, NAV_H), ("page", i)))
    pygame.draw.rect(screen, INK, (PHONE_W // 2 - 60, PHONE_H - 9, 120, 4), border_radius=2)   # ホームバー
    return buttons


# ---------- ログイン画面（走る2人） ----------
SKIN, FACE, EYE, CHEEK = (255, 225, 207), (255, 230, 214), (74, 64, 99), (255, 182, 200)
RUNNERS = {   # 女の子と男の子の色
    "girl": {"hair": (154, 102, 80), "shirt": (255, 182, 201), "bottom": (205, 189, 246), "shoe": (255, 159, 184)},
    "boy": {"hair": (110, 76, 60), "shirt": (168, 228, 207), "bottom": (169, 203, 244), "shoe": (143, 182, 243)},
}


def draw_runner(screen, kind, cx, ground, t, scale=0.9):
    """横から見た、走っている人を1人描く（右へ走る）。t（秒）で、ひざ・ひじが曲がりながら手足が動く。
    (cx, ground) が足もとの真ん中。長さは「体の目もり」で、scale 倍して画面に描く。"""
    c = RUNNERS[kind]
    phase = t / 0.62 * 2 * math.pi + (1.3 if kind == "boy" else 0)    # 2人の足を少しずらす
    rad = math.radians

    def P(x, y):
        return (cx + x * scale, ground + y * scale)

    def toward(p, length, angle):              # angle は「真下から前（右）へ」の角度
        return (p[0] + length * math.sin(angle), p[1] + length * math.cos(angle))

    def line(a, b, width, color):
        a, b = P(*a), P(*b)
        pygame.draw.line(screen, color, a, b, max(1, round(width * scale)))
        for q in (a, b):
            pygame.draw.circle(screen, color, q, width * scale / 2)

    def shade(color, k=0.88):                  # 奥の手足は少し暗くして、前後が分かるように
        return tuple(round(v * k) for v in color)

    hip = (0, -62 - 3 * math.cos(2 * phase))   # 1歩ごとに体が少し上下する
    shoulder = (hip[0] + 7, hip[1] - 34)       # 少し前かがみ
    head = (shoulder[0] + 5, shoulder[1] - 15)

    def leg(ph, near):
        a = rad(32) * math.sin(ph)             # 太もも: 前後にふる
        k = rad(12 + 70 * (0.5 + 0.5 * math.cos(ph)) ** 2)   # ひざ: 足を前に出すときに大きく曲がる
        knee = toward(hip, 31, a)
        ankle = toward(knee, 30, a - k)
        toe = (ankle[0] + 11, ankle[1] + 1.5)
        skin = SKIN if near else shade(SKIN)
        line(knee, ankle, 7, skin)
        line(hip, knee, 9, skin)
        line(hip, toward(hip, 12, a), 10, c["bottom"] if near else shade(c["bottom"]))   # 短パン
        line(ankle, toe, 6, c["shoe"] if near else shade(c["shoe"]))

    def arm(ph, near):
        b = rad(-38) * math.sin(ph)            # 腕: 足と反対にふる
        elbow = toward(shoulder, 21, b)
        hand = toward(elbow, 18, b + rad(95))  # ひじは90度くらいに曲げる
        skin = SKIN if near else shade(SKIN)
        line(elbow, hand, 5.5, skin)
        line(shoulder, elbow, 6.5, skin)
        line(shoulder, toward(shoulder, 8, b), 8, c["shirt"] if near else shade(c["shirt"]))   # そで

    w = int(40 * scale * (1 - 0.15 * abs(math.sin(phase))))          # かげ
    shadow = pygame.Surface((w, int(7 * scale)), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (90, 78, 120, 35), shadow.get_rect())
    screen.blit(shadow, shadow.get_rect(center=(cx + 4 * scale, ground)))
    arm(phase + math.pi, False)                # 奥の腕・足
    leg(phase + math.pi, False)
    line(hip, shoulder, 16, c["shirt"])        # 体（シャツ）
    line((hip[0] - 1, hip[1] - 2), (hip[0] + 1, hip[1] + 3), 14, c["bottom"])
    leg(phase, True)                           # 前の足
    hx, hy = head
    line((shoulder[0] + 1, shoulder[1] - 2), (hx - 1, hy + 8), 5, SKIN)   # 首
    if kind == "girl":                         # ポニーテール（走るとゆれる）
        sway = 6 * math.sin(phase * 2)
        root = (hx - 9, hy - 5)
        pts = [root, (root[0] - 9, root[1] + 2 + sway * 0.4), (root[0] - 15, root[1] + 10 + sway),
               (root[0] - 11, root[1] + 13 + sway), (root[0] - 4, root[1] + 6)]
        pygame.draw.polygon(screen, c["hair"], [P(*p) for p in pts])
        pygame.draw.circle(screen, (255, 143, 174), P(*root), 3 * scale)          # ヘアゴム
    pygame.draw.circle(screen, FACE, P(hx, hy), 11 * scale)                      # 顔
    hair = [(hx + 10, hy - 4), (hx + 4, hy - 11), (hx - 6, hy - 10), (hx - 11, hy - 3), (hx - 10, hy + 5),
            (hx - 5, hy + (9 if kind == "girl" else 3)), (hx - 3, hy - 3), (hx + 6, hy - 4)]
    pygame.draw.polygon(screen, c["hair"], [P(*p) for p in hair])
    if kind == "boy":                          # キャップ
        pygame.draw.polygon(screen, c["shoe"], [P(*p) for p in [(hx - 10, hy - 4), (hx - 6, hy - 12), (hx + 6, hy - 12),
                                                                (hx + 10, hy - 6), (hx + 17, hy - 5), (hx + 16, hy - 3)]])
    pygame.draw.circle(screen, FACE, P(hx - 2, hy + 1), 2.6 * scale)            # 耳
    pygame.draw.circle(screen, EYE, P(hx + 6, hy - 1), 1.5 * scale)            # 目
    pygame.draw.ellipse(screen, CHEEK, (*P(hx + 3, hy + 2.5), 4.5 * scale, 2.6 * scale))   # ほっぺ
    pygame.draw.line(screen, EYE, P(hx + 7, hy + 5), P(hx + 9.5, hy + 4.5), max(1, round(1.4 * scale)))   # 口
    arm(phase, True)                           # 前の腕（いちばん手前）


def cloud(screen, x, y, s):
    for dx, dy, r in ((0, 6, 12), (16, 0, 16), (34, 6, 12)):
        pygame.draw.circle(screen, WHITE, (x + dx * s, y + dy * s), r * s)
    pygame.draw.rect(screen, WHITE, (x, y + 6 * s, 34 * s, 12 * s), border_radius=int(6 * s))


SPRITE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "runners.png")
SPRITE_W, SPRITE_H, SPRITE_N = 240, 300, 16      # 1コマの大きさと、1歩ぶんのコマ数
_sprites = {}


def runner_frames(kind, scale):
    """Web版の3Dキャラ（Three.js）から書き出した「走る絵」の連番を読みこむ。無ければ None。"""
    key = (kind, scale)
    if key not in _sprites:
        try:
            sheet = pygame.image.load(SPRITE_FILE).convert_alpha()
        except (pygame.error, FileNotFoundError):
            _sprites[key] = None
            return None
        row = 0 if kind == "girl" else 1
        size = (round(SPRITE_W * scale), round(SPRITE_H * scale))
        _sprites[key] = [pygame.transform.smoothscale(sheet.subsurface((i * SPRITE_W, row * SPRITE_H, SPRITE_W, SPRITE_H)), size)
                         for i in range(SPRITE_N)]
    return _sprites[key]


def draw_runner3d(screen, kind, cx, ground, t, scale=0.55):
    """3Dキャラを描く。(cx, ground) が足もとの真ん中。絵が無いときは2Dの draw_runner で描く。"""
    frames = runner_frames(kind, scale)
    if not frames:
        draw_runner(screen, kind, cx, ground, t, 1.15)
        return
    img = frames[int(t / 0.62 * SPRITE_N) % SPRITE_N]
    screen.blit(img, (cx - img.get_width() // 2, ground - round(SPRITE_H * 0.95 * scale)))


def draw_login(screen, fonts, st):
    t = st.get("t", pygame.time.get_ticks() / 1000)       # アニメーションの時間（秒）
    gradient(screen, (0, 0, PHONE_W, PHONE_H), [(255, 227, 211), (246, 217, 239), (217, 205, 247)],
             radius=0, vertical=True)                       # 朝の空（ピーチ → ピンク → ラベンダー）
    status_bar(screen, fonts, INK)
    pygame.draw.circle(screen, (255, 246, 214), (300, 120), 62)   # 太陽
    pygame.draw.circle(screen, (255, 224, 143), (300, 120), 44)
    for x, w, top in ((0, 44, 230), (40, 34, 196), (150, 50, 214), (196, 30, 178), (230, 44, 238), (270, 38, 206),
                      (312, 46, 226), (352, 48, 190)):     # ビル（ラベンダー）
        pygame.draw.rect(screen, (233, 222, 250), (x, top, w, 340 - top), border_radius=6)
        for wy in range(top + 14, 320, 22):
            for wx in (x + 8, x + w - 14):
                pygame.draw.rect(screen, (247, 242, 253), (wx, wy, 6, 8), border_radius=2)
    pink = (255, 158, 179)                                  # 東京タワー
    pygame.draw.line(screen, pink, (108, 96), (108, 128), 3)
    pygame.draw.line(screen, pink, (108, 126), (86, 300), 5)
    pygame.draw.line(screen, pink, (108, 126), (130, 300), 5)
    for yy, half in ((190, 9), (232, 15), (268, 19)):
        pygame.draw.line(screen, pink, (108 - half, yy), (108 + half, yy), 4)
    for speed, y, s, start in ((22, 50, 1.0, 0), (14, 150, 0.7, 300)):   # 流れる雲
        cloud(screen, 440 - (t * speed + start) % 600, y, s)
    pygame.draw.rect(screen, MINT, (0, 330, PHONE_W, 42))  # 道（白い線が流れて、前に進んで見える）
    off = (t * 28) % 17
    for x in range(-17, PHONE_W + 17, 17):
        pygame.draw.line(screen, WHITE, (x - off, 344), (x - off + 10, 344), 5)
    draw_runner3d(screen, "girl", 128, 352, t)
    draw_runner3d(screen, "boy", 262, 358, t)
    title = fonts["hero"].render("朝ランツアー", True, INK)
    screen.blit(fonts["hero"].render("朝ランツアー", True, WHITE), (28, 380))
    screen.blit(title, (28, 378))
    screen.blit(fonts["small"].render("東京の名所をめぐる、朝ランのコースプランナー", True, SUB), (30, 426))
    sheet = pygame.Rect(0, 462, PHONE_W, PHONE_H - 462)    # 下の白いシート
    pygame.draw.rect(screen, WHITE, sheet, border_top_left_radius=26, border_top_right_radius=26)
    screen.blit(fonts["h1"].render("ようこそ", True, INK), (28, 486))
    screen.blit(fonts["tiny"].render("ニックネームを入れて、はじめよう", True, SUB), (30, 520))
    screen.blit(fonts["tiny"].render("ニックネーム", True, SUB), (30, 548))
    box = pygame.Rect(28, 566, PHONE_W - 56, 46)
    pill(screen, box, SOFT, (184, 166, 238), radius=14)
    blink = int(t * 2) % 2 == 0                             # カーソルの点めつ
    x = box.x + 14
    if st["name_in"] or st["typing"]:
        t1 = fonts["mid"].render(st["name_in"], True, INK)
        screen.blit(t1, (x, box.y + 12))
        x += t1.get_width()
        if st["typing"]:                                    # 変換中の文字（下線つき）
            c = fonts["mid"].render(st["typing"], True, SUB)
            screen.blit(c, (x, box.y + 12))
            pygame.draw.line(screen, SUB, (x, box.bottom - 10), (x + c.get_width(), box.bottom - 10))
            x += c.get_width()
    else:
        screen.blit(fonts["mid"].render("例）ゆうき", True, GRAY), (x, box.y + 12))
    if blink:
        pygame.draw.line(screen, (184, 166, 238), (x + 2, box.y + 12), (x + 2, box.bottom - 12), 2)
    pygame.key.set_text_input_rect(box)
    screen.blit(fonts["tiny"].render("走りたい距離", True, SUB), (30, 626))
    buttons = stepper(screen, fonts, PHONE_W // 2, 662, f"{st['target']} km", ("target", 1))
    start = pygame.Rect(28, 700, PHONE_W - 56, 50)
    pygame.draw.rect(screen, (233, 198, 220), start.move(0, 3), border_radius=25)
    gradient(screen, start, [PINK, LAV], radius=25)
    t2 = fonts["mid"].render("はじめる", True, INK)
    screen.blit(t2, t2.get_rect(center=start.center))
    buttons.append((start, ("login",)))
    t3 = fonts["small"].render("ゲストではじめる", True, (63, 115, 217))
    r = screen.blit(t3, t3.get_rect(center=(PHONE_W // 2, 768)))
    buttons.append((r.inflate(20, 12), ("guest",)))
    note = fonts["micro"].render("※ 名前はこのアプリの画面に出すだけ。どこにも保存・送信しない", True, SUB)
    screen.blit(note, note.get_rect(center=(PHONE_W // 2, 796)))
    return buttons


# ---------- 画面全体 ----------
def draw(screen, fonts, st, busy=""):
    """いまの画面を描き、タップできるボタンの一覧 [(窓の中の四角, やること)] を返す。"""
    if st["screen"] == "login":
        buttons = draw_login(screen, fonts, st)
        pygame.display.flip()
        return buttons
    if "surf" not in _content:
        _content["surf"] = pygame.Surface((PHONE_W, 2800), depth=24)   # 透明の情報なし（文字が黒く抜けないように）
    content = _content["surf"]
    content.fill(BG)
    page = st["page"]
    found, height = PAGE_FUNCS[page](content, fonts, st, busy)
    st["height"] = height
    st["scroll"][page] = max(0, min(st["scroll"][page], height - VIEW_H))
    scroll = st["scroll"][page]
    screen.fill(BG)
    screen.blit(content, (0, VIEW_TOP), (0, scroll, PHONE_W, VIEW_H))
    if height > VIEW_H:                         # スクロールの位置（右の細い線）
        bar_h = max(30, VIEW_H * VIEW_H // height)
        bar_y = VIEW_TOP + (VIEW_H - bar_h) * scroll // max(1, height - VIEW_H)
        pygame.draw.rect(screen, (215, 205, 230), (PHONE_W - 5, bar_y, 3, bar_h), border_radius=2)
    gradient(screen, (0, 0, PHONE_W, VIEW_TOP), [(255, 211, 223), (220, 207, 248)], radius=0)   # 上（時計・題名）
    status_bar(screen, fonts, INK)
    screen.blit(fonts["h1"].render(TABS[page][1], True, INK), (18, STATUS_H + 12))
    pygame.draw.circle(screen, WHITE, (PHONE_W - 34, STATUS_H + 28), 17)              # アイコン（名前の1文字目）
    t = fonts["mid"].render(st["name"][:1], True, INK)
    screen.blit(t, t.get_rect(center=(PHONE_W - 34, STATUS_H + 29)))
    view = pygame.Rect(0, VIEW_TOP, PHONE_W, VIEW_H)
    buttons = [(r.move(0, VIEW_TOP - scroll).clip(view), act) for r, act in found]
    buttons = [(r, act) for r, act in buttons if r.w and r.h]
    buttons += nav_bar(screen, fonts, page)
    if busy:                                    # 計算中のおしらせ
        box = pygame.Rect(50, PHONE_H // 2 - 50, PHONE_W - 100, 100)
        card(screen, box, WHITE, radius=18)
        t = fonts["mid"].render(busy, True, INK)
        screen.blit(t, t.get_rect(center=box.center))
    pygame.display.flip()
    return buttons


def make_fonts():
    fonts = {"hero": load_font(38), "h1": load_font(22), "num": load_font(40), "big": load_font(18),
             "mid": load_font(15), "small": load_font(13), "tiny": load_font(11), "micro": load_font(9),
             "label": load_font(13)}
    for k in ("hero", "num"):
        fonts[k].set_italic(True)               # 題名と大きい数字をななめにして、スピード感を出す
    return fonts


def save_flat(surface, path):
    """画像を、透明の情報を落として保存する（文字が白く抜けないように）。"""
    flat = pygame.Surface(surface.get_size(), depth=24)
    flat.blit(surface, (0, 0))
    pygame.image.save(flat, path)


def save_long(screen, fonts, st, path):
    """スクロールしないと見えない所までつなげた、たて長の画像を保存する（スライド用）。"""
    draw(screen, fonts, st)
    h = st["height"]
    long = pygame.Surface((PHONE_W, VIEW_TOP + h + NAV_H), depth=24)
    long.blit(screen, (0, 0), (0, 0, PHONE_W, VIEW_TOP))
    long.blit(_content["surf"], (0, VIEW_TOP), (0, 0, PHONE_W, h))
    long.blit(screen, (0, VIEW_TOP + h), (0, PHONE_H - NAV_H, PHONE_W, NAV_H))
    pygame.image.save(long, path)


def main():
    if len(SPOTS) > MAX_SPOTS:
        raise SystemExit(f"SPOTS は {MAX_SPOTS}か所までにしよう（いまは {len(SPOTS)}か所）")
    st = {"screen": "login", "name": "", "name_in": "", "typing": "", "chosen": set(START_CHOSEN) | {0},
          "pace": START_PACE, "target": START_TARGET_KM, "page": 0, "sub": 0, "rows": None, "scale": None,
          "scroll": [0] * len(TABS)}
    st["results"] = compare(chosen_spots(st["chosen"]))
    report_compare(chosen_spots(st["chosen"]), st["results"], st["pace"])
    verify(SPOTS)                               # 小さいデータで、bitDP が本当に最短かを確かめる

    pygame.init()
    screen = pygame.display.set_mode((PHONE_W, PHONE_H))
    pygame.display.set_caption(TITLE)
    fonts = make_fonts()
    capture = os.environ.get("AL2_CAPTURE")     # スライド用に、画面ごとの画像を保存して終わる
    if capture:
        st["name_in"] = st["name"] = os.environ.get("AL2_NAME", "ゲスト")
        st["t"] = 0.15                          # 走っているとちゅうの1コマ
        draw(screen, fonts, st)
        save_flat(screen, capture.replace(".png", "_0_login.png"))
        st["screen"], st["rows"], st["scale"] = "app", compare_sizes(), scale_test()
        for p in range(len(TABS)):
            st["page"] = p
            draw(screen, fonts, st)
            save_flat(screen, capture.replace(".png", f"_{p + 1}.png"))
            save_long(screen, fonts, st, capture.replace(".png", f"_{p + 1}_long.png"))
        st["sub"] = 1
        save_long(screen, fonts, st, capture.replace(".png", "_5b_long.png"))
        return

    pygame.key.start_text_input()
    buttons = draw(screen, fonts, st)
    while True:
        # ログイン画面では、2人が走るアニメーションのために 1秒に30回ほど描き直す
        event = pygame.event.wait(33) if st["screen"] == "login" else pygame.event.wait()
        action = ("redraw",) if event.type == pygame.NOEVENT else None   # キーやタップを「やること」にそろえる
        if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            break
        if st["screen"] == "login" and action is None:   # ログイン画面: 文字を入れる
            if event.type == pygame.TEXTINPUT and len(st["name_in"]) < 10:
                st["name_in"] += event.text
                st["typing"] = ""
                action = ("redraw",)
            elif event.type == pygame.TEXTEDITING:
                st["typing"] = event.text
                action = ("redraw",)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_BACKSPACE and not st["typing"]:
                st["name_in"] = st["name_in"][:-1]
                action = ("redraw",)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN and not st["typing"]:
                action = ("login",)
        elif event.type == pygame.KEYDOWN:
            keys = {pygame.K_LEFT: ("target", -1), pygame.K_RIGHT: ("target", 1),
                    pygame.K_UP: ("pace", -PACE_STEP), pygame.K_DOWN: ("pace", PACE_STEP)}
            letters = {"a": ("auto",), "c": ("clear",), **{str(i + 1): ("page", i) for i in range(len(TABS))}}
            action = keys.get(event.key) or letters.get(event.unicode.lower())
        elif event.type == pygame.MOUSEWHEEL:   # スクロール
            st["scroll"][st["page"]] -= event.y * 40
            action = ("redraw",)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            action = next((act for rect, act in buttons if rect.collidepoint(event.pos)), None)
        if action is None:
            continue
        kind = action[0]
        if kind in ("login", "guest"):
            st["name"] = st["name_in"].strip() if kind == "login" and st["name_in"].strip() else "ゲスト"
            st["screen"] = "app"
            pygame.key.stop_text_input()
            print(f"ログイン: {st['name']}さん")
        elif kind == "logout":
            st["screen"], st["page"], st["sub"], st["scroll"] = "login", 0, 0, [0] * len(TABS)
            pygame.key.start_text_input()
        elif kind == "page":
            st["page"] = action[1]
            if st["page"] == 2 and st["rows"] is None:   # 1回目だけ測る（15か所は少し時間がかかる）
                draw(screen, fonts, st, busy="名所の数を変えて計算中…")
                st["rows"] = compare_sizes()
                print("→ " + " / ".join(sizes_finding(st["rows"])))
            if st["page"] == 3 and st["scale"] is None:
                draw(screen, fonts, st, busy="2倍・3倍で計算中…")
                st["scale"] = scale_test()
        elif kind == "sub":
            st["sub"] = action[1]
            st["scroll"][4] = 0
        elif kind == "target":                  # コースは変わらないので、計算し直さない
            st["target"] = max(TARGET_MIN, min(TARGET_MAX, st["target"] + action[1]))
        elif kind == "pace":
            st["pace"] = max(FASTEST, min(SLOWEST, st["pace"] + action[1]))
        elif kind in ("toggle", "auto", "clear"):
            if kind == "toggle":
                st["chosen"] = st["chosen"] ^ {action[1]}    # 選んでいなければ入れる、選んでいれば外す
            elif kind == "auto":
                st["chosen"] = auto_pick(st["target"])
                print(f"おまかせ（目標 {st['target']}km）: {len(st['chosen'])}か所を選んだ")
            else:
                st["chosen"] = {0}
            draw(screen, fonts, st, busy="コースを計算中…")
            st["results"] = compare(chosen_spots(st["chosen"]))
            report_compare(chosen_spots(st["chosen"]), st["results"], st["pace"])
        buttons = draw(screen, fonts, st)
    pygame.quit()


if __name__ == "__main__":
    main()
