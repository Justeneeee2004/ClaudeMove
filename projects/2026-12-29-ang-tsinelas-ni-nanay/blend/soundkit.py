"""The sound kit of an earlier film, taken over from an earlier film and "Ang Huling Bus": instruments, noises and small helpers, synthesised with numpy (no samples, no services).

Most of it is the kit of "Ilista Mo Muna", which took its engines, electric piano, drums and city from "Runway Ito Noon" and its fan,
crickets, coins, door, flip-flops, flute and far voices from "Basura ni Pilo". Made for this film (at the end of the file): the music box,
a piano, the low horn, the bus inside and out (cabin, engine that dies, pneumatic door, hazard relay), rain (outside, on the roof, on the
glass), whispers, a snore, keyboards, beeps, a rooster, a squeaking screwdriver, the lamp's buzz, steps in puddles, the umbrella, the
wallet's clasp, leather, a wrapper and a cracker. make_audio.py uses it.
"""
import math
import wave

import numpy as np

SR = 48000
TAU = 2 * math.pi
rng = np.random.default_rng(2015)


# --- building blocks ---------------------------------------------------------------------------------------------------------------
def secs(n):
    return np.arange(int(n * SR)) / SR


def note(name):
    names = {"C": -9, "C#": -8, "Db": -8, "D": -7, "D#": -6, "Eb": -6, "E": -5, "F": -4, "F#": -3, "Gb": -3, "G": -2,
             "G#": -1, "Ab": -1, "A": 0, "A#": 1, "Bb": 1, "B": 2}
    n, octave = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((names[n] + 12 * (octave - 4)) / 12)


def band(x, lo=None, hi=None, edge=0.25):
    """Band-pass by FFT with soft (raised-cosine) edges; edge is the transition width as a share of the corner."""
    n = len(x)
    if n == 0:
        return x
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo:
        a, b = lo * (1 - edge), lo * (1 + edge)
        g *= np.clip((f - a) / (b - a), 0, 1)
    if hi:
        a, b = hi * (1 - edge), hi * (1 + edge)
        g *= np.clip((b - f) / (b - a), 0, 1)
    g = 0.5 - 0.5 * np.cos(np.pi * g)
    return np.fft.irfft(spec * g, n)


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def env_ad(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-t / max(decay, 1e-4))


def fades(x, fin=0.01, fout=0.05):
    n = len(x)
    a, b = min(n, int(fin * SR)), min(n, int(fout * SR))
    y = x.copy()
    if a:
        y[:a] *= np.linspace(0, 1, a)
    if b:
        y[n - b:] *= np.linspace(1, 0, b)
    return y


def ramp(n, points):
    """A gain curve over n samples through (seconds, gain) points."""
    ts, gs = zip(*points)
    return np.interp(np.arange(n) / SR, ts, gs)


def slow(dur, rate=0.3):
    """A slow random swell between 0 and 1 (for gusts, lapping, density)."""
    m = band(noise(dur), hi=rate)
    return (m - m.min()) / (np.ptp(m) + 1e-9)


def place(buf, clip, at, gain=1.0):
    s = int(round(at * SR))
    if s < 0:
        clip, s = clip[-s:], 0
    if s >= len(buf) or len(clip) == 0:
        return
    e = min(len(buf), s + len(clip))
    buf[s:e] += clip[:e - s] * gain


