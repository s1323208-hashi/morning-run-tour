"""ログイン画面の背景（朝のカフェ通り）を作る。空・遠くの街・お店・道の4枚に分けて、ちがう速さで流すと奥行きが出る。
使い方: python3 tools/make_scene.py（Pillow と numpy が必要。できた画像は docs/assets/ に入る）"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "assets")
W, H, TILE, SH = 1440, 1360, 2880, 800          # SH: お店の絵の高さ
rnd = random.Random(7)
INK, CREAM = (47, 39, 35), (246, 239, 226)


def font(size, name="Futura.ttc", index=0):
    for p in ("/System/Library/Fonts/Supplemental/" + name, "/System/Library/Fonts/" + name):
        if os.path.exists(p):
            return ImageFont.truetype(p, size, index=index)
    return ImageFont.load_default()


def tile_blur(im, r):
    """左右がつながるように、横に3枚ならべてからぼかす。"""
    big = Image.new("RGBA", (im.width * 3, im.height))
    for i in range(3):
        big.paste(im, (i * im.width, 0))
    big = big.convert("RGBa").filter(ImageFilter.GaussianBlur(r)).convert("RGBA")    # RGBa: ふちが黒くならない形
    return big.crop((im.width, 0, im.width * 2, im.height))


def sky():
    y = np.linspace(0, 1, H)
    stops = [(0, (222, 224, 220)), (.25, (238, 230, 216)), (.5, (250, 232, 208)), (1, (252, 238, 220))]
    c = np.stack([np.interp(y, [s[0] for s in stops], [s[1][k] for s in stops]) for k in range(3)], -1)[:, None]
    c = np.repeat(c, W, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    glow = (np.exp(-(np.hypot(xx - 1080, yy - 420) / 460) ** 2) * .8)[..., None]
    c = c * (1 - glow) + np.array([255, 246, 226]) * glow
    c += np.random.default_rng(1).normal(0, 1, c.shape)
    return Image.fromarray(c.clip(0, 255).astype(np.uint8)).convert("RGBA")


def far():
    """朝もやの中の街と東京タワー"""
    im = Image.new("RGBA", (TILE, 760))
    d = ImageDraw.Draw(im)
    for col, lo, hi in (((228, 215, 197), 300, 470), ((216, 200, 180), 200, 380)):
        x = 0
        while x < TILE - 20:
            w, h = min(rnd.randint(80, 170), TILE - x), rnd.randint(lo, hi)
            c = tuple(v + rnd.randint(-4, 4) for v in col)
            d.rectangle((x, 760 - h, x + w - 5, 760), fill=c)
            d.rectangle((x + w * .68, 760 - h, x + w - 5, 760), fill=tuple(v - 8 for v in c))
            for wy in range(760 - h + 18, 740, 28):
                for wx in range(int(x) + 12, int(x + w) - 22, 22):
                    if rnd.random() < .5:
                        d.rectangle((wx, wy, wx + 8, wy + 13), fill=tuple(min(255, v + 12) for v in c))
            x += w
    red = (214, 142, 112)
    for cx, top, k in ((560, 40, 1.0),):
        base = 760

        def half(y):
            return 6 + 118 * ((y - top - 60) / (base - top - 60)) ** 1.9
        ys = list(range(top + 60, base, 34))
        for sgn in (-1, 1):
            d.line([(cx + sgn * half(y), y) for y in ys], fill=red, width=9)
        for a, b in zip(ys, ys[1:]):
            d.line((cx - half(a), a, cx + half(b), b), fill=red, width=4)
            d.line((cx + half(a), a, cx - half(b), b), fill=red, width=4)
            d.line((cx - half(b), b, cx + half(b), b), fill=red, width=4)
        d.line((cx, top - 10, cx, top + 70), fill=(240, 228, 214), width=6)
        d.rounded_rectangle((cx - 42, 430, cx + 42, 462), 6, fill=(244, 234, 220))
        d.rounded_rectangle((cx - 18, 240, cx + 18, 258), 4, fill=(244, 234, 220))
    return tile_blur(im, 3)


def texture(w, h, base, amount, seed, scale=(1, 6)):
    """しっくいやコンクリートの、むらのある壁"""
    g = np.random.default_rng(seed)
    n = np.zeros((h, w))
    for s, a in ((4, .25), (24, .4), (90, .6)):
        small = Image.fromarray((g.random((h // s + 2, w // (s * 2) + 2)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        n += (np.asarray(small) / 255 - .5) * a
    c = np.array(base)[None, None] * (1 + n[..., None] * amount) + g.normal(0, 1.6, (h, w, 1))
    c *= np.linspace(1.03, .93, h)[:, None, None]
    return Image.fromarray(c.clip(0, 255).astype(np.uint8)).convert("RGBA")


def tiles(w, h, size, base, joint, seed):
    im = Image.new("RGBA", (w, h), joint)
    d, r = ImageDraw.Draw(im), random.Random(seed)
    tw, th = size
    for y in range(0, h, th):
        for x in range(0, w, tw):
            k = r.randint(-7, 7)
            d.rectangle((x, y, x + tw - 4, y + th - 4), fill=tuple(v + k for v in base))
            d.line((x, y, x + tw - 4, y), fill=tuple(min(255, v + k + 10) for v in base), width=2)
    return im


def glow(im, x, y, r, color, a):
    """電球の光"""
    g = Image.new("L", im.size)
    ImageDraw.Draw(g).ellipse((x - r, y - r, x + r, y + r), fill=a)
    g = g.filter(ImageFilter.GaussianBlur(r * .45))
    im.paste(Image.new("RGBA", im.size, color), (0, 0), ImageChops.multiply(g, im.getchannel("A")))


def shade(im, box, a, blur=14):
    """ひさしや窓わくの影"""
    g = Image.new("L", im.size)
    ImageDraw.Draw(g).rectangle(box, fill=a)
    g = g.filter(ImageFilter.GaussianBlur(blur))
    im.paste(Image.new("RGBA", im.size, (40, 26, 18)), (0, 0), ImageChops.multiply(g, im.getchannel("A")))


def text(d, xy, s, size, fill, name="Futura.ttc", index=0, track=0):
    f = font(size, name, index)
    total = sum(d.textlength(c, font=f) + track for c in s) - track
    x = xy[0] - total / 2
    for c in s:
        d.text((x, xy[1]), c, font=f, fill=fill, anchor="lm")
        x += d.textlength(c, font=f) + track


def window(im, x0, y0, x1, y1, frame=INK, cols=3, inside=(120, 84, 58), seed=0, kind="cafe"):
    """明るい店内が見える大きな窓"""
    r = random.Random(seed)
    w, h = x1 - x0, y1 - y0
    room = Image.new("RGBA", (w, h), inside)
    d = ImageDraw.Draw(room)
    for y in range(h):
        k = 1.2 - .45 * y / h
        d.line((0, y, w, y), fill=tuple(int(min(255, v * k)) for v in inside))
    wood, dark = (176, 128, 86), (74, 52, 40)
    for i in range(3):                          # たな: カップ・びん・植物・本
        sy = int(h * (.3 + .17 * i))
        d.rectangle((int(w * .06), sy, int(w * .94), sy + 7), fill=wood)
        x = w * .08
        while x < w * .9:
            c = r.choice([(240, 230, 214), (206, 122, 82), (134, 142, 104), (232, 200, 140), (88, 66, 54), (222, 212, 198)])
            bw, bh = r.randint(12, 26), r.randint(16, 40)
            if r.random() < .75:
                d.rounded_rectangle((x, sy - bh, x + bw, sy), 5, fill=c)
                if kind == "flower":
                    for _ in range(6):
                        a, b = x + r.randint(-6, bw + 6), sy - bh - r.randint(0, 22)
                        d.ellipse((a - 8, b - 8, a + 8, b + 8), fill=r.choice([(236, 196, 110), (226, 130, 98), (244, 226, 208), (232, 170, 154), (150, 164, 110)]))
            x += bw + r.randint(4, 20)
    d.rectangle((0, int(h * .76), w, h), fill=dark)      # カウンター
    d.rectangle((0, int(h * .75), w, int(h * .75) + 9), fill=wood)
    if kind == "cafe":
        mx = int(w * .62)                       # エスプレッソマシン
        d.rounded_rectangle((mx, int(h * .6), mx + 104, int(h * .75)), 8, fill=(214, 210, 204))
        d.rectangle((mx + 10, int(h * .67), mx + 94, int(h * .7)), fill=(70, 62, 58))
    for i in range(cols):                       # ペンダントライト
        lx = int(w * (i + .5) / cols)
        d.line((lx, 0, lx, int(h * .12)), fill=INK, width=3)
        glow(room, lx, int(h * .17), 52, (255, 222, 158), 190)
        d.pieslice((lx - 24, int(h * .12) - 4, lx + 24, int(h * .12) + 40), 180, 360, fill=INK)
        d.ellipse((lx - 9, int(h * .12) + 12, lx + 9, int(h * .12) + 30), fill=(255, 244, 214))
    ref = Image.new("L", (w, h))                # ガラスの映りこみ
    ImageDraw.Draw(ref).polygon([(w * .12, 0), (w * .3, 0), (w * .06, h), (-w * .12, h)], fill=34)
    ImageDraw.Draw(ref).polygon([(w * .36, 0), (w * .42, 0), (w * .18, h), (w * .12, h)], fill=26)
    room.paste(Image.new("RGBA", (w, h), (255, 250, 240)), (0, 0), ref)
    im.paste(room, (x0, y0))
    d = ImageDraw.Draw(im)
    d.rectangle((x0 - 9, y0 - 9, x1 + 9, y1 + 9), outline=frame, width=10)
    for i in range(1, cols):
        x = x0 + w * i // cols
        d.rectangle((x - 3, y0, x + 3, y1), fill=frame)


def door(im, x, y0, y1, w, color, handle=(214, 180, 120)):
    d = ImageDraw.Draw(im)
    d.rectangle((x - 8, y0 - 8, x + w + 8, y1), fill=tuple(int(v * .7) for v in color))
    d.rectangle((x, y0, x + w, y1), fill=color)
    d.rectangle((x + 20, y0 + 22, x + w - 20, y1 - 120), fill=(150, 112, 80))
    glow(im, x + w // 2, y0 + 120, 60, (255, 220, 160), 120)
    d.polygon([(x + 30, y1 - 122), (x + 60, y0 + 24), (x + 84, y0 + 24), (x + 54, y1 - 122)], fill=(178, 142, 108))
    d.rounded_rectangle((x + w - 15, y0 + 190, x + w - 9, y0 + 270), 3, fill=handle)


def awning(im, x0, x1, y, h, a, b, step=46):
    d = ImageDraw.Draw(im)
    shade(im, (x0, y + h, x1, y + h + 54), 110)
    n = round((x1 - x0) / step)
    for i in range(n):
        u0, u1 = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        c = a if i % 2 == 0 else b
        inset = 22
        t0, t1 = x0 + inset + (x1 - x0 - 2 * inset) * i / n, x0 + inset + (x1 - x0 - 2 * inset) * (i + 1) / n
        d.polygon([(t0, y), (t1, y), (u1, y + h), (u0, y + h)], fill=c)
        d.pieslice((u0, y + h - 14, u1, y + h + 16), 0, 180, fill=tuple(int(v * .93) for v in c))


def plant(im, x, y, s, seed, kind="olive"):
    """はち植え。(x, y) がはちの底のまん中"""
    d, r = ImageDraw.Draw(im), random.Random(seed)
    shade(im, (x - 40 * s, y - 8, x + 50 * s, y + 4), 90, 8)
    d.polygon([(x - 34 * s, y - 62 * s), (x + 34 * s, y - 62 * s), (x + 26 * s, y), (x - 26 * s, y)], fill=(226, 214, 196))
    d.polygon([(x + 10 * s, y - 62 * s), (x + 34 * s, y - 62 * s), (x + 26 * s, y), (x + 8 * s, y)], fill=(204, 190, 170))
    top = y - (250 if kind == "olive" else 120) * s
    if kind == "olive":
        d.line((x, y - 60 * s, x + 4 * s, top + 40 * s), fill=(122, 98, 78), width=int(9 * s))
    for _ in range(170 if kind == "olive" else 90):
        a, q = r.uniform(0, 6.28), r.random() ** .6
        px, py = x + math.cos(a) * 74 * s * q, top + math.sin(a) * (84 if kind == "olive" else 56) * s * q
        g = r.choice([(120, 132, 92), (142, 154, 110), (98, 112, 78), (164, 172, 130)])
        w = r.uniform(5, 9) * s
        ang = r.uniform(0, 3.14)
        dx, dy = math.cos(ang) * 15 * s, math.sin(ang) * 15 * s
        d.polygon([(px - dx, py - dy), (px - dy * w / 30, py + dx * w / 30), (px + dx, py + dy), (px + dy * w / 30, py - dx * w / 30)], fill=g)


def bench(d, x, y, w):
    d.rectangle((x, y - 62, x + w, y - 50), fill=(170, 124, 84))
    d.rectangle((x, y - 50, x + w, y - 45), fill=(128, 90, 60))
    for px in (x + 14, x + w - 22):
        d.rectangle((px, y - 46, px + 8, y), fill=INK)


def board(d, x, y, lines):
    """A型の黒板"""
    d.polygon([(x - 44, y), (x - 34, y - 132), (x + 34, y - 132), (x + 44, y)], fill=(160, 116, 78))
    d.polygon([(x - 35, y - 10), (x - 27, y - 123), (x + 27, y - 123), (x + 35, y - 10)], fill=(52, 46, 43))
    for i, s in enumerate(lines):
        text(d, (x, y - 102 + i * 24), s, 15, CREAM, track=1)


def bicycle(d, x, y, c):
    for cx in (x, x + 150):
        d.ellipse((cx - 50, y - 100, cx + 50, y), outline=INK, width=6)
        for k in range(8):
            a = k * math.pi / 4
            d.line((cx, y - 50, cx + 46 * math.cos(a), y - 50 + 46 * math.sin(a)), fill=(150, 140, 130), width=1)
    p = {"a": (x, y - 50), "b": (x + 62, y - 50), "s": (x + 42, y - 128), "h": (x + 128, y - 128), "f": (x + 150, y - 50)}
    for u, v in ("ab", "as", "bs", "sh", "bh", "hf"):
        d.line((p[u], p[v]), fill=c, width=7)
    d.line((x + 42, y - 128, x + 38, y - 146), fill=c, width=6)
    d.rounded_rectangle((x + 16, y - 154, x + 62, y - 144), 5, fill=(150, 98, 62))
    d.line((p["h"], (x + 122, y - 152), (x + 146, y - 154)), fill=INK, width=6)


def lamp(im, x, y):
    d = ImageDraw.Draw(im)
    d.line((x, y, x, y + 26), fill=INK, width=5)
    glow(im, x, y + 50, 74, (255, 226, 168), 150)
    d.ellipse((x - 19, y + 26, x + 19, y + 64), fill=(255, 243, 216))


def shops():
    """4けんの店（カフェ・コーヒースタンド・花屋・パン屋）。左右はつながる。"""
    im = Image.new("RGBA", (TILE, SH))
    g = SH                                       # 地面
    # 1. テラコッタのカフェ
    x, w, top = 0, 800, 90
    im.paste(texture(w, SH - top, (212, 146, 106), .3, 1), (x, top))
    d = ImageDraw.Draw(im)
    d.rectangle((x, top, x + w, top + 18), fill=(188, 122, 86))
    d.rectangle((x, g - 110, x + w, g), fill=(150, 134, 122))
    window(im, x + 60, 330, x + 520, g - 120, cols=3, seed=3)
    door(im, x + 600, 330, g, 140, (70, 58, 50))
    awning(im, x + 34, x + 546, 246, 74, (247, 238, 222), (116, 78, 56))
    text(d, (x + 400, 172), "ASA CAFE", 58, CREAM, track=16)
    lamp(im, x + 670, 232)
    plant(im, x + 566, g - 4, .95, 1)
    board(d, x + 350, g - 2, ["MORNING", "latte", "croissant"])
    # 2. 白いタイルのコーヒースタンド
    x, w, top = 800, 660, 30
    im.paste(tiles(w, SH - top, (38, 38), (240, 229, 204), (216, 203, 178), 2), (x, top))
    d.rectangle((x, top, x + w, top + 14), fill=(196, 180, 156))
    d.rectangle((x + 60, 210, x + 600, 300), fill=(58, 48, 43))
    text(d, (x + 330, 255), "COFFEE STAND", 44, CREAM, track=9)
    shade(im, (x + 60, 300, x + 600, 330), 90)
    window(im, x + 80, 336, x + 420, g - 250, cols=2, inside=(134, 96, 66), seed=8)
    d.rectangle((x + 60, g - 250, x + 440, g - 232), fill=(182, 134, 92))
    door(im, x + 466, 336, g, 130, (156, 110, 74), INK)
    bench(d, x + 80, g - 4, 200)
    bicycle(d, x + 260, g - 4, (86, 118, 160))
    # 3. コンクリートの花屋
    x, w, top = 1460, 700, 130
    im.paste(texture(w, SH - top, (196, 188, 176), .32, 5), (x, top))
    d.rectangle((x, top, x + w, top + 12), fill=(166, 156, 144))
    window(im, x + 220, 320, x + 640, g - 60, cols=3, inside=(150, 122, 92), seed=5, kind="flower", frame=(66, 74, 60))
    door(im, x + 50, 320, g, 130, (92, 102, 80))
    text(d, (x + 350, 224), "fleuriste", 74, (66, 58, 52), "Didot.ttc", 1, track=3)
    awning(im, x + 200, x + 660, 270, 46, (112, 122, 96), (112, 122, 96), 60)
    r = random.Random(4)
    for i in range(6):                           # 店先の花のバケツ
        bx, by = x + 250 + i * 68, g - 4 - (i % 2) * 6
        d.polygon([(bx - 24, by - 62), (bx + 24, by - 62), (bx + 18, by), (bx - 18, by)], fill=[(150, 146, 138), (198, 188, 172)][i % 2])
        col = [(238, 200, 116), (226, 128, 96), (246, 232, 214), (232, 168, 152), (214, 98, 74), (240, 214, 170)][i]
        for _ in range(26):
            a, b = bx + r.gauss(0, 20), by - 92 + r.gauss(0, 18)
            s = r.uniform(6, 12)
            d.ellipse((a - s, b - s, a + s, b + s), fill=r.choice([col, tuple(int(v * .9) for v in col), (136, 148, 104)]))
    # 4. 黄土色のパン屋
    x, w, top = 2160, 720, 60
    im.paste(texture(w, SH - top, (226, 184, 132), .26, 9), (x, top))
    d.rectangle((x, top, x + w, top + 20), fill=(200, 156, 108))
    d.rectangle((x, g - 96, x + w, g), fill=(118, 96, 80))
    window(im, x + 250, 340, x + 660, g - 120, cols=3, inside=(158, 110, 70), seed=12)
    door(im, x + 70, 330, g, 134, (118, 58, 42))
    awning(im, x + 224, x + 686, 258, 72, (176, 84, 58), (247, 238, 222))
    text(d, (x + 360, 172), "BOULANGERIE", 50, (92, 58, 40), track=9)
    lamp(im, x + 137, 226)
    plant(im, x + 30, g - 4, .9, 7)
    plant(im, x + 694, g - 4, .6, 9, "bush")
    for bx in range(120, TILE, 360):             # 車止め
        shade(im, (bx - 10, g - 8, bx + 46, g), 80, 6)
        d.rounded_rectangle((bx - 11, g - 96, bx + 11, g), 6, fill=(62, 55, 51))
        d.rectangle((bx - 11, g - 78, bx + 11, g - 73), fill=(112, 102, 94))
    return tile_blur(im, 1.5)


def road():
    """石だたみの歩道。目地をななめに引いて、奥行きを出す。"""
    h = 400
    y = np.linspace(0, 1, h)[:, None, None]
    c = (np.array([176, 164, 152]) * (1 - y) + np.array([204, 193, 180]) * y).repeat(TILE, 1)
    c += np.random.default_rng(3).normal(0, 3, (h, TILE, 1))
    im = Image.fromarray(c.clip(0, 255).astype(np.uint8)).convert("RGBA")
    big = Image.new("RGBA", (TILE, h))
    d, r = ImageDraw.Draw(big), random.Random(2)
    rows = [22, 56, 100, 156, 226, 310, 412]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        step = TILE // 16
        for k in range(-1, 18):
            sx, off = k * step + (i % 2) * step / 2, 34
            v = r.randint(-9, 9) if 0 <= k < 16 else 0
            q = [(sx + off * (h - a) / h, a), (sx + step + off * (h - a) / h, a), (sx + step + off * (h - b) / h, b), (sx + off * (h - b) / h, b)]
            d.polygon(q, fill=(255, 250, 240, max(0, v * 3)) if v > 0 else (60, 44, 34, -v * 3))
            d.line((q[0], q[3]), fill=(120, 106, 94, 170), width=2 + i // 2)
        d.line((0, a, TILE, a), fill=(120, 106, 94, 170), width=2 + i // 2)
    im = Image.alpha_composite(im, big)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, TILE, 14), fill=(214, 204, 190))      # 縁石
    d.rectangle((0, 14, TILE, 22), fill=(134, 120, 108))
    return im


os.makedirs(OUT, exist_ok=True)
for name, im in {"sky": sky(), "city": far(), "shops": shops(), "road": road()}.items():
    im.save(os.path.join(OUT, f"{name}.webp"), quality=88, method=4)
    print(name, im.size, os.path.getsize(os.path.join(OUT, f"{name}.webp")) // 1024, "KB")
