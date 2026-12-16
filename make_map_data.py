# 地図の背景データ（道・川・お堀・公園）を作るスクリプト。1回だけ動かせばよい。
# OpenStreetMap（だれでも使える地図データ）から東京駅のまわりを取ってきて、
# game.py の地図の目もり (x, y) に直し、tokyo_map.json に保存する。
#   使い方:  python3 make_map_data.py            … ネットから取ってくる
#            python3 make_map_data.py osm.json   … 取ってきたファイルを使う
# 地図データ © OpenStreetMap contributors（ODbL ライセンス）
import json
import sys
import urllib.parse
import urllib.request

from game import from_latlon

BOX = "35.650,139.714,35.713,139.820"     # 取ってくる範囲（南, 西, 北, 東）
QUERY = f"""[out:json][timeout:90];
(
 way["highway"~"^(motorway|trunk|primary|secondary|tertiary)$"]({BOX});
 way["waterway"~"^(river|canal)$"]({BOX});
 way["natural"="water"]({BOX});
 relation["natural"="water"]({BOX});
 way["natural"="coastline"](35.640,139.700,35.720,139.830);
 way["leisure"~"^(park|garden)$"]({BOX});
 relation["leisure"~"^(park|garden)$"]({BOX});
 way["railway"="rail"]["service"!~"."]({BOX});
);
out geom;"""
ROAD_CLASS = {"motorway": 0, "trunk": 0, "primary": 1, "secondary": 2, "tertiary": 3}


def simplify(points, tol=0.03):
    """ダグラス・ポーカー法で、見た目が変わらない程度に点を間引く（tol は地図の目もり）。"""
    if len(points) < 3:
        return points
    if points[0] == points[-1]:                # 輪（公園や池）は半分に分けて間引く（始点と終点が同じだと計算できない）
        half = len(points) // 2
        return simplify(points[:half + 1], tol)[:-1] + simplify(points[half:], tol)
    (x1, y1), (x2, y2) = points[0], points[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = (dx * dx + dy * dy) ** 0.5 or 1e-9
    far, index = 0, 0
    for i in range(1, len(points) - 1):
        d = abs(dy * (points[i][0] - x1) - dx * (points[i][1] - y1)) / norm
        if d > far:
            far, index = d, i
    if far <= tol:
        return [points[0], points[-1]]
    return simplify(points[:index + 1], tol)[:-1] + simplify(points[index:], tol)


def project(geometry):
    pts = [from_latlon(g["lat"], g["lon"]) for g in geometry]
    return [[round(x, 2), round(y, 2)] for x, y in simplify(pts)]


def rings(members):
    """マルチポリゴンの outer のかけらを、端どうしをつないで輪にする。"""
    parts = [[(g["lat"], g["lon"]) for g in m["geometry"]] for m in members
             if m.get("role") == "outer" and m.get("geometry")]
    done = []
    while parts:
        ring = parts.pop()
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, p in enumerate(parts):
                if p[0] == ring[-1]:
                    ring += p[1:]
                elif p[-1] == ring[-1]:
                    ring += p[::-1][1:]
                elif p[-1] == ring[0]:
                    ring = p[:-1] + ring
                elif p[0] == ring[0]:
                    ring = p[::-1][:-1] + ring
                else:
                    continue
                parts.pop(i)
                changed = True
                break
        done.append([{"lat": a, "lon": b} for a, b in ring])
    return done


def main():
    if len(sys.argv) > 1:
        data = json.load(open(sys.argv[1], encoding="utf-8"))
    else:
        body = urllib.parse.urlencode({"data": QUERY}).encode()
        req = urllib.request.Request("https://overpass-api.de/api/interpreter", body,
                                     {"User-Agent": "al2-course-map/1.0"})
        data = json.load(urllib.request.urlopen(req, timeout=180))
    out = {"roads": [[], [], [], []], "rail": [], "water": [], "rivers": [], "parks": [], "coast": []}
    for e in data["elements"]:
        t = e.get("tags", {})
        if e["type"] == "relation":
            key = "water" if t.get("natural") == "water" else "parks"
            out[key] += [project(r) for r in rings(e["members"]) if len(r) > 3]
            continue
        line = project(e["geometry"])
        if len(line) < 2:
            continue
        if "highway" in t:
            out["roads"][ROAD_CLASS[t["highway"]]].append(line)
        elif "railway" in t:
            out["rail"].append(line)
        elif t.get("natural") == "water":
            out["water"].append(line)
        elif t.get("natural") == "coastline":
            out["coast"].append(line)
        elif "waterway" in t:
            out["rivers"].append(line)
        else:
            out["parks"].append(line)
    json.dump(out, open("tokyo_map.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("tokyo_map.json を作った:", {k: (sum(map(len, v)) if k == "roads" else len(v)) for k, v in out.items()})


if __name__ == "__main__":
    main()