class Bus:
    """Two channels that clips are laid into. pan: -1 left, 0 middle, 1 right (one number, or a curve as long as the clip)."""

    def __init__(self, n):
        self.l, self.r = np.zeros(n), np.zeros(n)

    def add(self, x, at, gain=1.0, pan=0.0):
        x = np.array(x, float); m = min(32, len(x) // 4)                    # two thirds of a millisecond in and out: a clip cut out of noise clicks
        if m: r = np.linspace(0, 1, m); x[:m] *= r; x[-m:] *= r[::-1]
        a = (np.asarray(pan, float) + 1) * math.pi / 4
        place(self.l, x * np.cos(a) * math.sqrt(2), at, gain)
        place(self.r, x * np.sin(a) * math.sqrt(2), at, gain)

    def mid(self):
        return (self.l + self.r) / 2

    def scale(self, curve):
        self.l *= curve
        self.r *= curve

    def mix(self, other, curve=1.0, curve_r=None):
        self.l += other.l * curve
        self.r += other.r * (curve if curve_r is None else curve_r)


def reverb(x, length=1.6, mix=0.22, tone=6000, seed=0, block=1 << 18):
    """Convolution with a decaying noise tail, block by block (overlap-add). seed: another tail, for the other channel."""
    r = np.random.default_rng(900 + seed)
    ir = band(r.standard_normal(int(length * SR)), hi=tone) * np.exp(-secs(length) * 4.2)
    ir[0] = 0.0
    ir /= np.sqrt((ir ** 2).sum()) * 3
    L = len(ir)
    size = 1 << (block + L - 1).bit_length()
    H = np.fft.rfft(ir, size)
    wet = np.zeros(len(x) + L)
    for s in range(0, len(x), block):
        seg = x[s:s + block]
        y = np.fft.irfft(np.fft.rfft(seg, size) * H, size)[:len(seg) + L - 1]
        wet[s:s + len(y)] += y
    return x * (1 - mix) + wet[:len(x)] * mix * 3


def tail(x, length=1.6, mix=0.4, more=1.2, seed=0):
    """A clip with room around it."""
    return reverb(np.pad(x, (0, int(more * SR))), length, mix, seed=seed)


def glide(freqs, dur):
    """The running phase of a tone whose pitch follows (seconds, Hz) points."""
    t = secs(dur)
    ts, fs = zip(*freqs)
    return TAU * np.cumsum(np.interp(t, ts, fs)) / SR


# --- instruments -------------------------------------------------------------------------------------------------------------------

def pluck(freq, dur=2.2, bright=0.45, decay=0.9965):
    """Karplus-Strong string, worked a period at a time (each period depends only on the one before)."""
    N = max(2, int(round(SR / freq - 0.5)))
    total = int(dur * SR)
    burst = rng.uniform(-1, 1, N)
    burst = band(np.tile(burst, 4), hi=SR * bright * 0.25)[:N]  # a softer, nylon-like attack
    arr = np.zeros(total + 2 * N + 1)
    arr[1:N + 1] = burst
    s = N + 1
    while s < len(arr) - N:
        arr[s:s + N] = decay * 0.5 * (arr[s - N:s] + arr[s - N - 1:s - 1])
        s += N
    out = arr[1:total + 1]
    return fades(out, 0.002, 0.08) * 0.6


def pad(freqs, dur, attack=1.5, release=2.0):
    t = secs(dur)
    y = np.zeros_like(t)
    for f in freqs:
        for det in (-0.18, 0.0, 0.21):
            ph = rng.uniform(0, 2 * math.pi)
            for h, a in ((1, 1.0), (2, 0.25), (3, 0.08)):
                y += a * np.sin(2 * math.pi * (f + det) * h * t + ph)
    e = np.clip(np.minimum(t / attack, (dur - t) / release), 0, 1)
    return y * e / (len(freqs) * 3)


def bowed(freqs, dur, attack=1.8, release=2.0):
    """A low bowed pad: sawtooth strings with a slow vibrato."""
    t = secs(dur)
    y = np.zeros_like(t)
    for f in freqs:
        ph = 2 * math.pi * np.cumsum(f * (1 + 0.003 * np.sin(2 * math.pi * 4.6 * t + rng.uniform(0, 6)))) / SR
        y += sum(np.sin(h * ph) / h for h in range(1, 10))
    e = np.clip(np.minimum(t / attack, (dur - t) / release), 0, 1)
    return band(y, lo=40, hi=1800) * e / (len(freqs) * 2.5)


def bass(freq, dur=0.9):
    t = secs(dur)
    return (np.sin(2 * math.pi * freq * t) + 0.3 * np.sin(4 * math.pi * freq * t)) * env_ad(len(t), 0.008, 0.45) * 0.5


def banduria(freq, dur=1.6, vel=1.0):
    """A small plucked instrument with double strings, bright and short: the voice of Noon."""
    a, b = pluck(freq, dur, 0.80, 0.9935), pluck(freq * 1.0035, dur, 0.72, 0.9930)
    return fades(a + np.pad(b, (int(0.006 * SR), 0))[:len(a)] * 0.8, 0.0008, 0.10) * vel * 0.62


def nylon(freq, dur=2.2, vel=1.0):
    return pluck(freq, dur, 0.42, 0.9968) * vel


def wood_bar(freq, dur=0.9, vel=1.0):
    """A wooden bar struck with a soft mallet."""
    t = secs(dur)
    y = np.sin(TAU * freq * t) * np.exp(-t * 6.5) + 0.28 * np.sin(TAU * freq * 3.93 * t) * np.exp(-t * 20) + 0.08 * np.sin(TAU * freq * 9.2 * t) * np.exp(-t * 45)
    return fades(y * np.minimum(1, t / 0.0025), 0.0, 0.05) * vel * 0.55


def epiano(freq, dur=2.6, vel=1.0):
    """An electric piano: a round tone that barks a little at the start, with a soft tremble. The voice of Ngayon."""
    t = secs(dur)
    index = 1.25 * vel * np.exp(-t * 4.5) + 0.22
    y = np.sin(TAU * freq * t + index * np.sin(TAU * freq * t + 0.4))
    if freq * 14 < 13000:
        y += 0.09 * vel * np.sin(TAU * freq * 14 * t) * np.exp(-t * 30)
    y *= np.exp(-t * (0.95 + freq / 700)) * (1 + 0.10 * np.sin(TAU * 4.7 * t))
    return fades(y * np.minimum(1, t / 0.004), 0.0, 0.18) * vel * 0.46


def kick(vel=1.0):
    t = secs(0.32)
    y = np.sin(TAU * np.cumsum(46 + 74 * np.exp(-t * 38)) / SR) * np.exp(-t * 11)
    return y * np.minimum(1, t / 0.002) * vel * 0.9


def brush(vel=1.0):
    n = int(0.15 * SR)
    return (band(noise(0.15), lo=1300, hi=6800) * env_ad(n, 0.004, 0.040) + band(noise(0.15), lo=180, hi=420) * env_ad(n, 0.002, 0.030)) * 0.40 * vel


def hat(vel=1.0, dur=0.05):
    n = int(dur * SR)
    return band(noise(dur), lo=5500, hi=11500) * env_ad(n, 0.0015, dur / 3.2) * 0.34 * vel


def swell(dur, lo=300, hi=6500):
    """A soft cymbal that opens."""
    t = secs(dur)
    u = t / dur
    return (band(noise(dur), lo=lo, hi=hi * 0.45) * (1 - u) + band(noise(dur), lo=hi * 0.4, hi=hi) * u) * u ** 2.2 * 0.5


def bell(freq, dur=2.4, vel=1.0):
    """A small glass bell, tuned."""
    t = secs(dur)
    y = np.zeros_like(t)
    for m, a, d in ((1.0, 1.0, 2.6), (2.76, 0.36, 4.6), (5.40, 0.16, 8.0)):
        if freq * m < 14000:
            y += a * np.sin(TAU * freq * m * t + rng.uniform(0, 6)) * np.exp(-t * d)
    return fades(y * np.minimum(1, t / 0.0025), 0.0, 0.2) * vel * 0.32


def drum(f=60.0, dur=0.9, vel=1.0):
    """A big soft drum."""
    t = secs(dur)
    y = np.sin(TAU * np.cumsum(f * (1 + 0.9 * np.exp(-t * 30))) / SR) * np.exp(-t * 6.0) + band(noise(dur), lo=60, hi=420) * np.exp(-t * 24) * 0.5
    return y * np.minimum(1, t / 0.003) * vel * 0.8


def low_tone(freqs, dur, attack=1.0, release=0.8):
    """Almost no note: a low tone that breathes."""
    t = secs(dur)
    y = sum((np.sin(TAU * f * t + rng.uniform(0, 6)) + 0.30 * np.sin(2 * TAU * f * t)) * (1 + 0.25 * np.sin(TAU * 0.17 * t + k)) for k, f in enumerate(freqs))
    return y * np.clip(np.minimum(t / max(attack, 1e-3), (dur - t) / release), 0, 1) / len(freqs) * 0.6


# --- small noises --------------------------------------------------------------------------------------------------------------------

def click(lo=2000, hi=6000, dur=0.006):
    """A small click with a soft attack (the AAC encode overshoots on sharp ones)."""
    return band(noise(dur), lo=lo, hi=hi) * env_ad(int(dur * SR), 0.0005, 0.0015)


def clink(f0=2300.0):
    t = secs(0.5)
    y = sum(a * np.sin(2 * math.pi * f0 * r * t) * np.exp(-t * d) for r, a, d in ((1, 1.0, 9), (2.76, 0.5, 14), (5.4, 0.25, 20)))
    return y * 0.35


def knock(f=720.0, dur=0.12):
    """A bamboo knock: a hollow resonance and a tick."""
    tt = secs(dur)
    y = np.sin(2 * math.pi * f * tt) * np.exp(-tt * 45) + 0.4 * np.sin(2 * math.pi * f * 2.3 * tt) * np.exp(-tt * 70)
    n = int(0.004 * SR)
    y[:n] += band(noise(0.004), lo=1500, hi=6000)[:n] * 0.4
    return y * 0.5


def chirp(f0, f1, dur):
    t = secs(dur)
    f = np.linspace(f0, f1, len(t))
    return np.sin(2 * math.pi * np.cumsum(f) / SR) * np.sin(np.pi * np.linspace(0, 1, len(t))) ** 2


def birds(dur, density=1.0):
    out = np.zeros(int(dur * SR))
    t = rng.uniform(0, 0.8)
    while t < dur:
        base = rng.uniform(2800, 4800)
        for k in range(rng.integers(2, 6)):
            place(out, chirp(base * rng.uniform(0.9, 1.1), base * rng.uniform(1.1, 1.5), rng.uniform(0.04, 0.09)),
                  t + k * rng.uniform(0.07, 0.12), rng.uniform(0.2, 0.5))
        t += rng.uniform(0.9, 2.6) / density
    return out


def step_sound():
    thud = band(noise(0.06), hi=420) * env_ad(int(0.06 * SR), 0.002, 0.018) * 2.2
    grit = band(noise(0.05), lo=1800, hi=6000) * env_ad(int(0.05 * SR), 0.001, 0.012) * 0.25
    out = np.zeros(int(0.07 * SR))
    out[:len(thud)] += thud
    out[:len(grit)] += grit
    return out


def chatter(dur, voices=6, pitch=(260, 420)):
    """Far-off children: buzzy voices in short syllables through two moving formants, mostly blurred together."""
    out = np.zeros(int(dur * SR))
    for _ in range(voices):
        t = rng.uniform(0, 0.5)
        while t < dur:
            syl = rng.uniform(0.08, 0.2)
            f0 = rng.uniform(*pitch)
            tt = secs(syl)
            f = f0 * np.linspace(1.05, 0.95, len(tt))
            ph = 2 * math.pi * np.cumsum(f) / SR
            v = sum(np.sin(h * ph) / h for h in range(1, 12))
            lo = rng.uniform(500, 900)
            v = band(v, lo=lo, hi=lo * 2.6)
            place(out, v * np.sin(np.pi * np.linspace(0, 1, len(tt))), t, rng.uniform(0.15, 0.4))
            t += syl + rng.uniform(0.03, 0.35)
    return band(out, lo=300, hi=3500)


def room(dur, lo=60, hi=500):
    return band(noise(dur), lo=lo, hi=hi) * 0.25


def bubbles(dur, rate=12.0):
    out = np.zeros(int(dur * SR))
    for _ in range(max(1, int(dur * rate))):
        tt = secs(rng.uniform(0.015, 0.04))
        f0 = rng.uniform(250, 900)
        b = np.sin(2 * math.pi * np.cumsum(np.linspace(f0, f0 * 1.8, len(tt))) / SR)
        place(out, b * np.sin(np.pi * np.linspace(0, 1, len(tt))), rng.uniform(0, dur), rng.uniform(0.2, 0.6))
    return out


def wind(dur):
    m = slow(dur, 0.25)
    return band(noise(dur), lo=80, hi=700) * (0.35 + 0.65 * m) + band(noise(dur), lo=600, hi=1600) * 0.25 * m ** 2


def trickle(dur):
    out = band(noise(dur), lo=1200, hi=5000) * 0.05
    for _ in range(int(dur * 18)):
        tt = secs(0.03)
        f0 = rng.uniform(700, 1600)
        b = np.sin(2 * math.pi * np.cumsum(np.linspace(f0, f0 * 1.6, len(tt))) / SR) * np.sin(np.pi * tt / 0.03)
        place(out, b, rng.uniform(0, dur), rng.uniform(0.1, 0.3))
    return out


def splash():
    dur = 0.9
    n = int(dur * SR)
    y = band(noise(dur), lo=150, hi=8000) * env_ad(n, 0.004, 0.18) + band(noise(dur), lo=60, hi=400) * env_ad(n, 0.006, 0.25)
    place(y, bubbles(0.6, 16), 0.2, 0.4)
    return y * 0.8


def creak(dur=0.5, f0=220.0):
    """Rope or bamboo under load: a stick-slip pulse train that drags its rate."""
    out = np.zeros(int(dur * SR))
    t = 0.0
    while t < dur:
        u = math.sin(math.pi * t / dur)
        place(out, click(300, 3000, 0.004), t, 0.4 + 0.6 * u)
        t += 1 / (f0 * (0.6 + 0.6 * u)) * rng.uniform(0.85, 1.15)
    return band(out, lo=150, hi=2500) * 0.8


def rustle(dur=0.6, lo=1500, hi=8000, rate=120):
    out = np.zeros(int(dur * SR))
    for _ in range(int(dur * rate)):
        place(out, click(lo, hi, 0.006), rng.uniform(0, dur), rng.uniform(0.2, 0.7))
    return fades(out, 0.05, 0.1) * 0.6


def radio_static(dur):
    """The tower's radio: hiss and crackle, a voice under it with no clear words."""
    out = band(noise(dur), lo=500, hi=4000) * 0.15
    for _ in range(int(dur * 25)):
        place(out, click(1000, 6000, 0.004), rng.uniform(0, dur), rng.uniform(0.15, 0.5))
    voice = band(chatter(dur, voices=1, pitch=(120, 170)), lo=350, hi=2600) * 2.5
    t = secs(dur)
    return fades(out + voice * (0.6 + 0.4 * np.sin(2 * math.pi * 0.6 * t) ** 2), 0.05, 0.1)


def curve(levels, N, sh, default=0.0, xf=0.25):
    """A gain per shot: levels by shot name or by its scene's prefix (P51 for all of 5.1), crossfaded at the cuts."""
    pts = []
    for name, (s, e) in sorted(sh.items(), key=lambda kv: kv[1][0]):
        g = levels.get(name, levels.get(name[:3], default))
        pts += [(s + xf / 2, g), (e - xf / 2, g)]
    ts, gs = zip(*pts)
    return np.interp(np.arange(N) / SR, ts, gs)


# --- engines and roads ---------------------------------------------------------------------------------------------------------------

def radials(dur, rate=61.0, near=None, pitch=None):
    """The two radial engines of a small airliner with their propellers. near: loudness over the clip as (seconds, gain) points;
    pitch: the same for its pitch (the Doppler shift of a pass, or an engine that runs down)."""
    t = secs(dur)
    n = len(t)
    p = np.ones(n) if pitch is None else ramp(n, pitch)
    y = np.zeros(n)
    for k, (tune, g) in enumerate(((1.0, 1.0), (1.021, 0.85))):
        ph = TAU * np.cumsum(rate * tune * p * (1 + 0.004 * np.sin(TAU * (0.7 + 0.2 * k) * t + k))) / SR
        y += g * sum(np.sin(h * ph + 1.7 * h * h) / h ** 0.72 for h in range(1, 22))
        beat = 0.5 + 0.5 * np.sin(ph)
        y += g * band(noise(dur), lo=180, hi=2400) * (0.35 + 0.65 * beat ** 2) * 1.5
    y = band(y, lo=45, hi=3600)
    return y * (1.0 if near is None else ramp(n, near)) * 0.16


def cough(n=3):
    """An engine that is cranked and catches: slow blades, a few single shots."""
    out = np.zeros(int(1.0 * SR))
    for k in range(n):
        d = 0.16
        shot = band(noise(d), lo=70, hi=1500) * env_ad(int(d * SR), 0.003, 0.035) * 1.6
        place(out, shot, 0.05 + 0.17 * k + rng.uniform(-0.02, 0.02), 0.6 + 0.2 * k)
    return out


def diesel(dur, rate=27.0, near=None, pitch=None):
    """A bus: low, uneven pulses, a thin whine above them and the rush of its fan."""
    t = secs(dur)
    n = len(t)
    p = np.ones(n) if pitch is None else ramp(n, pitch)
    ph = TAU * np.cumsum(rate * p * (1 + 0.006 * np.sin(TAU * 1.7 * t))) / SR
    y = sum(np.sin(h * ph + 0.9 * h * h) / h ** 0.62 * (1.0 if h % 3 else 1.5) for h in range(1, 34))
    y += band(noise(dur), lo=160, hi=1900) * (0.4 + 0.6 * (0.5 + 0.5 * np.sin(3 * ph)) ** 2) * 2.4
    y += 0.35 * np.sin(23.0 * ph) + band(noise(dur), lo=1800, hi=5200) * 0.18
    return band(y, lo=40, hi=4200) * (1.0 if near is None else ramp(n, near)) * 0.12


def old_car(dur, rate=21.0, near=None, pitch=None):
    """A car of the thirties: four soft pops a turn and ticking valves."""
    t = secs(dur)
    n = len(t)
    p = np.ones(n) if pitch is None else ramp(n, pitch)
    ph = TAU * np.cumsum(rate * p * (1 + 0.012 * np.sin(TAU * 2.3 * t))) / SR
    y = sum(np.sin(h * ph + 1.3 * h * h) / h ** 0.8 for h in range(1, 24)) + band(noise(dur), lo=250, hi=2600) * (0.5 + 0.5 * np.sin(2 * ph)) ** 3 * 1.6
    y += band(noise(dur), lo=2500, hi=6500) * (0.5 + 0.5 * np.sin(4 * ph)) ** 8 * 0.5
    return band(y, lo=60, hi=6000) * (1.0 if near is None else ramp(n, near)) * 0.15


def small_car(dur, rate=33.0, near=None, pitch=None):
    """A car of today: almost only a hum and the tyres."""
    t = secs(dur)
    n = len(t)
    p = np.ones(n) if pitch is None else ramp(n, pitch)
    ph = TAU * np.cumsum(rate * p) / SR
    y = sum(np.sin(h * ph + h * h) / h ** 1.1 for h in range(1, 14)) + band(noise(dur), lo=120, hi=1600) * 0.7
    return band(y, lo=50, hi=2800) * (1.0 if near is None else ramp(n, near)) * 0.14


def passing(dur, at=0.5, wide=0.22):
    """Something that drives by: tyres on asphalt, loudest at the share `at` of its length."""
    t = secs(dur)
    near = 1 / (1 + ((t / dur - at) / wide * 2) ** 2)
    return fades(band(noise(dur), lo=150, hi=2600) * near ** 1.2, 0.05, 0.12) * 0.5


def tyres(dur, hi=1400):
    return band(noise(dur), lo=70, hi=hi) * (0.85 + 0.15 * slow(dur, 3.0)) * 0.45


def city(dur):
    """The wash of a wide street: many cars, none of them near."""
    a = band(noise(dur), lo=70, hi=700) * (0.55 + 0.45 * slow(dur, 0.18)) + band(noise(dur), lo=600, hi=2600) * (0.12 + 0.20 * slow(dur, 0.25))
    t = secs(dur)
    for f in (31.0, 38.5, 44.0):
        a += 0.16 * sum(np.sin(TAU * f * h * t + rng.uniform(0, 6)) / h for h in range(1, 7)) * (0.3 + 0.7 * slow(dur, 0.12))
    return a * 0.6


def car_horn(dur=0.22, f=420.0):
    """One short, small horn: two notes."""
    t = secs(dur)
    y = sum(np.sin(TAU * f * r * h * t) / h for r in (1.0, 1.26) for h in range(1, 9))
    return fades(band(y, lo=350, hi=3200), 0.012, 0.05) * 0.16


def air_brake(dur=0.7):
    n = int(dur * SR)
    return band(noise(dur), lo=1800, hi=8000) * env_ad(n, 0.02, 0.16) * 0.55


def roller(dur):
    """The road roller: a slow steam engine and its drum on gravel."""
    out = band(noise(dur), lo=50, hi=420) * (0.7 + 0.3 * slow(dur, 2.0)) * 0.6
    t, k = 0.0, 0
    while t < dur - 0.1:
        n = int(0.20 * SR)
        place(out, band(noise(0.20), lo=250, hi=2300) * env_ad(n, 0.018, 0.055) * (1.0 if k % 2 == 0 else 0.65), t, 0.85)
        t += 0.235
        k += 1
    return out


# --- things ----------------------------------------------------------------------------------------------------------------------------

def whoosh(dur=0.7, lo=300, hi=3800):
    t = secs(dur)
    e = np.sin(np.pi * t / dur) ** 2
    a, b = band(noise(dur), lo=lo, hi=hi * 0.4), band(noise(dur), lo=hi * 0.35, hi=hi)
    u = t / dur
    return (a * (1 - u) + b * u) * e * 0.6


def stones(dur, up=False):
    """Houses that sink into the ground, or rise out of it: a deep roll with small stones in it."""
    t = secs(dur)
    u = t / dur
    e = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8
    y = band(noise(dur), lo=28, hi=170) * e * 1.7 + band(noise(dur), lo=150, hi=900) * e * 0.35
    ph = glide([(0, 58), (dur, 104)] if up else [(0, 104), (dur, 50)], dur)
    y += (np.sin(ph) + 0.4 * np.sin(2 * ph)) * e * 0.38
    for _ in range(int(dur * 26)):
        place(y, click(500, 3200, 0.012), rng.uniform(0, dur * 0.95), rng.uniform(0.15, 0.5))
    return y


def wood_hit(f=150.0, dur=0.32):
    t = secs(dur)
    y = np.sin(TAU * f * t) * np.exp(-t * 22) + 0.6 * np.sin(TAU * f * 2.31 * t) * np.exp(-t * 34)
    return y * np.minimum(1, t / 0.002) * 0.7 + band(noise(dur), lo=300, hi=2600) * env_ad(len(t), 0.001, 0.018) * 0.5


def case_down():
    """A leather suitcase set down: a dull weight, its buckles after it."""
    y = np.zeros(int(0.5 * SR))
    place(y, wood_hit(86, 0.34), 0.0, 1.1)
    place(y, band(noise(0.18), lo=60, hi=520) * env_ad(int(0.18 * SR), 0.003, 0.045), 0.0, 1.2)
    for k, t in enumerate((0.012, 0.055, 0.085)):
        place(y, clink(2100 + 260 * k), t, 0.16)
    return y


def spring(dur=0.7):
    """The needle of a scale that jumps and settles."""
    t = secs(dur)
    ph = TAU * np.cumsum(520 * (1 + 0.10 * np.sin(TAU * 11 * t) * np.exp(-t * 6))) / SR
    return fades((np.sin(ph) + 0.4 * np.sin(2.4 * ph)) * np.exp(-t * 7), 0.002, 0.05) * 0.22


def stamp():
    y = wood_hit(170, 0.26)
    place(y, band(noise(0.09), lo=120, hi=1500) * env_ad(int(0.09 * SR), 0.002, 0.02), 0.0, 1.3)
    return y


def hammer(f=980.0):
    y = np.zeros(int(0.2 * SR))
    place(y, knock(f, 0.10), 0.0, 1.0)
    place(y, wood_hit(210, 0.18), 0.0, 0.7)
    return y


def tick(f=2300.0, vel=1.0):
    y = np.zeros(int(0.05 * SR))
    place(y, click(1700, 5200, 0.008), 0.0, 1.0)
    place(y, knock(f, 0.04), 0.0, 0.5)
    return y * vel


def pop(f=420.0):
    t = secs(0.13)
    return np.sin(TAU * np.cumsum(f * (1 + 1.1 * t / 0.13)) / SR) * np.exp(-t * 26) * np.minimum(1, t / 0.003) * 0.6


def drop(f=900.0):
    t = secs(0.35)
    y = np.sin(TAU * np.cumsum(f * (1 + 0.8 * np.clip(t / 0.05, 0, 1))) / SR) * np.exp(-t * 20)
    return y * np.minimum(1, t / 0.002) * 0.6


def boom(dist=1.0):
    """An explosion far behind a building: only its weight."""
    d = 2.2
    n = int(d * SR)
    y = band(noise(d), lo=24, hi=140) * env_ad(n, 0.022, 0.50) * 2.0 + band(noise(d), lo=100, hi=460) * env_ad(n, 0.018, 0.15) * 0.45
    return fades(y, 0.004, 0.5) * dist


def siren(dur):
    """A hand-cranked siren across the fields."""
    ph = glide([(0, 210), (dur * 0.55, 460), (dur, 400)], dur)
    y = sum(np.sin(h * ph) / h ** 1.2 for h in range(1, 9))
    return band(y, lo=250, hi=1700) * np.interp(secs(dur), [0, dur * 0.35, dur * 0.8, dur], [0, 1, 0.8, 0]) * 0.22


def paper(dur=0.5):
    """A sheet that is moved: soft crackle and air."""
    t = secs(dur)
    return rustle(dur, 1200, 7000, 90) * 0.9 + band(noise(dur), lo=700, hi=4200) * np.sin(np.pi * t / dur) ** 2 * 0.12


def switch(on=True):
    """An old switch: two small clicks, and for a lamp that comes on, the hum of its wire."""
    y = np.zeros(int(0.7 * SR))
    place(y, click(900, 4200, 0.010), 0.0, 1.4)
    place(y, click(1400, 5200, 0.008), 0.028, 0.9)
    if on:
        t = secs(0.6)
        place(y, (np.sin(TAU * 120 * t) + 0.5 * np.sin(TAU * 240 * t)) * np.sin(np.pi * t / 0.6) ** 2 * 0.10, 0.03)
    return y


def pencil(dur):
    """Graphite on paper, one long stroke."""
    t = secs(dur)
    grain = 0.65 + 0.35 * np.sin(TAU * 31 * t + 2.2 * np.sin(TAU * 5 * t))
    return fades(band(noise(dur), lo=1500, hi=6200) * grain * (0.7 + 0.3 * slow(dur, 6.0)), 0.03, 0.08) * 0.30


def cup_down():
    """A cup and its saucer on a wooden counter."""
    y = np.zeros(int(0.7 * SR))
    t = secs(0.5)
    for f, a, d in ((1840, 1.0, 13), (3120, 0.55, 18), (5230, 0.30, 26), (6900, 0.14, 34)):
        place(y, a * np.sin(TAU * f * t + rng.uniform(0, 6)) * np.exp(-t * d) * np.minimum(1, t / 0.0015) * 0.24, 0.0)
        place(y, a * np.sin(TAU * f * 1.013 * t) * np.exp(-t * d * 1.4) * np.minimum(1, t / 0.0015) * 0.10, 0.052)
    place(y, wood_hit(230, 0.2), 0.0, 0.45)
    return y


def flap(dur=0.45):
    """The wind sock fills."""
    t = secs(dur)
    return band(noise(dur), lo=120, hi=2500) * (0.4 + 0.6 * np.sin(TAU * 6 * t) ** 2) * env_ad(len(t), 0.02, dur / 2.5) * 0.9


def shovel():
    y = np.zeros(int(0.55 * SR))
    place(y, band(noise(0.22), lo=900, hi=5200) * np.sin(np.pi * np.linspace(0, 1, int(0.22 * SR))) ** 1.5 * 0.40, 0.0)
    place(y, band(noise(0.20), lo=120, hi=1600) * env_ad(int(0.20 * SR), 0.006, 0.05) * 0.8, 0.30)
    return y


def light(dur, f=1760.0):
    """The thin line of light: a high shimmer."""
    t = secs(dur)
    y = sum(a * np.sin(TAU * f * m * t + 1.5 * np.sin(TAU * r * t) + m) for m, a, r in ((1.0, 1.0, 0.7), (1.498, 0.6, 0.9), (2.0, 0.35, 1.1)))
    return y * np.sin(np.pi * t / dur) ** 1.2 * (0.8 + 0.2 * np.sin(TAU * 7 * t)) * 0.10


def rustling(dur):
    """Leaves of many trees."""
    return band(noise(dur), lo=1300, hi=7000) * (0.35 + 0.65 * slow(dur, 1.2)) * 0.30 + rustle(dur, 1500, 7500, 70) * 0.5


def field(dur):
    """Open fields: a soft wind, insects, and water between the rice."""
    t = secs(dur)
    hum = band(noise(dur), lo=3800, hi=5200) * (0.5 + 0.5 * np.sin(TAU * 21 * t)) * (0.4 + 0.6 * slow(dur, 0.3)) * 0.05
    return wind(dur) * 0.35 + hum + trickle(dur) * 0.55


# --- from Basura ni Pilo ------------------------------------------------------------------------------------------------------------

def plastic(dur=0.35):
    out = np.zeros(int(dur * SR))
    for _ in range(int(dur * 60)):
        c = band(noise(0.01), lo=2500, hi=10000) * env_ad(int(0.01 * SR), 0.0005, 0.002)
        place(out, c, rng.uniform(0, dur), rng.uniform(0.3, 1.0))
    click = band(noise(0.02), lo=900, hi=4000) * env_ad(int(0.02 * SR), 0.001, 0.004)
    place(out, click, 0.0, 1.2)
    return out * 0.6


def fan(dur):
    t = secs(dur)
    hum = 0.25 * np.sin(2 * math.pi * 100 * t) + 0.12 * np.sin(2 * math.pi * 200 * t)
    air = band(noise(dur), lo=150, hi=1400) * (0.75 + 0.25 * np.sin(2 * math.pi * 9 * t))
    return fades(hum * 0.3 + air * 0.6, 0.4, 0.4)


def laugh(n=5, f0=340.0):
    out = []
    for k in range(n):
        tt = secs(0.11)
        f = f0 * (1.0 - 0.012 * k) * np.linspace(1.08, 0.92, len(tt))
        ph = 2 * math.pi * np.cumsum(f) / SR
        v = sum(np.sin(h * ph) / h for h in range(1, 12))
        v = band(v, lo=650, hi=1900) + 0.3 * band(noise(0.11), lo=1500, hi=5000)
        out.append(v * np.sin(np.pi * np.linspace(0, 1, len(tt))) ** 1.5)
        out.append(np.zeros(int(0.07 * SR)))
    return np.concatenate(out) * 0.5


def crickets(dur, n=4):
    out = np.zeros(int(dur * SR))
    for _ in range(n):
        f, rate, period = rng.uniform(4200, 5200), rng.uniform(28, 40), rng.uniform(0.45, 0.8)
        L = 3 / rate
        tt = secs(L)
        c = np.sin(2 * math.pi * f * tt) * (0.5 + 0.5 * np.sin(2 * math.pi * rate * tt - math.pi / 2)) ** 2
        c *= np.sin(np.pi * tt / L)
        t, g = rng.uniform(0, period), rng.uniform(0.3, 0.8)
        while t < dur:
            place(out, c, t, g * rng.uniform(0.8, 1.0))
            t += period * rng.uniform(0.95, 1.05)
    return out


def coins():
    out = np.zeros(int(0.7 * SR))
    for k in range(4):
        place(out, clink(rng.uniform(3800, 5200)), k * rng.uniform(0.05, 0.09), rng.uniform(0.4, 0.8))
    return out


def door():
    """A wooden door shutting: a thump and the latch."""
    n = int(0.4 * SR)
    y = band(noise(0.4), lo=50, hi=350) * env_ad(n, 0.002, 0.06) * 1.6
    place(y, click(1500, 6000, 0.03) * 0.7, 0.03, 0.5)
    return y * 0.6


def flash_click():
    out = np.zeros(int(0.12 * SR))
    place(out, click(), 0.0, 0.8)
    place(out, click(), 0.05, 0.5)
    return out


def slipper():
    """A flip-flop step: a slap and a thud."""
    n = int(0.08 * SR)
    return (band(noise(0.08), lo=500, hi=4000) * env_ad(n, 0.001, 0.012)
            + band(noise(0.08), lo=60, hi=300) * env_ad(n, 0.002, 0.02) * 1.2) * 0.5


def voice_call(f0, dur, formants, end=None):
    """A wordless vowel with a rise and fall (a child's call, a murmured 'uy'): formants move from formants to end."""
    tt = secs(dur)
    ph = 2 * math.pi * np.cumsum(f0 * np.interp(tt, [0, dur * 0.35, dur], [0.95, 1.12, 0.9])) / SR
    v = sum(np.sin(h * ph) / h for h in range(1, 14))
    end = end or formants
    u = np.linspace(0, 1, len(tt))
    y = np.zeros_like(tt)
    for (a, b), g, (c, d) in zip(formants, (1.0, 0.55, 0.2), end):
        y += g * ((1 - u) * band(v, lo=a, hi=b) + u * band(v, lo=c, hi=d))
    return y * np.sin(np.pi * u) ** 0.7 * 0.6


def flute(freq, dur):
    """A bamboo-flute tone: nearly pure and breathy, with a late vibrato."""
    t = secs(dur)
    vib = 1 + 0.006 * np.sin(2 * math.pi * 5.0 * t) * np.clip((t - 0.2) / 0.3, 0, 1)
    ph = 2 * math.pi * np.cumsum(freq * vib) / SR
    y = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph) + band(noise(dur), lo=1200, hi=5000) * 0.035
    return y * np.interp(t, [0, 0.06, max(0.07, dur - 0.12), max(0.08, dur)], [0, 1, 0.85, 0]) * 0.35


