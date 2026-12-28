"""
UNBOUND — Automated Voice & Foley Mastering Processor for audio_drop/
Whenever you drop raw phone recordings into Unbound/audio_drop/ matching the PDF guide,
run this script to automatically trim silence, normalize, apply kid/monster pitch-shift
and dark wooden hall reverb, and install clean WAV assets straight into game/assets/audio/!
"""
import os
import glob
import wave
import subprocess
import numpy as np

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DROP_DIR = os.path.join(REPO_ROOT, "audio_drop")
OUT_DIR = os.path.join(REPO_ROOT, "game", "assets", "audio")
SR = 22050

# Mapping drop base filename -> (target game asset, pitch_factor, reverb_wet)
AUDIO_MAP = {
    "hey_01":        ("sfx_ping.wav",          1.22, 0.25),
    "can_clatter":   ("sfx_can_clatter.wav",   1.00, 0.22),
    "step_wood":     ("sfx_step_wood.wav",     1.15, 0.14),
    "step_water":    ("sfx_step_water.wav",    1.10, 0.26),
    "matron_stomp":  ("sfx_matron_stomp.wav",  0.68, 0.35),
    "matron_alert":  ("sfx_matron_alert.wav",  0.62, 0.42),
    "matron_spot":   ("sfx_matron_alert.wav",  0.60, 0.45),
    "lantern_click": ("sfx_checkpoint.wav",    1.00, 0.20),
    "creak_wood":    ("sfx_crank.wav",         0.82, 0.30),
}


def load_wav_mono(path: str) -> np.ndarray:
    with wave.open(path, "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        fr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    else:
        data = np.frombuffer(raw, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    if fr != SR:
        new_len = int(len(data) * SR / fr)
        data = np.interp(np.linspace(0, len(data) - 1, new_len), np.arange(len(data)), data).astype(np.float32)
    return data


def apply_pitch_and_reverb(sig: np.ndarray, pitch: float, wet: float) -> np.ndarray:
    # Trim leading/trailing silence
    thresh = np.max(np.abs(sig)) * 0.04
    nz = np.where(np.abs(sig) > thresh)[0]
    if len(nz) > 10:
        sig = sig[max(0, nz[0] - 400):min(len(sig), nz[-1] + 800)]
    # Resample pitch shift
    if abs(pitch - 1.0) > 0.01:
        n_out = max(128, int(len(sig) / pitch))
        sig = np.interp(np.linspace(0, len(sig) - 1, n_out), np.arange(len(sig)), sig).astype(np.float32)
    # Multi-tap dark architectural hall reverb tail
    tail = np.zeros(len(sig) + int(SR * 0.55), dtype=np.float32)
    tail[:len(sig)] += sig
    for delay_ms, gain in [(48, 0.42), (105, 0.28), (185, 0.18), (290, 0.11)]:
        d = int(SR * delay_ms / 1000.0)
        tail[d:d + len(sig)] += sig * (gain * wet)
    peak = np.max(np.abs(tail)) + 1e-6
    return (tail / peak * 0.88).astype(np.float32)


def process_all():
    os.makedirs(OUT_DIR, exist_ok=True)
    processed = 0
    for base, (dst_name, pitch, wet) in AUDIO_MAP.items():
        matches = glob.glob(os.path.join(DROP_DIR, f"{base}.*"))
        if not matches:
            continue
        src = matches[0]
        wav_src = src
        tmp_wav = None
        if not src.lower().endswith(".wav"):
            tmp_wav = os.path.join(DROP_DIR, f"_tmp_{base}.wav")
            res = subprocess.run(["ffmpeg", "-y", "-i", src, "-ac", "1", "-ar", str(SR), tmp_wav], capture_output=True)
            if res.returncode != 0:
                print(f"[SKIP] Need ffmpeg to convert {src}; save as .wav or install ffmpeg.")
                continue
            wav_src = tmp_wav
        sig = load_wav_mono(wav_src)
        mastered = apply_pitch_and_reverb(sig, pitch, wet)
        pcm = np.clip(mastered * 32767.0, -32768, 32767).astype(np.int16)
        dst = os.path.join(OUT_DIR, dst_name)
        with wave.open(dst, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
        if tmp_wav and os.path.exists(tmp_wav):
            os.remove(tmp_wav)
        print(f"[MASTERED] {os.path.basename(src)} -> game/assets/audio/{dst_name}")
        processed += 1
    print(f"Processed {processed} custom user recording(s) from audio_drop/.")


if __name__ == "__main__":
    process_all()
