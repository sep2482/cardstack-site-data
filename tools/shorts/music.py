"""Original, royalty-free backing music for The Card Stack videos (synthesized here: no samples, no copyrighted audio).

make_beat(seconds, seed, out_wav, style=None) writes a 44.1 kHz stereo WAV and returns (style, bpm).

Sean (Dec 21, 2026): every video must not sound the same. So there are several genres with different
drums, instruments, tempo, groove and key; the seed varies chords, melody and patterns inside a style.
Rotate styles between videos (never the same style twice in a row).
No beeps, ticks or square-wave "80s computer" tones: every synth voice is filtered or physically modelled.
"""
import numpy as np, wave
from scipy.signal import butter, sosfilt, lfilter, fftconvolve, sawtooth

SR = 44100
STYLES = ["lofi", "trap", "funk", "house", "cinematic", "pop", "afro"]
SCALES = {"minor": [0, 2, 3, 5, 7, 8, 10], "major": [0, 2, 4, 5, 7, 9, 11], "dorian": [0, 2, 3, 5, 7, 9, 10]}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def lp(x, fc, order=2):
    return sosfilt(butter(order, min(fc, SR * 0.45), "low", fs=SR, output="sos"), x)


def hp(x, fc, order=2):
    return sosfilt(butter(order, fc, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi):
    return sosfilt(butter(2, [lo, min(hi, SR * 0.45)], "band", fs=SR, output="sos"), x)


def tt(n):
    return np.arange(n) / SR


def adsr(n, a=0.005, d=0.1, s=0.7, r=0.1):
    t = tt(n); e = np.ones(n) * s
    e = np.where(t < a, t / max(a, 1e-4), e)
    m = (t >= a) & (t < a + d); e[m] = 1 - (1 - s) * (t[m] - a) / d
    rs = max(1, int(r * SR)); e[-rs:] *= np.linspace(1, 0, rs)
    return e


# ---------- drums ----------
def kick(n, kind, rng):
    t = tt(n)
    if kind == "soft":   f, dec, click = 45 + 60 * np.exp(-t * 25), 9, 0.0
    elif kind == "boom": f, dec, click = 38 + 70 * np.exp(-t * 18), 3.5, 0.15
    else:                f, dec, click = 48 + 110 * np.exp(-t * 40), 7, 0.3   # punch
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * dec)
    x += click * lp(rng.uniform(-1, 1, n), 3000) * np.exp(-t * 200)
    return np.tanh(1.4 * x)


def snare(n, rng, tone=185, bright=6000):
    t = tt(n)
    body = np.sin(2 * np.pi * tone * t) * np.exp(-t * 25)
    noise = bp(rng.uniform(-1, 1, n), 1200, bright) * np.exp(-t * 16)
    return 0.5 * body + 0.9 * noise


def clap(n, rng):
    t = tt(n); x = np.zeros(n); src = bp(rng.uniform(-1, 1, n), 900, 5000)
    for k, off in enumerate((0, 0.011, 0.022)):
        o = int(off * SR); e = np.zeros(n); e[o:] = np.exp(-tt(n - o) * (60 if k < 2 else 14))
        x += src * e
    return x


def hat(n, rng, open_=False):
    t = tt(n)
    return hp(rng.uniform(-1, 1, n), 7000, 4) * np.exp(-t * (9 if open_ else 55))


def shaker(n, rng):
    t = tt(n); e = np.minimum(1, t / 0.012) * np.exp(-t * 35)
    return bp(rng.uniform(-1, 1, n), 4000, 12000) * e


def rim(n):
    t = tt(n)
    return (np.sin(2 * np.pi * 1700 * t) * 0.6 + np.sin(2 * np.pi * 820 * t)) * np.exp(-t * 90)


def tom(n, f0):
    t = tt(n)
    return np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.5 * np.exp(-t * 20))) / SR) * np.exp(-t * 7)


