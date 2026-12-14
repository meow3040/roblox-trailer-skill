# Trailer compositor: captured frames + trailer.json timeline -> finished frames with captions and the "dopamine" layer.
# Usage: python comp.py <trailer.json> <frames_dir> <out_dir> [f0 f1]
#   Run 4-6 copies in parallel on frame ranges for speed. Frames are numbered at 30 fps.
# Layers, bottom to top: colour boost, vignette, in-world labels, beat zoom + punch + shake, speed lines, light rays,
# coin rain, headlines + subtitles, hit words, money HUD, logo + PLAY NOW, flashes, fades.
import sys, os, math, json, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

CFG = json.load(open(sys.argv[1])); CFG_DIR = os.path.dirname(os.path.abspath(sys.argv[1]))
FR, OUT = sys.argv[2], sys.argv[3]
N = CFG["frames"]
F0, F1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, N)
W, H = 1920, 1080
FONT = CFG.get("font", "C:/Windows/Fonts/ariblk.ttf")
CLEAN = CFG.get("style") == "clean"   # "clean" = calm gameplay showcase (SKILL.md, Style B); anything else = hype
if CLEAN and "font" not in CFG:       # Roblox Studio ships Fredoka One, the rounded font these trailers use
    import glob
    _ff = sorted(glob.glob(os.path.expandvars("%LOCALAPPDATA%/Roblox/Versions/*/content/fonts/FredokaOne-Regular.ttf")))
    if _ff: FONT = _ff[-1]
OUTLINE = (28, 22, 48)
SRC_W, SRC_H = CFG.get("src_size", [1296, 752])
SH = SRC_H * W / SRC_W; CROP = (SH - H) / 2          # viewport-normalised y -> output pixels

PAL = {
    "YELLOW": ((255, 246, 120), (255, 170, 20)), "GREEN": ((170, 255, 120), (40, 200, 60)), "WHITE": ((255, 255, 255), (200, 225, 255)),
    "PINK": ((255, 170, 220), (255, 60, 150)), "CYAN": ((160, 245, 255), (30, 170, 255)), "ORANGE": ((255, 210, 120), (255, 110, 30)),
    "PURPLE": ((225, 180, 255), (150, 70, 255)), "RED": ((255, 160, 140), (240, 50, 50)), "GOLD": ((255, 240, 150), (215, 150, 10)),
}
LOGO_CYCLE = ["YELLOW", "ORANGE", "PINK", "CYAN", "GREEN", "PURPLE"]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def back_out(t, s=2.4):
    t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1

_cache = {}
def sprite(text, size, top, bot, outline=OUTLINE, ow=None):
    key = (text, size, top, bot, outline)
    if key in _cache: return _cache[key]
    ow = ow or max(4, size // 9)
    font = ImageFont.truetype(FONT, size)
    x0, y0, x1, y1 = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), text, font=font, stroke_width=ow)
    pad = ow * 2
    w, h = x1 - x0 + pad * 2, y1 - y0 + pad * 2 + ow
    org = (pad - x0, pad - y0)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("L", (w, h), 0); ImageDraw.Draw(sh).text((org[0], org[1] + ow * 0.7), text, font=font, fill=255, stroke_width=ow, stroke_fill=255)
    im.paste((0, 0, 0, 120), (0, 0), sh)
    ol = Image.new("L", (w, h), 0); ImageDraw.Draw(ol).text(org, text, font=font, fill=255, stroke_width=ow, stroke_fill=255)
    im.paste((*outline, 255), (0, 0), ol)
    fm = Image.new("L", (w, h), 0); ImageDraw.Draw(fm).text(org, text, font=font, fill=255)
    grad = Image.new("RGBA", (w, h)); gd = ImageDraw.Draw(grad)
    for y in range(h):
        t = clamp((y - pad) / max(1, h - 2 * pad))
        gd.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)) + (255,))
    im.paste(grad, (0, 0), fm)
    hl = Image.new("L", (w, h), 0); ImageDraw.Draw(hl).rectangle([0, 0, w, pad + (h - 2 * pad) * 0.42], fill=60)
    hl = Image.composite(hl, Image.new("L", (w, h), 0), fm)
    im.paste((255, 255, 255, 255), (0, 0), hl)
    _cache[key] = im
    return im
def text_sprite(text, size, col, ow=None): return sprite(text, size, *PAL[col], ow=ow)

def put(canvas, spr, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    s = spr
    if abs(scale - 1) > 0.005: s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.1: s = s.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1:
        a = s.getchannel("A").point(lambda v: int(v * alpha)); s = s.copy(); s.putalpha(a)
    canvas.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2)))

def pop(f, a, b, ex=5):
    """caption scale while visible a..b: overshoot in, gentle bob, quick shrink out."""
    if f < a or f >= b: return 0.0
    t = f - a
    s = back_out(t / 7)
    if b - f <= ex: s *= (b - f) / ex
    return s * (1 + 0.025 * math.sin(t * 0.25))

