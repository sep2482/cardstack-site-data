"""Render a vertical Short from a JSON script. Usage: python3 render.py script.json out.mp4"""
import json, math, random, subprocess, sys, os, wave, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
# YouTube Shorts safe area: top ~250px (search/icons), bottom ~460px (title, channel, caption), right ~150px (like/comment rail)
SAFE_X0, SAFE_X1, SAFE_Y0, SAFE_Y1 = 70, 930, 300, 1450
CW = SAFE_X1 - SAFE_X0; CX = (SAFE_X0 + SAFE_X1) // 2
TOP_W = 980  # max width for a first, top-of-screen image (above the button rail)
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

_IMG = {}
def load_img(el):
    key = (el["src"], tuple(el.get("crop", [])), el.get("rotate", 0))
    if key not in _IMG:
        im = Image.open(el["src"]); im = im.convert("RGBA" if im.mode in ("RGBA", "LA") else "RGB")
        if el.get("crop"): im = im.crop(tuple(el["crop"]))
        if el.get("rotate"): im = im.rotate(el["rotate"], expand=True)
        _IMG[key] = im
    return _IMG[key]

def img_size(el):
    im = load_img(el)
    w = el.get("_w") or el.get("w", CW)
    w = min(w, TOP_W if el.get("_top") else CW); h = int(im.height * w / im.width)
    maxh = el.get("_maxh")
    if maxh and h > maxh: h = maxh; w = int(im.width * h / im.height)
    return w, h

def img_height(el):
    return img_size(el)[1]

def _text_h(d, sc):
    text_h = 0; n_img = 0; fixed = 0
    for el in sc["items"]:
        if el["type"] == "image":
            n_img += 1; text_h += el.get("gap", 40)
            if el.get("w"): fixed += img_height(el)
        else:
            kind = el["type"]; size = el.get("size", 92)
            f = font({"big": "black", "marker": "marker", "body": "body", "bold": "bold"}[kind], size)
            lh = int(size * (1.12 if kind != "body" else 1.3))
            text_h += lh * len(wrap(d, el["text"], f, CW)) + el.get("gap", 34)
    return text_h, n_img, fixed

def fit_images(d, sc):
    """Give 'hero' images (no fixed w) the height the text leaves inside the safe area; shrink text if needed."""
    area = SAFE_Y1 - SAFE_Y0
    for _ in range(12):
        text_h, n_img, fixed = _text_h(d, sc)
        heroes = [el for el in sc["items"] if el["type"] == "image" and not el.get("w")]
        need = 380 * len(heroes)
        if text_h + fixed + need <= area: break
        for el in sc["items"]:
            if el["type"] == "image" and el.get("w"): el["w"] = int(el["w"] * 0.9)
            elif el["type"] != "image": el["size"] = int(el.get("size", 92) * 0.93)
    text_h, n_img, fixed = _text_h(d, sc)
    avail = area - text_h - fixed
    for el in sc["items"]:
        if el["type"] == "image" and not el.get("w"):
            el["_maxh"] = max(300, int(avail / max(1, len([e for e in sc["items"] if e["type"] == "image" and not e.get("w")])))); el["_w"] = CW
            # the like/comment rail only covers the lower right, so a top image may run nearly full width
            if el is sc["items"][0]:
                el["_w"] = TOP_W; el["_top"] = True

def layout_height(d, sc):
    h = 0
    for el in sc["items"]:
        if el["type"] == "image":
            h += img_height(el) + el.get("gap", 40); continue
        kind = el["type"]; size = el.get("size", 92)
        f = font({"big": "black", "marker": "marker", "body": "body", "bold": "bold"}[kind], size)
        lh = int(size * (1.12 if kind != "body" else 1.3))
        h += lh * len(wrap(d, el["text"], f, CW)) + el.get("gap", 34)
    return h