# --- made for Ilista Mo Muna -------------------------------------------------------------------------------------------------------

def snip():
    """Barber's scissors closing once: the blades sliding along each other, a bright shear and a short ring."""
    t = secs(0.16)
    n = len(t)
    slide = band(noise(0.16), lo=3500, hi=11000) * env_ad(n, 0.004, 0.020) * 0.9
    shear = band(noise(0.16), lo=1800, hi=6000) * np.exp(-np.maximum(0, t - 0.012) * 260) * (t > 0.012) * 0.8
    ring = sum(a * np.sin(TAU * f * t + rng.uniform(0, 6)) * np.exp(-t * d) for f, a, d in ((3150, 0.22, 38), (5230, 0.14, 55), (7900, 0.08, 70)))
    return fades((slide + shear + ring * (t > 0.012)) * 0.55, 0.0006, 0.03)


def shop_bell(strength=1.0):
    """One stroke of the small brass bell over the shop door; a weak swing rings softer, duller and shorter."""
    t = secs(1.8)
    y = np.zeros_like(t)
    for m, a, d in ((1.0, 1.0, 2.2), (2.32, 0.45, 3.6), (4.25, 0.22, 6.0), (6.8, 0.10, 9.0)):
        f = 2093.0 * m
        if f < 15000:
            y += a * (0.6 + 0.4 * strength) ** (m - 1) * np.sin(TAU * f * t + rng.uniform(0, 6)) * np.exp(-t * d / (0.6 + 0.4 * strength))
    y += band(noise(1.8), lo=2500, hi=9000) * np.exp(-t * 300) * 0.3
    return fades(y * np.minimum(1, t / 0.0015), 0.0, 0.2) * 0.30 * strength ** 0.7


