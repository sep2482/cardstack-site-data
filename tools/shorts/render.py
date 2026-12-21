"""Render a vertical Short from a JSON script. Usage: python3 render.py script.json out.mp4"""
import json, math, random, subprocess, sys, os, wave, struct
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
BG = (11, 11, 15); RED = (225, 6, 0); WHITE = (245, 245, 242); GREY = (150, 150, 155)
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
def font(name, size):
    return ImageFont.truetype(os.path.join(F, {
        "black": "archivo-black-latin-400-normal.ttf",
        "marker": "permanent-marker-latin-400-normal.ttf",
        "bold": "montserrat-latin-800-normal.ttf",
        "body": "montserrat-latin-700-normal.ttf"}[name]), size)

def ease(t): t = max(0, min(1, t)); return 1 - (1 - t) ** 3

def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def grain_layer(seed):
    random.seed(seed)
    g = Image.new("L", (W // 4, H // 4))
    g.putdata([random.randint(0, 22) for _ in range(g.width * g.height)])
    return g.resize((W, H)).filter(ImageFilter.GaussianBlur(1))

GRAINS = [grain_layer(s) for s in range(3)]

def marker_line(d, x0, y, x1, prog, seed, width=10):
    random.seed(seed); pts = []; n = 24
    for i in range(n + 1):
        u = i / n
        if u > prog: break
        pts.append((x0 + (x1 - x0) * u, y + math.sin(u * 3.1 + seed) * 6 + random.uniform(-2, 2)))
    if len(pts) > 1: d.line(pts, fill=RED, width=width, joint="curve")

def marker_circle(d, box, prog, seed):
    random.seed(seed); x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2 + 30, (y1 - y0) / 2 + 26; pts = []; n = 60
    for i in range(n + 1):
        u = i / n * 1.08
        if u / 1.08 > prog: break
        a = -2.4 + u * 2 * math.pi
        r = 1 + random.uniform(-0.03, 0.03)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    if len(pts) > 1: d.line(pts, fill=RED, width=9, joint="curve")

def layout_height(d, sc):
    h = 0
    for el in sc["items"]:
        kind = el["type"]; size = el.get("size", 92)
        f = font({"big": "black", "marker": "marker", "body": "body", "bold": "bold"}[kind], size)
        lh = int(size * (1.12 if kind != "body" else 1.3))
        h += lh * len(wrap(d, el["text"], f, W - 160)) + el.get("gap", 34)
    return h

def draw_scene(img, d, sc, t, idx):
    """t = seconds since the scene started."""
    y = sc.get("y", int((H - layout_height(d, sc)) / 2 - 40))
    for k, el in enumerate(sc["items"]):
        delay = el.get("at", k * 0.35); p = ease((t - delay) / 0.35)
        if t < delay: continue
        kind = el["type"]; size = el.get("size", 92)
        col = RED if el.get("red") else (GREY if el.get("grey") else WHITE)
        f = font({"big": "black", "marker": "marker", "body": "body", "bold": "bold"}[kind], size)
        lines = wrap(d, el["text"], f, W - 160)
        lh = int(size * (1.12 if kind != "body" else 1.3))
        off = int((1 - p) * 40)
        for ln in lines:
            tw = d.textlength(ln, font=f)
            x = (W - tw) / 2 if el.get("center", True) else 80
            alpha_col = tuple(int(BG[i] + (col[i] - BG[i]) * p) for i in range(3))
            d.text((x, y + off), ln, font=f, fill=alpha_col)
            bb = d.textbbox((x, y + off), ln, font=f)
            if el.get("underline"):
                marker_line(d, x - 10, bb[3] + 18, x + tw + 10, ease((t - delay - 0.3) / 0.5), idx * 7 + k)
            if el.get("circle"):
                marker_circle(d, (bb[0], bb[1], bb[2], bb[3]), ease((t - delay - 0.3) / 0.6), idx * 5 + k)
            y += lh
        y += el.get("gap", 34)

def render(script, out):
    scenes = script["scenes"]; total = sum(s["dur"] for s in scenes)
    tmp = out + ".frames"; os.makedirs(tmp, exist_ok=True)
    nframes = int(total * FPS); starts = []; acc = 0
    for s in scenes: starts.append(acc); acc += s["dur"]
    for fi in range(nframes):
        ts = fi / FPS; idx = max(i for i, s0 in enumerate(starts) if s0 <= ts + 1e-9)
        sc = scenes[idx]; t = ts - starts[idx]
        img = Image.new("RGB", (W, H), BG)
        img.paste(Image.new("RGB", (W, H), (40, 40, 46)), mask=GRAINS[fi // 4 % 3])
        d = ImageDraw.Draw(img)
        # brand header + progress bar
        d.rectangle([0, 0, W, 14], fill=(40, 40, 44)); d.rectangle([0, 0, int(W * ts / total), 14], fill=RED)
        d.text((80, 120), "THE CARD STACK", font=font("black", 40), fill=WHITE)
        d.rectangle([80, 176, 190, 183], fill=RED)
        if script.get("tag"): d.text((W - 80 - d.textlength(script["tag"], font=font("bold", 32)), 126), script["tag"], font=font("bold", 32), fill=GREY)
        draw_scene(img, d, sc, t, idx)
        d.text((80, H - 230), script.get("footer", "cardstackdeals.com"), font=font("bold", 38), fill=GREY)
        if script.get("source"): d.text((80, H - 175), script["source"], font=font("body", 28), fill=(110, 110, 116))
        img.save(f"{tmp}/{fi:05d}.jpg", quality=90)
    # audio: soft tick on each scene start
    sr = 44100; n = int(total * sr); buf = [0.0] * n
    for s0 in starts:
        st = int(s0 * sr)
        for i in range(int(0.06 * sr)):
            if st + i < n: buf[st + i] += 0.22 * math.sin(2 * math.pi * 1800 * i / sr) * math.exp(-i / (0.012 * sr))
        for i in range(int(0.25 * sr)):
            if st + i < n: buf[st + i] += 0.18 * math.sin(2 * math.pi * 70 * i / sr) * math.exp(-i / (0.08 * sr))
    with wave.open(out + ".wav", "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32000)) for v in buf))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg", "-i", out + ".wav",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, total, "s")

if __name__ == "__main__":
    render(json.load(open(sys.argv[1])), sys.argv[2])
