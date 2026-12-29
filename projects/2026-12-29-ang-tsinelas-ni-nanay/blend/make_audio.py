"""Voice, music, background and effects of "Ang Tsinelas ni Nanay" as four files on the film's clock (48 kHz stereo, time 0 = first frame).

  uv run --offline --with numpy python make_audio.py

The voice is Ramon's take as voice/lay_voice.py laid it on the film's clock (assets/audio/vo/narration_film.wav). Everything else is made here
(soundkit.py and the instruments below: numpy only, no samples, no services). Every effect falls on the moment its picture is keyed to: the
shot functions count from the shot's first frame (t0) and from the words of its line (w), and so does this file.

The music is one joke that turns into the end of the story. "Lu-mi-ngon ka" has four notes: G A B C. The tune (HIMIG) plays the first three
again and again, and where the fourth should come there is only a tin can: tok. Every hit of the second half rings one step higher on that can
(TANG: C D E F G A B), and the last one stays in the air. The fourth note comes in shot 34, when she has his face between her hands. In shot 35
the tune stops on its last note but one once more, and the last note opens shot 36.
Silences: before the first throw (S01), after the twist (S20b), after "lumingon" (S28), after "anak" (S34).
"""
import json
import math
import os
import shutil
import subprocess
import sys

import numpy as np

import soundkit as K
import timing as T
from soundkit import SR, TAU, Bus, band, note, ramp, secs

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "..", "assets", "audio")
NARRATION = os.path.join(AUDIO, "vo", "narration_film.wav")
VOICE_OUT = os.path.join(AUDIO, "voice.wav")
FFMPEG = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")
FPS = T.FPS
SHOT = {n: ((a - 1) / FPS, b / FPS) for n, _, a, b in T.shots()}
A_ = lambda n: SHOT["S" + n][0]  # noqa: E731  a shot's first moment: A_("16b")
Z_ = lambda n: SHOT["S" + n][1]  # noqa: E731  and its last
_W = {i: T.words_of(i) for i in range(len(T.LINES))}
w = lambda n, k, end=0: _W[n - 1][k][3 + end]  # noqa: E731  film seconds of word k of line n, as the shots count them

VOICE = -16.0                                                  # the narration's loudness in the mix, LUFS
LOUD = dict(music=-21.0, ambience=-28.0, sfx=-23.0)            # each stem's own loudness before the voice holds it down
UNDER = dict(music=14.0, ambience=18.0, sfx=12.5)              # dB below the voice, 300 to 4000 Hz, while he speaks
UNDER_FULL = dict(music=14.0, ambience=18.0, sfx=12.5)         # the same over the whole band, K-weighted as loudness is measured
CEILING = dict(music=-17.5, ambience=-22.0, sfx=-14.0)         # never louder than this over half a second, dBFS


# --- instruments -----------------------------------------------------------------------------------------------------------------------

def tuba(f, dur=.42, vel=1.0):
    """A friendly tuba: round, a little breath at the start, brighter where it is blown harder."""
    t = secs(dur); u = t / dur; e = np.interp(u, [0, .06, .30, .80, 1], [0, 1, .80, .55, 0])
    ph = TAU * np.cumsum(f * (1 + .012 * np.exp(-t * 30))) / SR
    y = sum(np.sin(h * ph) * e ** (.7 + .22 * h) / h ** .75 for h in range(1, 15))
    return (band(y, lo=40, hi=1500) * .30 + band(K.noise(dur), lo=200, hi=900) * np.exp(-t * 40) * .10) * vel


def klarinet(f, dur=.5, vel=1.0, bend=0.0):
    """A clarinet: the odd partials, a soft tongue, a late vibrato. bend: semitones it slides up from."""
    t = secs(dur); fr = f * 2 ** (-bend / 12 * np.exp(-t * 14)) * (1 + .006 * np.sin(TAU * 5.2 * t) * np.clip((t - .22) / .3, 0, 1)); ph = TAU * np.cumsum(fr) / SR
    e = np.interp(t, [0, .025, max(.03, dur - .06), dur], [0, 1, .85, 0]); y = sum(np.sin(h * ph) * a for h, a in ((1, 1), (2, .06), (3, .52), (4, .05), (5, .26), (6, .06), (7, .15), (9, .08), (11, .04)) if f * h < 9000)
    return (y * e + band(K.noise(dur), lo=1500, hi=5000) * e * .012) * .20 * vel


def trumpeta(f, dur=.3, vel=1.0):
    t = secs(dur); e = np.interp(t, [0, .02, .06, max(.07, dur - .05), dur], [0, 1, .82, .78, 0]); ph = TAU * np.cumsum(f * (1 + .005 * np.sin(TAU * 5.6 * t) * np.clip((t - .15) / .2, 0, 1) - .03 * np.exp(-t * 60))) / SR
    return sum(np.sin(h * ph) * e ** (.6 + .20 * h) * math.exp(-((h * f - 1100) / 1900) ** 2) for h in range(1, 22) if h * f < 11000) * .16 * vel


def latang_trombon(pts, dur, vel=1.0, wah=((0, .25), (.35, 1), (1, .2)), nginig=0.0):
    """A trombone out of a tin can: it says wah. pts: (seconds, Hz) of its pitch; wah: how far the can is off its bell; nginig: vibrato."""
    t = secs(dur); u = t / dur; f = np.interp(t, *zip(*pts)) * (1 + nginig * np.sin(TAU * 5.4 * t) * np.clip((t - .12) / .15, 0, 1)); ph = TAU * np.cumsum(f) / SR; c = 420 + 950 * np.interp(u, *zip(*wah)); e = np.interp(t, [0, .03, max(.04, dur - .07), dur], [0, 1, .8, 0]); m = float(np.mean(f)); y = np.zeros(len(t))
    for h in range(1, int(4200 / m) + 1): y += np.sin(h * ph) / np.sqrt(1 + ((h * f - c) / 260) ** 2) / h ** .25
    return band(y * e, lo=170, hi=4200) * .22 * vel + band(np.tanh(y * 1.5) * e, lo=1500, hi=2600) * .05 * vel


def pitsikato(f, vel=1.0):
    """Strings plucked with a finger."""
    y = K.pluck(f, .55, .34, .985) + .7 * K.pluck(f * 1.004, .55, .30, .984); t = secs(.55); return y[:len(t)] * np.exp(-t * 5.5) * .8 * vel


def tremolo(names, dur, attack=.8, release=.3, rate=13.0):
    return K.bowed([note(n) for n in names], dur, attack, release) * (.55 + .45 * np.sin(TAU * rate * secs(dur)) ** 2)


def lata(vel=1.0, f=395.0):
    """The tin can as a drum: hollow, short, a little dented. Tok."""
    t = secs(.16); return (sum(a * np.sin(TAU * f * m * t + m) * np.exp(-t * d) for m, a, d in ((1, 1.0, 34), (2.32, .75, 42), (3.61, .5, 55), (5.3, .30, 70), (7.9, .16, 95))) * np.minimum(1, t / .0008) * .55 + band(K.noise(.16), lo=1200, hi=6500) * np.exp(-t * 190) * .5) * vel


def tang(f, dur=2.6, vel=1.0, tagal=1.0):
    """The can, hit as it wants to be hit: a clean note that rings on. Two close partials beat slowly. tagal: how much longer it rings."""
    t = secs(dur); y = sum(a * np.sin(TAU * f * m * t + p) * np.exp(-t * d / tagal) for m, a, d, p in ((1, 1.0, 1.7, 0), (1.004, .55, 1.6, 1), (2.0, .42, 2.6, 2), (2.98, .40, 3.6, .5), (4.17, .28, 5.5, 1.4), (5.43, .22, 8, 2.2), (7.9, .16, 13, .3), (11.2, .10, 21, 1.1)) if f * m < 15000)
    y *= np.minimum(1, t / .0010); K.place(y, band(K.noise(.05), lo=900, hi=8500) * K.env_ad(int(.05 * SR), .0008, .008), 0, 1.1); K.place(y, K.wood_hit(210, .12), 0, .5); return K.fades(y, 0, .4) * .42 * vel


def tambol(vel=1.0, f=62.0):
    """The band's bass drum."""
    return (K.drum(f, .55, 1.0) + np.pad(band(K.noise(.05), lo=250, hi=2200) * K.env_ad(int(.05 * SR), .001, .010) * .7, (0, int(.55 * SR) - int(.05 * SR)))) * vel


def redoble(vel=1.0):
    """One stroke on the band's snare drum."""
    t = secs(.13); return (band(K.noise(.13), lo=1300, hi=8000) * np.exp(-t * 34) * .55 + np.sin(TAU * 196 * t) * np.exp(-t * 42) * .55) * np.minimum(1, t / .0008) * .7 * vel


def simbal(dur=1.6, vel=1.0):
    t = secs(dur); return (band(K.noise(dur), lo=2600, hi=12500) * np.exp(-t * 3.0) + band(K.noise(dur), lo=500, hi=2600) * np.exp(-t * 8) * .5) * np.minimum(1, t / .003) * .22 * vel


def sipol(pts, dur, vel=1.0):
    """Somebody whistles: (seconds, Hz) of the pitch, one breath."""
    t = secs(dur); f = np.interp(t, *zip(*pts)) * (1 + .009 * np.sin(TAU * 5.3 * t) * np.clip((t - .25) / .3, 0, 1)); return K.fades(np.sin(TAU * np.cumsum(f) / SR) + band(K.noise(dur), lo=1100, hi=5200) * .05, .04, .12) * .30 * vel


# --- people without words ---------------------------------------------------------------------------------------------------------------

PATINIG = dict(a=((780, 170, 1.0), (1280, 190, .62), (2650, 260, .22), (3600, 320, .10)), e=((520, 130, 1.0), (1850, 200, .50), (2600, 260, .25), (3650, 320, .10)), i=((310, 100, 1.0), (2250, 210, .40), (3000, 280, .25), (3700, 320, .10)), o=((500, 130, 1.0), (900, 150, .55), (2500, 260, .10), (3400, 320, .05)))


def boses(f0, dur, vowel="a", env=None, breath=.16, tilt=.9, seed=0):
    """A voice on one vowel: the partials of f0 (Hz or (seconds, Hz) points) and its breath, both through the mouth's resonances."""
    r = np.random.default_rng(seed); t = secs(dur); n = len(t); f = np.full(n, float(f0)) if np.isscalar(f0) else np.interp(t, *zip(*f0)); f = f * (1 + .010 * np.interp(t, np.linspace(0, dur, 12), r.normal(0, 1, 12))); ph = TAU * np.cumsum(f) / SR; m = f.mean(); F = PATINIG[vowel]
    bibig = lambda q: sum(g / np.sqrt(1 + ((q - c) / (b / 2)) ** 2) for c, b, g in F)  # noqa: E731
    y = sum(np.sin(h * ph + r.uniform(0, 6)) * bibig(h * m) / h ** tilt for h in range(1, int(5200 / m) + 1)); q = np.fft.rfftfreq(n, 1 / SR); hh = np.fft.irfft(np.fft.rfft(r.standard_normal(n)) * bibig(q) * (q > 200), n)
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** .7 if env is None else np.interp(t, *zip(*env)); return (y * .55 + hh * breath * 3) * e