# ---------- tonal voices ----------
def epiano(f, n):
    t = tt(n)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 4) \
        + 0.12 * np.sin(2 * np.pi * 7 * f * t) * np.exp(-t * 18)        # soft "tine" bell
    return x * (1 + 0.1 * np.sin(2 * np.pi * 5 * t)) * adsr(n, 0.004, 0.6, 0.35, 0.15)


def piano(f, n):
    t = tt(n); x = np.zeros(n)
    for k, a in enumerate((1, 0.5, 0.3, 0.18, 0.1, 0.06), start=1):
        fk = f * k * np.sqrt(1 + 0.0004 * k * k)                        # slight string stiffness
        x += a * np.sin(2 * np.pi * fk * t) * np.exp(-t * (1.6 + 1.2 * k))
    return x * adsr(n, 0.002, 0.05, 1, 0.08)


def pluck(f, n, rng, damp=0.996, bright=1.0):
    """Karplus-Strong string (guitar / harp-like)."""
    L = max(2, int(SR / f)); x = np.zeros(n)
    burst = rng.uniform(-1, 1, L)
    if bright < 1: burst = lp(burst, 800 + 6000 * bright)
    x[:L] = burst
    a = np.zeros(L + 2); a[0] = 1; a[L] = -damp / 2; a[L + 1] = -damp / 2
    return lfilter([1], a, x)


def marimba(f, n):
    t = tt(n)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 5) + 0.35 * np.sin(2 * np.pi * 3.93 * f * t) * np.exp(-t * 22)) \
        * np.minimum(1, t / 0.002)


def strings(f, n, rng, cutoff=2200):
    t = tt(n); x = np.zeros(n)
    for d in (-0.004, 0, 0.0045):
        x += sawtooth(2 * np.pi * f * (1 + d) * t + rng.uniform(0, 6.28))
    x = lp(x, cutoff, 4) * (1 + 0.03 * np.sin(2 * np.pi * 5.5 * t))
    return x * adsr(n, 0.35, 0.3, 0.8, 0.4) / 3


def organ(f, n):
    t = tt(n)
    x = sum(a * np.sin(2 * np.pi * f * m * t) for m, a in ((0.5, 0.5), (1, 1), (2, 0.6), (3, 0.3), (4, 0.2)))
    return x * adsr(n, 0.004, 0.08, 0.6, 0.05) / 2.6


def sub(f, n, drive=1.5):
    t = tt(n)
    return np.tanh(drive * np.sin(2 * np.pi * f * t)) * adsr(n, 0.006, 0.1, 0.8, 0.05)


def b808(f, n, glide_from=None):
    t = tt(n)
    g = f if glide_from is None else f + (glide_from - f) * np.exp(-t * 18)
    g = g * (1 + 0.5 * np.exp(-t * 45))
    return np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(g) / SR)) * np.exp(-t * 1.3)


