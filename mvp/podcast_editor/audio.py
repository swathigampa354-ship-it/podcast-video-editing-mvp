"""Original speech normalization, deterministic synthesized ducked music bed and SFX."""
from __future__ import annotations

import math
import wave
from pathlib import Path
import numpy as np

from .util import run


def read_wav_float(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if sw == 2:
        arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 4:
        arr = np.frombuffer(raw, dtype="<f4").astype(np.float32)
    else:
        raise ValueError(f"Unsupported sample width {sw}")
    arr = arr.reshape(-1, ch)
    if ch == 1:
        arr = np.repeat(arr, 2, axis=1)
    return arr, sr


def write_wav_16(path: Path, audio: np.ndarray, sr: int = 48000):
    audio = np.clip(audio, -0.9999, 0.9999)
    pcm = np.rint(audio * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def rms_db(audio: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(np.square(audio.astype(np.float64)))))
    return 20.0 * math.log10(max(r, 1e-12))


def peak_db(audio: np.ndarray) -> float:
    p = float(np.max(np.abs(audio.astype(np.float64))))
    return 20.0 * math.log10(max(p, 1e-12))


def normalize_speech(raw_video: Path, out_wav: Path) -> np.ndarray:
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_video), "-vn",
        "-af", "aresample=48000:async=0,highpass=f=65,loudnorm=I=-16:TP=-1.8:LRA=9",
        "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(out_wav),
    ]
    r = run(cmd)
    if r["exit"] != 0:
        raise RuntimeError(f"Speech normalization failed: {r['stderr']}")
    speech, sr = read_wav_float(out_wav)
    assert sr == 48000
    return speech


