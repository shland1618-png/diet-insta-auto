"""저작권 걱정 없는 배경음악(로파이 느낌)을 직접 합성합니다.
사용법: python scripts/make_music.py 출력.wav [seed] [길이초]
"""
import sys, wave
import numpy as np

SR = 44100


def env(n, a=0.01, r=0.3):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / r)
    return e


def note(freq, dur, kind="tri", a=0.01, r=0.4, vol=0.2):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "tri":
        w = 2 * np.abs(2 * ((t * freq) % 1) - 1) - 1
    else:
        w = np.sin(2 * np.pi * freq * t)
    return w * env(n, a, r) * vol


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def make(path, seed=0, length=26):
    rng = np.random.default_rng(seed)
    bpm = 84 + seed % 8
    beat = 60 / bpm
    keys = [0, 2, 5, 7, 9][seed % 5]
    # I-vi-IV-V7 느낌의 7화음 진행
    prog = [[60, 64, 67, 71], [57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65]]
    n = int(length * SR)
    mix = np.zeros(n + SR * 8)
    bar = beat * 4
    t0 = 0.0; i = 0
    while t0 < length:
        ch = [m + keys - 12 * (keys > 6) for m in prog[i % 4]]
        s = int(t0 * SR)
        for m in ch:  # 패드
            x = note(hz(m), bar * 1.1, "sine", a=0.3, r=1.5, vol=0.05)
            mix[s:s + len(x)] += x
        b = note(hz(ch[0] - 24), bar, "sine", a=0.02, r=0.8, vol=0.18)  # 베이스
        mix[s:s + len(b)] += b
        for k in range(8):  # 아르페지오
            if rng.random() < 0.75:
                m = ch[rng.integers(0, 4)] + 12
                x = note(hz(m), beat, "tri", a=0.005, r=0.25, vol=0.045)
                ss = s + int(k * beat / 2 * SR); mix[ss:ss + len(x)] += x
        for k in range(4):  # 킥, 하이햇
            ss = s + int(k * beat * SR)
            if k in (0, 2):
                kn = int(0.25 * SR); tt = np.arange(kn) / SR
                kick = np.sin(2 * np.pi * (50 + 60 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12) * 0.35
                mix[ss:ss + kn] += kick
            hn = int(0.05 * SR)
            hat = rng.standard_normal(hn) * np.exp(-np.arange(hn) / SR * 80) * 0.03
            h2 = ss + int(beat / 2 * SR); mix[h2:h2 + hn] += hat
        t0 += bar; i += 1
    mix = mix[:n]
    # 따뜻하게: 간단한 저역 통과 + 페이드
    k = np.ones(6) / 6; mix = np.convolve(mix, k, mode="same")
    fade = int(1.5 * SR); mix[:fade] *= np.linspace(0, 1, fade); mix[-fade:] *= np.linspace(1, 0, fade)
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.8
    st = np.stack([mix, mix], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    make(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0, float(sys.argv[3]) if len(sys.argv) > 3 else 26)
