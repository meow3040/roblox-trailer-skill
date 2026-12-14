# Original synthesized music + SFX for the trailer (numpy only: no samples, no licensing issues).
# Usage: python audio.py <trailer.json> <out.wav>
# Music: 4-on-the-floor groove from beat.start_frame (the first big impact), quiet intro until audio.intro_until,
# half-time minor section over audio.tense (chase / danger), ringing final chord at audio.end_chord.
# Automatic SFX: whoosh before every cut, pop + thump on every headline, cha-ching on every money step.
# Manual SFX: audio.sfx = [[frame, name, gain, optional duration_s]], names in SFX below.
import sys, wave, json
import numpy as np

CFG = json.load(open(sys.argv[1])); A = CFG.get("audio", {})
SR = 48000; FPS = 30; DUR = CFG["frames"] / FPS
N = int(SR * DUR)
rng = np.random.default_rng(1)
def t_(sec): return np.arange(int(SR * sec)) / SR
def fr(f): return f / FPS
def add(buf, sig, at, gain=1.0):
    i = int(at * SR)
    if i >= len(buf) or i + len(sig) <= 0: return
    if i < 0: sig = sig[-i:]; i = 0
    j = min(len(buf), i + len(sig)); buf[i:j] += sig[:j - i] * gain
def lp(x, a):  # one-pole lowpass, smaller a = darker
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += a * (x[i] - acc); y[i] = acc
    return y
def saw(f, tt): return 2 * ((f * tt) % 1.0) - 1
def sq(f, tt, duty=0.5): return np.where((f * tt) % 1.0 < duty, 1.0, -1.0)
def note(n): return 440.0 * 2 ** ((n - 69) / 12)

music = np.zeros(N); sfx = np.zeros(N); kick_env = np.ones(N)

# ---------------------------------------------------------------- music
def kick():
    tt = t_(0.35); f = 50 + 110 * np.exp(-tt * 30); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt * 9) + 0.3 * np.exp(-tt * 200) * rng.uniform(-1, 1, len(tt))
def snare():
    tt = t_(0.25); n = rng.uniform(-1, 1, len(tt)); n = n - lp(n, 0.25)
    return 0.7 * n * np.exp(-tt * 18) + 0.5 * np.sin(2 * np.pi * 190 * tt) * np.exp(-tt * 25)
def hat(open_=False):
    tt = t_(0.18 if open_ else 0.05); n = rng.uniform(-1, 1, len(tt)); n = n - lp(n, 0.5)
    return n * np.exp(-tt * (18 if open_ else 80)) * 0.5
def crash():
    tt = t_(2.0); n = rng.uniform(-1, 1, len(tt)); n = n - lp(n, 0.4)
    return n * np.exp(-tt * 1.8) * 0.6
KICK, SNARE, HAT, OHAT, CRASH = kick(), snare(), hat(), hat(True), crash()

BEATCFG = CFG.get("beat", {"start_frame": 0, "bpm": 124})
BPM = BEATCFG["bpm"]; BEAT = 60 / BPM; T0 = fr(BEATCFG["start_frame"])
TENSE = [fr(x) for x in A.get("tense", [0, 0])]
INTRO_END = fr(A.get("intro_until", BEATCFG["start_frame"] + 90))
END_CHORD = fr(A.get("end_chord", CFG["frames"] - 120))
def duck(at, depth=0.55, length=0.22):
    i = int(at * SR); n = int(length * SR)
    if i >= N: return
    e = 1 - depth * np.exp(-np.arange(n) / SR * 14)
    j = min(N, i + n); kick_env[i:j] = np.minimum(kick_env[i:j], e[:j - i])

