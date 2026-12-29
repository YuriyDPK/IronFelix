"""Original 25-second temp score. Procedural instruments and Foley, no samples."""

from pathlib import Path
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sr = 48000
tau = 2 * np.pi
rng = np.random.default_rng(191720)
mix = np.zeros((sr * 25, 2))
sends = np.zeros_like(mix)


def time(duration):
    return np.arange(round(sr * duration)) / sr


def filter_band(y, low, high):
    return signal.sosfilt(
        signal.butter(2, [low, high], btype="bandpass", fs=sr, output="sos"), y
    )


def unit(x):
    return x / (np.mean(x * x) ** 0.5 + 1e-10)


def air(t, low, high):
    return unit(filter_band(rng.normal(size=len(t)), low, high))


def put(at, y, amp, pan=0, space=0.54):
    a = round(at * sr)
    n = min(len(y), len(mix) - a)
    src = y[:n, None] * amp * np.sqrt([1 - pan, 1 + pan])
    mix[a : a + n] += src
    sends[a : a + n] += src * space


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def bell(at, f, g):
    t = time(7)
    for partial, amp, decay in [
        (0.502, 0.64, 3.8),
        (1, 0.82, 2.4),
        (1.19, 0.56, 2),
        (1.507, 0.35, 1.8),
        (2, 1.01, 2.1),
        (2.522, 0.32, 1.3),
        (2.996, 0.26, 1.5),
        (4.13, 0.19, 0.68),
        (5.61, 0.12, 0.43),
        (6.85, 0.19, 0.37),
        (8.2, 0.09, 0.26),
    ]:
        y = (1 - np.exp(-98 * t)) * np.exp(-t / decay) * np.sin(t * tau * f * partial)
        put(at, y, g * amp, -0.38 + rng.uniform(-0.18, 0.18), 1.2)
        put(at + 0.016, y * np.cos(t * partial * 1.94), g * amp * 0.34, 0.57, 1.05)


def drum(at, amp, f=48, pan=0, decay=0.54):
    t = time(2.6)
    bend = 1.28 * (1 - np.exp(-t * 48))
    y = np.zeros_like(t)
    for mode, level in [
        (1, 1),
        (1.54, 0.58),
        (2.13, 0.36),
        (2.55, 0.18),
        (3.34, 0.12),
        (4.18, 0.1),
    ]:
        y += (
            level * np.sin(tau * (f * t + bend) * mode) * np.exp(-t * mode**0.8 / decay)
        )
    y += air(t, 64, 234) * 0.44 * np.exp(-t * 18) + air(t, 850, 3700) * 0.24 * np.exp(
        -t * 64
    )
    put(at, y * (1 - np.exp(-800 * t)), amp, pan, 0.41)


def snare(at, amp, pan):
    t = time(0.54)
    body = np.sin(tau * (173 * t + 0.35 * (1 - np.exp(-t * 90)))) + 0.69 * np.sin(
        tau * 291 * t
    )
    chain = 0.52 * air(t, 2300, 8800) + 0.34 * air(t, 480, 2500)
    y = (
        chain * np.exp(-t * 14)
        + 0.73 * body * np.exp(-t * 23)
        + 0.25 * air(t, 5000, 9700) * np.exp(-t * 72)
    )
    put(at, y * (1 - np.exp(-2300 * t)), amp, pan, 0.64)


def roll(start, end, step, amp):
    for i, at in enumerate(np.arange(start, end, step)):
        g = amp * (0.13 + 0.87 * ((at - start) / (end - start)) ** 1.25)
        snare(
            at + rng.uniform(-0.005, 0.005),
            g * rng.uniform(0.68, 1.13),
            0.44 if i % 2 else -0.36,
        )


def breath(at, duration, amp, pan):
    t = time(duration)
    peak = np.sin(np.pi * t / duration)
    y = air(t, 85, 570) * 0.73 + air(t, 700, 4600) * 0.21
    put(at, y * peak**3, amp, pan, 0.89)


def crack(at, amp):
    t = time(0.32)
    y = air(t, 450, 6400) * np.exp(-t * 61) + 0.45 * air(t, 210, 630) * np.exp(-t * 31)
    put(at, y, amp, rng.uniform(-0.66, 0.66), 0.42)


def phase(t, f, cents, depth, rate):
    vibrato = np.sin(tau * rate * t + rng.uniform(-np.pi, np.pi)) * np.minimum(1, t * 3)
    pitch = cents + depth * vibrato - 28 * np.exp(-t * 31) + 3 * np.sin(t * 7)
    return np.cumsum(tau * f / sr * 2 ** (pitch / 1200)) + rng.random() * tau


