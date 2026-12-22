"""Story-first Shorts engine. Usage: python3 story.py script.json out.mp4 [--stills]
Every scene is one short beat (a whole number of music beats), full-screen, always moving, with a fast transition.
script: {"style","seed","unit":3,"beats":[{"img","box":[x0,y0,x1,y1],"focus":[fx,fy],"move":"in|out|left|right|up|down",
 "lines":[...],"red":[i],"sub":"...","n":3,"credit":"...","card":true,"blur":true,"circle":[x0,y0,x1,y1],"trans":"whip|punch|flash|up"}]}"""
import json, math, os, subprocess, sys, tempfile
import numpy as np, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import music
from render import font, W, H, FPS, RED, WHITE
TW = 900
def out3(t): t = max(0., min(1., t)); return 1 - (1 - t) ** 3
def rd(p):
    im = Image.open(p)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, (14, 20, 34, 255)); im = Image.alpha_composite(bg, im)
    return np.asarray(im.convert("RGB"))[:, :, ::-1].copy()
_c = {}
def src(b):
    k = (b["img"], tuple(b.get("box", ())))
    if k not in _c:
        a = rd(b["img"])
        if b.get("box"): x0, y0, x1, y1 = b["box"]; a = a[y0:y1, x0:x1]
        _c[k] = a.copy()
    return _c[k]
def cover(a, fx, fy, z, ay=0.36):
    h, w = a.shape[:2]; s = max(W / w, H / h) * z; vw, vh = W / s, H / s
    x = min(max(fx * w - vw / 2, 0), w - vw); y = min(max(fy * h - vh * ay, 0), h - vh)
    M = np.float32([[s, 0, -x * s], [0, s, -y * s]])
    return cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR if s > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
def cam(b, t, d):
    """zoom + drift; a quick burst in the first quarter second, then steady movement so no frame is ever still"""
    u = t / d; burst = 0.10 * (1 - out3(t / .28)); m = b.get("move", "in"); z0 = b.get("z", 1.06); dx = dy = 0
    if m == "in": z = z0 + .17 * u
    elif m == "out": z = z0 + .20 * (1 - u)
    else: z = z0 + .12; q = (u - .5) * .16; dx = {"left": -q, "right": q}.get(m, 0); dy = {"up": -q, "down": q}.get(m, 0)
    return z + burst, dx, dy
