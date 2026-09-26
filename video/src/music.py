"""合成背景音乐（Am-F-C-G 氛围铺底 + 渐强节奏）与转场呼啸音效"""
import numpy as np, wave
from timeline import plan, T

SR = 44100
PL = plan(); TOTAL = PL[-1]["start"] + PL[-1]["dur"]
N = int(TOTAL * SR) + SR
t = np.arange(N) / SR
rng = np.random.default_rng(7)

def note(m): return 440 * 2 ** ((m - 69) / 12)
def lp(x, a):  # 一阶低通（向量化近似：指数滑动平均用卷积核实现）
    k = int(4 / a); ker = np.exp(-a * np.arange(k)); ker /= ker.sum()
    return np.convolve(x, ker, mode="same")

BPM = 96; beat = 60 / BPM; bar = 4 * beat
chords = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]   # Am F C G
roots = [45, 41, 48, 43]
chord_len = 2 * bar

pad = np.zeros(N); bass = np.zeros(N)
for ci in range(int(TOTAL / chord_len) + 2):
    c = chords[ci % 4]; s0 = ci * chord_len
    i0, i1 = int(s0 * SR), min(N, int((s0 + chord_len + 1.2) * SR))
    if i0 >= N: break
    tt = t[i0:i1] - s0
    env = np.minimum(1, tt / 0.9) * np.clip((chord_len + 1.2 - tt) / 1.2, 0, 1)
    for m in c:
        f = note(m)
        for det in (-0.12, 0.12):
            ph = 2 * np.pi * f * (1 + det / 100) * tt
            pad[i0:i1] += env * (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * 0.05
    # 8 分音符贝斯脉冲
    fb = note(roots[ci % 4])
    for k in range(16):
        bs = s0 + k * beat / 2
        j0, j1 = int(bs * SR), min(N, int((bs + beat / 2) * SR))
        if j0 >= N: break
        u = t[j0:j1] - bs
        bass[j0:j1] += np.sin(2 * np.pi * fb * u) * np.exp(-u * 7) * 0.22

kick = np.zeros(N); hat = np.zeros(N)
nb = int(TOTAL / beat) + 1
for b in range(nb):
    bs = b * beat
    j0 = int(bs * SR); j1 = min(N, j0 + int(0.35 * SR))
    if j0 >= N: break
    u = t[j0:j1] - bs
    f = 45 + 80 * np.exp(-u * 30)
    kick[j0:j1] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-u * 9) * 0.5
    for off in (0, beat / 2):
        h0 = int((bs + off) * SR); h1 = min(N, h0 + int(0.05 * SR))
        if h0 >= N: continue
        nz = rng.standard_normal(h1 - h0); nz = np.diff(nz, prepend=0)
        hat[h0:h1] += nz * np.exp(-np.arange(h1 - h0) / SR * 70) * (0.05 if off else 0.03)

# 编排：按场景开关层
start = {p["id"]: p["start"] for p in PL}
def gate(a, b, fade=0.8):
    g = np.clip((t - a) / fade, 0, 1) * np.clip((b - t) / fade, 0, 1); return g
g_hat = gate(start["s2_single"], start["s8_outro"] + 0.5)
g_bass = gate(start["s3_cycle"], start["s8_outro"] + 0.8)
g_kick = gate(start["s4_v8"], start["s8_outro"] + 0.3, 0.3)
master = np.clip(t / 1.5, 0, 1) * np.clip((TOTAL - t) / 2.5, 0, 1)
music = (lp(pad, 0.02) * 1.0 + bass * g_bass + kick * g_kick * 0.8 + hat * g_hat) * master
music /= np.abs(music).max() + 1e-9; music *= 0.7

# 转场呼啸 + 片头冲击
sfx = np.zeros(N)
for p in PL[1:]:
    c = p["start"] + T / 2; a, b = c - 0.55, c + 0.45
    i0, i1 = int(a * SR), int(b * SR); u = (t[i0:i1] - a) / (b - a)
    nz = rng.standard_normal(i1 - i0)
    env = np.sin(np.pi * u) ** 2
    sw = lp(nz, 0.08 + 0.5 * 0) * 3
    sfx[i0:i1] += sw * env * 0.35
i1 = int(1.2 * SR); u = t[:i1]
sfx[:i1] += np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-u * 8)) / SR) * np.exp(-u * 3.5) * 0.6

def save(name, x):
    x = np.clip(x, -1, 1); st = np.stack([x, x], 1)
    with wave.open(name, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
save("audio/music.wav", music); save("audio/sfx.wav", sfx)
print("music", TOTAL)