def brass(at, note, dur, amp, pan, attack=0.047, tone=1):
    """Unison desks with changing harmonic bandwidth under lip pressure."""
    f = hz(note)
    t = time(dur + 0.24)
    envelope = np.clip(t / attack, 0, 1) ** 0.78 * (0.78 + 0.22 * np.exp(-t * 5))
    envelope *= np.exp(-np.maximum(0, t - dur) * 21)
    for i in range(3):
        a = phase(t, f, (i - 1) * 7 + rng.uniform(-3, 3), 4, rng.uniform(4.3, 5.6))
        # Nonlinear lips create more upper partials on tongued attacks.
        bright = (0.69 + 0.45 * np.exp(-t * 4)) * tone
        y = np.arctan2(np.sin(a), 1.21 / bright**0.24 - np.cos(a))
        y += 0.24 * np.sin(2 * a) + 0.14 * np.sin(3 * a)
        y += filter_band(y, 620, 1420) * 1.15 * bright
        y += filter_band(y, 1480, 3120) * 0.54 * bright
        y += air(t, 830, 3430) * (0.015 + 0.05 * np.exp(-t * 17))
        y = unit(filter_band(y, 43, 4700))
        put(at + i * 0.008, y * envelope, amp * 0.51, pan + (i - 1) * 0.095, 0.69)


def men(at, chord, dur, amp, vowel):
    """Basses, baritones and tenors. Individual glottal pulses through vowel formants."""
    formants = {
        "o": [(490, 90, 1), (890, 125, 0.65), (2440, 310, 0.14), (3060, 320, 0.09)],
        "a": [(695, 117, 1), (1130, 156, 0.72), (2510, 248, 0.26), (3190, 288, 0.16)],
    }[vowel]
    t = time(dur + 0.43)
    for j, note in enumerate(chord):
        for i in range(5):
            f = hz(note)
            variation = rng.uniform(0.94, 1.045)
            a = phase(
                t, f, rng.uniform(-13, 13), rng.uniform(7, 18), rng.uniform(4, 5.4)
            )
            glottis = np.sin(a) / (1.11 - np.cos(a))
            glottis += 0.054 * rng.normal(size=len(t))
            y = 0.13 * glottis
            for freq, bw, strength in formants:
                b, d = signal.iirpeak(freq * variation, freq / bw, fs=sr)
                y += strength * signal.lfilter(b, d, glottis)
            env = np.minimum(1, t / rng.uniform(0.13, 0.41)) ** 0.81 * np.exp(
                -np.maximum(0, t - dur) * 8.7
            )
            env *= 0.87 + 0.13 * np.sin(3 * t + i)
            put(
                at + rng.uniform(0, 0.068),
                unit(y) * env,
                amp * 0.26,
                rng.uniform(-0.82, 0.82),
                0.95,
            )


def chord(at, notes, dur, amp, attack=0.055):
    for i, n in enumerate(notes):
        brass(
            at + 0.006 * i,
            n,
            dur,
            amp * (1 - i * 0.11),
            [-0.07, 0.28, -0.35, 0.49, -0.51][i],
            attack,
        )


# D pedal and a distant bell. The minor second reappears in the final cadence.
t = time(5.7)
for i, f in enumerate([36.7, 55.03, 73.43, 74.1]):
    contour = (1 - np.exp(-t * 1.14)) * np.exp(-np.maximum(0, t - 3.68) * 3.1)
    put(0, np.sin(t * tau * f) * contour, 0.235, (-1) ** i * 0.14)
put(0, air(t, 36, 151) * contour, 0.085, 0, 0.92)
bell(0.63, 146.83, 0.24)
for at, n, d in [(1.02, 53, 0.81), (1.92, 52, 0.68), (2.62, 50, 1.01)]:
    brass(at, n, d, 0.21, -0.31, 0.27, 0.68)
for at, g in [(2.56, 0.12), (2.94, 0.09), (3.32, 0.19), (3.61, 0.26), (3.74, 0.19)]:
    crack(at, g)
breath(3.21, 0.88, 0.36, -0.22)
roll(3.47, 3.96, 0.053, 0.17)

# Strike and falling type.
for at, g in [
    (4, 1.61),
    (5.48, 0.76),
    (6, 0.84),
    (6.73, 0.54),
    (7, 0.68),
    (7.5, 0.51),
    (8, 1.12),
    (9.43, 0.87),
    (10, 0.87),
    (11, 0.87),
    (11.5, 0.74),
    (12, 1.26),
    (13.5, 0.71),
    (14, 1.25),
    (15.93, 1.04),
    (17.5, 0.82),
    (18, 0.77),
    (18.75, 0.95),
    (19, 0.83),
    (20, 1.79),
]:
    drum(at, g, 43 if g > 1 else 55)
    drum(at + 0.023, g * 0.51, 72, 0.19, 0.38)
for start in [4, 14, 20]:
    crack(start, 0.92)
    t = time(3.4)
    put(
        start,
        air(t, 2600, 12900) * (1 - np.exp(-t * 85)) * np.exp(-t * 1.65),
        0.15,
        0.35,
        0.93,
    )
for at in [4.06, 4.14, 4.36, 4.5, 4.74, 5.1]:
    crack(at, 0.31)