def picture(b, t, d, first):
    a = src(b); z, dx, dy = cam(b, t, d); fx, fy = b.get("focus", [.5, .3])
    if not b.get("card"):
        f = cover(a, fx + dx, fy + dy, z)
        if first and t < .45: s = int(16 * (1 - t / .45)); f = np.roll(f, (int(s * math.sin(t * 90)), int(s * math.cos(t * 77))), (0, 1))
        return f
    k = ("bg", b["img"])
    if k not in _c:
        g = cv2.resize(cover(rd(b["img"]), .5, .45, 1.25), (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        _c[k] = cv2.resize(cv2.GaussianBlur(g, (0, 0), 7), (int(W * 1.2), int(H * 1.2)), interpolation=cv2.INTER_CUBIC)
    bg = _c[k]; ox = int((bg.shape[1] - W) * (.5 + .45 * math.sin(t * .9))); oy = int((bg.shape[0] - H) * .5)
    f = cv2.convertScaleAbs(bg[oy:oy + H, ox:ox + W], alpha=1.0, beta=14)
    h, w = a.shape[:2]; top, bot = b.get("area", [205, 1040]); s = min(960 / w, (bot - top) / h) * (.93 + .09 * t / d + .12 * (1 - out3(t / .25)))
    ang = b.get("tilt", 0) * (1 - .6 * t / d); cx, cy = W / 2, (top + bot) / 2
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, s); M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    im = a
    if b.get("blur"): im = cv2.resize(cv2.resize(a, (14, max(8, 14 * h // w)), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_CUBIC)
    mask = cv2.warpAffine(np.full((h, w), 255, np.uint8), M, (W, H)); sh = np.roll(cv2.blur(mask, (41, 41)), 16, 0)
    f = (f * (1 - (sh[..., None] / 255.) * .6)).astype(np.uint8)
    cv2.warpAffine(im, M, (W, H), dst=(w2 := f.copy()), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_TRANSPARENT); f = np.where(mask[..., None] > 128, w2, f)
    if b.get("circle") and t > .25:
        x0, y0, x1, y1 = b["circle"]; p = np.array([[(x0 + x1) / 2 * w, (y0 + y1) / 2 * h, 1]]).T; c = (M @ p)[:, 0]
        cv2.ellipse(f, (int(c[0]), int(c[1])), (int((x1 - x0) / 2 * w * s), int((y1 - y0) / 2 * h * s)), ang * -1 - 3, -100, -100 + 375 * out3((t - .25) / .3), RED[::-1], 11, cv2.LINE_AA)
    return f
SH = np.zeros((H, 1, 1)); ys = np.arange(H); SH[:, 0, 0] = 1 - .72 * np.clip((ys - 800) / 420, 0, 1) * np.clip((1920 - ys) / 260, .45, 1); SH[:, 0, 0] *= 1 - .45 * np.clip((230 - ys) / 230, 0, 1)
SH8 = (np.repeat(np.repeat(SH, W, 1), 3, 2) * 255).astype(np.uint8)
def words(b, t, first, last_url):
    """big line(s) pop in word by word; first beat is complete at frame 0"""
    lay = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(lay); lines = b.get("lines", []); red = b.get("red", [])
    size = b.get("size", 142 if b.get("card") else 168)
    while size > 70 and max([d.textlength(l, font=font("black", size)) for l in lines] or [0]) > TW: size -= 4
    lh = int(size * 1.06); sub = b.get("sub"); ss = 58; sl = []
    while sub and ss > 46 and d.textlength(sub, font=font("bold", ss)) > TW - 50: ss -= 2
    if sub:
        cur = ""
        for w in sub.split():
            if d.textlength((cur + " " + w).strip(), font=font("bold", ss)) > TW - 50: sl.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        sl.append(cur)
        if len(sl) == 2:  # balance two lines
            ws = sub.split(); k = min(range(1, len(ws)), key=lambda k: max(len(" ".join(ws[:k])), len(" ".join(ws[k:])))); sl = [" ".join(ws[:k]), " ".join(ws[k:])]
    tot = lh * len(lines) + (len(sl) * 74 + 44 if sl else 0); y = b.get("y", 1262 if b.get("card") else 1215) - tot / 2; i = 0
    for li, l in enumerate(lines):
        x = W / 2 - d.textlength(l, font=font("black", size)) / 2
        for w in l.split(" "):
            t0 = -1 if first else .04 + .075 * i; i += 1; ww = d.textlength(w + " ", font=font("black", size))
            if t >= t0:
                p = 1 if first and t > .25 else out3((t - max(t0, 0)) / .14); fs = size if first else int(size * (1 + .22 * (1 - p)))
                d.text((x + (ww - d.textlength(" ", font=font("black", size))) / 2, y + lh * (li + .5)), w, font=font("black", fs), fill=RED if li in red else WHITE, anchor="mm", stroke_width=max(9, size // 13), stroke_fill=(0, 0, 0))
            x += ww
    ts = b.get("sub_at", .35 if not first else .7)
    if sl and t >= ts:
        q = out3((t - ts) / .16); y1 = y + lh * len(lines) + 22 + (1 - q) * 40; w = max(d.textlength(s, font=font("bold", ss)) for s in sl)
        d.rounded_rectangle([W / 2 - w / 2 - 30, y1, W / 2 + w / 2 + 30, y1 + 74 * len(sl) + 22], 18, fill=WHITE)
        for k, s in enumerate(sl): d.text((W / 2, y1 + 11 + 74 * (k + .5)), s, font=font("bold", ss), fill=(11, 11, 15), anchor="mm")
    if b.get("credit"):
        cs = 25
        while d.textlength(b["credit"], font=font("body", cs)) > 960: cs -= 1
        d.text((60, 150), b["credit"], font=font("body", cs), fill=WHITE, stroke_width=3, stroke_fill=(0, 0, 0))
    if last_url: d.text((W / 2, 1475), "cardstackdeals.com", font=font("bold", 38), fill=WHITE, anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
    return lay
CARD8 = 255 - ((255 - SH8.astype(np.int32)) * 6 // 10).astype(np.uint8)
def comp(f, lay):
    bb = lay.getbbox()
    if not bb: return f
    a = np.asarray(lay.crop(bb)); al = a[..., 3:4].astype(np.uint16); r = f[bb[1]:bb[3], bb[0]:bb[2]]
    r[:] = ((r * (255 - al) + a[..., 2::-1] * al) // 255).astype(np.uint8); return f
def shift(f, dx, dy): return cv2.warpAffine(f, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
def trans(kind, prev, cur, t, T=.2):
    u = out3(t / T)
    if kind == "whip":
        k = int(150 * (1 - u)) | 1; m = np.concatenate([prev, cur], 1); x = int(W * u); return cv2.blur(m[:, x:x + W], (k, 1))
    if kind == "up":
        k = int(150 * (1 - u)) | 1; m = np.concatenate([prev, cur], 0); y = int(H * u); return cv2.blur(m[y:y + H], (1, k))
    if kind == "punch":
        z = 1 + 1.3 * u; p = cv2.warpAffine(prev, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H * .4 * (1 - z)]]), (W, H)); p = cv2.blur(p, (25, 25)); return cv2.addWeighted(p, 1 - u, cur, u, 0)
    return cv2.addWeighted(np.full_like(cur, 255), .85 * (1 - u), cur, 1 - .85 * (1 - u), 0)
def render(s, out, stills=False):
    probe = tempfile.mktemp(".wav"); bpm = music.make_beat(4, s["seed"], probe, s["style"]); bpm = float(next(x for x in bpm if not isinstance(x, str)) if isinstance(bpm, tuple) else bpm)
    unit = 60 / bpm; B = s["beats"]; dur = [b.get("n", s["unit"]) * unit for b in B]; st = np.concatenate([[0], np.cumsum(dur)]); total = st[-1]
    reveal = next((st[i] for i, b in enumerate(B) if b.get("card") and not b.get("blur") and not b.get("story")), None)
    print(f"{out}: {total:.1f}s, {len(B)} beats, {bpm:.0f} bpm, first card at {reveal:.1f}s, longest beat {max(dur):.2f}s")
    kinds = ["whip", "punch", "flash", "up"]; 
    def frame(i, t):
        b = B[i]; f = cv2.multiply(picture(b, t, dur[i], i == 0), CARD8 if b.get("card") else SH8, scale=1 / 255.); return comp(f, words(b, t, i == 0, i == len(B) - 1))
    if stills:
        ims = [cv2.resize(frame(i, t), (270, 480), interpolation=cv2.INTER_AREA) for i, t in [(0, 0)] + [(i, dur[i] - .1) for i in range(len(B))]]
        while len(ims) % 8: ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(out, np.concatenate([np.concatenate(ims[k:k + 8], 1) for k in range(0, len(ims), 8)], 0)); return total
    wav = out + ".wav"; music.make_beat(total + .05, s["seed"], wav, s["style"])
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-af", "volume=0.8", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    prev = None; last = 0; f = None
    for n in range(int(total * FPS)):
        ts = n / FPS; i = int(min(np.searchsorted(st, ts + 1e-6, "right") - 1, len(B) - 1)); t = ts - st[i]
        if i != last: prev = f; last = i
        f = frame(i, t); g = f
        if i and t < .2: g = trans(B[i].get("trans", kinds[i % 4]), prev, f, t)
        p.stdin.write(g.tobytes())
    p.stdin.close(); p.wait(); return total
if __name__ == "__main__": render(json.load(open(sys.argv[1])), sys.argv[2], "--stills" in sys.argv)