MAJOR = [(48, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69])]   # C G Am F
MINOR = [(45, [57, 60, 64]), (41, [57, 60, 65]), (38, [57, 62, 65]), (40, [56, 59, 64])]   # Am F Dm E
LEAD = [72, 76, 79, 76, 81, 79, 76, 74, 72, 74, 76, 79, 76, 74, 72, None]
for b in range(0, int((DUR - T0) / BEAT) + 1):
    t = T0 + b * BEAT
    if t >= min(DUR, END_CHORD + BEAT): break
    tense = TENSE[0] <= t < TENSE[1]; intro = t < INTRO_END
    root, chord = (MINOR if tense else MAJOR)[(b // 4) % 4]
    if tense:
        if b % 2 == 0: add(music, KICK, t, 1.0); duck(t)
        if b % 4 == 2: add(music, SNARE, t, 0.8)
        if t > TENSE[1] - 2 * BEAT:
            for k in range(4): add(music, SNARE, t + k * BEAT / 4, 0.35 + 0.1 * k)
    else:
        if intro:
            if b % 2 == 0: add(music, KICK, t, 0.8); duck(t, 0.35)
        else:
            add(music, KICK, t, 0.95); duck(t)
            if b % 2 == 1: add(music, SNARE, t, 0.7)
        add(music, HAT, t + BEAT / 2, 0.35)
        if not intro: add(music, HAT, t, 0.2)
        if b % 8 == 7 and not intro: add(music, OHAT, t + BEAT / 2, 0.3)
    for k in range(2):  # bass 8ths
        tt = t_(BEAT / 2 * 0.9); f = note(root - (12 if tense else 0) + (12 if (k == 1 and not tense) else 0))
        sig = (0.6 * sq(f, tt, 0.35) + 0.4 * np.sin(2 * np.pi * f * tt)) * np.exp(-tt * (3 if tense else 6))
        add(music, lp(sig, 0.08 if tense else 0.12), t + k * BEAT / 2, 0.42)
    if not intro or b % 2 == 1:  # offbeat chord stabs
        tt = t_(BEAT * 0.45)
        sig = sum(saw(note(n) * d, tt) for n in chord for d in (0.996, 1.004)) / 6
        add(music, lp(sig * np.exp(-tt * 5), 0.18), t + BEAT / 2, 0.22 if not tense else 0.16)
    if not intro and not tense:  # lead pluck
        for k in range(2):
            n = LEAD[(b * 2 + k) % 16]
            if n is None: continue
            tt = t_(BEAT / 2); sig = (sq(note(n), tt, 0.25) * 0.5 + np.sin(2 * np.pi * note(n + 12) * tt) * 0.3) * np.exp(-tt * 7)
            add(music, lp(sig, 0.3), t + k * BEAT / 2, 0.16)
if T0 > 0.2:  # riser + pad into the first impact
    tt = t_(T0); n = rng.uniform(-1, 1, len(tt)); n = n - lp(n, 0.6)
    add(music, n * (tt / T0) ** 2 * 0.25, 0)
    add(music, sum(np.sin(2 * np.pi * note(m) * tt) for m in (60, 64, 67, 72)) / 4 * np.minimum(1, tt * 2) * 0.18, 0)
for f in A.get("crash", [BEATCFG["start_frame"]]): add(music, CRASH, fr(f), 0.7)
music *= kick_env
tt = t_(max(0.1, DUR - END_CHORD))
fin = sum(saw(note(m) * d, tt) for m in (48, 60, 64, 67, 72) for d in (0.995, 1.005)) / 10
add(music, lp(fin, 0.15) * np.exp(-tt * 0.9), END_CHORD, 0.5)
fade = np.ones(N); k = int(1.0 * SR); fade[-k:] = np.linspace(1, 0, k); music *= fade

# ---------------------------------------------------------------- SFX
def whoosh(dur=0.5, up=True):
    tt = t_(dur); n = rng.uniform(-1, 1, len(tt)); y = np.empty_like(n); acc = 0.0
    for i in range(len(n)):
        a = 0.02 + 0.25 * (i / len(n) if up else 1 - i / len(n)); acc += a * (n[i] - acc); y[i] = acc
    return y * np.sin(np.pi * tt / dur) * 1.6
def boom(f0=55, dur=0.9, k=4):
    tt = t_(dur); f = f0 + 60 * np.exp(-tt * 12); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt * k) + 0.6 * lp(rng.uniform(-1, 1, len(tt)), 0.05) * np.exp(-tt * 6)
def coin():
    out = np.zeros(int(0.35 * SR))
    for k, f in enumerate((1318.5, 1760.0)):
        tt = t_(0.3); s = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 12) + 0.3 * np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 20)
        i = int(k * 0.06 * SR); out[i:i + len(s)] += s[:len(out) - i]
    return out * 0.5
def coins(nc=6):
    out = np.zeros(int(1.2 * SR))
    for _ in range(nc):
        c = coin(); i = int(rng.uniform(0, 0.6) * SR); out[i:i + len(c)] += c[:len(out) - i] * rng.uniform(0.4, 0.9)
    return out