chord(4, [26, 38, 45], 1.28, 0.43)
chord(5.5, [27, 39], 0.32, 0.33)
chord(6, [26, 38, 45], 0.91, 0.37)
brass(7, 33, 0.88, 0.32, -0.28, 0.21)
for at, d, g in [
    (5.71, 0.96, 0.16),
    (6.78, 1.25, 0.25),
    (9.12, 0.65, 0.25),
    (11.54, 0.75, 0.32),
    (13.48, 0.75, 0.22),
    (15.51, 0.77, 0.31),
    (19.27, 0.77, 0.46),
]:
    breath(at, d, g, -0.58)
    breath(at + 0.06, d * 0.88, g * 0.91, 0.62)

# The printing press gives the march its upbeats.
for at in np.arange(8.06, 9.43, 0.18):
    crack(at, 0.115)
roll(7.14, 7.99, 0.064, 0.28)
for bar in [8, 10, 16, 18]:
    for k, g in [
        (0, 0.46),
        (0.375, 0.19),
        (0.5, 0.31),
        (0.75, 0.18),
        (0.875, 0.19),
        (1, 0.37),
        (1.5, 0.32),
        (1.75, 0.24),
    ]:
        if bar + k > 19.38:
            continue
        snare(bar + k, g, 0.28)
        snare(bar + k + 0.017, g * 0.64, -0.42)
for a, n, d, g in [
    (8, [38, 45, 53, 62], 0.65, 0.46),
    (8.75, [38, 45, 53, 60], 0.16, 0.33),
    (9, [36, 43, 51, 58], 0.34, 0.38),
    (9.43, [33, 45, 52, 57], 0.45, 0.42),
    (10, [34, 41, 50, 58], 0.68, 0.46),
    (10.75, [33, 45, 52, 57], 0.18, 0.32),
    (11, [31, 43, 50, 55], 0.4, 0.4),
    (11.5, [33, 45, 49, 57], 0.36, 0.42),
]:
    chord(a, n, d, g)
roll(11.57, 11.98, 0.058, 0.22)
for a, ns, d, g, vow in [
    (11.88, [38, 45, 53], 1.92, 0.55, "o"),
    (13.91, [34, 41, 50, 53], 1.96, 0.54, "a"),
    (15.84, [31, 43, 50, 58], 1.55, 0.49, "o"),
    (17.39, [33, 45, 49, 52], 1.98, 0.61, "a"),
    (19.94, [38, 45, 50, 53], 2.65, 0.68, "a"),
]:
    men(a, ns, d, g, vow)
for a, ns, d, g in [
    (12, [26, 38, 45], 1.37, 0.32),
    (13.5, [36, 43], 0.34, 0.34),
    (14, [34, 41, 50], 1.25, 0.39),
    (15.44, [33, 45], 0.27, 0.29),
    (15.93, [31, 43, 50, 58], 0.9, 0.37),
    (17, [31, 43, 53], 0.36, 0.33),
    (17.5, [33, 45, 52, 57], 0.42, 0.37),
    (18, [33, 45, 49, 55], 0.64, 0.42),
    (18.75, [33, 45, 52, 57], 0.19, 0.33),
    (19, [33, 45, 49, 64], 0.4, 0.46),
    (20, [26, 38, 45, 53, 62], 2.02, 0.58),
]:
    chord(a, ns, d, g)
for i, at in enumerate(np.arange(18.34, 19.65, 0.113)):
    drum(at, 0.12 + 0.026 * i, 72 + i % 2 * 34, 0.39, 0.24)
roll(18.84, 19.68, 0.047, 0.31)
bell(20.025, 146.83, 0.18)

# Early reflections and two decorrelated, frequency-dependent hall tails.
for ch in range(2):
    t = time(3.85)
    noise = air(t, 60, 6250)
    ir = (noise * np.exp(-2.77 * t) + air(t, 62, 910) * np.exp(-2.05 * t) * 0.41) * (
        1 - np.exp(-21 * t)
    )
    ir[: int(sr * 0.03)] = 0
    ir = ir / np.linalg.norm(ir) * 0.55
    for delay, amp in [(0.043, 0.21), (0.063, 0.17), (0.109, 0.13), (0.141, 0.08)]:
        ir[round(sr * delay * rng.uniform(0.91, 1.11))] += amp
    feed = 0.69 * sends[:, ch] + 0.31 * sends[:, 1 - ch]
    mix[:, ch] += signal.fftconvolve(feed, ir)[: len(mix)]

# Linked leveling keeps stereo position stable at accents.
mix = signal.sosfilt(
    signal.butter(2, 27, btype="highpass", fs=sr, output="sos"), mix, axis=0
)
power = np.sqrt(
    signal.fftconvolve(
        np.mean(mix**2, axis=1), np.ones(7200) / 7200, mode="same"
    ).clip(0)
)
mix /= 1 + np.maximum(0, power[:, None] - 0.43) * 0.72
mix = np.tanh(mix * 0.295)
mix *= np.clip((24.93 - time(25)) / 0.96, 0, 1)[:, None]
mix *= 0.63 / np.max(np.abs(mix))
wavfile.write(Path(sys.argv[1]), sr, np.round(mix * 32767).astype("<i2"))