def tv(x, lo=420.0, hi=3800.0, drive=1.6):
    """Through a small TV's speaker: no lows, no highs, a little crunch."""
    y = band(x, lo=lo, hi=hi)
    return np.tanh(y * drive) / np.tanh(drive)


def tv_strings(freqs, dur, attack=0.25, release=0.5):
    """The sweeping strings of a teleserye, as a TV across the room plays them."""
    return tv(bowed(freqs, dur, attack, release) * 1.4 + pad([f * 2 for f in freqs], dur, attack, release) * 0.4)


def tape():
    """Clear tape pulled off and pressed down once: a short crackle."""
    out = np.zeros(int(0.45 * SR))
    for _ in range(70):
        c = band(noise(0.004), lo=1500, hi=9000) * env_ad(int(0.004 * SR), 0.0004, 0.001)
        place(out, c, rng.uniform(0, 0.30) ** 1.4, rng.uniform(0.2, 1.0))
    t = secs(0.45)
    return (out + band(noise(0.45), lo=600, hi=3000) * np.exp(-t * 14) * 0.25) * 0.5


def eraser(dur):
    """A rubber eraser on paper: a dry rub that goes back and forth."""
    t = secs(dur)
    rub = 0.5 + 0.5 * np.sin(TAU * 5.5 * t) ** 2
    return fades(band(noise(dur), lo=500, hi=4200) * rub * 0.35, 0.03, 0.06)