def synth_bed(n: int, sr: int, seed: int = 2026, target_rms_db: float = -34.0) -> np.ndarray:
    """Warm, restrained original ambient bed: pads, soft pulse, sparse plucks, air."""
    t = np.arange(n, dtype=np.float32) / float(sr)
    bed = np.zeros((n, 2), dtype=np.float32)
    chords = [
        (0.0, 5.2, [110.00, 164.81, 220.00, 261.63]),   # A minor
        (5.2, 10.4, [87.31, 130.81, 174.61, 220.00]),   # F major
        (10.4, 15.6, [130.81, 196.00, 261.63, 329.63]), # C major
        (15.6, 20.8, [98.00, 146.83, 196.00, 246.94]),  # G major
    ]
    for ci, (s, e, freqs) in enumerate(chords):
        i0, i1 = int(s * sr), min(n, int(e * sr))
        tt = t[i0:i1]
        seg = np.zeros((i1 - i0, 2), dtype=np.float32)
        fade = np.minimum(1.0, np.minimum(tt - s, e - tt) / 0.45)
        fade = np.clip(fade, 0.0, 1.0) ** 1.4
        for fi, f in enumerate(freqs):
            amp = 0.24 / (1.0 + 0.22 * fi)
            phase = 0.7 * ci + 0.9 * fi
            for side, det in ((0, 0.9988), (1, 1.0012)):
                w = 2.0 * math.pi * f * det
                sig = np.sin(w * tt + phase + 0.15 * side) + 0.11 * np.sin(2.0 * w * tt + phase)
                seg[:, side] += (amp * sig).astype(np.float32)
        lfo = (0.86 + 0.14 * np.sin(2.0 * math.pi * 0.23 * tt)).astype(np.float32)
        bed[i0:i1] += seg * (fade * lfo)[:, None]
    # soft low pulse on a 96 BPM grid
    beat = 60.0 / 96.0
    bt = t % beat
    pulse = np.exp(-bt / 0.14) * (0.7 + 0.3 * np.sin(2.0 * math.pi * 0.5 * t))
    roots = np.interp(t, [0.0, 5.2, 10.4, 15.6, 20.8], [55.0, 43.65, 65.41, 49.0, 49.0])
    phase = 2.0 * math.pi * np.cumsum(roots, dtype=np.float64) / float(sr)
    sub = (0.055 * pulse * np.sin(phase)).astype(np.float32)
    bed[:, 0] += sub
    bed[:, 1] += sub
    # sparse octave plucks locked to half-beats
    pluck_period = beat / 2.0
    pluck_idx = np.arange(0, 20.8, pluck_period)
    octaves = {
        0: [440.00, 523.25, 659.25],
        1: [349.23, 440.00, 523.25],
        2: [523.25, 659.25, 783.99],
        3: [392.00, 493.88, 587.33],
    }
    for k, pt in enumerate(pluck_idx):
        ci = min(3, int(pt / 5.2))
        f = octaves[ci][k % 3]
        i0 = int(pt * sr)
        ln = min(int(0.42 * sr), n - i0)
        if ln <= 0:
            continue
        tt = np.arange(ln, dtype=np.float32) / float(sr)
        env = np.exp(-tt / 0.11) * np.minimum(1.0, tt / 0.004)
        tone = (0.022 * env * (np.sin(2 * math.pi * f * tt) + 0.18 * np.sin(4 * math.pi * f * tt))).astype(np.float32)
        side = k % 2
        bed[i0:i0 + ln, side] += tone
    # very quiet airy texture (deterministic, filtered noise)
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n).astype(np.float32)
    kernel = np.ones(64, dtype=np.float32) / 64.0
    air = np.convolve(noise, kernel, mode="same") * (0.006 * (0.7 + 0.3 * np.sin(2 * math.pi * 0.17 * t)))
    bed[:, 0] += air
    bed[:, 1] += np.roll(air, 97)
    # normalize pre-duck RMS
    cur = rms_db(bed)
    scale = 10.0 ** ((target_rms_db - cur) / 20.0)
    bed *= scale
    # global fades
    fi = int(0.22 * sr)
    fo = int(0.75 * sr)
    bed[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    bed[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    return bed


def duck_envelope(speech: np.ndarray, sr: int, depth: float = 0.78) -> np.ndarray:
    """RMS sidechain ducking with fast attack / gentle release, computed on 5 ms blocks."""
    block = 240
    n = speech.shape[0]
    nb = (n + block - 1) // block
    padded = np.zeros((nb * block, 2), dtype=np.float32)
    padded[:n] = speech
    sq = np.mean(np.square(padded.reshape(nb, block, 2)), axis=(1, 2))
    rms = np.sqrt(sq)
    env = np.clip((rms - 0.010) / 0.065, 0.0, 1.0)
    env = np.sqrt(env)
    attack_blocks = 10    # 50 ms
    release_blocks = 64   # 320 ms
    down_step = (1.0 - depth) / float(attack_blocks)
    up_step = (1.0 - depth) / float(release_blocks)
    g = 1.0
    gains = np.empty(nb, dtype=np.float32)
    for i, e in enumerate(env):
        target = 1.0 - depth * float(e)
        if target < g:
            g = max(target, g - down_step)
        else:
            g = min(target, g + up_step)
        gains[i] = g
    block_centers = np.arange(nb, dtype=np.float32) * block + block / 2.0
    sample_positions = np.arange(n, dtype=np.float32)
    return np.interp(sample_positions, block_centers, gains).astype(np.float32)


def synth_sfx(n: int, sr: int, plan: dict, seed: int = 4242) -> tuple[np.ndarray, dict]:
    cues = plan.get("audio_cues", {})
    sfx = np.zeros((n, 2), dtype=np.float32)
    rng = np.random.default_rng(seed)
    whooshes = [int(f) for f in cues.get("whooshes", [])]
    ticks = [int(f) for f in cues.get("ticks", [])]
    payoff_frames = [int(f) for f in cues.get("payoff", [])]
    for k, frame in enumerate(whooshes):
        center = frame / float(plan.get("fps", 30))
        dur = 0.40
        i0 = int(round((center - 0.16) * sr))
        ln = int(round(dur * sr))
        i0 = max(0, i0)
        ln = min(ln, n - i0)
        if ln <= 0:
            continue
        u = np.linspace(0.0, 1.0, ln, dtype=np.float32)
        raw = rng.standard_normal(ln).astype(np.float32)
        smooth = np.convolve(raw, np.ones(56, dtype=np.float32) / 56.0, mode="same")
        smooth /= max(1e-6, float(np.max(np.abs(smooth))))
        env = np.sin(math.pi * u) ** 2
        pan = u if k % 2 == 0 else (1.0 - u)
        sig = (0.048 * smooth * env).astype(np.float32)
        sfx[i0:i0 + ln, 0] += sig * (0.45 + 0.55 * (1.0 - pan))
        sfx[i0:i0 + ln, 1] += sig * (0.45 + 0.55 * pan)
    for frame in ticks:
        center = frame / float(plan.get("fps", 30))
        i0 = int(round(center * sr))
        ln = min(int(0.075 * sr), n - i0)
        if i0 < 0 or ln <= 0:
            continue
        tt = np.arange(ln, dtype=np.float32) / float(sr)
        env = np.exp(-tt / 0.018) * np.minimum(1.0, tt / 0.002)
        sig = (0.036 * env * (np.sin(2 * math.pi * 1174.66 * tt) + 0.45 * np.sin(2 * math.pi * 1760 * tt))).astype(np.float32)
        sfx[i0:i0 + ln, 0] += sig
        sfx[i0:i0 + ln, 1] += sig
    for frame in payoff_frames:
        center = frame / float(plan.get("fps", 30))
        i0 = int(round(center * sr))
        ln = min(int(0.85 * sr), n - i0)
        if i0 < 0 or ln <= 0:
            continue
        tt = np.arange(ln, dtype=np.float32) / float(sr)
        tone = np.zeros(ln, dtype=np.float32)
        for f, delay, amp in ((880.0, 0.0, 0.022), (1046.50, 0.07, 0.020), (1318.51, 0.14, 0.018)):
            dt = np.maximum(0.0, tt - delay)
            gate = (tt >= delay).astype(np.float32)
            tone += (amp * gate * np.exp(-dt / 0.26) * np.sin(2 * math.pi * f * dt)).astype(np.float32)
        sub = (0.040 * np.exp(-tt / 0.16) * np.sin(2 * math.pi * 110.0 * tt)).astype(np.float32)
        sfx[i0:i0 + ln, 0] += tone + sub
        sfx[i0:i0 + ln, 1] += tone * 0.92 + sub
    return sfx, {
        "whoosh_count": len(whooshes), "whoosh_frames": whooshes,
        "tick_count": len(ticks), "tick_frames": ticks,
        "payoff_count": len(payoff_frames), "payoff_frames": payoff_frames,
        "sfx_peak_db": round(peak_db(sfx), 2),
    }


def build_audio(job_dir: Path, config: dict, plan: dict, out_wav: Path) -> dict:
    sr = 48000
    n = int(round(config["frame_count"] / float(config["fps"]) * sr))
    raw_video = job_dir / plan["source"]["video"]
    work_wav = job_dir / "work" / "speech_norm.wav"
    work_wav.parent.mkdir(parents=True, exist_ok=True)
    speech = normalize_speech(raw_video, work_wav)
    if speech.shape[0] < n:
        speech = np.pad(speech, ((0, n - speech.shape[0]), (0, 0)))
    else:
        speech = speech[:n].copy()
    speech_rms = rms_db(speech)
    bed_pre = synth_bed(n, sr, seed=int(config.get("bed_seed", 2026)),
                        target_rms_db=float(config["audio"]["bed_target_rms_db"]))
    bed_pre_rms = rms_db(bed_pre)
    duck = duck_envelope(speech, sr, depth=float(config["audio"]["duck_depth"]))
    bed = bed_pre * duck[:, None]
    bed_rms = rms_db(bed)
    sfx, sfx_stats = synth_sfx(n, sr, plan)
    mix = speech + bed + sfx
    # gentle start/end fades so no clicks
    fi, fo = int(0.006 * sr), int(0.060 * sr)
    mix[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    mix[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    limit = 10.0 ** (float(config["audio"]["max_peak_dbfs"]) / 20.0)
    pk = float(np.max(np.abs(mix)))
    gain = 1.0
    if pk > limit:
        gain = limit / pk
        mix *= gain
    write_wav_16(out_wav, mix, sr)
    return {
        "sample_rate": sr, "samples": n, "duration_s": round(n / sr, 6),
        "speech_rms_db": round(speech_rms, 2),
        "bed_pre_duck_rms_db": round(bed_pre_rms, 2),
        "bed_after_duck_rms_db": round(bed_rms, 2),
        "duck_gain_min": round(float(np.min(duck)), 4),
        "duck_gain_max": round(float(np.max(duck)), 4),
        "limiter_gain": round(gain, 4),
        "mix_rms_db": round(rms_db(mix), 2),
        "mix_peak_db": round(peak_db(mix), 2),
        "output": str(out_wav),
        **sfx_stats,
    }