# ---------------------------------------------------------------- in-world labels
def label_at(pts, f):
    """pts: [(frame, x, y, scale, opacity)] -> interpolated [x, y, scale, opacity] or None."""
    if f < pts[0][0] or f > pts[-1][0]: return None
    for p, q in zip(pts, pts[1:]):
        if p[0] <= f <= q[0]:
            u = (f - p[0]) / max(1, q[0] - p[0])
            return [p[i] + (q[i] - p[i]) * u for i in range(1, 5)]
    return list(pts[-1][1:])

def tracks_from_dump(path, style):
    """T.dumpLabels output -> label tracks. A track breaks on a time gap or a jump (camera cut)."""
    tr = []; cur = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if "=" not in line or line.startswith("VS="): continue
        fr, rest = line.split("=", 1); fr = int(fr)
        for item in rest.split(";"):
            key, text, x, y, s, a = item.split("|"); x, y, s, a = float(x), float(y), float(s), float(a)
            if not (-0.1 < x < 1.1 and -0.1 < y < 1.1): continue
            k = (key, text); last = cur.get(k)
            if last is None or fr - last["pts"][-1][0] > 6 or abs(x - last["pts"][-1][1]) + abs(y - last["pts"][-1][2]) > 0.15:
                col, size = style.get(key, ["WHITE", 72])
                last = {"text": text, "color": col, "size": size, "pts": []}; cur[k] = last; tr.append(last)
            last["pts"].append((fr, x, y, s, 1 - a))
    return tr

LABELS = []
for path in CFG.get("label_dumps", []):
    LABELS += tracks_from_dump(os.path.join(CFG_DIR, path), CFG.get("label_style", {}))
for l in CFG.get("labels", []):
    LABELS.append({"text": l["text"], "color": l["color"], "size": l.get("size", 72),
                   "pts": [tuple(p) + (1.0,) * (5 - len(p)) for p in l["keys"]]})
for p in CFG.get("popups", []):  # [frame, text, [x0, y0], [x1, y1], optional [xm, ym]] -> 24-frame rising pop-up
    f0, txt, a, b = p[:4]; mid = p[4] if len(p) > 4 else [a[0] + (b[0] - a[0]) * .66, a[1] + (b[1] - a[1]) * .66]
    LABELS.append({"text": txt, "color": "GREEN", "size": 64, "pts": [
        (f0, a[0], a[1], .6, 1), (f0 + 4, a[0] + (b[0] - a[0]) * .08, a[1] + (b[1] - a[1]) * .08, 1.1, 1),
        (f0 + 16, mid[0], mid[1], 1, 1), (f0 + 24, b[0], b[1], 1, 0)]})

# ---------------------------------------------------------------- dopamine layer
BEAT = CFG.get("beat", {"start_frame": 0, "bpm": 124})
T0F, BEATF = BEAT["start_frame"], 30 * 60 / BEAT["bpm"]
PUNCH = CFG.get("punch", [])
def cam_fx(f):
    z, sh = 1.0, 0.0
    if f >= T0F and not CLEAN:  # zoom pulse on every beat, bigger on the bar
        b = (f - T0F) / BEATF
        z += (0.035 if int(b) % 4 == 0 else 0.018) * math.exp(-(b % 1) * 7)
    for h in PUNCH:
        if 0 <= f - h < 14:
            k = math.exp(-(f - h) / 3.5); z += 0.07 * k; sh = max(sh, 24 * k)
    for a, b in CFG.get("rumble", []):
        if a <= f < b: sh = max(sh, 5)
    return z + 2.2 * sh / H, sh       # extra zoom so the shaken crop never shows an edge
def apply_cam(c, f):
    z, sh = cam_fx(f)
    if z < 1.001: return c
    rnd = random.Random(f)
    w, h = W / z, H / z
    x0 = clamp((W - w) / 2 + rnd.uniform(-sh, sh), 0, W - w); y0 = clamp((H - h) / 2 + rnd.uniform(-sh, sh), 0, H - h)
    return c.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))

def speed_lines(c, f, strength):
    rnd = random.Random(f * 7); lay = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(lay)
    for _ in range(int(48 * strength)):
        a = rnd.uniform(0, 2 * math.pi); r0 = rnd.uniform(0.62, 0.82) * W * 0.55; r1 = W * 0.8; e = rnd.uniform(0.004, 0.011)
        d.polygon([(W / 2 + math.cos(a) * r0, H / 2 + math.sin(a) * r0 * 0.75), (W / 2 + math.cos(a - e) * r1, H / 2 + math.sin(a - e) * r1 * 0.75),
                   (W / 2 + math.cos(a + e) * r1, H / 2 + math.sin(a + e) * r1 * 0.75)], fill=(255, 255, 255, int(rnd.uniform(70, 150))))
    c.alpha_composite(lay)

