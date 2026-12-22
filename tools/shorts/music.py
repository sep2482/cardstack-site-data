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
# Themed styles: original music in the FEEL of a topic, never a copy of a real theme or song.
THEMED = ["hero", "space", "celtic", "westcoast", "latin", "brassband", "soul", "anthem", "vegas", "alien", "philly", "swing50s"]
ALL_STYLES = STYLES + THEMED
SCALES = {"minor": [0, 2, 3, 5, 7, 8, 10], "major": [0, 2, 4, 5, 7, 9, 11], "dorian": [0, 2, 3, 5, 7, 9, 10], "phrygian": [0, 1, 3, 5, 7, 8, 10]}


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
    rs = max(1, min(n, int(r * SR))); e[-rs:] *= np.linspace(1, 0, rs)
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


def strings(f, n, rng, cutoff=2200, attack=0.35):
    t = tt(n); x = np.zeros(n)
    for d in (-0.004, 0, 0.0045):
        x += sawtooth(2 * np.pi * f * (1 + d) * t + rng.uniform(0, 6.28))
    x = lp(x, cutoff, 4) * (1 + 0.03 * np.sin(2 * np.pi * 5.5 * t))
    return x * adsr(n, attack, 0.3, 0.8, min(0.4, n / SR / 3)) / 3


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



def brass(f, n, rng, cutoff=1800):
    """Brass section: detuned filtered saws, swelling attack, slow vibrato (horns, not a synth beep)."""
    t = tt(n); vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.4)
    x = sum(sawtooth(2 * np.pi * np.cumsum(f * (1 + d) * vib) / SR + rng.uniform(0, 6.28)) for d in (-0.006, 0, 0.005))
    bright = lp(x, cutoff * 1.8, 2) * np.minimum(1, t / 0.05)
    return (lp(x, cutoff, 2) * 0.7 + bright * 0.3) * adsr(n, 0.06, 0.2, 0.75, 0.15) / 3


def timpani(n, f0):
    t = tt(n)
    return (np.sin(2 * np.pi * f0 * t) + 0.5 * np.sin(2 * np.pi * f0 * 1.5 * t) * np.exp(-t * 4)) * np.exp(-t * 2.5)


def choir(f, n, rng):
    """Wordless 'aah' choir pad: saws through two vowel formants."""
    t = tt(n)
    x = sum(sawtooth(2 * np.pi * f * (1 + d) * t + rng.uniform(0, 6.28)) for d in (-0.007, 0, 0.006))
    x = bp(x, 650, 1100) * 0.8 + bp(x, 1000, 1400) * 0.5
    return x * adsr(n, 0.5, 0.3, 0.85, 0.5) / 3


def fiddle(f, n, rng):
    t = tt(n); vib = 1 + 0.006 * np.sin(2 * np.pi * 6 * t) * np.minimum(1, t / 0.15)
    x = sawtooth(2 * np.pi * np.cumsum(f * vib) / SR)
    x = bp(x, 400, 4000) + 0.3 * bp(x, 2500, 3500)
    return x * adsr(n, 0.03, 0.1, 0.8, 0.06) * 0.5


def whistle(f, n, rng):
    """Tin whistle: breathy tone with a flick of ornament at the start."""
    t = tt(n); vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t)
    orn = 1 + 0.06 * np.exp(-t * 60)
    tone = np.sin(2 * np.pi * np.cumsum(f * vib * orn) / SR) + 0.15 * np.sin(2 * np.pi * np.cumsum(2 * f * vib) / SR)
    breath = bp(rng.uniform(-1, 1, n), f * 0.8, f * 1.6) * 0.25
    return (tone + breath) * adsr(n, 0.02, 0.05, 0.8, 0.05) * 0.6


def glide_lead(f, n, f_from=None):
    """West Coast portamento lead: filtered saw sliding into the note, wide vibrato."""
    t = tt(n); g = f if f_from is None else f + (f_from - f) * np.exp(-t * 14)
    g = g * (1 + 0.008 * np.sin(2 * np.pi * 5 * t) * np.minimum(1, t / 0.2))
    return lp(sawtooth(2 * np.pi * np.cumsum(g) / SR), 1600, 2) * adsr(n, 0.02, 0.1, 0.8, 0.08) * 0.6


