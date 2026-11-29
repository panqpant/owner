"""Every sound in the game, synthesised from scratch (no samples, nothing from a library), written
to export/audio/<name>.ogg for upload to Roblox. Then paste each id into Config.Sounds.

    python audio/synth.py           (plain Python 3 with numpy; needs ffmpeg on the PATH)

Sounds: click, coin, star, deliver, levelup, crash, hit, nearmiss, boost, thief, engine (a seamless
loop the game pitches with speed) and music (a 16-bar seamless loop, 128 bpm).
"""

import os
import subprocess
import tempfile
import wave

import numpy as np

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "audio")
rng = np.random.default_rng(7)


def t_(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def env(n, attack=0.005, decay=None, release=0.05):
    """Attack, then exponential decay (if given) or hold, then a short release."""
    t = np.arange(n) / RATE
    e = np.minimum(1, t / max(attack, 1e-4))
    if decay:
        e *= np.exp(-t / decay)
    r = int(release * RATE)
    if r and r < n:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def sine(f, t):
    return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / RATE)


def square(f, t, duty=0.5):
    phase = np.cumsum(np.broadcast_to(f, t.shape)) / RATE % 1
    return np.where(phase < duty, 1.0, -1.0) - (2 * duty - 1)  # minus its average: no DC offset


def saw(f, t):
    phase = np.cumsum(np.broadcast_to(f, t.shape)) / RATE % 1
    return 2 * phase - 1


def tri(f, t):
    return 2 * np.abs(saw(f, t)) - 1


def lowpass(x, cutoff):
    """One-pole low-pass (cutoff may vary per sample)."""
    a = np.exp(-2 * np.pi * np.broadcast_to(cutoff, x.shape) / RATE)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def lowpass2(x, cutoff):
    """Two poles: a steeper roll-off, for noise that should sound dull rather than hissy."""
    return lowpass(lowpass(x, cutoff), cutoff)


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


def noise(n):
    return rng.uniform(-1, 1, n)


def note(name):
    """'C5' -> Hz."""
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    pitch, octave = name[:-1], int(name[-1])
    return 440 * 2 ** ((names[pitch] + 12 * (octave + 1) - 69) / 12)


def place(out, x, at):
    i = int(at * RATE)
    end = min(len(out), i + len(x))
    out[i:end] += x[: end - i]


def normal(x, peak=0.89):
    return x * peak / max(1e-9, np.max(np.abs(x)))


# ---------------------------------------------------------------- effects


def click():
    t = t_(0.06)
    return sine(1400 * np.exp(-t * 40) + 500, t) * env(len(t), 0.001, 0.015)


def coin():
    a, b = t_(0.07), t_(0.35)
    x = np.concatenate([square(note("B5"), a, 0.25) * 0.6, square(note("E6"), b, 0.25) * env(len(b), 0.001, 0.12)])
    return lowpass(x, 6000)


def star():
    t = t_(0.5)
    x = sum(sine(note("E6") * k, t) / k**1.5 for k in (1, 2, 3, 4.2))
    return x * env(len(t), 0.002, 0.15)


def deliver():
    out = np.zeros(int(0.9 * RATE))
    for k, n in enumerate(["C5", "E5", "G5", "C6"]):
        t = t_(0.5 if k == 3 else 0.14)
        tone = square(note(n), t, 0.5) * 0.5 + tri(note(n) * 2, t) * 0.3
        place(out, tone * env(len(t), 0.002, 0.25 if k == 3 else 0.1), k * 0.08)
    return lowpass(out, 7000)


def levelup():
    out = np.zeros(int(1.6 * RATE))
    seq = [("G4", 0), ("C5", 0.1), ("E5", 0.2), ("G5", 0.3), ("E5", 0.45), ("G5", 0.55)]
    for n, at in seq:
        t = t_(0.18)
        place(out, (square(note(n), t, 0.25) * 0.5) * env(len(t), 0.002, 0.12), at)
    t = t_(0.9)
    chord = sum(square(note(n), t, 0.5) for n in ("C5", "E5", "G5", "C6")) / 4
    vibrato = 1 + 0.004 * np.sin(2 * np.pi * 6 * t)
    chord += sum(saw(note(n) * vibrato, t) for n in ("C4", "G4")) * 0.15
    place(out, chord * env(len(t), 0.01, 0.4), 0.7)
    return lowpass(out, 6500)


def crash():
    t = t_(0.9)
    thud = sine(110 * np.exp(-t * 6) + 40, t) * env(len(t), 0.001, 0.12)
    crunch = lowpass2(noise(len(t)), 2500 * np.exp(-t * 4) + 300) * env(len(t), 0.001, 0.09)
    clang = sum(sine(f, t) / (k + 1) for k, f in enumerate((523, 1187, 1741, 2633))) * env(len(t), 0.001, 0.18)
    rattle = highpass(noise(len(t)), 3000) * env(len(t), 0.02, 0.25) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * t)))
    return thud * 1.4 + crunch * 1.6 + clang * 0.3 + rattle * 0.08