def draw_scene(img, d, sc, t, idx):
    """t = seconds since the scene started."""
    if "_fitted" not in sc: fit_images(d, sc); sc["_fitted"] = True
    lh_total = layout_height(d, sc)
    y = sc.get("y", int(SAFE_Y0 + max(0, (SAFE_Y1 - SAFE_Y0 - lh_total) / 2)))
    for k, el in enumerate(sc["items"]):
        delay = el.get("at", k * 0.35); p = ease((t - delay) / 0.35)
        if el["type"] == "image":
            ih = img_height(el)
            if t >= delay:
                im = load_img(el); w, ih = img_size(el)
                z0, z1 = el.get("zoom", [1.0, 1.06]); z = z0 + (z1 - z0) * min(1, t / max(0.1, sc["dur"]))
                zw, zh = int(w * z), int(ih * z)
                frame = im.resize((zw, zh), Image.LANCZOS)
                cx = (zw - w) // 2; cy = (zh - ih) // 2
                frame = frame.crop((cx, cy, cx + w, cy + ih))
                x0 = (W // 2 if el.get("_top") else CX) - w // 2; yy = y + int((1 - p) * 30)
                shadow = Image.new("RGB", (w + 24, ih + 24), (0, 0, 0))
                cut = frame.mode == "RGBA"  # cut-out images (e.g. a pack) keep their own outline
                if not cut: img.paste(shadow, (x0 - 12 + 8, yy - 12 + 14), mask=Image.new("L", shadow.size, int(120 * p)))
                img.paste(frame, (x0, yy), mask=frame.getchannel("A").point(lambda a: int(a * p)) if cut else Image.new("L", frame.size, int(255 * p)))
                if el.get("border", True) and not cut: d.rectangle([x0 - 3, yy - 3, x0 + w + 2, yy + ih + 2], outline=RED if el.get("red_border") else (60, 60, 66), width=3)
                if el.get("circle_at"):
                    bx0, by0, bx1, by1 = el["circle_at"]
                    marker_circle(d, (x0 + bx0 * w, yy + by0 * ih, x0 + bx1 * w, yy + by1 * ih), ease((t - delay - 0.5) / 0.6), idx * 3 + k)
            y += ih + el.get("gap", 40); continue
        if t < delay: continue
        kind = el["type"]; size = el.get("size", 92)
        col = RED if el.get("red") else (GREY if el.get("grey") else WHITE)
        f = font({"big": "black", "marker": "marker", "body": "body", "bold": "bold"}[kind], size)
        lines = wrap(d, el["text"], f, CW)
        lh = int(size * (1.12 if kind != "body" else 1.3))
        off = int((1 - p) * 40)
        for ln in lines:
            tw = d.textlength(ln, font=f)
            x = CX - tw / 2 if el.get("center", True) else SAFE_X0
            alpha_col = tuple(int(BG[i] + (col[i] - BG[i]) * p) for i in range(3))
            if sc.get("_cardbg"): d.text((x, y + off), ln, font=f, fill=col, stroke_width=max(4, size // 16), stroke_fill=(0, 0, 0))
            else: d.text((x, y + off), ln, font=f, fill=alpha_col)
            bb = d.textbbox((x, y + off), ln, font=f)
            if el.get("underline"):
                marker_line(d, x - 10, bb[3] + 18, x + tw + 10, ease((t - delay - 0.3) / 0.5), idx * 7 + k)
            if el.get("circle"):
                marker_circle(d, (bb[0], bb[1], bb[2], bb[3]), ease((t - delay - 0.3) / 0.6), idx * 5 + k)
            y += lh
        y += el.get("gap", 34)

def card_bg(src, bright=0.55):
    """Blurred, colourful full-frame background made from the card photo (instead of flat black)."""
    im = Image.open(src).convert("RGB"); s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s / 8) + 1, int(im.height * s / 8) + 1)).filter(ImageFilter.GaussianBlur(9))
    x = (im.width - W // 8) // 2; y = (im.height - H // 8) // 2
    im = im.crop((x, y, x + W // 8, y + H // 8)).resize((W, H), Image.BICUBIC)
    return im.point(lambda v: int(min(255, v * bright)))

def draw_collage(img, h, t):
    """Original collage opening: slanted colour panels plus cut-out layers that slide in and keep drifting."""
    p = ease(t / 0.5); d = ImageDraw.Draw(img); n = len(h["panels"]); w = W / n; s = 150
    for i, c in enumerate(h["panels"]):
        o = (1 - p) * (90 if i % 2 else -90) + t * (6 if i % 2 else -6)
        x0 = -s - 260 if i == 0 else i * w - s / 2 + o; x1 = W + s + 260
        d.polygon([(x0 + s, 0), (x1 + s, 0), (x1, H), (x0, H)], fill=tuple(c))
        if i: d.line([(x0 + s, 0), (x0, H)], fill=WHITE, width=12)
    for k, L in enumerate(h["layers"]):
        key = ("layer", L["src"], L["h"], L.get("rotate", 0))
        if key not in _IMG:
            im = Image.open(L["src"]).convert("RGBA")
            if L.get("frame"): im = im.resize((int(im.width * L["h"] / im.height), L["h"]), Image.LANCZOS); b = Image.new("RGBA", (im.width + 20, im.height + 20), (*WHITE, 255)); b.paste(im, (10, 10)); im = b
            else:
                im = im.resize((int(im.width * L["h"] / im.height), L["h"]), Image.LANCZOS)
                pad = Image.new("RGBA", (im.width + 24, im.height + 24)); pad.paste(im, (12, 12))
                edge = pad.getchannel("A").filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1))
                b = Image.new("RGBA", pad.size, (*WHITE, 255)); b.putalpha(edge); im = Image.alpha_composite(b, pad)
            if L.get("rotate"): im = im.rotate(L["rotate"], expand=True, resample=Image.BICUBIC)
            _IMG[key] = im
        im = _IMG[key]; dx, dy = L.get("from", [0, 200]); z = 1 + 0.02 * t
        im = im.resize((int(im.width * z), int(im.height * z)), Image.BILINEAR)
        x = int(L["at"][0] + dx * (1 - p) - im.width / 2); y = int(L["at"][1] + dy * (1 - p) - (z - 1) * 0.3 * im.height)
        img.paste(im, (x, y), im)
    if "floor" not in _IMG:  # fade the lower part so cut-out edges never show
        g = Image.new("L", (1, H)); g.putdata([int(255 * max(0, min(1, (y - 1080) / 330))) for y in range(H)]); _IMG["floor"] = g.resize((W, H))
    img.paste(BG, (0, 0, W, H), mask=_IMG["floor"])

HOOK_Y = 930  # centre of the opening words
def draw_photo(img, h, t):
    key = ("hook", h["src"])
    if key not in _IMG: _IMG[key] = Image.open(h["src"]).convert("RGB")
    im = _IMG[key]; fx, fy = h.get("focus", [0.5, 0.35]); z0, z1 = h.get("zoom", [1.0, 1.7])
    base = max(W / im.width, H / im.height)
    p = ease(t / 0.5); z = base * (z0 + (z1 - z0) * p + 0.05 * max(0, t - 0.5))
    # the focus point (face, patch, number) glides from its own place to the upper third
    ax = W * (0.5); ay = 560
    cx0, cy0 = W / 2 / base + (im.width - W / base) / 2, im.height / 2
    cx = cx0 + (fx * im.width - cx0) * p; cy = cy0 + (fy * im.height + (H / 2 - ay) / z - cy0) * p
    hw, hh = W / 2 / z, H / 2 / z
    cx = min(max(cx, hw), im.width - hw); cy = min(max(cy, hh), im.height - hh)
    img.paste(im.resize((W, H), Image.BICUBIC, box=(cx - hw, cy - hh, cx + hw, cy + hh)))

def draw_hook(img, sc, t):
    """Opening scene (Sean, Dec 21, 2026): full-screen card already moving at frame 0, a fast zoom in the first 0.5 s,
    3-5 huge centred words at second 0, supporting stat ~2 s later."""
    h = sc["hook"]
    if len(h["text"].split()) > 5: raise ValueError("hook text must be 5 words or fewer")
    if h.get("layers"): draw_collage(img, h, t)
    else: draw_photo(img, h, t)
    if h.get("over"):  # full-frame cut-out that rises in front of the moving background
        if h["over"] not in _IMG: _IMG[h["over"]] = Image.open(h["over"]).convert("RGBA")
        o = _IMG[h["over"]]; q = ease(t / 0.45); z = 1 + 0.012 * t
        b = o.resize((int(W * z), int(H * z)), Image.BILINEAR); img.paste(b, (int((W - b.width) / 2), int((1 - q) * 130 - (z - 1) * 0.2 * H)), b)
    if "shade" not in _IMG:
        g = Image.new("L", (1, H)); g.putdata([int(150 * math.exp(-((y - 1030) / 330) ** 2)) for y in range(H)]); _IMG["shade"] = g.resize((W, H))
    img.paste((0, 0, 0), (0, 0, W, H), mask=_IMG["shade"])
    d = ImageDraw.Draw(img); size = h.get("size", 230); red = set(h.get("red", []))
    lines = h.get("lines") or wrap(d, h["text"], font("black", size), CW + 60)
    while size > 90 and max(d.textlength(l, font=font("black", size)) for l in lines) > CW + 60: size -= 4
    punch = 1 + 0.10 * (1 - ease(t / 0.22)); fs = int(size * punch); f = font("black", fs); lh = int(size * 1.04)
    y = h.get("y", HOOK_Y + 80) - lh * len(lines) / 2
    for i, ln in enumerate(lines):
        d.text((W / 2, y + lh * (i + .5)), ln, font=f, fill=RED if i in red else WHITE, anchor="mm", stroke_width=max(8, fs // 13), stroke_fill=(0, 0, 0))
    if h.get("credit"):  # photographer credit, required by CC BY
        d.text((SAFE_X0, 118), h["credit"], font=font("body", 26), fill=WHITE, stroke_width=3, stroke_fill=(0, 0, 0))
    if h.get("stat") and t >= h.get("stat_at", 1.9):
        q = ease((t - h.get("stat_at", 1.9)) / 0.3); sf = font("bold", h.get("stat_size", 58)); sl = wrap(d, h["stat"], sf, CW - 60)
        sh = int(h.get("stat_size", 58) * 1.25); w = max(d.textlength(l, font=sf) for l in sl); y1 = y + lh * len(lines) + 40 + int((1 - q) * 60)
        d.rounded_rectangle([W / 2 - w / 2 - 36, y1, W / 2 + w / 2 + 36, y1 + sh * len(sl) + 36], 22, fill=WHITE)
        for i, l in enumerate(sl): d.text((W / 2, y1 + 18 + sh * (i + .5)), l, font=sf, fill=BG, anchor="mm")

def render(script, out):
    scenes = script["scenes"]; total = sum(s["dur"] for s in scenes)
    tmp = out + ".frames"; os.makedirs(tmp, exist_ok=True)
    nframes = int(total * FPS); starts = []; acc = 0
    for s in scenes: starts.append(acc); acc += s["dur"]
    for fi in range(nframes):
        ts = fi / FPS; idx = max(i for i, s0 in enumerate(starts) if s0 <= ts + 1e-9)
        sc = scenes[idx]; t = ts - starts[idx]
        srcs = [e["src"] for e in sc.get("items", []) if e["type"] == "image"]
        if "hook" in sc: img = Image.new("RGB", (W, H), BG); draw_hook(img, sc, t)
        elif script.get("bg") == "card" and srcs:
            sc["_cardbg"] = True
            if ("bg", srcs[0]) not in _IMG: _IMG[("bg", srcs[0])] = card_bg(srcs[0])
            img = _IMG[("bg", srcs[0])].copy()
        else:
            img = Image.new("RGB", (W, H), BG)
            img.paste(Image.new("RGB", (W, H), (40, 40, 46)), mask=GRAINS[fi // 4 % 3])
        d = ImageDraw.Draw(img)
        if "hook" in sc:  # nothing else to read on the opening screen
            d.rectangle([0, 0, int(W * ts / total), 14], fill=RED); img.save(f"{tmp}/{fi:05d}.jpg", quality=92); continue
        # brand header + progress bar
        d.rectangle([0, 0, W, 14], fill=(40, 40, 44)); d.rectangle([0, 0, int(W * ts / total), 14], fill=RED)
        d.text((SAFE_X0, 165), "THE CARD STACK", font=font("black", 40), fill=WHITE)
        d.rectangle([SAFE_X0, 219, SAFE_X0 + 110, 226], fill=RED)
        if script.get("tag"): d.text((SAFE_X1 - d.textlength(script["tag"], font=font("bold", 30)), 172), script["tag"], font=font("bold", 30), fill=WHITE if sc.get("_cardbg") else RED)
        src_line = sc.get("source", script.get("source"))
        if src_line: d.text((SAFE_X0, 244), src_line, font=font("body", 24), fill=(215, 215, 220) if sc.get("_cardbg") else (125, 125, 132))
        draw_scene(img, d, sc, t, idx)
        ft = script.get("footer", "cardstackdeals.com")
        d.text((CX - d.textlength(ft, font=font("bold", 36)) / 2, SAFE_Y1 + 10), ft, font=font("bold", 36), fill=WHITE if sc.get("_cardbg") else GREY)
        img.save(f"{tmp}/{fi:05d}.jpg", quality=90)
    # audio: soft tick on each scene start
    sr = 44100; n = int(total * sr); buf = [0.0] * n
    # no beeps or ticks on cuts (Sean, Dec 21, 2026); the music carries the audio
    with wave.open(out + ".wav", "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32000)) for v in buf))
    inputs = ["-i", out + ".wav"]; afilter = []
    if script.get("music_seed") is not None:
        import music
        bpm = music.make_beat(total, int(script["music_seed"]), out + ".music.wav", script.get("music_style"))
        inputs += ["-i", out + ".music.wav"]
        afilter = ["-filter_complex", "[2:a]volume=0.8[m];[1:a]volume=0.0[t];[m][t]amix=inputs=2:normalize=0[a]", "-map", "0:v", "-map", "[a]"]
        print("music bpm", bpm)
    if script.get("stills"): print("frames kept in", tmp); return
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg", *inputs, *afilter,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, total, "s")

if __name__ == "__main__":
    render(json.load(open(sys.argv[1])), sys.argv[2])