def clap(vel=1.0):
    """One hand clap."""
    n = int(0.09 * SR)
    return (band(noise(0.09), lo=900, hi=4200) * env_ad(n, 0.0008, 0.012) + band(noise(0.09), lo=250, hi=900) * env_ad(n, 0.001, 0.008) * 0.6) * 0.8 * vel


def phone_chime():
    """A short, friendly message tone: two glassy notes."""
    out = np.zeros(int(1.2 * SR))
    place(out, bell(1318.5, 1.0, 1.0), 0.0, 1.0)
    place(out, bell(1975.5, 1.0, 1.0), 0.12, 1.0)
    return out * 1.4


def slide_up(dur=0.9, f0=700.0, f1=2600.0):
    """A slide whistle going up."""
    t = secs(dur)
    f = f0 * (f1 / f0) ** ((t / dur) ** 1.3)
    y = np.sin(TAU * np.cumsum(f * (1 + 0.006 * np.sin(TAU * 6 * t))) / SR) + band(noise(dur), lo=1500, hi=6000) * 0.05
    return fades(y * np.minimum(1, t / 0.04) * 0.22, 0.0, 0.03)


def comb_drop():
    """A steel comb that drops on a tiled floor: a hit, two bounces, a small rattle."""
    out = np.zeros(int(0.9 * SR))
    for at, g in ((0.0, 1.0), (0.11, 0.55), (0.19, 0.3), (0.24, 0.18)):
        place(out, clink(rng.uniform(3200, 4200)) * 0.8, at, g)
        place(out, click(1500, 7000, 0.01) * 2.0, at, g)
    return out * 0.6