def halakhak(dur, f0=230.0, vowel="a", rate=5.0, seed=0):
    """Somebody laughs for dur seconds: ha-ha-ha in bouts, each a little lower and softer, a breath in between."""
    r = np.random.default_rng(seed); out = np.zeros(int((dur + .4) * SR)); t = r.uniform(0, .12)
    while t < dur - .1:
        k = int(r.integers(4, 9)); top = f0 * r.uniform(1.0, 1.25); v = r.uniform(.75, 1.0)
        for i in range(k):
            if t > dur: break
            d = r.uniform(.085, .120); fa = top * (1 - .045 * i) * r.uniform(.97, 1.03); g = v * (1 - .085 * i)
            K.place(out, boses(fa, .045, vowel, [(0, 0), (.02, 1), (.045, .6)], breath=.55, seed=int(r.integers(1e6))) * .16, t - .040, g); K.place(out, boses([(0, fa * 1.10), (d, fa * .88)], d, vowel, breath=.16, seed=int(r.integers(1e6))), t, g); t += 1 / rate * r.uniform(.90, 1.10)
        if t < dur - .35: K.place(out, boses(180, .26, vowel, [(0, 0), (.18, 1), (.26, 0)], breath=.5, seed=int(r.integers(1e6))) * .10, t + .03, v)
        t += r.uniform(.28, .50)
    return K.fades(out, .01, .12)


TAO = ((170, "a", 4.7), (205, "o", 4.9), (150, "a", 4.4), (330, "a", 5.3), (375, "i", 5.7), (480, "i", 6.0), (240, "a", 5.0), (300, "e", 5.2), (190, "e", 4.8), (420, "a", 5.6), (260, "o", 5.1), (350, "e", 5.5))


def tawanan(bus, t, dur, gain=1.0, n=8, seed=0, spread=.8, starts=.35):
    """A street full of people who laugh."""
    r = np.random.default_rng(seed)
    for i in range(n):
        f, v, q = TAO[(i + seed) % len(TAO)]; a = r.uniform(0, starts); x = halakhak(max(.5, dur - a), f * r.uniform(.94, 1.06), v, q, seed * 100 + i); bus.add(K.tail(x, .55, .22, .5, seed=i % 5), t + a, gain * r.uniform(.45, 1.0) / math.sqrt(n), spread * (2 * (i + .5) / n - 1))


def gulat(bus, t, gain=1.0, n=6, seed=0):
    """Everybody draws in air at once."""
    r = np.random.default_rng(seed)
    for i in range(n): d = r.uniform(.24, .34); bus.add(boses(r.uniform(180, 380), d, "a" if i % 2 else "e", [(0, 0), (.05, .5), (d * .7, 1), (d, 0)], breath=.9, tilt=2.4, seed=seed * 50 + i), t + r.uniform(0, .07), gain * .42 / math.sqrt(n), .7 * (2 * i / max(1, n - 1) - 1))


def sigaw(bus, t, gain=1.0, n=7, vowel="e", dur=.35, seed=0, spread=.7, taas=1.0):
    """A short shout of many, on one vowel. taas: 1.6 for children only."""
    r = np.random.default_rng(seed)
    for i in range(n): f = TAO[(i * 5 + seed) % len(TAO)][0] * r.uniform(1.0, 1.25); f = f * taas if taas == 1 else r.uniform(330, 470); d = dur * r.uniform(.85, 1.15); bus.add(K.tail(boses([(0, f * .92), (d * .3, f * 1.12), (d, f * .86)], d, vowel, breath=.2, seed=seed * 70 + i), .6, .2, .5), t + r.uniform(0, .05), gain * .55 / math.sqrt(n), spread * (2 * i / max(1, n - 1) - 1))


def hinga(dur, into=True):
    """One breath in, or out."""
    u = secs(dur) / dur
    return band(K.noise(dur), lo=700, hi=3800) * np.interp(u, [0, .55, .85, 1], [0, 1, .6, 0]) * .34 if into else band(K.noise(dur), lo=350, hi=2300) * np.interp(u, [0, .12, 1], [0, 1, 0]) ** 1.5 * .34


def hilik(vel=1.0):
    """A boy who pretends to snore: far too much of it, and a whistle on the way out."""
    y = np.zeros(int(1.25 * SR)); t = secs(.60); ph = TAU * np.cumsum(96 * (1 + .18 * np.sin(np.pi * t / .6))) / SR; K.place(y, band((np.maximum(0, np.sin(ph)) ** 3 - .2 + K.noise(.60) * .16), lo=140, hi=2100) * np.sin(np.pi * t / .60) ** .8 * .9, 0); t = secs(.55); f = np.interp(t, [0, .1, .55], [900, 1250, 700]); K.place(y, (np.sin(TAU * np.cumsum(f) / SR) * .28 + band(K.noise(.55), lo=600, hi=3000) * .25) * np.sin(np.pi * t / .55) ** 1.3 * .5, .64); return y * vel


def lala(f, dur=.30, seed=0):
    """A boy sings la, and is sure that he does it well."""
    return boses([(0, f * .93), (.06, f * 1.01), (dur, f * .985)], dur, "a", [(0, 0), (.035, 1), (dur * .7, .8), (dur, 0)], breath=.10, seed=seed) * .8


# --- things ------------------------------------------------------------------------------------------------------------------------------

def whup(vel=1.0, bagal=1.0, f=430.0):
    """One turn of the slipper in the air: the sole chops it. bagal: how much slower than life."""
    d = .15 * bagal; t = secs(d); u = t / d; e = np.sin(np.pi * u ** .72) ** 2; k = bagal ** -.42; ph = TAU * np.cumsum(f * k * (1.25 - .75 * u)) / SR
    return (band(K.noise(d), lo=f * k * .55, hi=min(9000, f * k * 5.5)) * e * 1.25 + np.sin(ph * .5) * e * .50 + np.sin(ph) * e * .22) * .75 * vel


def lipad(bus, a, b, n, gain=1.0, p0=-.6, p1=.3, crescendo=(.45, 1.0), f=430.0):
    """n turns of a slipper that flies from a to b."""
    for i in range(n): q = (i + .3) / n; bus.add(whup(1.0, 1.0, f * (1 + .10 * q)), a + (b - a) * q - .02, gain * (crescendo[0] + (crescendo[1] - crescendo[0]) * q), p0 + (p1 - p0) * q)


def sampal(vel=1.0):
    """A rubber sole on a road."""
    return np.pad(K.slipper(), (0, int(.05 * SR))) * 1.5 * vel + np.pad(K.knock(310, .06), (0, int(.13 * SR) - int(.06 * SR)))[:int(.08 * SR) + int(.05 * SR)] * .5 * vel


def kaluskos(dur=.5, vel=1.0):
    """Something in the leaves."""
    return (K.rustle(dur, 1400, 7600, 260) * 1.2 + band(K.noise(dur), lo=1300, hi=7000) * np.sin(np.pi * secs(dur) / dur) ** 2 * .30) * vel


def takip(k=0, vel=1.0):
    """A ladle on tin: the partials of a thin steel plate that lies on wood, so it dies quickly."""
    r = np.random.default_rng(8100 + k % 4); t = secs(.42); f0 = 640.0 * (1 + .03 * (k % 4 - 1.5)); y = sum(a * np.sin(TAU * f0 * m * t + r.uniform(0, 6)) * np.exp(-t * q) for m, a, q in ((1, .8, 9), (1.73, 1.0, 11), (2.33, .8, 13), (3.07, .9, 15), (4.11, .7, 19), (5.42, .5, 26), (7.3, .35, 34), (9.6, .2, 45))) * np.minimum(1, t / .0012) * .35
    K.place(y, K.click(1800, 8000, .006), 0, .8); K.place(y, K.knock(420, .05), 0, .4); return y * vel


def tela(dur=.5, hi=5200):
    """Cloth in motion."""
    return band(K.noise(dur), lo=250, hi=hi) * np.sin(np.pi * secs(dur) / dur) ** 1.4 * .28 + K.rustle(dur, 900, 5200, 60) * .25


def basang_tela():
    """A wet sheet that falls: a slap, then water."""
    y = np.zeros(int(.6 * SR)); K.place(y, band(K.noise(.22), lo=90, hi=1700) * K.env_ad(int(.22 * SR), .004, .045) * 1.8, 0); K.place(y, band(K.noise(.16), lo=1500, hi=7000) * K.env_ad(int(.16 * SR), .003, .035) * .6, .01); K.place(y, K.bubbles(.35, 22) * .3, .10); return y


def niyog(vel=1.0):
    """TOK: a coconut meets something harder than a head."""
    y = np.zeros(int(.5 * SR)); K.place(y, K.wood_hit(172, .34) * 1.5, 0); K.place(y, K.knock(560, .10) * 1.5, 0); K.place(y, K.knock(1130, .05), .001, .7); return y * vel


def gulong(dur, vel=1.0, f=95.0):
    """Something round and heavy rolls away over the ground."""
    t = secs(dur); e = np.interp(t / dur, [0, .06, .45, 1], [0, 1, .55, 0]); r_ = 9.0 * (1 - .55 * t / dur); ph = TAU * np.cumsum(r_) / SR; return (band(K.noise(dur), lo=f * .6, hi=f * 5) * (.45 + .55 * np.maximum(0, np.sin(ph)) ** 2) * 1.3 + band(K.noise(dur), lo=900, hi=3800) * (.3 + .7 * np.maximum(0, np.sin(ph + 1)) ** 3) * .16) * e * vel


def kuryente(dur, density=16.0, seed=0, lapit=(1.0, 1.0)):
    """A broken wire: hum, spit, crackle. lapit: how near at its start and its end."""
    r = np.random.default_rng(700 + seed); y = np.zeros(int(dur * SR)); t = 0.0
    while t < dur:
        d = r.uniform(.006, .055); x = band(r.standard_normal(int(d * SR) + 8), lo=1400, hi=9500) * np.exp(-secs(d + 8 / SR)[:int(d * SR) + 8] * r.uniform(30, 160)); K.place(y, x, t, r.uniform(.3, 1.0)); K.place(y, band(K.buzz(max(.03, d), 120), hi=2600) * 2.2, t, r.uniform(.4, 1.0)); t += r.exponential(1 / density)
    return K.fades(y * np.linspace(*lapit, len(y)), .005, .03) * .9


def klak(vel=1.0):
    """The big lever on the post falls: iron on iron, and the box answers."""
    y = np.zeros(int(.7 * SR)); K.place(y, K.wood_hit(128, .30) * 1.4, 0); K.place(y, band(K.noise(.05), lo=700, hi=7500) * K.env_ad(int(.05 * SR), .0006, .009) * 1.8, 0); K.place(y, K.clink(1340)[:int(.30 * SR)] * np.linspace(1, 0, int(.30 * SR)) * .7, .001); K.place(y, K.clink(2090)[:int(.20 * SR)] * np.linspace(1, 0, int(.20 * SR)) * .4, .03); K.place(y, K.knock(480, .08), .045, .6); return y * vel


def patay_ilaw(f, vel=1.0):
    """A lamp dies: its hum slides down and is gone."""
    t = secs(.62); g = f * (1 - .16 * np.clip(t / .5, 0, 1) ** 1.5); ph = TAU * np.cumsum(g) / SR; return ((np.sin(ph) + .35 * np.sin(2 * ph) + .18 * np.sin(3.01 * ph)) * np.exp(-t * 5.2) * np.minimum(1, t / .002) * .36 + np.pad(K.click(1600, 6500, .008), (0, len(t) - int(.008 * SR))) * .8) * vel


def tahol():
    """One small bark of a very patient dog."""
    y = np.zeros(int(.30 * SR)); K.place(y, boses([(0, 330), (.03, 560), (.12, 300)], .12, "a", [(0, 0), (.012, 1), (.07, .7), (.12, 0)], breath=.5, tilt=.5, seed=3) * 1.3, 0); K.place(y, band(K.noise(.05), lo=800, hi=4200) * K.env_ad(int(.05 * SR), .003, .012), 0, .5); return K.tail(y, .5, .18, .3)