def hit():
    t = t_(0.22)
    return sine(170 * np.exp(-t * 18) + 60, t) * env(len(t), 0.001, 0.05) + lowpass2(noise(len(t)), 1500) * env(len(t), 0.001, 0.02)


def nearmiss():
    t = t_(0.6)
    sweep = 400 + 2600 * np.sin(np.pi * t / 0.6) ** 2
    whoosh = highpass(lowpass2(noise(len(t)), sweep), sweep * 0.4)
    return whoosh * np.sin(np.pi * t / 0.6) ** 1.5


def boost():
    t = t_(1.6)
    f = 90 + 260 * (1 - np.exp(-t * 2.5))
    roar = saw(f, t) * 0.5 + saw(f * 1.01, t) * 0.5
    jet = lowpass(noise(len(t)), 1500 + 3000 * t / 1.6)
    return lowpass(roar, 2200) * env(len(t), 0.05, None, 0.4) + jet * env(len(t), 0.1, None, 0.5) * 0.8


def thief():
    """A cheeky two-note 'nee-naw' alarm."""
    out = np.zeros(int(1.2 * RATE))
    for k in range(4):
        t = t_(0.28)
        place(out, square(note("A5" if k % 2 == 0 else "E5"), t, 0.5) * env(len(t), 0.005, None, 0.03), k * 0.3)
    return lowpass(out, 4000)


def engine():
    """One second of a little two-stroke putt. 30 firings a second, whole cycles: loops seamlessly."""
    seconds, firing = 1.0, 30
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    out = np.zeros(n)
    period = RATE // firing
    for k in range(firing):
        i = k * period
        m = min(period, n - i)
        tt = np.arange(m) / RATE
        level = 0.8 + 0.4 * rng.random()  # uneven firings sound mechanical
        pulse = np.exp(-tt * 90) * np.sin(2 * np.pi * (95 + 10 * rng.random()) * tt) * level
        out[i : i + m] += pulse
    body = out + 0.25 * np.sin(2 * np.pi * 60 * t) * np.sin(2 * np.pi * firing * t) ** 2
    hiss = lowpass(noise(n), 900) * 0.08
    x = lowpass(body + hiss, 1800)
    fade = int(0.005 * RATE)  # smooth the loop point
    x[:fade] = x[:fade] * np.linspace(0, 1, fade) + x[-fade:] * np.linspace(1, 0, fade)
    return x


# ---------------------------------------------------------------- music

BPM = 128
BEAT = 60 / BPM


def music():
    """16 bars, I-V-vi-IV then IV-V-iii-vi, chiptune-ish: kick/snare/hats, a bouncing bass, a hook."""
    bars = 16
    n = int(bars * 4 * BEAT * RATE)
    out = np.zeros(n)
    prog = ["C", "G", "A", "F", "C", "G", "A", "F", "F", "G", "E", "A", "F", "G", "C", "C"]
    roots = {"C": "C3", "G": "G2", "A": "A2", "F": "F2", "E": "E2"}
    minor = {"A", "E"}
    for bar, chord in enumerate(prog):
        start = bar * 4 * BEAT
        root = note(roots[chord])
        third = root * (2 ** (3 / 12) if chord in minor else 2 ** (4 / 12))
        fifth = root * 2 ** (7 / 12)
        # drums
        for beat in range(4):
            at = start + beat * BEAT
            t = t_(0.25)
            if beat in (0, 2):
                place(out, sine(150 * np.exp(-t * 30) + 45, t) * env(len(t), 0.001, 0.08) * 0.9, at)
            else:
                place(out, lowpass2(highpass(noise(len(t)), 900), 5000) * env(len(t), 0.001, 0.06) * 0.4, at)
            for half in (0, 0.5):
                h = t_(0.05)
                place(out, highpass(noise(len(h)), 6000) * env(len(h), 0.001, 0.012) * 0.07, at + half * BEAT)
        # bass: root on the beat, octave bounce on the off-beat
        for eighth in range(8):
            t = t_(BEAT / 2 * 0.9)
            f = root * (2 if eighth % 2 else 1)
            place(out, lowpass(square(f, t, 0.5), 900) * env(len(t), 0.003, 0.18) * 0.32, start + eighth * BEAT / 2)
        # pad: soft triad
        t = t_(4 * BEAT)
        pad = sum(tri(f * 2, t) for f in (root, third, fifth)) / 3
        place(out, pad * env(len(t), 0.08, None, 0.2) * 0.08, start)
        # hook: a pentatonic phrase that follows the chord, 8 eighths a bar, rests on some
        scale = [0, 2, 4, 7, 9, 12]
        phrase = [0, 2, 4, 2, 5, -1, 4, 3] if bar % 2 == 0 else [5, 4, 2, -1, 3, 2, 0, -1]
        if bar >= 8:
            phrase = [p if p < 0 else min(5, p + 1) for p in phrase]
        base = note("C5")  # C major pentatonic sits over every chord here
        for eighth, step in enumerate(phrase):
            if step < 0:
                continue
            t = t_(BEAT / 2 * 0.85)
            f = base * 2 ** (scale[step] / 12)
            lead = lowpass2(square(f, t, 0.25) * 0.6 + tri(f, t) * 0.4, 3500)
            place(out, lead * env(len(t), 0.004, 0.2) * 0.17, start + eighth * BEAT / 2)
    return out