def tricycle(dur, near=None):
    """A Philippine tricycle: a small two-stroke engine, buzzy and nasal."""
    t = secs(dur)
    n = len(t)
    ph = TAU * np.cumsum(52.0 * (1 + 0.02 * np.sin(TAU * 1.3 * t))) / SR
    y = sum(np.sin(h * ph + 0.7 * h * h) / h ** 0.55 for h in range(1, 30))
    y = band(y, lo=180, hi=3200) + band(noise(dur), lo=900, hi=4000) * (0.5 + 0.5 * np.sin(ph)) ** 4 * 0.8
    return y * (1.0 if near is None else ramp(n, near)) * 0.10


def panting(dur, rate=2.3):
    """Out of breath: quick breaths in and out."""
    t = secs(dur)
    cyc = (t * rate) % 1.0
    env = np.where(cyc < 0.45, np.sin(np.pi * cyc / 0.45), 0.6 * np.sin(np.pi * np.clip((cyc - 0.5) / 0.4, 0, 1)))
    return fades(band(noise(dur), lo=500, hi=3200) * np.clip(env, 0, 1) ** 1.5 * 0.35, 0.05, 0.1)


def murmur(dur, pitch=(150, 210)):
    """Someone saying lines to himself, too low to make out the words."""
    return band(chatter(dur, voices=1, pitch=pitch), lo=250, hi=2200) * 0.9


def hum(dur, f=60.0):
    """Tube lights and a building's hum."""
    t = secs(dur)
    y = sum(np.sin(TAU * f * h * t + rng.uniform(0, 6)) / h for h in (2, 4, 6, 8))
    return (y * 0.05 + band(noise(dur), lo=80, hi=400) * 0.25) * 0.6