def gansa(dur=.17):
    """A goose, until it has its beak full."""
    t = secs(dur); f = np.interp(t, [0, .04, dur], [430, 560, 500]); ph = TAU * np.cumsum(f) / SR; y = sum(np.sin(h * ph) / np.sqrt(1 + ((h * f - 1250) / 420) ** 2) for h in range(1, 12)); return band(y, lo=350, hi=5000) * np.minimum(1, t / .012) * np.clip((dur - t) / .01, 0, 1) * .32


def maleta_gulong(dur, vel=1.0):
    """Two small wheels on a rough road."""
    y = band(K.noise(dur), lo=130, hi=1500) * (.45 + .55 * K.slow(dur, 11)) * .55 + band(K.noise(dur), lo=1500, hi=5200) * (.2 + .8 * K.slow(dur, 17)) ** 2 * .22
    for _ in range(int(dur * 26)): K.place(y, K.click(350, 2600, .010), K.rng.uniform(0, max(.01, dur - .02)), K.rng.uniform(.2, .9))
    return y * vel


def makina(dur, near=None):
    """A tricycle that waits with its engine running: put, put, put."""
    t = secs(dur); ph = TAU * np.cumsum(9.2 * (1 + .05 * K.slow(dur, 1.5))) / SR; return K.tricycle(dur, near) * (.30 + .70 * np.maximum(0, np.sin(ph)) ** 1.5) * 1.5


def tisa(dur, vel=1.0):
    """Chalk on a rough wall."""
    t = secs(dur); x = band(K.noise(dur), lo=1100, hi=7200) * (.55 + .45 * np.sin(TAU * 31 * t + 2 * np.sin(TAU * 4.3 * t))) + band(K.noise(dur), lo=260, hi=800) * .30; y = K.fades(x * .30, .008, min(.04, dur / 2)); K.place(y, K.knock(980, .04), 0, .6); return y * vel


def yapak(kind="lupa", vel=1.0):
    """One step: a slipper, a bare foot, or shoes on the road."""
    if kind == "tsinelas": return K.slipper() * vel
    if kind == "paa": return (band(K.noise(.09), lo=70, hi=430) * K.env_ad(int(.09 * SR), .004, .020) * 1.5 + band(K.noise(.09), lo=900, hi=3000) * K.env_ad(int(.09 * SR), .004, .010) * .18) * vel
    return (band(K.noise(.10), lo=80, hi=520) * K.env_ad(int(.10 * SR), .003, .024) * 1.5 + band(K.noise(.10), lo=1200, hi=5200) * K.env_ad(int(.10 * SR), .006, .022) * .30) * vel


def mj_inv(s):
    """When a minimum-jerk move has gone the share s of its way."""
    u = np.linspace(0, 1, 2001); return np.interp(s, 10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5, u)


# --- the tune ----------------------------------------------------------------------------------------------------------------------------
# (beat, note, length): eight bars of two beats. Three times it runs up G A B, and three times there is only the can (TOK) where C should be.
HIMIG = ((0, "G4", .5), (.5, "A4", .5), (1, "B4", .5), (2, "E5", .5), (2.5, "D5", .25), (2.75, "E5", .25), (3, "G5", .5), (3.5, "E5", .5),
         (4, "G4", .5), (4.5, "A4", .5), (5, "B4", .5), (6, "F5", .5), (6.5, "E5", .25), (6.75, "F5", .25), (7, "D5", 1),
         (8, "A4", .5), (8.5, "C5", .5), (9, "F5", .5), (9.5, "A5", .5), (10, "G5", .5), (10.5, "E5", .5), (11, "D5", .5), (11.5, "E5", .5),
         (12, "F5", .5), (12.5, "D5", .5), (13, "B4", .5), (13.5, "D5", .5), (14, "G4", .5), (14.5, "A4", .5), (15, "B4", .5))
TOK = (1.5, 5.5, 15.5)
AKORDE = ("G7", "C", "G7", "G7", "F", "C", "G7", "G7")                                 # one for each bar
TUNOG = dict(C=("C3", "G3", "E4", "G4", "C5"), G7=("G2", "D3", "B3", "F4", "G4"), F=("F2", "C3", "A3", "C4", "F4"), Am=("A2", "E3", "C4", "E4", "A4"), Dm=("D3", "A3", "D4", "F4", "A4"), G=("G2", "D3", "B3", "D4", "G4"), Em=("E3", "B3", "E4", "G4", "B4"))
IBABA = {"G4": "D4", "A4": "F4", "B4": "G4", "C5": "A4", "D5": "B4", "E5": "C5", "F5": "D5", "G5": "E5", "A5": "F5"}      # the second trumpet


def tono(n, up=0): return note(n) * 2 ** up


def himig(bus, t, beat, a=0, b=16, gain=.5, voice="gitara", up=0, pan=0.0, tok=0.0, skip=()):
    """The tune's beats a to b, from t on; tok: how loud the can says its word."""
    for q, n, d in HIMIG:
        if a <= q < b and q not in skip:
            f = tono(n, up); dur = d * beat; at = t + (q - a) * beat
            x = (K.nylon(f, max(1.0, dur * 2.2), .95) if voice == "gitara" else klarinet(f, dur * .90) if voice == "klarinet" else trumpeta(f, max(.09, dur * .82)) if voice == "trumpeta" else pitsikato(f) if voice == "pitsikato" else K.music_box(f, 2.2, .9) if voice == "kahon" else tuba(f, min(.5, dur * .9)))
            bus.add(x, at, gain, pan)
    for q in TOK:
        if tok and a <= q < b and q not in skip: bus.add(lata(1.0), t + (q - a) * beat, tok, .1)