# ---------- harmony ----------
def chord_tones(key, scale, deg, size=4):
    s = SCALES[scale]
    return [key + s[(deg + 2 * i) % 7] + 12 * ((deg + 2 * i) // 7) for i in range(size)]


PROGS = {
    "minor": [[0, 5, 2, 6], [0, 3, 5, 4], [0, 5, 3, 4], [5, 3, 0, 4], [0, 6, 5, 6]],
    "major": [[0, 4, 5, 3], [0, 5, 3, 4], [3, 4, 0, 5], [0, 3, 4, 4], [5, 3, 0, 4]],
    "dorian": [[0, 3, 0, 3], [0, 6, 3, 4], [1, 4, 0, 0]],
}


class Mix:
    def __init__(self, n, rng):
        self.n, self.rng = n, rng
        self.dry = np.zeros((n, 2)); self.send = np.zeros((n, 2))

    def add(self, x, pos, gain=1.0, pan=0.0, verb=0.0):
        if pos >= self.n or pos < 0: return
        x = x[: self.n - pos] * gain
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        self.dry[pos:pos + len(x), 0] += x * l * 1.414; self.dry[pos:pos + len(x), 1] += x * r * 1.414
        if verb:
            self.send[pos:pos + len(x), 0] += x * l * verb; self.send[pos:pos + len(x), 1] += x * r * verb

    def render(self, room=1.6, tone=5000):
        ir_n = int(room * SR); t = tt(ir_n)
        out = self.dry.copy()
        for c in (0, 1):
            ir = lp(self.rng.standard_normal(ir_n), tone) * np.exp(-t * 6.9 / room); ir[: int(0.012 * SR)] = 0
            ir /= np.sqrt((ir ** 2).sum())                     # unit-energy room
            out[:, c] += fftconvolve(self.send[:, c], ir)[: self.n] * 0.45
        return out


def make_beat(seconds, seed, out_wav, style=None):
    rng = np.random.default_rng(seed)
    style = style or STYLES[seed % len(STYLES)]
    cfg = {
        "lofi":      dict(bpm=rng.integers(76, 88), scale="minor", swing=0.6, room=1.8),
        "trap":      dict(bpm=rng.choice([136, 140, 145]), scale="minor", swing=0.5, room=1.4),
        "funk":      dict(bpm=rng.integers(102, 112), scale="dorian", swing=0.54, room=0.9),
        "house":     dict(bpm=rng.integers(120, 125), scale=rng.choice(["minor", "dorian"]), swing=0.5, room=1.2),
        "cinematic": dict(bpm=rng.integers(84, 96), scale="minor", swing=0.5, room=3.0),
        "pop":       dict(bpm=rng.integers(110, 120), scale="major", swing=0.5, room=1.3),
        "afro":      dict(bpm=rng.integers(100, 108), scale="major", swing=0.56, room=1.2),
    }[style]
    bpm = int(cfg["bpm"]); scale = str(cfg["scale"]); swing = cfg["swing"]
    step = 60 / bpm / 4
    key = 48 + int(rng.integers(-4, 6))                       # chord register around C3
    prog = PROGS[scale][int(rng.integers(len(PROGS[scale])))]
    n = int(seconds * SR); m = Mix(n, rng)
    steps = int(seconds / step) + 1

    def at(s):                                                # swing the off 16ths
        base = (s // 2) * 2 * step + (s % 2) * 2 * step * swing
        return int(base * SR)

    # a 2-bar motif reused through the track (repetition makes it catchy)
    motif = [(i, int(rng.integers(0, 5))) for i in range(32) if rng.random() < {"lofi": .25, "trap": .3, "funk": .2,
             "house": .22, "cinematic": .5, "pop": .3, "afro": .38}[style]]
    roll_bar = int(rng.integers(1, 4))

    for s in range(steps):
        pos = at(s)
        if pos >= n: break
        i = s % 16; bar = s // 16
        deg = prog[bar % 4]; ch = chord_tones(key, scale, deg)
        root = key + SCALES[scale][deg % 7]
        bar_n = int(16 * step * SR)

        if style == "lofi":
            if i in (0, 10) or (i == 7 and bar % 2): m.add(kick(int(.4 * SR), "soft", rng), pos, .8)
            if i in (4, 12): m.add(lp(snare(int(.3 * SR), rng, 170, 4500), 5000), pos, .5, .05, .5)
            if i % 2 == 0: m.add(lp(hat(int(.06 * SR), rng), 9000), pos, .09 + .04 * (i % 4 == 2), .35)
            if i == 0:
                for k, mi in enumerate(ch + [ch[1] + 12]):
                    m.add(epiano(hz(mi + 12), bar_n), pos + int(k * .012 * SR), .16, -.3 + .2 * k, .4)
                m.add(pluck(hz(root - 12), int(1.2 * SR), rng, .995, .3), pos, .7)
            if i == 8: m.add(pluck(hz(root - 12 + 7), int(.8 * SR), rng, .993, .3), pos, .5)
        elif style == "trap":
            if i in (0, 11) or (i == 6 and bar % 2 == 0):
                prev = None if i == 0 else hz(root - 12 + 12)
                m.add(b808(hz(root - 24 + (7 if i == 11 and bar % 2 else 0)), int(1.1 * SR), prev), pos, .55)
                m.add(kick(int(.25 * SR), "punch", rng), pos, .55)
            if i == 8: m.add(clap(int(.3 * SR), rng), pos, .55, 0, .4)
            if bar % 4 == roll_bar and i >= 12:
                for r in range(3): m.add(hat(int(.04 * SR), rng), pos + int(r * step / 3 * SR), .1, .25)
            elif i % 2 == 0 or rng.random() < .25: m.add(hat(int(.05 * SR), rng), pos, .12 if i % 4 == 0 else .08, .25)
            if i == 0:
                for mi in ch[:3]: m.add(strings(hz(mi + 12), bar_n, rng, 1400), pos, .12, 0, .5)
        elif style == "funk":
            if i in (0, 3, 10) or (i == 7 and bar % 2): m.add(kick(int(.3 * SR), "punch", rng), pos, .75)
            if i in (4, 12): m.add(snare(int(.25 * SR), rng, 200, 7000), pos, .55, 0, .2)
            if i == 15 and bar % 2: m.add(snare(int(.15 * SR), rng, 200, 7000), pos, .2)
            m.add(hat(int(.05 * SR), rng, open_=(i == 14)), pos, .09 if i % 2 else .13, .3)
            if i in (2, 6, 10, 14) or (i in (7, 15) and rng.random() < .5):     # muted chicken-scratch guitar
                for k, mi in enumerate(ch[:3]):
                    m.add(lp(pluck(hz(mi + 12), int(.12 * SR), rng, .97, .7), 4500) * np.exp(-tt(int(.12 * SR)) * 25),
                          pos + int(k * .004 * SR), .22, -.4)
            if i in (0, 3, 6, 8, 11, 14):
                o = 12 if i in (6, 14) else 0
                m.add(lp(pluck(hz(root - 24 + o), int(.4 * SR), rng, .985, .6), 1800), pos, .75, .05)
            if i == 0:
                for mi in ch: m.add(organ(hz(mi + 12), bar_n), pos, .05, .4, .3)
        elif style == "house":
            if i % 4 == 0: m.add(kick(int(.3 * SR), "punch", rng), pos, .85)
            if i in (4, 12): m.add(clap(int(.3 * SR), rng), pos, .45, 0, .35)
            if i % 4 == 2: m.add(hat(int(.2 * SR), rng, True), pos, .1, .3)
            if i % 2: m.add(shaker(int(.06 * SR), rng), pos, .07, -.4)
            if i in (2, 6, 10, 14): m.add(sub(hz(root - 12), int(step * 1.6 * SR)), pos, .45)
            if i in (3, 10) or (i == 14 and bar % 2):
                for mi in ch: m.add(organ(hz(mi + 12), int(step * 1.5 * SR)), pos, .13, -.15, .45)
        elif style == "cinematic":
            if i == 0: m.add(kick(int(1.2 * SR), "boom", rng), pos, .9, 0, .5)
            if i in (6, 10) or (i in (12, 13, 14, 15) and bar % 4 == 3):
                m.add(tom(int(.6 * SR), 95 if i < 12 else 80 + 10 * (15 - i)), pos, .45, -.3 + .1 * (i % 6), .5)
            if i in (4, 12): m.add(snare(int(.4 * SR), rng, 170, 5000), pos, .35, 0, .8)
            if i == 0:
                for k, mi in enumerate(ch[:3]): m.add(strings(hz(mi + 12), bar_n, rng, 2600), pos, .14, -.5 + .5 * k, .8)
                m.add(strings(hz(root - 12), bar_n, rng, 900), pos, .22, 0, .4)
            if i % 2 == 0:
                mi = ch[(i // 2) % 3] + 24
                m.add(piano(hz(mi), int(.5 * SR)), pos, .17, .3, .7)
        elif style == "pop":
            if i in (0, 8) or (i == 10 and bar % 2): m.add(kick(int(.3 * SR), "punch", rng), pos, .8)
            if i in (4, 12): m.add(clap(int(.3 * SR), rng), pos, .5, 0, .35)
            m.add(shaker(int(.06 * SR), rng), pos, .06 + .03 * (i % 4 == 2), .35)
            if i % 4 == 0:
                for k, mi in enumerate(ch[:3] + [ch[0] + 12]): m.add(piano(hz(mi + 12), int(4 * step * SR)), pos, .15, -.2 + .15 * k, .35)
            if i % 2 == 0: m.add(sub(hz(root - 12 + (12 if i % 8 == 6 else 0)), int(step * 1.7 * SR), 1.2), pos, .38)
        elif style == "afro":
            if i in (0, 7, 10) or (i == 3 and bar % 2): m.add(kick(int(.3 * SR), "soft", rng), pos, .8)
            if i in (3, 6, 11, 14): m.add(rim(int(.08 * SR)), pos, .16, .3, .25)
            m.add(shaker(int(.07 * SR), rng), pos, .08 + .04 * (i % 4 == 2), -.35)
            if i == 8: m.add(snare(int(.2 * SR), rng, 220, 6000), pos, .3, 0, .4)
            if i == 0:
                for mi in ch[:3]: m.add(epiano(hz(mi + 12), bar_n), pos, .07, .2, .5)
            if i in (0, 6, 10): m.add(sub(hz(root - 12 + (0 if i != 10 else 7)), int(step * 3 * SR), 1.3), pos, .4)

        # lead motif (from bar 2 so the hook text lands first, then the tune comes in)
        if bar >= 1:
            for (ms, idx) in motif:
                if ms == (s % 32):
                    pitch = ch[idx % 4] + 12 * (1 + idx // 4) + 12
                    voice = {"lofi": lambda f: epiano(f, int(.5 * SR)),
                             "trap": lambda f: lp(pluck(f, int(.7 * SR), rng, .996, .5), 3500),
                             "funk": lambda f: organ(f, int(.25 * SR)),
                             "house": lambda f: piano(f, int(.4 * SR)),
                             "cinematic": lambda f: strings(f, int(.8 * SR), rng, 3500),
                             "pop": lambda f: marimba(f, int(.6 * SR)),
                             "afro": lambda f: marimba(f, int(.5 * SR))}[style]
                    m.add(voice(hz(pitch)), pos, .16, .25, .5)

    out = m.render(cfg["room"])
    out = hp(out.T, 30).T                                     # clean rumble
    if style == "lofi":                                       # dusty tape tone + soft vinyl crackle
        out = lp(out.T, 4200).T
        cr = np.zeros(n); idx = rng.integers(0, n, int(seconds * 9)); cr[idx] = rng.uniform(-1, 1, len(idx))
        cr = bp(cr, 1500, 7000) * 0.5 + lp(rng.standard_normal(n), 300) * 0.004
        out += cr[:, None] * np.array([0.9, 1.0])
    fi = int(.03 * SR); fo = int(.8 * SR)
    out[:fi] *= np.linspace(0, 1, fi)[:, None]; out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out = np.tanh(out * 1.1); out /= max(1e-9, np.abs(out).max()); out *= 0.89
    with wave.open(out_wav, "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32000).astype("<i2").tobytes())
    return style, bpm


if __name__ == "__main__":
    import sys
    st = sys.argv[3] if len(sys.argv) > 3 else None
    print(make_beat(float(sys.argv[1]), int(sys.argv[2]), sys.argv[4] if len(sys.argv) > 4 else "beat.wav", st))
