"""Original, royalty-free backing beats for The Card Stack videos (no samples, no copyrighted audio).
make_beat(seconds, seed, out_wav) writes a 44.1 kHz mono WAV. Each seed changes tempo, key, chords and pattern."""
import numpy as np, wave

SR = 44100
KEYS = [0, 2, 3, 5, 7, 8, 10]          # semitone offsets from A for the root
PROGS = [[0, 5, 3, 4], [0, 3, 5, 4], [0, 4, 5, 3], [0, 5, 6, 4]]   # scale-degree progressions (minor)
MINOR = [0, 2, 3, 5, 7, 8, 10]

def note_hz(semi_from_a2):
    return 110.0 * 2 ** (semi_from_a2 / 12)

def env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)

def kick(n):
    t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)

def snare(n, rng):
    t = np.arange(n) / SR
    return (rng.uniform(-1, 1, n) * 0.6 + 0.4 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 18)

def hat(n, rng):
    x = rng.uniform(-1, 1, n)
    x = np.diff(np.concatenate([[0], x]))  # crude high-pass
    return x * np.exp(-np.arange(n) / SR * 60)

def chord_pad(freqs, n):
    """Warm electric-piano style chord: sines with soft harmonics, gentle tremolo, slow decay (no square waves)."""
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.0025, 0.0025):
            ph = 2 * np.pi * f * (1 + det) * t
            out += np.sin(ph) * 0.5 + np.sin(2 * ph) * 0.12 * np.exp(-t * 3) + np.sin(3 * ph) * 0.04 * np.exp(-t * 6)
    out *= 1 + 0.08 * np.sin(2 * np.pi * 4.5 * t)
    return out * env(n, a=0.008, r=0.9) / max(1, len(freqs))

def bass808(f, n):
    t = np.arange(n) / SR
    glide = f * (1 + 0.6 * np.exp(-t * 40))
    return np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(glide) / SR)) * np.exp(-t * 1.6)

def make_beat(seconds, seed, out_wav):
    rng = np.random.default_rng(seed)
    bpm = int(rng.choice([88, 92, 96, 100, 140]))
    half_time = bpm == 140
    beat = 60 / bpm; step = beat / 4
    root = int(rng.choice(KEYS)); prog = PROGS[seed % len(PROGS)]
    n = int(seconds * SR) + SR
    mix = np.zeros(n)
    steps = int(seconds / step) + 1
    kick_pat = [1,0,0,0, 0,0,1,0, 1,0,0,0, 0,1,0,0] if not half_time else [1,0,0,0, 0,0,0,0, 0,0,1,0, 0,0,0,0]
    if seed % 3 == 1: kick_pat = [1,0,0,1, 0,0,1,0, 0,0,1,0, 0,0,0,0]
    snare_pat = [0,0,0,0, 1,0,0,0, 0,0,0,0, 1,0,0,0] if not half_time else [0]*8 + [1] + [0]*7
    for s in range(steps):
        pos = int(s * step * SR)
        if pos >= n: break
        i = s % 16; bar = s // 16
        if kick_pat[i]: seg = kick(int(0.4 * SR)); mix[pos:pos+len(seg)] += 0.9 * seg[:n-pos]
        if snare_pat[i]: seg = snare(int(0.25 * SR), rng); mix[pos:pos+len(seg)] += 0.45 * seg[:n-pos]
        if i % 2 == 0 or (half_time and rng.random() < 0.35):
            seg = hat(int(0.05 * SR), rng); mix[pos:pos+len(seg)] += (0.10 if i % 4 else 0.14) * seg[:n-pos]
        if i == 0:  # new chord + bass each bar
            deg = prog[bar % 4]; r = root + MINOR[deg % 7]
            ch = [note_hz(r + 12), note_hz(r + 12 + (3 if deg in (0, 3, 4) else 4)), note_hz(r + 19)]
            seg = chord_pad(ch, int(16 * step * SR)); mix[pos:pos+len(seg)] += 0.55 * seg[:n-pos]
            for b in (0, 6, 10):
                bp = pos + int(b * step * SR)
                if bp < n:
                    bseg = bass808(note_hz(r - 12), int(0.6 * SR))
                    mix[bp:bp+len(bseg)] += 0.45 * bseg[:n-bp]
    mix = mix[:int(seconds * SR)]
    fade = int(0.6 * SR); mix[:int(0.05*SR)] *= np.linspace(0, 1, int(0.05*SR)); mix[-fade:] *= np.linspace(1, 0, fade)
    mix = np.tanh(mix * 1.2); mix /= max(1e-9, np.abs(mix).max()); mix *= 0.9
    with wave.open(out_wav, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32000).astype("<i2").tobytes())
    return bpm