def saliw(bus, t, beat, a=0, b=16, gain=.3, can=.0, bass=.5):
    """What goes under it: a bass on the beat, a short strum behind it, and the can that keeps the time."""
    for q in range(int(a), int(b)):
        ch = TUNOG[AKORDE[(q // 2) % 8]]; at = t + (q - a) * beat; f = note(ch[0] if q % 2 == 0 else ch[1]); bus.add(K.nylon(f, .8, .9), at, gain, -.1)
        if bass: bus.add(K.bass(f / (2 if f > 100 else 1), min(.5, beat)), at, gain * bass * 2.0)
        for j, n in enumerate(ch[2:]): bus.add(K.nylon(note(n) * 2, .26, .75), at + .5 * beat + .008 * j, gain * .60, .3)
        if can: bus.add(lata(.55, 520), at + .5 * beat, can, .35); bus.add(K.kick(.7), at, can * .6); bus.add(lata(.35, 620), at + .75 * beat, can * (.7 if q % 2 else 0), .35)


def banda(bus, t, beat, a=0, b=16, gain=1.0, drums=1.0):
    """The town's brass band: trumpets in two parts, a clarinet on top, a tuba that counts, drums."""
    himig(bus, t, beat, a, b, .55 * gain, "trumpeta", 0, -.25)
    for q, n, d in HIMIG:
        if a <= q < b: bus.add(trumpeta(note(IBABA[n]), max(.09, d * beat * .8)), t + (q - a) * beat + .008, .36 * gain, .25); bus.add(klarinet(note(n) * 2, d * beat * .85), t + (q - a) * beat, .22 * gain, .5)
    for q in range(int(a), int(b)):
        ch = TUNOG[AKORDE[(q // 2) % 8]]; at = t + (q - a) * beat; f = note(ch[0] if q % 2 == 0 else ch[1]); bus.add(tuba(f / (2 if f > 90 else 1), min(.36, beat * .8)), at, .62 * gain)
        for n in ch[2:4]: bus.add(trumpeta(note(n), .10), at + .5 * beat, .16 * gain, .1)
        if drums:
            bus.add(tambol(.9), at, .42 * drums * gain); bus.add(redoble(.8), at + .5 * beat, .42 * drums * gain, .15); q % 2 and [bus.add(redoble(.5), at + (.5 + .125 * i) * beat, .30 * drums * gain, .15) for i in (1, 2, 3)]; q % 4 == 0 and bus.add(simbal(1.0, .8), at, .24 * drums * gain, -.3)
    for q in TOK:
        if a <= q < b: bus.add(lata(1.0), t + (q - a) * beat, .55 * gain, .1)


def tugtog(bus, t, names, gain=.3, gap=.014, ring=2.0):
    """One chord, strummed."""
    for j, n in enumerate(names): bus.add(K.nylon(note(n), ring, .85), t + gap * j, gain, -.3 + .6 * j / max(1, len(names) - 1))


def malayo(bus, N, src, hi=1500, room=.4, gain=1.0, length=1.8, seed=0):
    """src as one hears it from two streets away."""
    bus.mix(Bus_of(*(K.reverb(band(x, lo=90, hi=hi), length, room, seed=seed + i) for i, x in enumerate((src.l, src.r)))), gain); return bus


def Bus_of(l, r): b = Bus(1); b.l, b.r = l, r; return b


def wah_wah(bus, t, gain=.6, step=.27, last=.62, n=4):
    """A sad trombone: wah, wah, wah, waaah."""
    names = ("Eb4", "D4", "Db4", "C4")[4 - n:]
    for i, q in enumerate(names):
        f = note(q); end = i == n - 1; d = last if end else step * .88; bus.add(latang_trombon([(0, f * .94), (.05, f), (d * .7, f), (d, f * (.90 if end else .97))], d, 1.0, ((0, .15), (.35, 1), (1, .10)) if not end else ((0, .15), (.2, 1), (.45, .5), (.7, .9), (1, .1)), .018 if end else 0), t + i * step, gain, .1)


def score(N, L):
    """The music, in the shots' order."""
    M = Bus(N)
    # S01 nothing at all; then the can says it once, and the guitar runs up to the first cut
    [M.add(pitsikato(note(n)), 2.86 + .135 * i, .42, -.2 + .2 * i) for i, n in enumerate(("G4", "A4", "B4"))]; M.add(lata(1.0), 3.27, .5); M.add(latang_trombon([(0, 300), (.05, 392), (.16, 392), (.19, 523), (.42, 494), (.50, 440)], .50, 1.0, ((0, .3), (.2, 1), (.36, .2), (.55, 1), (1, .3))), 2.47, .62, -.3)
    # S02 and S03 the tune: a small guitar and a tin can; its missing note is the pop of S03
    t0 = A_("02"); beat = (A_("03") - t0) / 12; himig(M, t0, beat, 0, 12, .50, tok=.62); saliw(M, t0, beat, 0, 12, .20, .30)
    t0 = A_("03"); beat = (A_("04") - t0) / 8; himig(M, t0, beat, 8, 16, .48, tok=.62); saliw(M, t0, beat, 8, 15, .20, .30); himig(M, t0, beat, 8, 16, .16, "klarinet", 1, .3)
    # S04 a court: two low strings with every blow; they run; one last word of the can
    hit = [A_("04") + .16 + .36 * i for i in range(3)]; [M.add(pitsikato(note(n)), h, .55) for h in hit for n in ("G2", "D3")]; an, wala, balik = w(4, 4) - .52, w(4, 4) - .12, w(4, 6) - .10
    M.add(tremolo(("G2", "Db3"), wala - an + .05, .2, .05, 11), an, .30); [M.add(pitsikato(note(n)), wala + .045 * i, .34, -.5 + .12 * i) for i, n in enumerate(("G5", "F5", "E5", "D5", "C5", "B4", "A4", "G4"))]; [M.add(pitsikato(note("D5")), balik + .32 + .36 * i, .26, .2) for i in range(2)]; M.add(lata(1.1), w(4, 6, 1) + .10, .75); M.add(pitsikato(note("G3")), w(4, 6, 1) + .10, .45)
    # S05 on tiptoe
    t = A_("05"); [M.add(pitsikato(note(n)), t + .10 + .29 * i, .36 if i % 2 == 0 else .26, -.25 + .5 * (i % 2)) for i, n in enumerate(("C4", "E4", "Eb4", "E4", "C4", "Gb3", "G3", "Ab3"))]; M.add(K.bell(note("G5"), 1.0, .8), w(5, 0) + .05, .30); M.add(klarinet(note("Ab3"), .34), w(5, 4) + .30, .26, -.3); M.add(klarinet(note("G3"), .34), w(5, 4) + .66, .26, -.3)
    # S06 and S11 the shout: the same dark chord both times
    for s, g in (("06", 1.0), ("11", .8)): t, d = A_(s), Z_(s) - A_(s); M.add(tremolo(("G2", "D3", "Ab3"), d, .35, .04, 11), t, .42 * g); M.add(tremolo(("Eb5", "Ab5"), d - .3, .8, .04, 14), t + .3, .12 * g); M.add(K.drum(52, .7, .9), t + .16, .5 * g)
    # S07 la, la, and then a sad trombone out of a tin can
    wah_wah(M, w(7, 4) + .16, .75); tugtog(M, A_("07") + .10, TUNOG["C"], .16, .02, 1.0)
    # S08 the hammock: the tune, as lazy as it gets; the shout breaks it off; S09 G, A, B, and the coconut
    t0 = A_("08") + .10; himig(M, t0, .44, 0, 4, .42, tok=.45); saliw(M, t0, .44, 0, 4, .17, 0, .5); t = w(8, 3) - .06; M.add(tremolo(("G2", "Ab3"), .95, .1, .3, 11), t, .30); M.add(pitsikato(note("Gb4")), w(8, 5) + .05, .25)
    t, tok = w(9, 0), w(9, 5, 1) + .24; [M.add(K.nylon(note(n), 1.6, .9), q, .50, p) for n, q, p in (("G4", t + .10, -.3), ("A4", t + .78, 0), ("B4", t + 1.46, .3))]; M.add(K.bowed([note("G5"), note("D6")], tok - t - .05, 1.3, .05), t, .055); wah_wah(M, w(9, 7, 1) - .02, .62, .24, .55, 2)
    # S10 the guitar under water
    lubog = Bus(N); t0 = A_("10"); himig(lubog, t0 + .05, .41, 0, 6, .62, tok=.7); saliw(lubog, t0 + .05, .41, 0, 6, .28, .2); ug = 1 + .22 * np.sin(TAU * 5.3 * np.arange(N) / SR) * np.sin(TAU * 1.3 * np.arange(N) / SR); lubog.l, lubog.r = (K.reverb(band(x, lo=120, hi=950), 1.4, .35, seed=3 + i) * ug for i, x in enumerate((lubog.l, lubog.r))); M.mix(lubog, 1.5); M.add(K.bell(note("B5"), 1.0, .8), A_("10") + .22, .26)
    # S12 each lamp is one note, lower and lower; S13 one low word
    [M.add(K.epiano(note(n), 1.6, .8), q, .42, p) for n, q, p in ILAW_12]; M.add(K.bowed([note("D3"), note("A2")], 2.0, .8, .4), 38.0, .16); M.add(latang_trombon([(0, 128), (.06, 139), (.35, 139), (.55, 117)], .58, 1.0), w(13, 2, 1) + .02, .50)
    # S14 all of it, and it stops with its nose in the air
    t0 = A_("14"); beat = (Z_("14") - t0) / 9.6; himig(M, t0, beat, 6, 16, .48, tok=0); himig(M, t0, beat, 6, 16, .24, "klarinet", 1, .3); himig(M, t0, beat, 6, 16, .22, "trumpeta", 0, -.3); saliw(M, t0, beat, 6, 15, .22, .34, .8)
    # S15 slower, one guitar
    t0 = A_("15") + .05; beat = (Z_("15") - t0) / 6.4; himig(M, t0, beat, 0, 6, .44, skip=(5.5,)); [M.add(K.nylon(note(n), 1.8, .7), t0 + q * beat, .20, -.2) for q, n in ((0, "G2"), (1, "D3"), (2, "C3"), (3, "G3"), (4, "G2"), (5, "D3"))]
    # S16 a brass band two streets away, and it breaks off when she says one word
    far = Bus(N); t0 = A_("16"); beat = (A_("17") + .12 - t0) / 12; banda(far, t0, beat, 0, 12, 1.0); f = note("G4"); far.add(latang_trombon([(0, f), (.12, f * .9), (.42, f * .52)], .44, 1.0, ((0, 1), (1, .1))), A_("17") + .12, .8, -.3); far.add(tuba(note("F2"), .30), A_("17") + .16, .7, .3); far.add(redoble(.8), A_("17") + .34, .5); malayo(M, N, far, 3200, .30, 1.0)
    # S17 somebody whistles two notes; a low string waits
    x = sipol([(0, note("G5") * .97), (.06, note("G5")), (.34, note("G5")), (.40, note("D6")), (1.1, note("D6")), (1.2, note("D6") * .97)], 1.2); M.add(K.tail(x, 2.2, .5, 1.4), A_("17") + .92, .42, .4); M.add(tremolo(("E2", "B2"), Z_("17") - A_("17") - 1.2, 1.6, .05, 9), A_("17") + 1.2, .30); [M.add(K.drum(48, .5, .8), A_("17") + q, .34 + .06 * i) for i, q in enumerate((1.75, 2.35, 2.95))]
    # S18 only the slipper; then light
    ta = TANG_18; M.add(K.pad([note(n) for n in ("C4", "G4", "D5", "E5")], Z_("18") - ta - .05, .5, .4), ta + .10, .34); [M.add(K.bell(note(n), 1.6, .7), w(18, 4) + .05 * i, .16, -.4 + .2 * i) for i, n in enumerate(("G5", "C6", "E6", "G6"))]; M.add(K.low_tone([note("C2"), note("G2")], .95, .3, .3), 62.60, .55)
    # S19 the band again; in S20 the fiesta sinks away
    far = Bus(N); t0 = A_("19") + .15; banda(far, t0, .46, 6, 16, .9, .8); banda(far, t0 + 10 * .46, .46, 0, 7, .8, .7); lay = Bus(N); malayo(lay, N, far, 2400, .35, .75, seed=5); lub = Bus(N); malayo(lub, N, far, 420, .5, 1.1, 2.4, 7); g = np.interp(np.arange(N) / SR, [A_("20") - .1, A_("20") + 2.6], [1, 0]); lay.scale(g); lub.scale((1 - g) * np.interp(np.arange(N) / SR, [A_("20b") + .1, A_("20b") + 1.25], [1, 0])); M.mix(lay); M.mix(lub); M.add(pitsikato(note("E5")), 68.79, .34, -.2)
    # S21 to S24 the same story again, and now something drives it: one chord for each hit, higher and higher
    hits = [("21", "G", TAMA["21"]), ("22", "Am", TAMA["22"]), ("23", "F", TAMA["23b"]), ("24", "C", TAMA["24b"])]; b8 = .195; t = A_("21"); k = 0
    while t < A_("24e") - .05:
        ch = "G" if t < A_("22") else "Am" if t < A_("23") else "Dm" if t < A_("23b") else "F" if t < A_("24") else "C" if t < A_("24c") else "F" if t < A_("24d") else "G"; u = (t - A_("21")) / (A_("24e") - A_("21")); c = TUNOG[ch]; M.add(band(K.bowed([note(c[0]), note(c[1]), note(c[2])], .17, .008, .06), hi=2600), t, (.40 if k % 4 == 0 else .24) * (.55 + .6 * u), -.2); k % 2 == 0 and M.add(K.nylon(note(c[(k // 2) % 3 + 2]) * (2 if u > .45 else 1), .5, .9), t, .20 + .12 * u, .3); k % 4 == 0 and M.add(K.drum(58, .4, .8), t, .30 + .30 * u); k % 4 == 2 and M.add(lata(.8, 420), t, .22 + .20 * u, .3); t += b8; k += 1
    for s, ch, q in hits: tugtog(M, q, TUNOG[ch], .30, .006, 1.4)
    M.add(K.swell(1.5, 400, 8500), A_("24e") - 1.35, .30); M.add(tremolo(("D3", "G3"), A_("22") - A_("21"), 1.0, .3, 12), A_("21"), .10); M.add(tremolo(("A3", "E4"), A_("23") - A_("22"), 1.0, .2, 12), A_("22"), .13); M.add(tremolo(("D4", "A4", "Ab4"), A_("23b") - A_("23") + .3, 1.2, .1, 13), A_("23"), .16); [M.add(K.epiano(note(n), 1.2, .8), q, .30, p) for n, q, p in ILAW_23]
    # S24e the last one stays in the air
    q = TAMA["24e"]; M.add(K.pad([note(n) for n in ("G3", "D4", "F4", "B4")], 1.7, .12, 1.1), q, .34); M.add(K.light(1.7, note("B6")), q, .55); tugtog(M, q, ("G2", "D3", "B3", "F4", "B4"), .34, .010, 2.0); M.add(tambol(.8, 50), q, .5)
    # S25 and S26 the band plays it slowly, far away, for people who dance close together
    far = Bus(N); t0 = A_("25") + .10; himig(far, t0, .60, 0, 9.5, .60, "trumpeta"); [far.add(tuba(note(TUNOG[AKORDE[(q // 2) % 8]][0 if q % 2 == 0 else 1]) / 2 if note(TUNOG[AKORDE[(q // 2) % 8]][0 if q % 2 == 0 else 1]) > 90 else note(TUNOG[AKORDE[(q // 2) % 8]][0 if q % 2 == 0 else 1]), .50), t0 + q * .60, .42, .2) for q in range(9)]; [far.add(K.bowed([note(n) for n in TUNOG[AKORDE[j]][1:4]], 1.25, .25, .30), t0 + j * 1.2, .30) for j in range(5)]; malayo(M, N, far, 1300, .48, 1.0, 2.2, 9)
    # S27 beside her: a heart, and one thin note; S28 nothing
    t = A_("27"); [M.add(K.drum(46, .5, .8), t + .55 + .62 * i, .42) for i in range(5)]; [M.add(K.drum(42, .4, .5), t + .72 + .62 * i, .32) for i in range(5)]; M.add(K.bowed([note("A2"), note("E3")], Z_("27") - t, 1.0, .5), t, .26); M.add(K.bowed([note("E5"), note("B5")], Z_("27") - w(27, 4) + .9, .5, 1.0), w(27, 4) - .05, .10); M.add(K.piano(note("A3"), 3.0, .7), w(27, 4), .50); M.add(K.piano(note("C4"), 3.0, .6), w(27, 5), .38)
    t = A_("28"); M.add(K.bowed([note("F2"), note("C3")], 2.2, .5, 1.2), t, .22); M.add(K.piano(note("A3"), 2.6, .5), w(28, 3), .36); M.add(K.piano(note("G3"), 2.6, .45), w(28, 5), .36)
    # S29 a guitar before sunrise: G, A, B, and she shouts
    t0 = A_("29") + .15; g8 = .29
    for i, n in enumerate(("C3", "G3", "E4", "G4", "A2", "E3", "C4", "E4", "F2", "C3", "A3", "C4")): M.add(K.nylon(note(n), 2.0, .8), t0 + i * g8, .30 if i % 4 == 0 else .22, -.2 + .1 * (i % 4))
    [M.add(K.nylon(note(n), 1.4, .9), 104.62 + .36 * i, .42) for i, n in enumerate(("G4", "A4", "B4"))]; M.add(K.nylon(note("G2"), 1.4, .8), 104.62, .30); M.add(K.pad([note("C4"), note("G4")], 3.4, 1.2, .8), A_("29"), .12)
    # S30 and S31 almost nothing; S32 one held note, which thins out over the empty branch and the empty hammock
    M.add(K.bowed([note("G4"), note("B4")], 3.4, 1.4, .5), 106.3, .055); M.add(pitsikato(note("B4")), 109.57, .28); t = 110.60; x = K.bowed([note("B4")], 4.5, .9, 1.4) + .5 * K.flute(note("B4"), 4.5); M.add(x * np.interp(secs(4.5), [0, 1.4, 2.2, 4.5], [.7, 1, .65, .25])[:len(x)], t, .30); M.add(K.pad([note(n) for n in ("G3", "D4", "F4")], 1.5, .5, .7), A_("33c"), .22)
    # S34 four notes. The fourth comes when she has his face between her hands.
    for n, q, b_ in (("G4", 119.35, "G2"), ("A4", 119.92, "D3"), ("B4", 120.49, "F3")): M.add(K.nylon(note(n), 2.2, 1.0), q, .60); M.add(K.nylon(note(b_), 2.0, .7), q, .24, -.2)
    KA = 121.07; M.add(K.nylon(note("C5"), 3.0, 1.0), KA, .70); [M.add(K.nylon(note(n), 3.0, .85), KA + .02 + .085 * i, .34, -.3 + .15 * i) for i, n in enumerate(("C3", "G3", "E4", "G4", "C5"))]; M.add(K.pad([note(n) for n in ("C4", "G4", "E5")], 2.4, .5, 1.2), KA, .22); M.add(K.epiano(note("E5"), 2.0, .5), KA + .42, .22, .2)
    # S35 the tune, whole and slow, up to its last note but one; S36 the last note
    for n, q in (("E5", 122.45), ("D5", 122.92), ("E5", 123.16), ("G5", 123.40), ("E5", 123.88), ("F5", 124.36), ("A5", 124.84), ("G5", 125.10), ("E5", 125.52), ("G4", 125.95), ("A4", 126.37), ("B4", 126.79)): M.add(K.nylon(note(n), 2.2, .95), q, .50)
    for i, (n, q) in enumerate((("C3", 122.45), ("G3", 122.69), ("E4", 122.92), ("C4", 123.16), ("Am", 0), ("A2", 123.40), ("E3", 123.64), ("C4", 123.88), ("F2", 124.36), ("C3", 124.60), ("A3", 124.84), ("C3", 125.10), ("G3", 125.32), ("E4", 125.52), ("G2", 125.95), ("D3", 126.16), ("F3", 126.37), ("G3", 126.58), ("F4", 126.79))):
        if q: M.add(K.nylon(note(n), 1.8, .75), q, .22, -.2)
    M.add(K.pad([note(n) for n in ("C4", "E4", "G4")], 2.2, .8, .8), A_("35"), .14); M.add(K.pad([note(n) for n in ("F3", "A3", "D4")], 1.7, .5, .5), 124.3, .14); M.add(K.pad([note(n) for n in ("G3", "B3", "F4")], 1.55, .4, .2), 125.95, .16)
    t = A_("36") + .02; [M.add(K.nylon(note(n), 3.2, .95), t + .012 * i, .40 if n != "C5" else .72, -.3 + .13 * i) for i, n in enumerate(("C3", "G3", "C4", "E4", "G4", "C5"))]; M.add(K.pad([note(n) for n in ("C4", "G4", "E5")], 3.6, .4, 1.4), t, .20); M.add(K.music_box(note("C6"), 2.6, .9), t, .26)
    for q, ch in ((w(36, 3) + .02, "Am"), (w(36, 6) + .02, "F"), (w(36, 8) + .02, "G")): tugtog(M, q, TUNOG[ch], .19, .035, 1.6)
    q = w(36, 10, 1) + .10; tugtog(M, q, ("C3", "G3", "E4", "G4", "C5"), .30, .05, 2.2); [M.add(K.music_box(note(n), 1.8, .8), q + .30 + .21 * i, .24, .2) for i, n in enumerate(("G5", "A5", "B5", "C6"))]
    # and it begins again: G, A, B, and a slipper
    [M.add(pitsikato(note(n)), Z_("36") - 1.10 + .27 * i, .42, -.2 + .2 * i) for i, n in enumerate(("G4", "A4", "B4"))]
    M.l, M.r = K.reverb(M.l, 1.4, .14, seed=1), K.reverb(M.r, 1.4, .14, seed=2)
    return M


TANG_18 = 61.53
TAMA = {"21": w(21, 3) + .06, "22": w(22, 5) + .04, "23b": w(23, 7) + .02, "24b": A_("24b") + .20, "24c": A_("24c") + .24, "24d": A_("24d") + .26, "24e": w(24, 3) - .04}
ILAW_12 = [(n, w(12, 2) - .06 + d, p) for n, d, p in zip(("C6", "B5", "A5", "G5", "F5", "E5", "D5"), (0, .20, .42, .66, .92, 1.16, 1.22), (-.5, -.35, -.2, 0, .1, .4, .2))]
ILAW_23 = [(n, TAMA["23b"] + .26 + d, p) for n, d, p in zip(("C6", "B5", "A5", "G5", "F5", "E5", "D5"), (0, .08, .12, .20, .26, .36, .44), (.3, .1, -.1, 0, -.2, .1, .4))]


# --- what is heard around them ---------------------------------------------------------------------------------------------------------

def background(N, L):
    A = Bus(N)
    def lay(x, a, gain, pan=0.0, fin=.06, fout=.06): A.add(K.fades(x, fin, fout), a, gain, pan)
    def bakuran(a, b, g=1.0, ibon=1.0):
        d = b - a; ibon and lay(band(K.birds(d, 1.3), lo=1800, hi=6500), a, .15 * g * ibon, -.5); ibon and lay(band(K.birds(d, 1.0), lo=1800, hi=5500), a, .10 * g * ibon, .5); lay(K.wind(d), a, .30 * g); lay(K.rustling(d), a, .10 * g, .3)
    def tanghali(a, b, g=1.0): d = b - a; t = secs(d); lay(band(K.noise(d), lo=4200, hi=6200) * (.6 + .4 * np.sin(TAU * 34 * t)) * (.5 + .5 * K.slow(d, .8)), a, .10 * g, .4); lay(K.rustling(d), a, .22 * g, -.3); lay(K.wind(d), a, .35 * g)
    def ulan(a, b, g=1.0, lapit=.6): d = b - a; lay(K.rain(d, lapit, int(a)), a, .85 * g, -.2); lay(K.rain_roof(d, .7, int(a) + 1), a, .70 * g, .35); lay(K.trickle(d) * 1.4, a, .8 * g, -.4)
    def pista(a, b, g=1.0): d = b - a; lay(K.chatter(d, 8, (120, 260)), a, .55 * g, -.3); lay(K.chatter(d, 5, (270, 430)), a, .34 * g, .4); lay(K.room(d, 90, 700), a, .16 * g); lay(K.crickets(d, 3), a, .05 * g, .5)
    def gabi(a, b, g=1.0): d = b - a; lay(K.crickets(d, 5), a, .15 * g, .3); lay(K.crickets(d, 4), a, .11 * g, -.4); lay(K.room(d, 60, 380), a, .16 * g)
    def liwayway(a, b, g=1.0): d = b - a; lay(band(K.birds(d, .9), lo=1800, hi=6000), a, .11 * g, .4); lay(K.crickets(d, 2), a, .035 * g, -.5); lay(K.wind(d), a, .28 * g)
    lay(K.low_tone([note("C2")], 2.5, .4, .2), 0, .18); bakuran(2.45, A_("06") + .10, 1.0); lay(K.wind(A_("08") - A_("06")), A_("06"), .35); bakuran(20.2, A_("08"), .8, .5)
    tanghali(A_("08"), A_("10")); ulan(A_("10"), A_("11"), 1.0); ulan(A_("11"), A_("12"), .85); ulan(A_("12"), A_("13"), .95); ulan(A_("13"), A_("14"), 1.1, 1.0); bakuran(A_("14"), A_("15"), .9)
    # S15 two and a half days in three and a half seconds
    a, b = A_("15"), A_("16"); d = b - a; q = secs(d); araw = .5 + .5 * np.cos(TAU * 2.5 * q / d); lay(K.birds(d, 2.2) * araw, a, .16, -.3); lay(K.crickets(d, 6) * (1 - araw), a, .20, .3); lay(K.wind(d), a, .25)
    pista(A_("16"), A_("17"), 1.0); pista(A_("17"), A_("17") + .5, .7); lay(K.wind(A_("18") - A_("17")), A_("17"), .75); lay(K.wind(TANG_18 - A_("18")), A_("18"), .35); pista(A_("19"), A_("20"), .9)
    a, b = A_("20"), A_("20b") + 1.3; x = Bus(N); d = b - a; c = K.chatter(d, 8, (120, 260)) * .55; q = secs(d); lay(c * np.interp(q, [0, 2.6], [1, 0]), a, .8, -.2); lay(band(c, hi=380) * np.interp(q, [0, 2.4, 3.2, d], [0, 1.5, 1.5, 0]), a, 1.2, .1)
    bakuran(A_("21"), A_("22"), .9); tanghali(A_("22"), A_("23"), .8); ulan(A_("23"), A_("23b"), .9); ulan(A_("23b"), A_("24"), .9); bakuran(A_("24"), A_("24e"), .6); bakuran(A_("24e"), A_("25"), .5, .5)
    gabi(A_("25"), A_("27"), .9); pista(A_("25"), A_("27"), .16); lay(K.wind(A_("28") - A_("27")), A_("27"), .5); gabi(A_("28"), A_("29"), .9)
    liwayway(A_("29"), A_("33"), 1.0); lay(K.wind(A_("33c") - A_("33")), A_("33"), .55); liwayway(A_("33c"), A_("35"), .7); liwayway(A_("35"), Z_("36"), 1.25); lay(band(K.birds(Z_("36") - A_("36"), 1.4), lo=1800, hi=6500), A_("36"), .12, -.4)
    return A


# --- what the pictures do --------------------------------------------------------------------------------------------------------------

def tinig(a, b):
    """The narrator from a to b, as he stands in the mix."""
    raw = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{a:.4f}", "-t", f"{b - a:.4f}", "-i", VOICE_OUT, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout; return np.frombuffer(raw, np.float32).astype(float)


def alingawngaw(bus, a, b, gain=1.0, delays=((.23, .50, -.7), (.45, .34, .7), (.70, .22, -.4), (.98, .12, .4)), hi=3400):
    """Her shout runs round the yard and comes back."""
    x = K.fades(band(tinig(a, b), lo=350, hi=hi), .01, .05); [bus.add(K.tail(x, 1.5, .45, .8, seed=i), a + d, gain * g, p) for i, (d, g, p) in enumerate(delays)]


def effects(N, L):
    X = Bus(N)
    # S01: three slow turns of the slipper; then wind, feet, everything
    X.add(whup(1.25, 3.4, 470)[int(.12 * SR):], 0, 1.35, -.25); [X.add(whup(1.25, 3.4, 470), q, 1.35, p) for q, p in ((.93, .10), (1.72, .35))]
    X.add(K.whoosh(.55, 260, 5200), 2.36, .95, np.linspace(-.7, .6, int(.55 * SR))); [X.add(yapak("lupa"), 2.52 + .175 * i, .85, .4 - .15 * i) for i in range(5)]; lipad(X, 2.45, 2.80, 3, 1.0, .2, .9, (1.0, .5)); X.add(tela(.4), 2.55, .5, .3)
    # S02: a stick along a fence: one tick for each piece of the camera's way; he blows the smoke off his finger
    a, z = A_("02") + .42, w(2, 5) - .28; [X.add(K.knock(880 + 260 * (i % 3), .05) + np.pad(K.click(1800, 6500, .005), (0, int(.05 * SR) - int(.005 * SR))) * .7, a + (z - a) * mj_inv((i + .5) / 46), .60, -.5 + i / 46) for i in range(46)]; X.add(K.whoosh(.30, 500, 5000), z - .12, .55); X.add(band(K.noise(.24), lo=900, hi=5200) * np.sin(np.pi * secs(.24) / .24) ** 1.2 * .5, w(2, 5) + .43, .55, .2)
    # S03: the branch creaks; the world turns over; a pop
    X.add(K.creak(.6, 95), A_("03") + .15, .55, .3); X.add(K.creak(.5, 110), A_("03") + 1.75, .40, .3); r0 = w(3, 0) + .55; X.add(K.slide_up(1.30, 420, 1250), r0, .34); X.add(K.pop(520), Z_("03") - .20, 1.3)
    # S04: the ladle; a shadow; nobody; a finger
    hit = [A_("04") + .16 + .36 * i for i in range(3)]; [X.add(takip(i, 1.0), h, 1.1, -.1) for i, h in enumerate(hit)]; an, wala, balik = w(4, 4) - .52, w(4, 4) - .12, w(4, 6) - .10; X.add(K.whoosh(.62, 140, 1500), an - .28, .8, np.linspace(-.8, .8, int(.62 * SR))); X.add(K.whoosh(.26, 400, 5200), wala - .05, .9); [X.add(yapak("lupa"), wala + .02 + .055 * i, .65, (-1) ** i * (.2 + .09 * i)) for i in range(9)]; X.add(K.pop(330), balik + .04, 1.0); X.add(K.whoosh(.22, 700, 4000), balik + .20, .22); X.add(K.whoosh(.22, 700, 4000), balik + .56, .20)
    # S05: a leaf moves although there is no wind; he chews
    [X.add(kaluskos(d, v), q, .8, .5) for q, d, v in ((A_("05") + .35, .30, .6), (A_("05") + .95, .34, .8), (A_("05") + 1.70, .45, 1.1))]; kain = w(5, 2) + .10; X.add(K.pop(760), kain, .55, .1); [X.add(band(K.noise(.11), lo=420, hi=3200) * np.sin(np.pi * np.linspace(0, 1, int(.11 * SR))) ** 2 * .6, kain + .18 + .42 * i, .8, .1) for i in range(3)]
    # S06: a wet sheet, and her voice all round the yard
    X.add(basang_tela(), A_("06") + .17, 1.0, .1); X.add(K.whoosh(.62, 180, 2600), A_("06") + .16, .60); alingawngaw(X, w(6, 0) - .03, w(6, 2, 1) + .06, 1.0)
    # S07: he sings; the slipper; leaves; a thud that nobody asks about
    t0 = A_("07"); tama = w(7, 3, 1) + .34; [X.add(lala(note(n), .32, i), t0 + .52 + .60 * i, .60, .1) for i, n in enumerate(("G4", "A4"))]; X.add(tela(.25), t0 + .30, .25); lipad(X, tama - .52, tama, 4, 1.15, -.8, .5); X.add(kaluskos(.9, 1.6), tama, 1.25, .5); X.add(band(K.noise(.12), lo=500, hi=5200) * K.env_ad(int(.12 * SR), .001, .022), tama, 1.0, .5); X.add(band(K.wood_hit(120, .28), hi=420), tama + .05, 1.0, .5)
    # S08: ropes; her voice, further away; a man's snore out of a small boy; high up something cracks
    t0 = A_("08"); [X.add(K.creak(.7, 82), t0 + q, .60, p) for q, p in ((.10, -.5), (1.60, .5), (3.15, -.5), (4.1, .4))]; alingawngaw(X, w(8, 3) - .03, w(8, 4, 1) + .06, .8, ((.26, .42, .6), (.52, .26, -.6), (.8, .14, .4)), 2600); tulog = w(8, 5) - .22; [X.add(hilik(1.0), tulog + .15 + 1.25 * i, 1.0, .1) for i in range(2)]; X.add(K.creak(.16, 330), tulog - .10, .55, -.3); X.add(K.snap(), tulog + .04, .6, -.3)
    # S09: the sole over his nose; TOK; it rolls away
    a, z, tok = w(9, 0) - .02, w(9, 5) + .10, w(9, 5, 1) + .24
    for i, q in enumerate((.16, .50, .84)): X.add(whup(1.3, 3.8, 520), a + (z - a) * q - .30, 1.3, -.6 + .6 * i)
    X.add(kaluskos(.4, .8), tok - .04, .6, .5); X.add(gulong(1.9, 1.0), tok + .10, 1.1, np.linspace(.2, -.7, int(1.9 * SR))); X.add(K.pop(610), w(9, 7) + .28, .35)
    # S10: he sings in the shower of the gutter; far behind, a small crackle
    t0 = A_("10"); [X.add(lala(note(n), d, 20 + i), t0 + q, .55, -.1) for i, (n, q, d) in enumerate((("G4", .10, .26), ("A4", .32, .26), ("B4", .54, .34), ("E5", .98, .30), ("D5", 1.30, .22), ("E5", 1.52, .30), ("G5", 1.86, .44)))]; [X.add(K.puddle_step(), t0 + .14 + .435 * i, .55, .1) for i in range(6)]; X.add(kuryente(.30, 20, 1), t0 + 1.75, .22, .5)
    # S11: the shout through the rain; a crackle, and no thunder
    X.add(K.whoosh(.62, 180, 2200), A_("11") + .10, .45); alingawngaw(X, w(11, 0) - .03, w(11, 2, 1) + .06, .7, ((.20, .40, -.5), (.38, .26, .5)), 1900); X.add(kuryente(.42, 26, 2), w(11, 0, 1) + .02, .55, .6); X.add(kuryente(.36, 24, 3), w(11, 2, 1) + .06, .55, .6)
    # S12: past him, once on the water, and into the dark
    X.add(whup(1.2), 37.05, 1.1, .5); X.add(whup(1.2), 37.22, 1.2, .1); X.add(K.splash()[:int(.4 * SR)], 37.36, .9, -.2); X.add(whup(1.1), 37.40, .9, -.4); [X.add(patay_ilaw(note(n) / 4, .7), q, 1.1, p) for n, q, p in ILAW_12]
    # S13: eyes, one pair after the other; three children in the dark
    [X.add(K.pop(f), q, .55, p) for f, q, p in ((420, 40.62, 0), (520, 41.20, -.5), (600, 41.44, .5))]; [X.add(halakhak(d, f, v, r_, 40 + i) * .5, q, .75, p) for i, (d, f, v, r_, q, p) in enumerate(((1.3, 430, "i", 6.0, 41.62, 0), (1.1, 500, "i", 6.4, 41.85, -.5), (1.2, 380, "e", 5.8, 41.95, .5)))]
    # S14: zero; a hundred; three throats and a can
    X.add(takip(1, .8), w(14, 1), .55, -.3); q = w(14, 3) - .02; [X.add(takip(2, 1.0), q + .02 + .13 * i, .75, .3) for i in range(5)]; sigaw(X, w(14, 2, 1) + .06, .9, 3, "e", .24, 11, .5, 1.6); sigaw(X, w(14, 3, 1) - .02, 1.3, 3, "e", .26, 12, .5, 1.6); sigaw(X, w(14, 3, 1) + .26, 1.4, 3, "e", .46, 13, .5, 1.6); [X.add(kaluskos(.4, .7), q, .35, p) for q, p in ((45.10, -.2), (45.85, .1), (46.55, .2))]; X.add(K.whoosh(.9, 200, 2600), w(14, 2) - .10, .35)
    # S15: doors, feet, a rooster, night, a rooster
    t0 = A_("15"); X.add(K.rooster(), t0 + .05, .75, -.6); X.add(K.rooster(), t0 + 2.55, .80, .5); [(X.add(K.creak(.20, 150), q - .26, .22, .3), X.add(K.door(), q - .04, 1.1, .3), X.add(yapak(k), q + .16, .8, 0), X.add(yapak(k), q + .34, .7, .1)) for q, k in ((t0 + .82, "lupa"), (w(15, 2) + .10, "lupa"), (w(15, 4) + .22, "lupa"))]; X.add(yapak("paa"), t0 + .30, .8); X.add(yapak("paa"), t0 + .48, .7)
    # S16: ten throws, ten misses: road, road, tin, road, wood, road, cloth; people enjoy themselves
    T_ = [A_("16") + .36 + .53 * i for i in range(7)]; D_ = (.52, .50, .54, .56, .52, .50, .32)
    for i, (q, d) in enumerate(zip(T_, D_)):
        X.add(K.whoosh(.24, 350, 3800), q - .10, .45, .3); lipad(X, q + .04, q + d, 2, .50, .2, -.3)
        if i != 6: X.add(sampal(1.0) if i in (0, 1, 3, 5) else takip(3, .8) if i == 2 else K.wood_hit(240, .2) * 1.2, q + d, .85, (-.3, .3, .5, -.4, -.5, .2)[i])
    tawanan(X, A_("16") + .55, 1.3, .40, 5, 21); tawanan(X, 53.0, 1.2, .45, 6, 22); [X.add(K.clap(.8), 52.0 + .21 * i + .03 * (i % 3), .20, (-1) ** i * .5) for i in range(9)]
    X.add(tahol(), 55.65, 1.35, .1); tawanan(X, 55.0, 1.0, .35, 4, 23)
    # S17: they stop, they step aside; paper flags; her sole; the slipper comes off
    t0 = A_("17"); gulat(X, t0 + .42, .55, 5, 3); [X.add(yapak("tsinelas"), t0 + .22 + .11 * i, .30, .7 * (-1) ** i) for i in range(8)]; X.add(yapak("tsinelas"), t0 + .20, .9); X.add(yapak("tsinelas"), t0 + .55, 1.3); X.add(K.rustling(Z_("17") - t0 - .6) * .9, t0 + .6, .55, .2); [X.add(K.flap(.40), t0 + q, .45, p) for q, p in ((.95, -.5), (1.40, .5), (2.05, -.3), (2.75, .4))]; X.add(tela(.22), t0 + 1.02, .35); X.add(K.creak(.22, 260), 57.88, .45); X.add(sampal(.8), 58.15, .55); X.add(tela(.3), 58.20, .30); X.add(yapak("paa"), 58.80, 1.2)
    # S18: behind the slipper; after the blow nobody breathes, then all of them do
    t0, ta = A_("18"), TANG_18; X.add(K.whoosh(.4, 250, 3600), t0 - .10, .7); lipad(X, t0 + .02, ta, 9, 1.25, 0, 0, (.60, 1.15)); X.add(band(K.noise(ta - t0), lo=250, hi=2600) * np.linspace(.15, 1, int((ta - t0) * SR)) * .22, t0, 1.0); gulat(X, ta + .20, 1.1, 8, 6); sigaw(X, w(18, 4, 1) + .02, .55, 8, "o", .55, 31); X.add(K.whoosh(.9, 120, 1500), 62.55, .7); [X.add(K.clink(2600 - 90 * i) * .4, 62.80 + .19 * i, .22, -.3 + .2 * i) for i in range(4)]
    # S19: she dusts her hands; the can on the road; his laugh, a little too long
    t0, bag = A_("19"), A_("19") + .34; [X.add(K.clap(.7) * .8 + np.pad(band(K.noise(.05), lo=300, hi=2600), (0, int(.09 * SR) - int(.05 * SR))) * .1, t0 - .1 + .19 * j + .09, .34, -.4) for j in range(1, 7)]; X.add(lata(1.3, 520) + 0, bag, 1.0); X.add(K.clink(1650) * .5, bag, .6); X.add(lata(1.0, 560), bag + .56, .8); X.add(K.clink(1720) * .4, bag + .56, .45); X.add(lata(.8, 600), bag + .86, .6); X.add(band(gulong(1.1, 1.0, 260), lo=300) + band(K.noise(1.1), lo=1800, hi=6000) * np.exp(-secs(1.1) * 3) * .05, bag + .88, .55, .2)
    X.add(halakhak(1.05, 172, "a", 5.2, 8), w(19, 3, 1) + .0, 1.0, .25); X.add(halakhak(.55, 165, "a", 5.0, 9), w(19, 2) - .30, .5, .25); tawanan(X, w(19, 3), 1.2, .40, 7, 24); [X.add(K.clap(.8), t0 + .1 + .10 * i + .02 * (i % 4), .22, (-1) ** i * .6) for i in range(14)]; X.add(tela(.3), w(19, 6) - .05, .20)
    # S20b: nothing. Then a slipper, somewhere in his eye, turning.
    t = 71.92; d = .36
    while t < A_("21") - .10: X.add(whup(1.2, 2.6 * d / .36, 500), t, 1.25 * min(1, .45 + (t - 71.9) * .5), .3 * math.sin(t * 5)); t += d; d = max(.15, d * .86)
    # S21: shot 7 again, note for note, up to the blow
    t0, tama = A_("21"), TAMA["21"]; X.add(lala(note("G4"), .32, 0), t0 + .18, .42, .1); X.add(lala(note("A4"), .32, 1), t0 + .72, .42, .1); X.add(band(K.noise(.5), lo=3200, hi=9000) * np.sin(np.pi * secs(.5) / .5) ** 1.5 * .30, t0 + .55, .55, .3); lipad(X, tama - .42, tama, 3, 1.15, -.5, .3); X.add(kaluskos(.7, 1.2), tama + .02, .9, .4); [X.add(K.bell(2400 + 300 * i, .5, .5), tama + .22 + .10 * i, .14, .3) for i in range(4)]
    # S22: the air of a long fall; and the same rolling as before
    t0, tok = A_("22"), TAMA["22"]; q = secs(tok - t0); X.add((np.sin(TAU * np.cumsum(np.interp(q, [0, q[-1]], [1500, 520])) / SR) * .16 + band(K.noise(tok - t0), lo=300, hi=3600)[:len(q)] * .30) * np.interp(q, [0, .3, q[-1]], [.2, .5, 1.1]), t0, 1.0); X.add(hilik(.7)[:int(.6 * SR)], t0 + .05, .45); lipad(X, tok - .30, tok, 2, 1.1, .7, .2); X.add(gulong(.62, 1.0), tok + .28, .8, np.linspace(.2, -.6, int(.62 * SR)))
    # S23: the crackle, nearer and nearer; past him; the switch; dark
    t0 = A_("23"); X.add(kuryente(A_("23b") - t0, 20, 5, (.45, 1.25)), t0, 1.0, np.linspace(.6, -.1, int((A_("23b") - t0) * SR))); [X.add(lala(note(n), .26, 60 + i), t0 + .15 + .42 * i, .30, -.2) for i, n in enumerate(("G4", "A4", "B4", "E5"))]; [X.add(K.puddle_step(), t0 + .20 + .435 * i, .40, -.2) for i in range(10)]; lipad(X, 79.98, 80.60, 4, 1.0, .7, -.2); lipad(X, 80.64, TAMA["23b"], 3, 1.1, .3, -.3); X.add(K.splash()[:int(.35 * SR)], TAMA["23b"] - .16, .55, -.2)
    X.add(kuryente(TAMA["23b"] - A_("23b") + .04, 30, 6), A_("23b"), .95, -.2); [X.add(patay_ilaw(note(n) / 4, .7), q, .85, p) for n, q, p in ILAW_23]; [X.add(lala(note(n), .24, 70 + i), 81.75 + .30 * i, .30, 0) for i, n in enumerate(("G4", "A4", "B4"))]
    # S24: a hundred marks light up; a goose, a flower pot, a bicycle; then all of them fly over to her side
    t0, d = A_("24") + .06, Z_("24") - A_("24") - .06; pen = [m * 2 ** o for o in (0, 1, 2) for m in (note("C5"), note("D5"), note("E5"), note("G5"), note("A5"))]
    for i in range(30): X.add(K.wood_bar(pen[i // 2], .35, .7) + .3 * lata(.4, 900)[:1].sum() * 0, t0 + d * ((i + 1) / 30) ** (1 / 1.9), .16 + .010 * i, -.6 + 1.2 * i / 30)
    X.add(gansa(.17), TAMA["24b"] - .17, .95, .4); X.add(K.pop(260), TAMA["24b"] + .01, .6, .4); lipad(X, TAMA["24b"] - .20, TAMA["24b"], 2, .8); lipad(X, TAMA["24c"] - .22, TAMA["24c"], 2, .8); X.add(K.clink(1180)[:int(.2 * SR)] * .8 + band(K.noise(.2), lo=900, hi=5200) * K.env_ad(int(.2 * SR), .001, .02) * .8, TAMA["24c"], .7); X.add(K.squeak(.26, 1500) * 2.2, A_("24d"), .8); X.add(K.wood_hit(140, .3), TAMA["24d"], .8); X.add(boses([(0, 520), (.2, 640), (.3, 560)], .30, "a", seed=5) * .7, A_("24d"), .45)
    a, z = A_("24e") + .10, TAMA["24e"]; X.add(K.whoosh(.75, 300, 7500), a - .10, .9, np.linspace(.6, -.5, int(.75 * SR))); gam = [note(n) * o for o in (1, 2) for n in ("C5", "D5", "E5", "F5", "G5", "A5", "B5")]; [X.add(tang(f, .55, .5), a + (z - a) * i / 14, .42, .6 - 1.1 * i / 14) for i, f in enumerate(gam)]; [X.add(K.bell(note("B6") * (1 + .002 * i), 1.4, .5), z + .06 * i, .10, .3 * (-1) ** i) for i in range(6)]
    # S25 and S26: a dented can in his hands; the neck of his shirt
    X.add(K.creak(.12, 700), A_("25") + .35, .22); X.add(lata(.35, 480), A_("25") + .40, .35); [X.add(tela(.22), q, .42, -.1) for q in (90.22, 90.35, 90.67, 90.91)]; [X.add(band(K.noise(.09), lo=150, hi=1500) * K.env_ad(int(.09 * SR), .003, .018) * 1.1, q, .8, -.1) for q in (91.96, 92.16)]; X.add(hinga(.7, False), 92.80, .45, -.2)
    # S27: the wet sheet, very near; her breath
    t0 = A_("27"); X.add(K.whoosh(.8, 160, 2000), t0 + .14, .45); X.add(hinga(.42), t0 + .02, .8); X.add(hinga(.50, False), 95.20, .9); X.add(hinga(.34), 96.42, .9); [X.add(hinga(.16, i % 2 == 1), 96.76 + .17 * i, .55) for i in range(3)]
    # S28: his laugh, further and further away; she goes down on her knees; then nothing
    far = Bus(N); t0 = A_("28"); far.add(halakhak(2.3, 440, "a", 5.6, 51), t0, 1.1, -.1); [far.add(yapak("lupa"), t0 + .02 + .150 * i, .95, -.1) for i in range(16)]; k = np.interp(np.arange(N) / SR, [t0, t0 + .9, t0 + 2.4], [1, .45, 0]); near = Bus_of(far.l * k ** 1.5, far.r * k ** 1.5); g = np.interp(np.arange(N) / SR, [t0, t0 + .7, t0 + 1.8, t0 + 2.6], [0, .5, .35, 0]); X.mix(near, 1.0); X.mix(Bus_of(*(K.reverb(band(x, hi=1500), 1.8, .5, seed=i) * g for i, x in enumerate((far.l, far.r)))), 1.0)
    X.add(band(K.wood_hit(90, .25), hi=600) * .9, w(28, 2, 1) + .36, .8); X.add(tela(.45), w(28, 2, 1) + .12, .45); X.add(hinga(.75, False), w(28, 2, 1) + .52, .75); X.add(tela(.35), 99.50, .30); X.add(hinga(.30), 100.02, .35)
    # S29: suitcase wheels, an engine that waits, a rooster; his steps
    t0 = A_("29"); stop = 109.46; X.add(makina(112.0 - t0, [(0, .55), (A_("29b") - t0, .8), (A_("30") - t0, .45), (A_("31") - t0, .7), (110.5 - t0, .7), (111.2 - t0, .25), (111.6 - t0, 0), (112.0 - t0, 0)]), t0, 1.0, .5); X.add(K.rooster(), t0 + .15, .50, -.6); X.add(maleta_gulong(A_("30") - t0, .7), t0, .60, .2); [X.add(yapak("tsinelas"), q, v, .1) for q, v in ((101.95, .35), (102.75, .35), (103.55, .35), (104.25, .7), (104.85, .7), (105.45, .7))]
    # S30: no echo; S31: a tired arc; pok; everything stops
    X.add(tela(.3), A_("30") + .05, .30); X.add(maleta_gulong(stop - A_("31"), 1.0), A_("31"), .75, .3); [X.add(yapak("tsinelas"), q, .75, .3) for q in (107.95, 108.50, 109.05)]
    for i, q in enumerate((107.80, 108.25, 108.72, 109.14)): X.add(whup(1.15, 1.7, 400), q, 1.0, -.4 + .25 * i)
    X.add(sampal(.9), 109.86, .75, .3); X.add(sampal(.45), 110.08, .55, .3)
    # S32: he turns on the gravel; S33: a leaf, a rope, her breath
    X.add(band(K.noise(.5), lo=500, hi=4200) * np.sin(np.pi * secs(.5) / .5) * (.3 + .7 * K.slow(.5, 14)) * .35, 110.72, .55); X.add(tela(.4), 110.95, .25); X.add(kaluskos(.35, .5), A_("33") + .30, .55, .2); X.add(kaluskos(.30, .8), A_("33") + 1.04, .9, .2); X.add(K.click(1200, 5200, .012), A_("33") + 1.02, .5, .2); X.add(K.creak(.75, 70), A_("33b") + .12, .60, -.2); X.add(yapak("paa"), 114.98, .9); X.add(yapak("tsinelas"), 115.40, .75); X.add(hinga(.55), 115.92, .55)
    # S34: cloth; the slipper goes on her foot; two hands
    X.add(tela(.5), 116.80, .22); X.add(tela(.45), A_("34b") + .02, .35); X.add(band(K.noise(.62), lo=300, hi=2400) * np.sin(np.pi * secs(.62) / .62) ** .8 * (.6 + .4 * np.sin(TAU * 21 * secs(.62))) * .30, 118.95, .60); X.add(yapak("tsinelas"), 119.97, 1.1); X.add(band(K.noise(.10), lo=120, hi=1100) * K.env_ad(int(.10 * SR), .004, .022), 120.13, .8); X.add(band(K.noise(.16), lo=200, hi=1700) * K.env_ad(int(.16 * SR), .012, .040) * .8, 121.07, .55); X.add(hinga(.8, False), 121.25, .28)
    # S35: a hand and chalk on a wall
    t0 = A_("35"); X.add(band(K.noise(.66), lo=500, hi=4200) * (.35 + .65 * np.abs(np.sin(TAU * 3.0 * secs(.66)))) * np.sin(np.pi * secs(.66) / .66) ** .5 * .30, t0 + .07, .8); [X.add(tisa(d, 1.0), t0 + q, .85) for q, d in ((.96, .20), (1.30, .38), (1.82, .38))]; a, z = w(35, 5, 1) + .14, w(35, 6, 1) + .02; X.add(band(K.noise(z - a), lo=500, hi=4200) * np.sin(np.pi * secs(z - a) / (z - a)) ** .6 * .28, a, .7); X.add(tisa(.34, 1.1), w(35, 7) - .02, 1.0)
    # S36: she takes it off again. One whup, and the film is back at its first second.
    z = Z_("36"); X.add(tela(.28), z - 1.22, .40, .3); X.add(sampal(.5), z - 1.14, .45, .3); X.add(K.pop(480), z - .52, .40, -.2); X.add(whup(1.3, 1.6, 470), z - .30, 1.35, -.1)
    return X


# --- the blows that fall into a word ----------------------------------------------------------------------------------------------------

def at_peak(x, db):
    return x * 10 ** (db / 20) / np.abs(x).max()


TAIL = 0.045                                                    # how much of a blow stays as it is when it falls into a word
CLEAR = (15.0, 14.0)                                            # dB the voice stands above the blows alone: 300 to 4000 Hz, K-weighted


def hits(N, L):
    """The blows the story is about. Most of them fall on a spoken word, so the voice may not hold them down like the rest: each stands at a
    level of its own (peak in dBFS), sharp and short under the word, and rings on after it (sa_ilalim)."""
    H, T_ = Bus(N), []
    def tama(x, t, db, pan=0.0): H.add(at_peak(x, db), t, 1.0, pan); T_.append(t)
    tama(niyog(), w(9, 5, 1) + .24, -9.0, .2)                                                        # S09 TOK
    tama(klak(), 37.53, -9.0, -.3)                                                                   # S12 CLACK
    tama(band(K.noise(.10), lo=120, hi=5200) * K.env_ad(int(.10 * SR), .002, .022), 54.63, -13.0)    # S16b a slipper lands on a dog's head
    tama(tang(note("C5"), 3.4, 1, 2.0), TANG_18, -6.0)                                               # S18 TANG, the first clean note of the film
    tama(tang(note("D5"), 2.0), TAMA["21"], -9.0, .2)
    tama(niyog(), TAMA["22"], -9.0); tama(tang(note("E5"), 1.6), TAMA["22"], -14.0)
    tama(klak(), TAMA["23b"], -9.0, -.2); tama(tang(note("F5"), 1.6), TAMA["23b"], -13.0, -.2)
    for s, n, db in (("24b", "G5", -9.0), ("24c", "A5", -8.5), ("24d", "B5", -8.0)): tama(tang(note(n), 1.3), TAMA[s], db)
    tama(tang(note("B5"), 2.9, 1, 2.6), TAMA["24e"], -8.0)
    tama(basang_tela(), A_("27") + .17, -12.0)                                                       # S27 the wet sheet, very near
    pok = np.zeros(int(.35 * SR)); K.place(pok, K.wood_hit(142, .26), 0); K.place(pok, band(K.noise(.09), lo=180, hi=1900) * K.env_ad(int(.09 * SR), .002, .016), 0, 1.3); K.place(pok, K.knock(430, .08), 0, .7); tama(pok, w(31, 3) - .04, -9.0, .1)      # S31 pok
    H.scale(sa_ilalim(H, N, T_)); return H


def sa_ilalim(H, N, T_):
    """What the blows keep of themselves while he speaks: their first moment stays (softer only where it alone would cover the words), what
    rings on steps back until the subtitle's words are over, and comes up again after them."""
    vo = tinig(0, N / SR)[:N]; vo = np.pad(vo, (0, N - len(vo))); m = H.mid(); first = np.zeros(N, bool); hz = 1000; env = np.ones(N * hz // SR + 1)
    for t in T_: first[int(t * SR):int((t + TAIL) * SR)] = True
    pairs = ((band(m, lo=300, hi=4000), band(vo, lo=300, hi=4000), CLEAR[0]), (kweight(m), kweight(vo), CLEAR[1]))
    for i, j, a, b, words in T.chunks():
        k = np.concatenate([np.arange(int(p * SR), min(N, int(q * SR))) for _, p, q in words]); f = first[k]; ga = gb = 1.0
        if np.abs(m[k]).max() < 1e-4: continue
        for y, v, under in pairs:
            lim = float(np.mean(v[k] ** 2)) * 10 ** (-under / 10); e0, e1 = float(np.sum(y[k][f] ** 2)) / len(k), float(np.sum(y[k][~f] ** 2)) / len(k)
            ga = min(ga, math.sqrt(.75 * lim / e0) if e0 > .75 * lim else 1.0); gb = min(gb, math.sqrt(max(0.0, lim - min(e0, .75 * lim)) / e1) if e1 > 1e-12 else 1.0)
        print(f"  blow under {i + 1}.{j + 1} ({words[0][0]} ...): its first {TAIL * 1000:.0f} ms {20 * math.log10(ga):+.1f} dB, the rest {20 * math.log10(max(gb, 1e-3)):+.1f} dB", flush=True)
        p, q = int((a - .03) * hz), int((b + .02) * hz); x = first[np.minimum(N - 1, np.arange(p, q) * SR // hz)]; env[p:q] = np.minimum(env[p:q], np.where(x, ga, min(ga, gb)))
    out = env.copy()
    for i in range(1, len(out)): out[i] = max(env[i], out[i - 1] - 1 / 18) if env[i] < out[i - 1] else min(env[i], out[i - 1] + 1 / 260) if not first[min(N - 1, i * SR // hz)] else env[i]
    return np.interp(np.arange(N) / SR, np.arange(len(out)) / hz, out)


# --- levels ------------------------------------------------------------------------------------------------------------------------------

def lufs(path):
    """Integrated loudness of a sound file, by FFmpeg's EBU R128 filter."""
    err = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return [float(line.split()[1]) for line in err.splitlines() if line.strip().startswith("I:")][-1]


def narration(n):
    """Ramon on the film's clock, set to his level in the mix."""
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", NARRATION, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    out = np.zeros(n)
    out[:min(n, len(x))] = x[:n]
    K.save(VOICE_OUT, out, out)
    out *= 10 ** ((VOICE - lufs(VOICE_OUT)) / 20)
    K.save(VOICE_OUT, out, out)
    return out


HOP = 480                      # level curves run at 100 points a second


def loudness_curve(x, win):
    """RMS in dB over win seconds, every HOP samples."""
    p = np.add.reduceat(x[:len(x) // HOP * HOP] ** 2, np.arange(0, len(x) // HOP * HOP, HOP)) / HOP
    m = max(1, int(win * SR / HOP))
    q = np.convolve(p, np.ones(m) / m, "same")
    return 10 * np.log10(np.maximum(q, 1e-14))


def kweight(x):
    """x through the two filters of BS.1770 loudness (a high shelf of about +4 dB above 1.7 kHz, a high pass at 38 Hz), by FFT."""
    f0, G, Q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    k = math.tan(math.pi * f0 / SR)
    vh, vb = 10 ** (G / 20), (10 ** (G / 20)) ** 0.4996667741545416
    a0 = 1 + k / Q + k * k
    b1, a1 = [(vh + vb * k / Q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / Q + k * k) / a0], [1, 2 * (k * k - 1) / a0, (1 - k / Q + k * k) / a0]
    f0, Q = 38.13547087602444, 0.5003270373238773
    k = math.tan(math.pi * f0 / SR)
    a0 = 1 + k / Q + k * k
    b2, a2 = [1, -2, 1], [1, 2 * (k * k - 1) / a0, (1 - k / Q + k * k) / a0]
    z = np.exp(-2j * np.pi * np.fft.rfftfreq(len(x)))                        # cycles per sample: with Hz here the weighting is nonsense
    h = lambda b, a: (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)  # noqa: E731
    return np.fft.irfft(np.fft.rfft(x) * np.abs(h(b1, a1) * h(b2, a2)), len(x))


def level(name, bus, vo, path):
    """The gain curve that sets a stem: its own loudness, a ceiling, and a fixed distance below the voice wherever he speaks, both in
    the band of speech and over the whole band."""
    K.save(path, bus.l * 0.2, bus.r * 0.2)      # well under full scale: nothing clips in the measurement
    g0 = 0.2 * 10 ** ((LOUD[name] - lufs(path)) / 20)
    y = bus.mid() * g0
    side = np.maximum(loudness_curve(bus.l * g0, 0.5), loudness_curve(bus.r * g0, 0.5))
    cut = np.minimum(0.0, CEILING[name] - side)
    mid, vmid = loudness_curve(band(y, lo=300, hi=4000), 0.22), band(vo, lo=300, hi=4000)
    full, vfull = loudness_curve(kweight(y), 0.22), kweight(vo)
    for _, _, a, b, words in T.chunks():
        i0, i1 = max(0, int((a - 0.12) * SR / HOP)), int((b + 0.10) * SR / HOP)
        for curve, voice, under in ((mid, vmid, UNDER[name]), (full, vfull, UNDER_FULL[name])):
            said = np.concatenate([voice[int(p * SR):int(q * SR)] for _, p, q in words])
            want = 20 * math.log10(max(1e-6, float(np.sqrt(np.mean(said ** 2))))) - under
            cut[i0:i1] = np.minimum(cut[i0:i1], want - curve[i0:i1])
    ahead = 14                 # ahead of the voice by 0.14 s, back up over about half a second
    low = np.array([cut[max(0, i - ahead // 2):i + ahead].min() for i in range(len(cut))])
    out = low.copy()
    for i in range(1, len(out)):
        out[i] = min(low[i], out[i - 1] + 0.22) if low[i] > out[i - 1] else low[i]
    k = np.hanning(15)
    out = np.convolve(np.pad(out, 7, "edge"), k / k.sum(), "valid")
    return g0 * 10 ** (np.interp(np.arange(len(y)), np.arange(len(out)) * HOP, out) / 20)


def hush(N, L, name):
    """The film's silences: (from, to, what is left of music, background and effects). S20b keeps only the slipper, S28 only her, S34 only the
    slipper that goes on her foot."""
    keep = dict(music=(.0, .0, .0), ambience=(.0, .06, .12), sfx=(1.0, .5, 1.0))[name]; pts = [(0.0, 1.0)]
    for (a, b), k in zip(((A_("20b") + 1.15, A_("21")), (100.35, A_("29")), (w(34, 6, 1) + .12, 119.30)), keep): pts += [(a - .35, 1.0), (a, k), (b - .012, k), (b + .02, 1.0)]
    return ramp(N, pts + [(L - 0.12, 1.0), (L, 0.0)])


def main():
    L = T.length() / FPS
    N = int(L * SR)
    vo = narration(N)
    print(f"make_audio: {L:.2f} s, voice {lufs(VOICE_OUT):.1f} LUFS", flush=True)
    import concurrent.futures as cf
    names = ("music", "ambience", "sfx", "hits")
    with cf.ProcessPoolExecutor(4) as ex:                                    # all stems at once, each with its own noise
        stems = dict(zip(names, ex.map(_make, ((n, N, L) for n in names))))
    H = stems.pop("hits")
    for name, bus in stems.items():
        path = os.path.join(AUDIO, name + ".wav")
        bus.scale(level(name, bus, vo, path) * hush(N, L, name))
        if name == "sfx": bus.mix(H)
        K.save(path, bus.l, bus.r)
        print(f"  {name}: {lufs(path):.1f} LUFS, peak {20 * math.log10(max(np.abs(bus.l).max(), np.abs(bus.r).max())):.1f} dBFS")
    for name, bus in stems.items():
        rms = {n: 20 * math.log10(max(1e-6, float(np.sqrt(np.mean(bus.mid()[int(a * SR):int(b * SR)] ** 2))))) for n, (a, b) in SHOT.items()}
        print(f"  {name:9s}", " ".join(f"{n[1:]}:{v:.0f}" for n, v in rms.items()))


def _make(job):
    name, N, L = job
    K.rng = np.random.default_rng(dict(music=1, ambience=2, sfx=3, hits=4)[name])
    return dict(music=score, ambience=background, sfx=effects, hits=hits)[name](N, L)


if __name__ == "__main__":
    main()