def save(path, left, right):
    """24-bit stereo, at the level it has."""
    z = np.clip(np.stack([left, right], 1), -1, 1)
    q = np.round(z * 8388607).astype("<i4")
    with wave.open(path, "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(3)
        fh.setframerate(SR)
        fh.writeframes(q.view(np.uint8).reshape(-1, 4)[:, :3].tobytes())


# --- made for "Ang Huling Bus" ---------------------------------------------------------------------------------------------------------

def music_box(freq, dur=2.6, vel=1.0):
    """A music-box tine: a steel tongue plucked by a pin (the partials of a clamped bar, 1 : 6.27 : 17.6), a tiny click, a long ring."""
    t = secs(dur)
    y = np.zeros_like(t)
    for m, a, d in ((1.0, 1.0, 1.25), (2.0, 0.06, 2.5), (6.27, 0.22, 7.5), (17.55, 0.05, 18.0)):
        if freq * m < 15000:
            y += a * np.sin(TAU * freq * m * t + rng.uniform(0, 6)) * np.exp(-t * d)
    y *= np.minimum(1, t / 0.0012)
    place(y, click(2500, 9000, 0.003), 0.0, 0.25)
    return fades(y, 0.0, 0.25) * vel * 0.30


def piano(freq, dur=4.0, vel=1.0):
    """A soft piano note: slightly stretched partials that die away one after another, a felt hammer."""
    t = secs(dur)
    B = 0.0004 if freq < 200 else 0.0002
    y = np.zeros_like(t)
    for h in range(1, 13):
        f = freq * h * math.sqrt(1 + B * h * h)
        if f > 12000:
            break
        a = (1.0 / h ** 1.1) * (0.6 + 0.4 * vel) ** (h * 0.25)
        y += a * np.sin(TAU * f * t + rng.uniform(0, 6)) * (0.7 * np.exp(-t * (0.9 + 0.45 * h)) + 0.3 * np.exp(-t * (0.25 + 0.08 * h)))
    thud = band(noise(0.03), lo=60, hi=900) * env_ad(int(0.03 * SR), 0.001, 0.008) * 0.25
    y[:len(thud)] += thud
    return fades(y * np.minimum(1, t / 0.003), 0.0, 0.4) * vel * 0.34


def low_horn(f0=146.8, f1=110.0, dur=0.42):
    """A grumpy "hmph" on a low horn: a brassy note whose brightness follows its push, falling at the end."""
    t = secs(dur)
    u = t / dur
    f = f0 + (f1 - f0) * np.clip((u - 0.55) / 0.45, 0, 1) ** 1.5
    ph = TAU * np.cumsum(f) / SR
    env = np.interp(u, [0, 0.12, 0.5, 0.85, 1.0], [0, 1.0, 0.8, 0.5, 0.0])
    y = sum(np.sin(h * ph) * (env ** (0.6 + 0.25 * h)) / h for h in range(1, 16))
    return band(y, lo=60, hi=2400) * 0.30


def cabin(dur, rate=23.0, pitch=None):
    """Inside a long-distance bus at speed: the diesel far behind under the floor, the body's rumble, the road, the vents."""
    eng = band(diesel(dur, rate, pitch=pitch), hi=650) * 1.5
    t = secs(dur)
    road = band(noise(dur), lo=30, hi=240) * (0.8 + 0.2 * slow(dur, 1.3)) * 0.55
    body = sum(np.sin(TAU * f * t + rng.uniform(0, 6)) for f in (47.0, 63.5)) * (0.6 + 0.4 * slow(dur, 0.4)) * 0.035
    vent = band(noise(dur), lo=1600, hi=5200) * 0.030
    return eng + road + body + vent


def engine_dies(dur=3.6, rate=23.0):
    """The engine coughs and dies: its pulse stumbles three times, slows, shakes the body once and stops."""
    n = int(dur * SR)
    pitch = [(0.0, 1.0), (dur * 0.30, 0.92), (dur * 0.42, 0.98), (dur * 0.60, 0.78), (dur * 0.80, 0.50), (dur, 0.30)]
    y = cabin(dur, rate, pitch=pitch)
    g = ramp(n, [(0.0, 1.0), (dur * 0.25, 1.0), (dur * 0.28, 0.35), (dur * 0.33, 1.0), (dur * 0.45, 0.95), (dur * 0.48, 0.3), (dur * 0.53, 0.9),
                 (dur * 0.66, 0.7), (dur * 0.69, 0.25), (dur * 0.74, 0.6), (dur * 0.90, 0.25), (dur, 0.0)])
    y = y * g
    for k, at in enumerate((0.27, 0.47, 0.68)):
        place(y, cough(2) * (1.0 - 0.2 * k), dur * at, 0.5)
    place(y, band(noise(0.5), lo=30, hi=200) * env_ad(int(0.5 * SR), 0.01, 0.15) * 1.2, dur * 0.9, 0.6)    # the last shudder
    return fades(y, 0.01, 0.3)


def door_hiss(opening=True):
    """A bus's pneumatic door: a hiss of air, the leaf running, a soft clunk where it stops."""
    y = np.zeros(int(1.1 * SR))
    place(y, air_brake(0.55) * 0.9, 0.0)
    place(y, band(noise(0.45), lo=200, hi=1400) * np.sin(np.pi * np.linspace(0, 1, int(0.45 * SR))) ** 2 * 0.18, 0.08)
    place(y, wood_hit(110 if opening else 95, 0.25) * 0.9, 0.48)
    place(y, click(600, 3000, 0.01) * 0.5, 0.48)
    return y


def relay(on=True):
    """The hazard lights' relay ticking in the dashboard."""
    y = np.zeros(int(0.02 * SR))
    place(y, click(1500, 5000, 0.006) * (0.9 if on else 0.6), 0.0)
    place(y, band(click(400, 1800, 0.008), hi=1800) * 0.4, 0.0)
    return y


def rain(dur, heavy=0.6, seed=0):
    """Rain falling outside: a hiss of countless drops, and single drops close by on hard ground."""
    r = np.random.default_rng(4100 + seed)
    t = secs(dur)
    bed = band(r.standard_normal(len(t)), lo=400, hi=9000) * (0.80 + 0.20 * slow(dur, 0.5)) * 0.22
    bed += band(r.standard_normal(len(t)), lo=120, hi=800) * 0.08
    out = bed * (0.6 + 0.6 * heavy)
    for _ in range(int(dur * (30 + 90 * heavy))):
        d = 0.012
        place(out, band(r.standard_normal(int(d * SR)), lo=1200, hi=8000) * env_ad(int(d * SR), 0.0004, 0.002), r.uniform(0, dur),
              r.uniform(0.10, 0.45))
    return out


def rain_roof(dur, heavy=0.6, seed=1):
    """Rain on the bus's roof, heard from inside: a dull drumming on the steel and a softer hiss on the glass."""
    r = np.random.default_rng(4200 + seed)
    t = secs(dur)
    out = band(r.standard_normal(len(t)), lo=90, hi=1600) * (0.75 + 0.25 * slow(dur, 0.4)) * 0.20 * (0.6 + 0.6 * heavy)
    out += band(r.standard_normal(len(t)), lo=1500, hi=6000) * 0.035
    for _ in range(int(dur * (60 + 140 * heavy))):
        d = 0.02
        f = r.uniform(300, 900)
        tt = secs(d)
        drop = np.sin(TAU * f * tt) * np.exp(-tt * 260) + band(r.standard_normal(len(tt)), lo=400, hi=3000) * np.exp(-tt * 400) * 0.6
        place(out, drop, r.uniform(0, dur), r.uniform(0.05, 0.22))
    return out


def rain_glass(dur, heavy=1.0, seed=2):
    """Rain hammering on a window close by: hard taps on the glass and runs of water."""
    r = np.random.default_rng(4300 + seed)
    out = band(r.standard_normal(int(dur * SR)), lo=700, hi=7000) * 0.10 * heavy
    for _ in range(int(dur * 160 * heavy)):
        d = 0.01
        f = r.uniform(1800, 4200)
        tt = secs(d)
        tap = np.sin(TAU * f * tt) * np.exp(-tt * 650) + band(r.standard_normal(len(tt)), lo=2000, hi=9000) * np.exp(-tt * 900) * 0.5
        place(out, tap, r.uniform(0, dur), r.uniform(0.08, 0.35))
    return out + trickle(dur) * 0.25


def whisper(dur, rate=5.5, seed=0):
    """Two people whispering: breath through moving formants, in syllables, with no words to hear."""
    r = np.random.default_rng(4400 + seed)
    out = np.zeros(int(dur * SR))
    t = r.uniform(0.0, 0.2)
    while t < dur:
        syl = r.uniform(0.07, 0.18)
        lo = r.uniform(900, 1800)
        x = band(r.standard_normal(int(syl * SR)), lo=lo, hi=lo * 2.8) + 0.4 * band(r.standard_normal(int(syl * SR)), lo=3000, hi=7000)
        place(out, x * np.sin(np.pi * np.linspace(0, 1, len(x))) ** 1.4, t, r.uniform(0.3, 1.0))
        t += syl + (r.uniform(0.03, 0.12) if r.uniform() < 0.8 else r.uniform(0.3, 0.6)) / (rate / 5.5)
    return out * 0.35


def snore(dur, period=3.6):
    """A passenger asleep: a soft, low, rattling breath in, a long breath out."""
    out = np.zeros(int(dur * SR))
    t = 0.3
    while t < dur:
        d = 1.1
        tt = secs(d)
        ph = TAU * np.cumsum(np.full(len(tt), 62.0) * (1 + 0.1 * np.sin(TAU * 0.9 * tt))) / SR
        x = band(noise(d) * (0.6 + 0.4 * np.sin(ph)) ** 2, lo=70, hi=900) * np.sin(np.pi * tt / d) ** 2
        place(out, x, t, 0.6)
        place(out, band(noise(1.4), lo=300, hi=2500) * np.sin(np.pi * secs(1.4) / 1.4) ** 2 * 0.15, t + 1.2)
        t += period * rng.uniform(0.9, 1.1)
    return out * 0.5


def keyboard(dur, rate=7.0):
    """Many keyboards in an office: plastic clicks in bursts."""
    out = np.zeros(int(dur * SR))
    t = 0.0
    while t < dur:
        for k in range(int(rng.integers(3, 9))):
            at, g = t + k * rng.uniform(0.07, 0.15), rng.uniform(0.4, 1.0)
            place(out, click(1500, 7000, 0.006) * 0.8, at, g)
            place(out, click(300, 1500, 0.01) * 0.5, at, g)
        t += rng.uniform(0.4, 1.4) / (rate / 7.0)
    return out * 0.5


def beep(f=1000.0, dur=0.12, second=None):
    """A clean electronic beep (and a second, higher tone right after it, for a computer that starts)."""
    t = secs(dur)
    y = np.sin(TAU * f * t) * np.clip(np.minimum(t / 0.004, (dur - t) / 0.02), 0, 1)
    if second:
        y = np.concatenate([y, np.zeros(int(0.03 * SR)), np.sin(TAU * second * t) * np.clip(np.minimum(t / 0.004, (dur - t) / 0.04), 0, 1)])
    return y * 0.25


def rooster():
    """A rooster far off: four syllables, the last long and falling, heard across the yards."""
    parts = [(0.10, 520, 560), (0.10, 600, 640), (0.16, 640, 700), (0.55, 760, 520)]
    out = []
    for d, fa, fb in parts:
        tt = secs(d)
        f = np.linspace(fa, fb, len(tt)) * (1 + 0.015 * np.sin(TAU * 28 * tt))
        ph = TAU * np.cumsum(f) / SR
        v = sum(np.sin(h * ph) / h ** 0.9 for h in range(1, 14))
        v = band(v, lo=500, hi=3200) + 0.3 * band(noise(d), lo=1500, hi=4000)
        out += [v * np.sin(np.pi * np.linspace(0, 1, len(tt))) ** 0.6, np.zeros(int(0.03 * SR))]
    return tail(band(np.concatenate(out), lo=400, hi=2800), 1.4, 0.55) * 0.45


def squeak(dur=0.28, f0=1700.0):
    """A screwdriver turning a tight screw: a short metal squeal that wavers in pitch."""
    t = secs(dur)
    f = f0 * (1 + 0.06 * np.sin(TAU * 17 * t) + 0.1 * t / dur)
    ph = TAU * np.cumsum(f) / SR
    y = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * (0.5 + 0.5 * np.sin(TAU * 31 * t) ** 2)
    return fades(y * np.sin(np.pi * t / dur) ** 0.8, 0.01, 0.04) * 0.10


def buzz(dur, f=120.0):
    """An old street lamp's ballast: a rough hum with the buzz of a loose contact."""
    t = secs(dur)
    y = sum(np.sin(TAU * f * h * t + rng.uniform(0, 6)) / h ** 0.8 for h in range(1, 14))
    y = np.tanh(y * 1.6) * (0.75 + 0.25 * np.sin(TAU * 7.3 * t + 2 * np.sin(TAU * 0.5 * t)))
    return band(y, lo=100, hi=3500) * 0.12


def puddle_step():
    """A foot coming down in a shallow puddle."""
    y = np.zeros(int(0.35 * SR))
    place(y, step_sound() * 0.7, 0.0)
    place(y, band(noise(0.25), lo=500, hi=7000) * env_ad(int(0.25 * SR), 0.004, 0.05) * 0.8, 0.005)
    place(y, bubbles(0.2, 30) * 0.25, 0.03)
    return y


def argue(dur, f0=125.0, seed=0):
    """A man arguing in the rain: short, hard syllables with no words to hear."""
    r = np.random.default_rng(4500 + seed)
    out = np.zeros(int(dur * SR))
    t = 0.0
    while t < dur:
        syl = r.uniform(0.10, 0.22)
        tt = secs(syl)
        f = f0 * r.uniform(1.1, 1.5) * np.linspace(1.08, 0.9, len(tt))
        ph = TAU * np.cumsum(f) / SR
        v = sum(np.sin(h * ph) / h for h in range(1, 16))
        lo = r.uniform(500, 800)
        v = band(v, lo=lo, hi=lo * 3.0)
        place(out, v * np.sin(np.pi * np.linspace(0, 1, len(tt))) ** 0.8, t, r.uniform(0.5, 1.0))
        t += syl + (r.uniform(0.02, 0.10) if r.uniform() < 0.75 else r.uniform(0.25, 0.5))
    return band(out, lo=250, hi=3200) * 0.6


def umbrella_snap():
    """An umbrella blown inside out: the cloth cracks in the gust and the ribs click over."""
    y = np.zeros(int(0.6 * SR))
    place(y, flap(0.3) * 1.2, 0.0)
    for k in range(4):
        place(y, click(900, 5000, 0.008), 0.12 + 0.025 * k, 0.8)
    return y


def leather(dur=0.45, f0=95.0):
    """Leather creaking as it is gripped: a slow stick-slip."""
    return creak(dur, f0) * 0.9 + band(noise(dur), lo=200, hi=1200) * np.sin(np.pi * secs(dur) / dur) ** 2 * 0.05


def clasp():
    """A wallet's snap fastener coming open: a small metal pop."""
    y = np.zeros(int(0.3 * SR))
    place(y, click(1200, 6000, 0.008) * 1.2, 0.0)
    place(y, clink(3900.0)[:int(0.12 * SR)] * 0.25, 0.002)
    return y


def wrapper(dur=0.7):
    """A plastic cracker pack crinkling in the hand."""
    return rustle(dur, 2200, 9500, 420) * 0.8 + plastic(dur) * 0.4


def snap():
    """A cracker broken in two: a dry crack."""
    n = int(0.06 * SR)
    return band(noise(0.06), lo=900, hi=7500) * env_ad(n, 0.0005, 0.006) * 1.2 + band(noise(0.06), lo=200, hi=900) * env_ad(n, 0.001, 0.01) * 0.4


def punch():
    """The conductor's ticket punch: a metal snap through card."""
    y = np.zeros(int(0.2 * SR))
    place(y, click(1500, 7000, 0.006) * 1.3, 0.0)
    place(y, clink(4600.0)[:int(0.06 * SR)] * 0.3, 0.001)
    return y


def wool(dur=0.8):
    """A wool cardigan moving: a soft brushing rustle."""
    return rustle(dur, 400, 3500, 70) * 0.6 + band(noise(dur), lo=300, hi=2500) * np.sin(np.pi * secs(dur) / dur) ** 2 * 0.05


def lapping(dur):
    """Water moving among reeds and lily pads: small slaps and gurgles."""
    out = band(noise(dur), lo=150, hi=900) * (0.3 + 0.7 * slow(dur, 0.6)) * 0.06
    for _ in range(int(dur * 6)):
        place(out, band(bubbles(0.15, 25), lo=300, hi=2500) * 0.5, rng.uniform(0, dur), rng.uniform(0.2, 0.6))
    return out + trickle(dur) * 0.2