def make_rays(n=18, size=1400):
    m = Image.new("L", (size, size), 0); d = ImageDraw.Draw(m); r = size / 2
    for i in range(n):
        a0 = i * 2 * math.pi / n; a1 = a0 + math.pi / n
        d.polygon([(r, r), (r + math.cos(a0) * size, r + math.sin(a0) * size), (r + math.cos(a1) * size, r + math.sin(a1) * size)], fill=255)
    yy, xx = np.mgrid[0:size, 0:size]; dist = np.hypot(xx - r, yy - r) / r
    fade = np.clip(1 - dist, 0, 1) ** 1.3 * np.clip(dist * 6, 0, 1) * 120
    im = Image.new("RGBA", (size, size), (255, 236, 150, 0)); im.putalpha(Image.fromarray((np.asarray(m) / 255 * fade).astype(np.uint8)))
    return im
RAYS = make_rays()

def make_coin(sz=90):
    im = Image.new("RGBA", (sz, sz)); d = ImageDraw.Draw(im)
    d.ellipse([2, 2, sz - 3, sz - 3], fill=(150, 95, 0, 255)); d.ellipse([7, 7, sz - 8, sz - 8], fill=(255, 205, 40, 255))
    d.ellipse([16, 14, sz - 17, sz - 19], fill=(255, 232, 110, 255))
    d.text((sz / 2, sz / 2), "$", font=ImageFont.truetype(FONT, int(sz * 0.5)), fill=(190, 120, 0, 255), anchor="mm")
    return im
COIN = make_coin()
_r = random.Random(5)
COINS = [(_r.uniform(0, W), _r.uniform(0, 700), _r.uniform(18, 30), _r.uniform(0.45, 1.0), _r.uniform(0, 6)) for _ in range(46)]
def coin_rain(c, f, f0, f1):
    if not f0 <= f < f1: return
    fade = clamp((f1 - f) / 8)
    for x, off, v, s, ph in COINS:
        y = (f - f0) * v - off - 60
        if not -100 < y < H + 100: continue
        sq = max(0.12, abs(math.cos(f * 0.22 + ph)))  # spinning coin = squashed width
        spr = COIN.resize((max(1, int(COIN.width * s * sq)), int(COIN.height * s)), Image.BICUBIC)
        put(c, spr, x + 30 * math.sin(f * 0.05 + ph), y, 1.0, alpha=fade)

