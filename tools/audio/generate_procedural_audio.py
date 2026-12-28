"""
UNBOUND — Procedural Horror Soundscape & Foley Synthesizer (Phase 3)
Generates crisp, atmospheric stereo/mono 16-bit WAV loops & SFX directly into game/assets/audio/
so Chapter 1 sounds genuinely haunting right out of the box — and seamlessly supports overriding
with your personal voice/Foley recordings from audio_drop/ later!
"""
import os
import wave
import math
import numpy as np

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "audio"))
os.makedirs(OUT_DIR, exist_ok=True)
SR = 22050


def save_wav(name: str, samples: np.ndarray):
    peak = np.max(np.abs(samples)) + 1e-6
    if peak > 0.95:
        samples = samples / peak * 0.92
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    path = os.path.join(OUT_DIR, name)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"Synthesized audio: {name} ({len(pcm) / SR:.2f}s)")


def lowpass(x: np.ndarray, cutoff_hz: float) -> np.ndarray:
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / SR
    a = dt / (rc + dt)
    y = np.zeros_like(x)
    prev = 0.0
    for i in range(len(x)):
        prev = prev + a * (x[i] - prev)
        y[i] = prev
    return y


def make_loop_crossfade(x: np.ndarray, fade_sec: float = 0.35) -> np.ndarray:
    n = int(fade_sec * SR)
    if n * 2 >= len(x):
        return x
    head = x[:n]
    tail = x[-n:]
    w = np.linspace(0.0, 1.0, n, dtype=np.float32)
    blended = tail * (1.0 - w) + head * w
    return np.concatenate([blended, x[n:-n]])


def gen_amb_rain():
    rng = np.random.default_rng(1)
    n = int(SR * 8.0)
    white = rng.normal(0.0, 1.0, n).astype(np.float32)
    rain_bed = lowpass(white, 2400.0) * 0.30 - lowpass(white, 340.0) * 0.16
    wind = lowpass(rng.normal(0.0, 1.0, n).astype(np.float32), 180.0) * 0.42
    t = np.linspace(0.0, 8.0, n, endpoint=False, dtype=np.float32)
    swell = 0.72 + 0.28 * np.sin(2.0 * math.pi * t / 4.0)
    sig = make_loop_crossfade(rain_bed * swell + wind * 0.65)
    save_wav("amb_1a_rain.wav", sig * 0.65)


def gen_amb_dorm():
    rng = np.random.default_rng(2)
    n = int(SR * 8.0)
    t = np.linspace(0.0, 8.0, n, endpoint=False, dtype=np.float32)
    # Eerie low hollow room drone + muffled wind draft
    drone = (np.sin(2 * math.pi * 54.0 * t) * 0.20 + np.sin(2 * math.pi * 81.2 * t) * 0.12)
    draft = lowpass(rng.normal(0, 1, n).astype(np.float32), 280.0) * 0.35
    sig = make_loop_crossfade(drone * (0.7 + 0.3 * np.sin(2 * math.pi * t / 4.0)) + draft)
    save_wav("amb_1b_dorm.wav", sig * 0.55)


def gen_amb_furnace():
    rng = np.random.default_rng(3)
    n = int(SR * 6.0)
    t = np.linspace(0.0, 6.0, n, endpoint=False, dtype=np.float32)
    roar = lowpass(rng.normal(0, 1, n).astype(np.float32), 220.0) * 0.85
    # Random hearth ember crackles
    crackle = np.zeros(n, dtype=np.float32)
    for _ in range(42):
        idx = int(rng.integers(100, n - 500))
        burst = rng.normal(0, 1, 220).astype(np.float32) * np.exp(-np.linspace(0, 9, 220))
        crackle[idx:idx + 220] += burst * 0.35
    sig = make_loop_crossfade(roar * (0.8 + 0.2 * np.sin(2 * math.pi * t * 1.5)) + crackle)
    save_wav("amb_1c_furnace.wav", sig * 0.72)


def gen_amb_cellar():
    rng = np.random.default_rng(4)
    n = int(SR * 8.0)
    t = np.linspace(0.0, 8.0, n, endpoint=False, dtype=np.float32)
    hum = np.sin(2 * math.pi * 42.0 * t) * 0.28 + np.sin(2 * math.pi * 63.0 * t) * 0.15
    drips = np.zeros(n, dtype=np.float32)
    for drop_t in [0.9, 2.4, 4.1, 5.7, 7.1]:
        idx = int(drop_t * SR)
        dt = np.linspace(0, 0.16, int(0.16 * SR), dtype=np.float32)
        freq = 950.0 + 1800.0 * (dt / 0.16)
        blip = np.sin(2 * math.pi * freq * dt) * np.exp(-dt * 28.0) * 0.45
        drips[idx:idx + len(blip)] += blip
    sig = make_loop_crossfade(hum + drips + lowpass(rng.normal(0, 1, n).astype(np.float32), 140.0) * 0.3)
    save_wav("amb_1d_cellar.wav", sig * 0.65)


