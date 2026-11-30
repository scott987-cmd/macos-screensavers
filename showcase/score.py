"""An original stereo score synthesized for the comparison cut, at 48 kHz."""

import wave

import numpy as np

RATE = 48000


def pitch(midi):
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


def soundtrack(path, cues):
    length = sum(seconds for _, seconds in cues)
    result = np.zeros((round(RATE * length), 2), np.float32)
    rng = np.random.default_rng(83)

    def mix(start, sound, pan=0):
        offset = round(start * RATE)
        count = min(len(sound), len(result) - offset)
        if count > 0:
            result[offset : offset + count] += sound[:count, None] * np.sqrt(
                [(1 - pan) / 2, (1 + pan) / 2]
            )

    def clock(seconds):
        return np.arange(round(RATE * seconds), dtype=np.float32) / RATE

    # Slowly bowed fifths, alternating bass roots and a felt-key melody. Delay taps
    # place the keys to either side without putting a repetitive drum under every cut.
    roots = [38, 34, 41, 36]
    position = 0.0
    for i, (name, seconds) in enumerate(cues):
        root = roots[i % len(roots)]
        t = clock(seconds + 0.85)
        swell = np.minimum(1.0, t / 0.75) * np.clip((seconds + 0.85 - t) / 1.15, 0, 1)
        for voice, interval in enumerate([0, 7, 14]):
            freq = pitch(root + interval)
            phase = 2 * np.pi * (freq * t + 0.14 * np.sin(t * 0.72 + voice))
            bow = (
                np.sin(phase)
                + 0.17 * np.sin(2 * phase + 0.35)
                + 0.065 * np.sin(3 * phase)
            ) * swell
            mix(
                position,
                bow * [0.066, 0.043, 0.031][voice],
                [-0.19, 0.31, -0.38][voice],
            )
        for j, note in enumerate([19, 14, 21, 17]):
            start = position + j * 1.43 + 0.18
            if start > position + seconds - 0.65:
                break
            k = clock(2.65)
            freq = pitch(root + note + (12 if i % 3 == 1 else 0))
            env = (1 - np.exp(-k * 170)) * np.exp(-k * 2.1)
            tone = np.zeros_like(k)
            for ratio, amp in [(1, 1), (2.002, 0.31), (3.008, 0.11), (4.017, 0.04)]:
                tone += (
                    amp
                    * np.sin(2 * np.pi * freq * ratio * k)
                    * np.exp(-0.9 * (ratio - 1) * k)
                )
            tone *= 0.087 * env
            for delay, gain, pan in [
                (0, 1.0, -0.13),
                (0.15, 0.26, 0.62),
                (0.34, 0.14, -0.59),
            ]:
                mix(start + delay, tone * gain, pan)
        # A filtered noise wash rises and falls with the sea and rain passages.
        if name in {"TideWatch", "RainTram", "KoiGarden"}:
            t = clock(seconds)
            for pan in [-0.62, 0.62]:
                grain = rng.normal(0, 1, len(t)).astype(np.float32)
                air = np.convolve(grain, np.hanning(29) / 14, mode="same")
                drift = (0.48 + 0.35 * np.cos(2 * np.pi * t / 3.7 + pan)) * np.sin(
                    np.pi * t / seconds
                ) ** 0.7
                mix(position, 0.055 * air * drift, pan)
        position += seconds
    fade = np.minimum(1.0, np.arange(len(result)) / (0.22 * RATE))
    fade *= np.minimum(1.0, np.arange(len(result))[::-1] / (1.05 * RATE))
    result *= fade[:, None]
    # Soft saturation and peak headroom for the subsequent AAC encode.
    result = np.tanh(1.15 * result)
    result *= 0.72 / max(0.001, float(np.abs(result).max()))
    with wave.open(str(path), "wb") as output:
        output.setparams((2, 2, RATE, 0, "NONE", ""))
        output.writeframes((result * 32767).astype("<i2").tobytes())