def vignette():
    v = Image.new("L", (W // 4, H // 4), 0)
    ImageDraw.Draw(v).ellipse([-W // 16, -H // 14, W // 4 + W // 16, H // 4 + H // 14], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(40)).resize((W, H))
    dark = Image.new("RGBA", (W, H), (0, 0, 20, 0)); dark.putalpha(v.point(lambda x: int((255 - x) * 0.33)))
    return dark
VIG = vignette()

MONEY = CFG.get("money", {"hud": [0, 0], "steps": []})
def money_at(f):
    v = 0; st = MONEY["steps"]
    for i, (fr, val) in enumerate(st):
        if f >= fr:
            prev = st[i - 1][1] if i else 0
            v = prev + (val - prev) * clamp((f - fr) / 8)
    return int(v)

# ---------------------------------------------------------------- frame
LOGO = CFG.get("logo")
def frame(f):
    c = Image.open(os.path.join(FR, "f%04d.png" % f)).convert("RGB")
    c = ImageEnhance.Contrast(ImageEnhance.Color(c).enhance(CFG.get("saturation", 1.28))).enhance(1.06).convert("RGBA")
    if not CLEAN: c.alpha_composite(VIG)
    for l in LABELS:
        p = label_at(l["pts"], f)
        if p and -0.1 < p[0] < 1.1:
            put(c, text_sprite(l["text"], l["size"], l["color"]), p[0] * W, p[1] * SH - CROP, p[2] * (1 + 0.03 * math.sin(f * 0.3)), alpha=p[3])
    c = apply_cam(c, f)
    for a, b, k in CFG.get("speed_lines", []):
        if a <= f < b: speed_lines(c, f, k)
    for a, b, x, y, s in CFG.get("rays", []):
        if a <= f < b: put(c, RAYS, x * W, y * H, s * back_out((f - a) / 8), rot=f * 1.5, alpha=clamp((b - f) / 12))
    for a, b in CFG.get("coin_rain", []): coin_rain(c, f, a, b)
    if LOGO and f >= LOGO["start"]: put(c, RAYS, W / 2, LOGO.get("y", 400), 1.7 * back_out((f - LOGO["start"]) / 10), rot=f * 0.8)
    for a, b, txt, col, subs in CFG.get("heads", []):
        if CLEAN:  # flat white caption, thin outline, on from cut to cut, no animation
            if a <= f < b: put(c, sprite(txt, CFG.get("head_size", 104), (255, 255, 255), (255, 255, 255), ow=7), W / 2, CFG.get("head_y", 200))
            for sa, sb, st in subs:
                if sa <= f < sb: put(c, sprite(st, 52, (255, 255, 255), (255, 255, 255), ow=5), W / 2, CFG.get("head_y", 200) + 95)
            continue
        s = pop(f, a, b)
        if s: put(c, text_sprite(txt, 118, col), W / 2, 125, s, rot=2.0 * math.sin((f - a) * 0.08))
        for sa, sb, st in subs:
            s2 = pop(f, sa, sb, 4)
            if s2: put(c, text_sprite(st, 52, "WHITE"), W / 2, 228, s2)
    for f0, txt, col, rot, x, y in CFG.get("hits", []):
        s = pop(f, f0, f0 + 22, 4)
        if s: put(c, text_sprite(txt, 140, col), x * W, y * H, s, rot=rot)
    ha, hb = MONEY["hud"]
    if ha <= f < hb:
        bump = 1.0
        for fr, _ in MONEY["steps"]:
            if 0 <= f - fr < 8: bump = 1 + 0.18 * math.sin((f - fr) / 8 * math.pi)
        spr = sprite("$ {:,}".format(money_at(f)), 64, (190, 255, 140), (60, 210, 70))
        put(c, spr, W - 70 - spr.width / 2, 78, bump * pop(f, ha, hb, 4))
    if LOGO and f >= LOGO["start"]:
        size = 168; font = ImageFont.truetype(FONT, size); text = LOGO["text"]
        widths = [ImageDraw.Draw(Image.new("L", (1, 1))).textlength(ch, font=font) for ch in text]
        x = W / 2 - sum(widths) / 2; y0 = LOGO.get("y", 400); ci = 0
        for i, ch in enumerate(text):
            cx = x + widths[i] / 2; x += widths[i]
            if ch == " ": continue
            s = back_out((f - LOGO["start"] - i * 2) / 8) if f >= LOGO["start"] + i * 2 else 0
            put(c, text_sprite(ch, size, LOGO_CYCLE[ci % len(LOGO_CYCLE)], ow=20), cx, y0 + 10 * math.sin(f * 0.12 + i * 0.6), s, rot=4 * math.sin(f * 0.1 + i))
            ci += 1
        pf = LOGO.get("play", LOGO["start"] + 40)
        if f >= pf:
            put(c, text_sprite(LOGO.get("cta", "PLAY NOW!"), 104, "WHITE"), W / 2, y0 + 220, back_out((f - pf) / 8) * (1 + 0.06 * math.sin((f - pf) * 0.25)))
            if f >= pf + 10:
                put(c, sprite(LOGO.get("sub", "ON ROBLOX"), 48, (255, 255, 255), (220, 220, 220)), W / 2, y0 + 325, back_out((f - pf - 10) / 8))
    END = CFG.get("endcard")  # clean ending: world shot blurred and dimmed, game name, "Play free on Roblox"
    if END and f >= END["start"]:
        k = clamp((f - END["start"]) / END.get("fade", 12))
        c = c.filter(ImageFilter.GaussianBlur(END.get("blur", 12) * k))
        c.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(END.get("dim", 70) * k))))
        put(c, sprite(END["title"], END.get("size", 190), (255, 255, 255), (255, 255, 255), ow=12), W / 2, H * 0.43, alpha=k)
        k2 = clamp((f - END["start"] - 8) / 10)
        put(c, sprite(END.get("sub", "Play free on Roblox"), 66, (255, 222, 80), (255, 200, 40), ow=6), W / 2, H * 0.64, alpha=k2)
    for f0, d in CFG.get("flash", []):
        if f0 <= f < f0 + d: c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(230 * (1 - (f - f0) / d)))))
    fi, fo = CFG.get("fade_in", 8), CFG.get("fade_out", 24)
    if f < fi: c.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - f / fi)))))
    if f >= N - fo: c.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, min(255, int(255 * (f - (N - fo - 1)) / fo)))))
    c.convert("RGB").save(os.path.join(OUT, "c%04d.png" % f), compress_level=1)

if __name__ == "__main__":
    assert label_at([(0, 0, 0, 1, 1), (10, 1, 2, 1, 0)], 5) == [0.5, 1.0, 1.0, 0.5]           # self-check: interpolation
    assert apply_cam(Image.new("RGBA", (W, H)), PUNCH[0] if PUNCH else 0).size == (W, H)       # self-check: zoom keeps full frame
    os.makedirs(OUT, exist_ok=True)
    for f in range(F0, F1): frame(f)
    print("COMP DONE", F0, F1)