def gen_sfx_all():
    rng = np.random.default_rng(10)
    # 1. Soft wood footstep
    t = np.linspace(0, 0.12, int(0.12 * SR), dtype=np.float32)
    step_w = (np.sin(2 * math.pi * 165.0 * t) * 0.6 + lowpass(rng.normal(0, 1, len(t)).astype(np.float32), 900) * 0.5) * np.exp(-t * 38.0)
    save_wav("sfx_step_wood.wav", step_w * 0.55)

    # 2. Shallow cellar water splash step
    t = np.linspace(0, 0.22, int(0.22 * SR), dtype=np.float32)
    step_wat = (lowpass(rng.normal(0, 1, len(t)).astype(np.float32), 2600) - lowpass(rng.normal(0, 1, len(t)).astype(np.float32), 450)) * np.exp(-t * 16.0)
    save_wav("sfx_step_water.wav", step_wat * 0.65)

    # 3. Co-op Ping ("Hey!" warm haunting flute-like vocal cue until user drops hey_01!)
    t = np.linspace(0, 0.34, int(0.34 * SR), dtype=np.float32)
    f = 580.0 + 160.0 * np.exp(-t * 9.0)
    ping = (np.sin(2 * math.pi * f * t) + 0.3 * np.sin(4 * math.pi * f * t)) * np.sin(math.pi * t / 0.34) * np.exp(-t * 4.5)
    save_wav("sfx_ping.wav", ping * 0.62)

    # 4. Metallic Tin Can Clatter (distraction throw!)
    t = np.linspace(0, 0.65, int(0.65 * SR), dtype=np.float32)
    can = np.zeros_like(t)
    for offset, amp in [(0.0, 1.0), (0.14, 0.55), (0.26, 0.32), (0.37, 0.18)]:
        i0 = int(offset * SR)
        dt = np.linspace(0, 0.18, min(len(t) - i0, int(0.18 * SR)), dtype=np.float32)
        ring = (np.sin(2 * math.pi * 1340 * dt) + 0.7 * np.sin(2 * math.pi * 2180 * dt) + 0.5 * np.sin(2 * math.pi * 3420 * dt)) * np.exp(-dt * 22.0)
        can[i0:i0 + len(ring)] += ring * amp
    save_wav("sfx_can_clatter.wav", can * 0.85)

    # 5. The Matron heavy booming footstep
    t = np.linspace(0, 0.42, int(0.42 * SR), dtype=np.float32)
    stomp = (np.sin(2 * math.pi * (78.0 - 38.0 * t) * t) * np.exp(-t * 8.5) + lowpass(rng.normal(0, 1, len(t)).astype(np.float32), 260) * np.exp(-t * 14.0))
    save_wav("sfx_matron_stomp.wav", stomp * 0.90)

    # 6. The Matron alert / spotted horror string sting!
    t = np.linspace(0, 1.1, int(1.1 * SR), dtype=np.float32)
    sting = (np.sin(2 * math.pi * 92 * t) * 0.6 + np.sin(2 * math.pi * 98.5 * t) * 0.5 + np.sin(2 * math.pi * 311 * t) * 0.35) * (1.0 - np.exp(-t * 18.0)) * np.exp(-t * 2.4)
    save_wav("sfx_matron_alert.wav", sting * 0.88)

    # 7. Checkpoint Lantern Ignite & Sluice Crank Ratchet
    t = np.linspace(0, 0.55, int(0.55 * SR), dtype=np.float32)
    ignite = (lowpass(rng.normal(0, 1, len(t)).astype(np.float32), 1400) * np.exp(-t * 6.5) + np.sin(2 * math.pi * 440 * t) * np.exp(-t * 5.0) * 0.35 + np.sin(2 * math.pi * 660 * t) * np.exp(-t * 4.5) * 0.25)
    save_wav("sfx_checkpoint.wav", ignite * 0.72)

    t = np.linspace(0, 0.20, int(0.20 * SR), dtype=np.float32)
    crank = (np.sin(2 * math.pi * 240 * t) + 0.6 * np.sin(2 * math.pi * 780 * t)) * np.exp(-t * 24.0)
    save_wav("sfx_crank.wav", crank * 0.65)


if __name__ == "__main__":
    gen_amb_rain()
    gen_amb_dorm()
    gen_amb_furnace()
    gen_amb_cellar()
    gen_sfx_all()
    print("All Phase 3 procedural horror audio assets generated!")