def music2():
    """A second track, so a session isn't the same loop: 112 bpm, G major, I-vi-IV-V, laid back, with a
    swung bass and a plucked arpeggio instead of a lead hook. 16 bars, seamless."""
    beat = 60 / 112
    bars = 16
    n = int(bars * 4 * beat * RATE)
    out = np.zeros(n)
    prog = ["G", "E", "C", "D"] * 4
    roots = {"G": "G2", "E": "E2", "C": "C3", "D": "D3"}
    minor = {"E"}
    for bar, chord in enumerate(prog):
        start = bar * 4 * beat
        root = note(roots[chord])
        third = root * (2 ** (3 / 12) if chord in minor else 2 ** (4 / 12))
        fifth = root * 2 ** (7 / 12)
        for b in range(4):  # softer kit: kick on 1 and 3, a rim click on 2 and 4
            at = start + b * beat
            t = t_(0.2)
            if b in (0, 2):
                place(out, sine(120 * np.exp(-t * 25) + 40, t) * env(len(t), 0.001, 0.09) * 0.8, at)
            else:
                place(out, lowpass2(highpass(noise(len(t)), 1500), 6000) * env(len(t), 0.001, 0.025) * 0.25, at)
        for k, swing in enumerate((0, 0.62, 1, 1.62, 2, 2.62, 3, 3.62)):  # swung eighths
            t = t_(beat * 0.45)
            f = root * (2 if k % 2 else 1)
            place(out, lowpass(tri(f, t), 700) * env(len(t), 0.004, 0.2) * 0.45, start + swing * beat)
        arp = [root * 4, third * 4, fifth * 4, third * 4]  # plucked, two octaves up
        for k in range(8):
            t = t_(beat * 0.5)
            f = arp[k % 4] * (2 if bar % 4 == 3 and k >= 4 else 1)
            pluck = lowpass2(square(f, t, 0.3) * 0.5 + tri(f, t) * 0.5, 2800) * env(len(t), 0.002, 0.12)
            place(out, pluck * 0.14, start + k * beat / 2)
        t = t_(4 * beat)
        place(out, sum(tri(f * 2, t) for f in (root, third, fifth)) / 3 * env(len(t), 0.1, None, 0.3) * 0.07, start)
    return out


def ambience():
    """City background, 20 s seamless loop: traffic rumble that swells and fades, birds, the odd far-off horn."""
    seconds = 20.0
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    swell = 0.6 + 0.4 * np.sin(2 * np.pi * t / seconds) ** 2  # whole cycles: loops cleanly
    out = lowpass2(noise(n), 260) * swell * 1.6
    for k in range(9):  # birds: little rising chirps
        at = (k * 2.17 + 0.6) % (seconds - 0.5)
        for c in range(2 + k % 3):
            ct = t_(0.07)
            f = 3200 + 900 * ct / 0.07 + 400 * (k % 3)
            place(out, sine(f, ct) * env(len(ct), 0.004, 0.025) * 0.06, at + c * 0.11)
    for at, (a, b) in ((7.3, ("D4", "F4")), (15.8, ("C4", "E4"))):  # two distant horns
        ht = t_(0.5)
        horn = (square(note(a), ht, 0.5) + square(note(b), ht, 0.5)) * env(len(ht), 0.02, None, 0.1)
        place(out, lowpass2(horn, 900) * 0.05, at)
    fade = int(0.05 * RATE)  # the tail is blended into the start and dropped: no click at the loop point
    looped = out[:-fade].copy()
    looped[:fade] = out[:fade] * np.linspace(0, 1, fade) + out[-fade:] * np.linspace(1, 0, fade)
    return looped


SOUNDS = {
    "click": (click, 0.7),
    "coin": (coin, 0.8),
    "star": (star, 0.75),
    "deliver": (deliver, 0.85),
    "levelup": (levelup, 0.85),
    "crash": (crash, 0.95),
    "hit": (hit, 0.85),
    "nearmiss": (nearmiss, 0.8),
    "boost": (boost, 0.85),
    "thief": (thief, 0.4),  # a square wave is loud for its peak
    "engine": (engine, 0.8),
    "music": (music, 0.8),
    "music2": (music2, 0.8),
    "ambience": (ambience, 0.6),
}


def write(name, x, peak):
    x = normal(highpass(x, 25), peak)  # no rumble or DC offset
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, name + ".wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm.tobytes())
        ogg = os.path.join(OUT, name + ".ogg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "5", ogg], check=True)
    return len(x) / RATE


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, (make, peak) in SOUNDS.items():
        seconds = write(name, make(), peak)
        print(f"{name:9s} {seconds:5.2f} s")


if __name__ == "__main__":
    main()