def chime():
    out = np.zeros(int(1.2 * SR))
    for k, m in enumerate((84, 88, 91, 96)):
        tt = t_(0.7); s = np.sin(2 * np.pi * note(m) * tt) * np.exp(-tt * 6); i = int(k * 0.07 * SR); out[i:i + len(s)] += s
    return out * 0.35
def pop_s():
    tt = t_(0.18); f = 300 + 1400 * tt / 0.18; ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt * 14)
def tap():
    tt = t_(0.06); return np.sin(2 * np.pi * 620 * tt) * np.exp(-tt * 70)
def roar(dur=1.0):
    tt = t_(dur); f = 85 + 15 * np.sin(2 * np.pi * 6 * tt); ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.tanh(3 * (((ph / (2 * np.pi)) % 1) * 2 - 1) + 1.5 * lp(rng.uniform(-1, 1, len(tt)), 0.1))
    return lp(s, 0.2) * np.minimum(1, tt * 6) * np.minimum(1, (dur - tt) * 3)
def boing():
    tt = t_(0.22); f = 300 + 500 * tt / 0.22; ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt * 10) * 0.6
def ding():
    tt = t_(0.8); return (np.sin(2 * np.pi * 1568 * tt) + 0.4 * np.sin(2 * np.pi * 3136 * tt)) * np.exp(-tt * 5) * 0.5
def riser(dur=1.5):
    tt = t_(dur); u = tt / dur; f = 200 + 1800 * u ** 2; ph = 2 * np.pi * np.cumsum(f) / SR
    n = rng.uniform(-1, 1, len(tt)); n = n - lp(n, 0.3)
    return (0.5 * np.sin(ph) + 0.6 * n) * u ** 2
def chaching():
    tt = t_(0.5); bell = (np.sin(2 * np.pi * 2093 * tt) + 0.5 * np.sin(2 * np.pi * 2637 * tt)) * np.exp(-tt * 7) * 0.5
    out = np.concatenate([coin() * 1.2, np.zeros(len(bell))]); i = int(0.08 * SR); out[i:i + len(bell)] += bell
    return out

SFX = {  # name -> (signal maker(duration), time offset): risers end ON the frame, so they start dur earlier
    "whoosh": (lambda d: whoosh(d or 0.45), lambda d: -0.3), "fall": (lambda d: whoosh(d or 1.6, True), lambda d: -(d or 1.6) * 0.55),
    "boom": (lambda d: boom(), None), "stomp": (lambda d: boom(40, 1.0, 3.5), None), "thump": (lambda d: boom(90, 0.4, 9), None),
    "ding": (lambda d: ding(), None), "roar": (lambda d: roar(d or 1.0), None), "boing": (lambda d: boing(), None),
    "tap": (lambda d: tap(), None), "pop": (lambda d: pop_s(), None), "chime": (lambda d: chime(), None),
    "coin": (lambda d: coin(), None), "coins": (lambda d: coins(int(d or 6)), None), "chaching": (lambda d: chaching(), None),
    "riser": (lambda d: riser(d or 1.5), lambda d: -(d or 1.5)),
    "hatch": (lambda d: hatch(), None),
}
def hatch():  # egg/box opening: pop + chime + small thump
    out = np.zeros(int(1.3 * SR)); p, b, c = pop_s(), boom(120, 0.5, 8) * 0.6, chime()
    out[:len(p)] += p; out[:len(b)] += b; i = int(0.06 * SR); out[i:i + len(c)] += c
    return out
def play(f, name, gain=1.0, d=None):
    make, off = SFX[name]
    add(sfx, make(d), fr(f) + (off(d) if off else 0), gain)

for f in A.get("cuts", []): play(f, "whoosh", 0.35)
if CFG.get("style") != "clean":  # clean captions arrive silently on the cut
    for h in CFG.get("heads", []): play(h[0], "pop", 0.55); play(h[0], "thump", 0.45)
for f, _ in CFG.get("money", {}).get("steps", []): play(f, "chaching", 0.6)
for item in A.get("sfx", []): play(*item)

mix = music * 0.85 + sfx * 0.75
mix = np.tanh(mix * 1.1)
mix = mix / np.max(np.abs(mix)) * 0.89
st = np.stack([mix, mix], 1)
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print("AUDIO DONE", round(DUR, 2), "s")