def tuba(f, n):
    t = tt(n)
    return lp(sawtooth(2 * np.pi * f * t), 500, 2) * adsr(n, 0.03, 0.1, 0.8, 0.05)


def timbale(n, f0):
    t = tt(n)
    return (np.sin(2 * np.pi * f0 * t) * 0.7 + np.sin(2 * np.pi * f0 * 2.3 * t) * 0.3) * np.exp(-t * 14)


def tambourine(n, rng):
    t = tt(n)
    return bp(rng.uniform(-1, 1, n), 6000, 14000) * np.exp(-t * 25) * (1 + 0.5 * np.sin(2 * np.pi * 55 * t))

# ---------- harmony ----------
def chord_tones(key, scale, deg, size=4):
    s = SCALES[scale]
    return [key + s[(deg + 2 * i) % 7] + 12 * ((deg + 2 * i) // 7) for i in range(size)]


PROGS = {
    "minor": [[0, 5, 2, 6], [0, 3, 5, 4], [0, 5, 3, 4], [5, 3, 0, 4], [0, 6, 5, 6]],
    "major": [[0, 4, 5, 3], [0, 5, 3, 4], [3, 4, 0, 5], [0, 3, 4, 4], [5, 3, 0, 4]],
    "dorian": [[0, 3, 0, 3], [0, 6, 3, 4], [1, 4, 0, 0]],
    "phrygian": [[0, 0, 1, 5]],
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
    assert style in ALL_STYLES, f"unknown style {style}; choose from {ALL_STYLES}"
    cfg = {
        "lofi":      dict(bpm=rng.integers(76, 88), scale="minor", swing=0.6, room=1.8),
        "trap":      dict(bpm=rng.choice([136, 140, 145]), scale="minor", swing=0.5, room=1.4),
        "funk":      dict(bpm=rng.integers(102, 112), scale="dorian", swing=0.54, room=0.9),
        "house":     dict(bpm=rng.integers(120, 125), scale=rng.choice(["minor", "dorian"]), swing=0.5, room=1.2),
        "cinematic": dict(bpm=rng.integers(84, 96), scale="minor", swing=0.5, room=3.0),
        "pop":       dict(bpm=rng.integers(110, 120), scale="major", swing=0.5, room=1.3),
        "afro":      dict(bpm=rng.integers(100, 108), scale="major", swing=0.56, room=1.2),
        "hero":      dict(bpm=rng.integers(112, 124), scale=rng.choice(["major", "minor"]), swing=0.5, room=2.6),
        "space":     dict(bpm=rng.integers(80, 92), scale="minor", swing=0.5, room=3.2),
        "celtic":    dict(bpm=rng.integers(150, 165), scale=rng.choice(["major", "dorian"]), swing=0.5, room=1.0),
        "westcoast": dict(bpm=rng.integers(88, 96), scale="minor", swing=0.57, room=1.2),
        "latin":     dict(bpm=rng.integers(92, 100), scale="minor", swing=0.5, room=1.0),
        "brassband": dict(bpm=rng.integers(100, 112), scale="major", swing=0.6, room=1.4),
        "soul":      dict(bpm=rng.integers(92, 104), scale="major", swing=0.55, room=1.6),
        "swing50s":  dict(bpm=88, scale="major", swing=0.65, room=1.5),   # 2 steps = 1 beat, so this is 176 bpm
        "philly":    dict(bpm=97, scale="minor", swing=0.57, room=1.5),
        "alien":     dict(bpm=146, scale="phrygian", swing=0.5, room=2.0),
        "vegas":     dict(bpm=128, scale="minor", swing=0.5, room=1.4),
        "anthem":    dict(bpm=rng.integers(124, 130), scale="major", swing=0.5, room=1.5),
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
             "house": .22, "cinematic": .5, "pop": .3, "afro": .38, "hero": .35, "space": .22, "celtic": .55,
             "westcoast": .2, "latin": .3, "brassband": .32, "soul": .22, "anthem": .3, "vegas": .3, "alien": .3, "philly": .3, "swing50s": .3}[style]]
    if style == "philly":                                     # written riff over VImaj7-v7-i7-IIImaj7
        prog = [5, 4, 0, 2]
        motif = [(0, 2), (2, 4), (3, 5), (6, 4), (8, 2), (10, 1), (11, 2), (14, 0), (16, 2), (18, 4), (19, 5), (22, 6), (24, 5), (26, 4), (27, 2), (30, 1)]
    pump = Mix(n, rng)                                        # synth bus that ducks under each kick (vegas)
    if style == "vegas":                                      # written festival hook over i-VI-III-VII
        prog = [0, 5, 2, 6]
        motif = [(0, 4), (3, 4), (6, 2), (8, 4), (11, 5), (14, 4), (16, 2), (19, 2), (22, 1), (24, 2), (27, 4), (30, 5)]
    if style == "anthem":                                     # written victory hook over I-V-vi-IV
        prog = [0, 4, 5, 3]
        motif = [(0, 2), (3, 2), (6, 4), (8, 2), (12, 1), (14, 2), (16, 4), (19, 4), (22, 2), (24, 1), (28, 2), (30, 4)]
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

        elif style == "hero":        # superhero: driving strings ostinato, brass fanfare, big drums
            if i in (0, 8) or (i == 14 and bar % 2): m.add(kick(int(.6 * SR), "boom", rng), pos, .8, 0, .3)
            if i in (4, 12): m.add(snare(int(.35 * SR), rng, 180, 6000), pos, .5, 0, .6)
            if i % 2 == 0: m.add(strings(hz(root + (12 if i % 4 else 0)), int(step * 2 * SR), rng, 3000, 0.01), pos, .16, -.4, .3)
            if i == 0:
                for k, mi in enumerate(ch[:3]): m.add(brass(hz(mi), int(14 * step * SR), rng), pos, .16, -.3 + .3 * k, .6)
                m.add(timpani(int(1.2 * SR), hz(root - 24)), pos, .45, .2, .5)
            if bar % 4 == 3 and i >= 12: m.add(timpani(int(.4 * SR), hz(root - 24)), pos, .3, .2, .4)
        elif style == "space":       # space opera: choir, low strings, timpani rolls, slow and huge
            if i == 0:
                for k, mi in enumerate(ch[:3]): m.add(choir(hz(mi + 12), bar_n, rng), pos, .2, -.5 + .5 * k, .9)
                m.add(strings(hz(root - 12), bar_n, rng, 900), pos, .25, 0, .5)
                m.add(timpani(int(1.6 * SR), hz(root - 24)), pos, .5, 0, .7)
            if i in (8,): m.add(kick(int(1.0 * SR), "boom", rng), pos, .55, 0, .6)
            if bar % 2 == 1 and i >= 12: m.add(timpani(int(.3 * SR), hz(root - 24)), pos, .18 + .05 * (i - 12), 0, .5)
            if i in (4, 12) and bar % 2 == 0: m.add(brass(hz(ch[0] + 12), int(step * 6 * SR), rng, 1400), pos, .14, .3, .8)
        elif style == "celtic":      # Celtic punk / pub feel: fiddle and whistle over driving drums and bodhran
            if i in (0, 8) or i in (6, 14) and bar % 2: m.add(kick(int(.25 * SR), "punch", rng), pos, .7)
            if i in (4, 12): m.add(snare(int(.25 * SR), rng, 210, 8000), pos, .55, 0, .3)
            if i % 2 == 0: m.add(hat(int(.08 * SR), rng, open_=(i % 4 == 2)), pos, .1, .3)
            if i % 4 in (0, 3): m.add(tom(int(.25 * SR), 90), pos, .25, -.3)            # bodhran
            if i % 2 == 0:
                for k, mi in enumerate(ch[:3]):                                          # strummed guitar
                    m.add(lp(pluck(hz(mi), int(.3 * SR), rng, .985, .8), 5000), pos + int(k * .006 * SR), .14, -.35)
            if i % 4 == 0: m.add(lp(pluck(hz(root - 12), int(.35 * SR), rng, .99, .5), 1200), pos, .6)
        elif style == "westcoast":   # West Coast G-funk feel: laid-back drums, deep bass, sliding lead
            if i in (0, 7, 10): m.add(kick(int(.4 * SR), "punch", rng), pos, .8)
            if i in (4, 12): m.add(clap(int(.3 * SR), rng), pos, .45, 0, .3)
            if i % 2 == 0: m.add(hat(int(.05 * SR), rng), pos, .1, .3)
            if i in (0, 3, 8, 10, 14): m.add(sub(hz(root - 12 + (7 if i == 14 else 0)), int(step * 2.5 * SR), 1.8), pos, .5)
            if i == 0:
                for mi in ch: m.add(epiano(hz(mi + 12), bar_n), pos, .09, -.3, .3)
        elif style == "latin":       # dembow / reggaeton feel with timbales and piano montuno
            if i in (0, 4, 8, 12): m.add(kick(int(.3 * SR), "punch", rng), pos, .8)
            if i in (3, 6, 11, 14): m.add(snare(int(.15 * SR), rng, 230, 7000), pos, .38, .1, .2)
            if i in (2, 10) or (i == 15 and bar % 2): m.add(timbale(int(.2 * SR), 420 + 60 * (i % 3)), pos, .22, .45, .3)
            m.add(shaker(int(.05 * SR), rng), pos, .05, -.4)
            if i in (0, 3, 6, 10, 12):
                mi = ch[(i // 3) % 3] + 12
                m.add(piano(hz(mi + 12), int(.3 * SR)), pos, .14, -.2, .3); m.add(piano(hz(mi + 24), int(.3 * SR)), pos, .08, -.2, .3)
            if i in (0, 3, 8, 11): m.add(sub(hz(root - 12), int(step * 2.5 * SR), 1.6), pos, .45)
        elif style == "brassband":   # New Orleans second line: snare rolls, tuba bass, horn stabs
            if i in (0, 10): m.add(kick(int(.4 * SR), "soft", rng), pos, .7)
            if i in (4, 12) or (i in (7, 15) and rng.random() < .6): m.add(snare(int(.2 * SR), rng, 220, 8000), pos, .35 if i in (4, 12) else .18, .1, .3)
            if i % 4 == 2: m.add(rim(int(.08 * SR)), pos, .12, -.3)
            if i in (0, 4, 8, 12, 14): m.add(tuba(hz(root - 12 + (7 if i in (4, 12) else 0)), int(step * 1.8 * SR)), pos, .55)
            if i in (6, 14) and bar % 2 == 0:
                for k, mi in enumerate(ch[:3]): m.add(brass(hz(mi + 12), int(step * 1.5 * SR), rng, 2600), pos, .16, -.3 + .3 * k, .4)
        elif style == "soul":        # Motown / Philly soul: tambourine, warm keys, walking bass, string swells
            if i in (0, 8) or (i == 10 and bar % 2): m.add(kick(int(.35 * SR), "soft", rng), pos, .7)
            if i in (4, 12): m.add(snare(int(.25 * SR), rng, 200, 6000), pos, .45, 0, .4)
            if i in (4, 12): m.add(tambourine(int(.2 * SR), rng), pos, .18, .4)
            if i % 2 == 0: m.add(tambourine(int(.06 * SR), rng), pos, .06, .4)
            if i % 4 == 0:
                for k, mi in enumerate(ch): m.add(epiano(hz(mi + 12), int(4 * step * SR)), pos, .09, -.2, .35)
                m.add(lp(pluck(hz(root - 12 + [0, 4, 7, 9][(i // 4) % 4]), int(.5 * SR), rng, .99, .5), 1400), pos, .6)
            if i == 0 and bar % 2 == 0:
                for mi in ch[:3]: m.add(strings(hz(mi + 24), int(32 * step * SR), rng, 3200), pos, .07, .3, .7)

        elif style == "anthem":      # championship / arena: four on the floor, claps, horn hits, big piano, bright and fast
            if i % 4 == 0: m.add(kick(int(.3 * SR), "punch", rng), pos, .85)
            if i in (4, 12): m.add(clap(int(.3 * SR), rng), pos, .6, 0, .35); m.add(snare(int(.25 * SR), rng, 200, 8000), pos, .35, 0, .3)
            if i % 4 == 2: m.add(hat(int(.2 * SR), rng, True), pos, .13, .3)
            m.add(tambourine(int(.06 * SR), rng), pos, .07 if i % 2 else .1, -.4)
            if bar % 4 == 3 and i >= 12: m.add(snare(int(.15 * SR), rng, 200, 8000), pos, .2 + .08 * (i - 12), 0, .3)
            if i % 2 == 0: m.add(sub(hz(root - 12 + (12 if i % 8 == 6 else 0)), int(step * 1.7 * SR), 1.6), pos, .42)
            if i in (0, 3, 6, 8, 11, 14):
                for k, mi in enumerate(ch[:3] + [ch[0] + 12]): m.add(piano(hz(mi + 12), int(3 * step * SR)), pos, .13, -.3 + .2 * k, .3)
            if i in (0, 6):
                for k, mi in enumerate(ch[:3]): m.add(brass(hz(mi + 12), int(step * (5 if i == 0 else 2) * SR), rng, 3000), pos, .17, -.3 + .3 * k, .4)

        elif style == "vegas":       # Las Vegas club night: big-room drop, two-bar build with riser, second drop
            build = bar % 8 in (6, 7)
            if not build:
                if i % 4 == 0: m.add(kick(int(.32 * SR), "punch", rng), pos, .8)
                if i in (4, 12): m.add(clap(int(.3 * SR), rng), pos, .75, 0, .35)
                if i % 4 == 2: m.add(hat(int(.2 * SR), rng, True), pos, .2, .25)
                if i % 2: m.add(shaker(int(.05 * SR), rng), pos, .1, -.35)
                if i % 4: pump.add(b808(hz(root - 12), int(step * 1.1 * SR)), pos, .24)         # rolling offbeat bass
                if i in (0, 3, 6, 10, 12):
                    for k, mi in enumerate(ch[:3] + [ch[0] + 12]):
                        for d in (-.4, .4): pump.add(strings(hz(mi + 12) * (1 + d * .006), int(step * 2.2 * SR), rng, 6500, .005), pos, .34, d, .3)
                if i == 0 and bar % 8 == 0: m.add(hp(rng.standard_normal(int(1.6 * SR)), 3500) * np.exp(-tt(int(1.6 * SR)) * 2.5), pos, .12, 0, .5)
            else:
                g = ((bar % 8 - 6) * 16 + i) / 32
                if i % 4 == 0 or bar % 8 == 7 and (i % 2 == 0 or i >= 8):
                    m.add(snare(int(.15 * SR), rng, 190 + 120 * g, 8000), pos, .25 + .4 * g, 0, .3)
                if i == 0:
                    for k, mi in enumerate(ch[:3]): m.add(strings(hz(mi + 12), bar_n, rng, 3500 + 3000 * g, .05), pos, .18, -.4 + .4 * k, .5)
                    if bar % 8 == 6:
                        rn = int(32 * step * SR); m.add(hp(rng.standard_normal(rn), 2500) * np.linspace(0, 1, rn) ** 2, pos, .11, 0, .3)

        elif style == "alien":       # invasion / revenge: distorted 808s, stalking strings, low horn blasts, theremin lead
            if s == 0:                                                                    # landing sweep
                k_ = int(.9 * SR); t_ = tt(k_); f_ = 1500 * np.exp(-t_ * 3.2) + 90 + 60 * np.sin(2 * np.pi * 11 * t_)
                m.add(np.sin(2 * np.pi * np.cumsum(f_) / SR) * np.exp(-t_ * 2.2), pos, .4, 0, .7)
            if i in (0, 6, 11) or (i == 14 and bar % 2):
                m.add(np.tanh(2.5 * b808(hz(root - 24 + 12), int(.55 * SR), hz(root - 5) if i == 11 else None)), pos, .34)
                m.add(kick(int(.25 * SR), "punch", rng), pos, .7)
            if i == 8: m.add(clap(int(.35 * SR), rng), pos, .8, 0, .5); m.add(snare(int(.3 * SR), rng, 175, 7000), pos, .55, 0, .4)
            if i % 2 == 0: m.add(hat(int(.05 * SR), rng), pos, .17, .25)
            if bar % 2 and i >= 12:
                for q in range(3): m.add(hat(int(.04 * SR), rng), pos + int(q * step / 3 * SR), .13, -.25)
            if i % 2 == 0:                                                                # stalking string ostinato
                o = [0, 0, 1, 0, 7, 0, 1, 0][i // 2]
                for d in (-.35, .35): m.add(strings(hz(key + 12 + o), int(step * 1.6 * SR), rng, 4200, .006), pos, .24, d, .25)
            if i == 0:                                                                    # low horn blast
                for q in (0, 7, 12): m.add(np.tanh(3 * brass(hz(root - 12 + q), int(step * 7 * SR), rng, 1500)), pos, .15, 0, .5)

        elif style == "swing50s":    # post-war dance hall big band: walking bass, ride cymbal, sax riff, trumpet shouts
            me = s // 8; j = s % 8                                                        # measure, swung eighth inside it
            d2 = [0, 5, 1, 4, 0, 5, 1, 4, 3, 3, 0, 5, 1, 4, 0, 4][me % 16]
            c6 = [key + SCALES["major"][(d2 + q) % 7] + 12 * ((d2 + q) // 7) for q in (0, 2, 4, 5)]     # sixth chords
            if j % 2 == 0:
                nx = [0, 5, 1, 4, 0, 5, 1, 4, 3, 3, 0, 5, 1, 4, 0, 4][(me + 1) % 16]
                w_ = [c6[0], c6[1], c6[2], key + SCALES["major"][nx] + 1][j // 2] - 12
                m.add(lp(pluck(hz(w_), int(.5 * SR), rng, .992, .6), 1500), pos, .85)      # walking upright bass
                m.add(kick(int(.2 * SR), "soft", rng), pos, .28)
            if j in (0, 2, 3, 4, 6, 7):                                                   # ride: ding, ding-a-ding
                m.add(hp(rng.uniform(-1, 1, int(.22 * SR)), 6000, 2) * np.exp(-tt(int(.22 * SR)) * 14), pos, .13 if j % 4 == 2 else .09, .35)
            if j in (2, 6): m.add(clap(int(.2 * SR), rng), pos, .3, -.2, .3); m.add(tambourine(int(.25 * SR), rng), pos, .22, .4, .2)
            if me % 4 == 3 and j >= 4: m.add(snare(int(.16 * SR), rng, 210, 8000), pos, .22 + .06 * (j - 4), 0, .3)
            if j in (2, 6) or j == 7 and me % 2:                                          # piano comping
                for q, mi in enumerate(c6): m.add(piano(hz(mi + 12), int(.22 * SR)), pos, .13, -.4 + .15 * q, .25)
            if me % 4 in (1, 3) and j in (0, 3, 6):                                       # trumpet section shouts
                for q, mi in enumerate(c6): m.add(brass(hz(mi + 12), int((.3 if j == 6 else .16) * SR), rng, 4200), pos, .17, -.3 + .2 * q, .35)
            riff = {0: [(0, 2), (1, 3), (2, 4), (5, 3), (6, 2)], 1: [(4, 2), (5, 3)], 2: [(0, 4), (1, 3), (2, 2), (5, 1), (6, 2)], 3: []}[me % 4]
            for (rj, ri) in riff:                                                         # sax section riff
                if rj == j:
                    mi = (c6 + [c6[0] + 12])[ri] + 12
                    for det, pn in ((0, -.2), (-12, .2)): m.add(brass(hz(mi + det), int(.24 * SR), rng, 2300), pos, .3, pn, .35)
        elif style == "philly":      # early-2000s hip-hop drums and plucks + new-school R&B keys, 808 and vocal pads
            if i in (0, 3, 10) or (i == 7 and bar % 2): m.add(kick(int(.3 * SR), "punch", rng), pos, .8)
            if i in (4, 12): m.add(snare(int(.28 * SR), rng, 195, 9000), pos, .6, 0, .25); m.add(clap(int(.25 * SR), rng), pos, .4, .1, .3)
            if i == 15 and bar % 2: m.add(snare(int(.12 * SR), rng, 210, 8000), pos, .22, 0, .2)
            if i % 2 == 0 or i in (7, 13): m.add(hat(int(.06 * SR), rng, open_=(i == 14)), pos, .2 if i % 4 == 2 else .14, .3)
            if i == 9 and bar % 2 == 0:
                for q in range(4): m.add(hat(int(.03 * SR), rng), pos + int(q * step / 4 * SR), .1 + .02 * q, -.3)
            if i in (0, 10) or (i == 6 and bar % 2): m.add(b808(hz(root - 12), int(step * (5 if i == 0 else 3) * SR)), pos, .4)
            if i in (0, 3, 8, 11):
                for k, mi in enumerate(ch + [ch[2] + 12]):
                    m.add(epiano(hz(mi + 12), int(step * (3 if i in (0, 8) else 4) * SR)), pos + int(k * .006 * SR), .13, -.4 + .2 * k, .35)
            if i == 0:
                for k, mi in enumerate(ch[1:4]): m.add(choir(hz(mi + 12), bar_n, rng), pos, .13, -.6 + .6 * k, .6)
            if i in (6, 14):                                                              # string stabs
                for mi in ch[:3]: m.add(strings(hz(mi + 24), int(step * 1.2 * SR), rng, 5000, .006), pos, .13, .35, .35)

        # lead motif (from bar 2 so the hook text lands first, then the tune comes in)
        if bar >= 1:
            for (ms, idx) in motif:
                if ms == (s % 32):
                    if style in ("alien", "swing50s"): continue
                    pitch = ch[idx % 4] + 12 * (1 + idx // 4) + 12
                    voice = {"lofi": lambda f: epiano(f, int(.5 * SR)),
                             "trap": lambda f: lp(pluck(f, int(.7 * SR), rng, .996, .5), 3500),
                             "funk": lambda f: organ(f, int(.25 * SR)),
                             "house": lambda f: piano(f, int(.4 * SR)),
                             "cinematic": lambda f: strings(f, int(.8 * SR), rng, 3500),
                             "pop": lambda f: marimba(f, int(.6 * SR)),
                             "afro": lambda f: marimba(f, int(.5 * SR)),
                             "hero": lambda f: brass(f, int(.45 * SR), rng, 2600),
                             "space": lambda f: brass(f / 2, int(1.0 * SR), rng, 1600),
                             "celtic": lambda f: (fiddle if (s // 32) % 2 else whistle)(f, int(.22 * SR), rng),
                             "westcoast": lambda f: glide_lead(f, int(.6 * SR), f * 0.94),
                             "latin": lambda f: lp(pluck(f, int(.5 * SR), rng, .993, .8), 5000),
                             "brassband": lambda f: brass(f, int(.3 * SR), rng, 3000),
                             "soul": lambda f: organ(f, int(.4 * SR)),
                             "philly": lambda f: hp(pluck(f, int(.45 * SR), rng, .992, 1.0), 250) * 3,
                             "alien": lambda f: None,
                             "vegas": lambda f: strings(f, int(.24 * SR), rng, 7500, .004) * 5,
                             "anthem": lambda f: brass(f / 2, int(.32 * SR), rng, 3600) * 1.5}[style]
                    m.add(voice(hz(pitch)), pos, .16, .25, .5)

    if style == "alien":                                      # one continuous gliding theremin line over the whole track
        notes = [(0, 19, 6), (6, 20, 2), (8, 19, 4), (12, 15, 4), (16, 13, 6), (22, 15, 2), (24, 12, 8),
                 (32, 19, 6), (38, 20, 2), (40, 24, 8), (48, 25, 6), (54, 24, 2), (56, 19, 8)]      # step, semitones, length
        p = np.full(n, hz(key + 12 + 19.0)); a = np.zeros(n); loop = 64
        for rep in range(steps // loop + 1):
            for (st_, sm, ln) in notes:
                a0 = int((st_ + rep * loop + 16) * step * SR); a1 = min(n, a0 + int(ln * step * SR))
                if a0 < n: p[a0:a1] = hz(key + 12 + sm); a[a0:a1] = 1; a[max(a0, a1 - int(.03 * SR)):a1] = .35
        g = np.exp(-1 / (.045 * SR)); p = lfilter([1 - g], [1, -g], p - p[0]) + p[0]                 # portamento
        g = np.exp(-1 / (.02 * SR)); a = lfilter([1 - g], [1, -g], a)
        ph = 2 * np.pi * np.cumsum(p * (1 + .018 * np.sin(2 * np.pi * 6.2 * tt(n)))) / SR
        m.add((np.sin(ph) + .35 * np.sin(2 * ph) + .15 * np.sin(3 * ph)) * a, 0, .3, .1, .6)
    out = m.render(cfg["room"])
    if style == "vegas":                                      # side-chain pump
        ph = (tt(n) % (4 * step)) / (4 * step)
        out += pump.render(cfg["room"]) * (0.15 + 0.85 * np.clip(ph / 0.45, 0, 1) ** 1.3)[:, None]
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
