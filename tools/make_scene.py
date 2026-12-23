"""ログイン画面の背景（朝の東京）を作る。空・遠くの街・近くの木・道の4枚に分けて、ちがう速さで流すと奥行きが出る。
使い方: python3 tools/make_scene.py（Pillow と numpy が必要。できた画像は docs/assets/ に入る）"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "assets")
W, H, TILE = 1440, 1360, 2400
rnd = random.Random(7)


def tile_blur(im, r):
    """左右がつながるように、横に3枚ならべてからぼかす。"""
    big = Image.new("RGBA", (im.width * 3, im.height))
    for i in range(3):
        big.paste(im, (i * im.width, 0))
    big = big.convert("RGBa").filter(ImageFilter.GaussianBlur(r)).convert("RGBA")    # RGBa: ふちが黒くならない形
    return big.crop((im.width, 0, im.width * 2, im.height))


def sky():
    y = np.linspace(0, 1, H)[:, None, None]
    stops = [(0, (190, 214, 246)), (.35, (226, 214, 246)), (.6, (255, 214, 214)), (.78, (255, 230, 205)), (1, (255, 240, 220))]
    c = np.stack([np.interp(y[..., 0], [s[0] for s in stops], [s[1][k] for s in stops]) for k in range(3)], -1)
    c = np.repeat(c, W, 1).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - 1010, yy - 560)
    glow = (np.exp(-(d / 420) ** 2) * .75 + np.clip((92 - d) / 3, 0, 1))[..., None].clip(0, 1)
    c = c * (1 - glow) + np.array([255, 247, 222]) * glow
    im = Image.fromarray(c.clip(0, 255).astype(np.uint8)).convert("RGBA")
    cl = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(cl)
    for cx, cy, s in ((260, 250, 1.2), (820, 150, .9), (1230, 330, 1.0), (560, 420, .7)):
        for _ in range(26):
            r = rnd.uniform(22, 62) * s
            x, yv = cx + rnd.gauss(0, 95) * s, cy + rnd.gauss(0, 14) * s
            d.ellipse((x - r * 1.5, yv - r * .6, x + r * 1.5, yv + r * .6), fill=(255, 250, 250, 120))
    return Image.alpha_composite(im, cl.convert("RGBa").filter(ImageFilter.GaussianBlur(14)).convert("RGBA"))


def far():
    im = Image.new("RGBA", (TILE, 760))
    d = ImageDraw.Draw(im)
    x = 0
    for depth, (col, lo, hi) in enumerate((((214, 202, 236), 220, 430), ((198, 186, 228), 130, 310))):
        x = 0
        while x < TILE - 20:
            w = min(rnd.randint(70, 150), TILE - x)
            h = rnd.randint(lo, hi)
            shade = rnd.randint(-6, 6)
            c = tuple(v + shade for v in col)
            d.rectangle((x, 760 - h, x + w - 6, 760), fill=c)
            d.rectangle((x + w * .68, 760 - h, x + w - 6, 760), fill=tuple(v - 12 for v in c))   # 日かげの面
            for wy in range(760 - h + 18, 740, 26):
                for wx in range(int(x) + 12, int(x + w) - 22, 20):
                    if rnd.random() < .62:
                        d.rectangle((wx, wy, wx + 8, wy + 12), fill=(255, 240, 224) if rnd.random() < .45 else tuple(v + 14 for v in c))
            x += w
    red = (244, 132, 124)                       # 東京タワー
    cx, base, top = 520, 760, 110

    def half(y):
        return 6 + 104 * ((y - top - 60) / (base - top - 60)) ** 1.9
    ys = list(range(top + 60, base, 34))
    for sgn in (-1, 1):
        d.line([(cx + sgn * half(y), y) for y in ys], fill=red, width=9)
    for a, b in zip(ys, ys[1:]):
        d.line((cx - half(a), a, cx + half(b), b), fill=red, width=4)
        d.line((cx + half(a), a, cx - half(b), b), fill=red, width=4)
        d.line((cx - half(b), b, cx + half(b), b), fill=red, width=4)
    d.line((cx, top, cx, top + 70), fill=(250, 240, 240), width=6)
    d.rounded_rectangle((cx - 40, 470, cx + 40, 502), 6, fill=(252, 244, 242))
    d.rounded_rectangle((cx - 18, 290, cx + 18, 308), 4, fill=(252, 244, 242))
    s, sk = 1720, (186, 192, 226)              # スカイツリー
    d.polygon([(s - 30, 760), (s - 13, 250), (s + 13, 250), (s + 30, 760)], fill=sk)
    d.rounded_rectangle((s - 26, 262, s + 26, 300), 8, fill=(206, 210, 238))
    d.rounded_rectangle((s - 18, 190, s + 18, 214), 6, fill=(206, 210, 238))
    d.line((s, 60, s, 250), fill=sk, width=10)
    return tile_blur(im, 2.6)


def near():
    im = Image.new("RGBA", (TILE, 420))
    d = ImageDraw.Draw(im)

    def blob(x, y, r, c):
        for off in (-TILE, 0, TILE):
            d.ellipse((x + off - r, y - r, x + off + r, y + r), fill=c)
    for x in range(0, TILE, 24):                # 植えこみ
        r = rnd.randint(30, 46)
        blob(x, 402, r, (150, 204, 166))
        blob(x - 6, 392, r * .7, (176, 220, 184))
    for i, x in enumerate(range(110, TILE, 300)):    # 桜と緑の木
        pink = i % 2 == 0
        dark, mid, light = ((240, 160, 186), (252, 188, 206), (255, 216, 226)) if pink else ((132, 194, 156), (160, 212, 174), (194, 230, 198))
        d.polygon([(x - 11, 400), (x - 6, 210), (x + 6, 210), (x + 11, 400)], fill=(168, 134, 128))
        pts = [(x + math.cos(a) * rnd.uniform(20, 66), 150 + math.sin(a) * rnd.uniform(14, 52)) for a in np.linspace(0, 6.28, 14)]
        for px, py in pts:
            blob(px + 6, py + 12, 40, dark)
        for px, py in pts:
            blob(px, py, 36, mid)
        for px, py in pts[7:]:
            blob(px - 12, py - 14, 20, light)
    return tile_blur(im, 1.6)


def road():
    h = 400
    y = np.linspace(0, 1, h)[:, None, None]
    c = (np.array([226, 214, 226]) * (1 - y) + np.array([246, 226, 226]) * y).repeat(TILE, 1)
    n = np.random.default_rng(3).normal(0, 2.2, (h, TILE, 1))
    im = Image.fromarray((c + n).clip(0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, TILE, 12), fill=(250, 244, 246))
    d.rectangle((0, 12, TILE, 22), fill=(206, 192, 212))
    for x in range(0, TILE, 240):
        d.rounded_rectangle((x, 262, x + 140, 274), 6, fill=(255, 252, 252))
    return im


os.makedirs(OUT, exist_ok=True)
layers = {"sky": sky(), "city": far(), "trees": near(), "road": road()}
for name, im in layers.items():
    im.save(os.path.join(OUT, f"{name}.webp"), quality=88, method=4)
    print(name, im.size, os.path.getsize(os.path.join(OUT, f"{name}.webp")) // 1024, "KB")
