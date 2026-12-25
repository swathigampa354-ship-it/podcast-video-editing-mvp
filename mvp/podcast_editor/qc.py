"""Technical QC for the rendered MP4: probe, full decode, luma/motion, black/freeze, loudness, speech sync."""
from __future__ import annotations

import math
import re
import subprocess
from pathlib import Path
import numpy as np

from .util import ffprobe_json, run

GRAY_W, GRAY_H = 72, 128
GRAY_BYTES = GRAY_W * GRAY_H


def probe_facts(video: Path) -> dict:
    d = ffprobe_json(Path(video))
    fmt = d.get("format", {})
    streams = d.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), {})
    return {
        "path": str(video), "bytes": int(fmt.get("size", 0)),
        "duration_s": float(fmt.get("duration", 0.0)),
        "bit_rate_bps": int(fmt.get("bit_rate", 0)) if fmt.get("bit_rate") else None,
        "format_name": fmt.get("format_name"),
        "video": {k: v.get(k) for k in ("codec_name", "profile", "width", "height", "pix_fmt",
                                       "r_frame_rate", "avg_frame_rate", "nb_frames", "bit_rate",
                                       "color_space", "color_primaries", "color_transfer", "color_range")},
        "audio": {k: a.get(k) for k in ("codec_name", "profile", "sample_rate", "channels",
                                       "channel_layout", "bit_rate", "duration")},
    }


def full_decode(video: Path) -> dict:
    r = run(["ffmpeg", "-v", "error", "-i", str(video), "-f", "null", "-"])
    return {"exit": r["exit"], "clean": r["exit"] == 0 and not r["stderr"].strip(),
            "stderr": r["stderr"][:1500]}


def luma_motion(video: Path) -> dict:
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:v:0",
         "-vf", f"scale={GRAY_W}:{GRAY_H},format=gray", "-f", "rawvideo", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if r.returncode != 0:
        raise RuntimeError(f"Gray decode failed: {r.stderr.decode(errors='replace')}")
    raw = np.frombuffer(r.stdout, dtype=np.uint8)
    frames = raw.reshape(-1, GRAY_BYTES).astype(np.float32) / 255.0
    means = frames.mean(axis=1)
    diffs = np.abs(np.diff(frames, axis=0)).mean(axis=1) * 255.0
    return {
        "frames_decoded": int(frames.shape[0]),
        "mean_luma_min": round(float(means.min()), 5),
        "mean_luma_max": round(float(means.max()), 5),
        "mean_luma_avg": round(float(means.mean()), 5),
        "frames_below_pix_th_0_10": int(np.sum(means < 0.10)),
        "frame_diff_min": round(float(diffs.min()), 4) if len(diffs) else None,
        "frame_diff_p05": round(float(np.percentile(diffs, 5)), 4) if len(diffs) else None,
        "frame_diff_median": round(float(np.median(diffs)), 4) if len(diffs) else None,
        "near_static_frame_pairs_below_0_5": int(np.sum(diffs < 0.5)),
    }


def blackdetect(video: Path) -> dict:
    r = run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf",
             "blackdetect=d=0.06:pix_th=0.10", "-an", "-f", "null", "-"])
    hits = re.findall(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)\s+black_duration:([0-9.]+)", r["stderr"])
    return {"intervals": [{"start": float(a), "end": float(b), "duration": float(c)} for a, b, c in hits],
            "count": len(hits)}


def freezedetect(video: Path, noise_db: float = -60.0, duration_s: float = 0.5) -> dict:
    r = run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf",
             f"freezedetect=n={noise_db}dB:d={duration_s}", "-an", "-f", "null", "-"])
    starts = re.findall(r"freeze_start:\s*([0-9.]+)", r["stderr"])
    ends = re.findall(r"freeze_end:\s*([0-9.]+)", r["stderr"])
    durs = re.findall(r"freeze_duration:\s*([0-9.]+)", r["stderr"])
    return {
        "noise_threshold_db": noise_db, "min_duration_s": duration_s,
        "intervals": [{"start": float(a), "end": float(b), "duration": float(c)}
                      for a, b, c in zip(starts, ends, durs)],
        "count": len(starts),
    }


def loudness(video: Path) -> dict:
    r = run(["ffmpeg", "-hide_banner", "-i", str(video), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    text = r["stderr"]
    tail = text[-1600:]
    mi = re.findall(r"^\s*I:\s*(-?[0-9.]+) LUFS", tail, re.M)
    li = re.findall(r"^\s*LRA:\s*(-?[0-9.]+) LU", tail, re.M)
    pk = re.findall(r"^\s*Peak:\s*(-?[0-9.]+) dBFS", tail, re.M)
    return {
        "integrated_lufs": float(mi[-1]) if mi else None,
        "lra_lu": float(li[-1]) if li else None,
        "true_peak_dbfs": float(pk[-1]) if pk else None,
    }


def _decode_mono_8k(path: Path) -> np.ndarray:
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if r.returncode != 0:
        raise RuntimeError(f"Audio decode failed for {path}: {r.stderr.decode(errors='replace')}")
    return np.frombuffer(r.stdout, dtype="<i2").astype(np.float32) / 32768.0


def speech_alignment(video: Path, speech_norm_wav: Path, max_lag_s: float = 0.5) -> dict:
    a = _decode_mono_8k(Path(video))
    b = _decode_mono_8k(Path(speech_norm_wav))
    n = min(len(a), len(b))
    a = a[:n] - float(a[:n].mean())
    b = b[:n] - float(b[:n].mean())
    fft_n = 1 << (int(math.ceil(math.log2(2 * n))) )
    cc = np.fft.irfft(np.fft.rfft(a, n=fft_n) * np.conj(np.fft.rfft(b, n=fft_n)), n=fft_n)
    denom = float(np.sqrt(np.sum(a * a) * np.sum(b * b))) + 1e-12
    cc /= denom
    max_lag = int(round(max_lag_s * 8000))
    lags = np.arange(-max_lag, max_lag + 1, dtype=np.int64)
    vals = np.where(lags >= 0, cc[lags % fft_n], cc[(fft_n + lags) % fft_n])
    idx = int(np.argmax(vals))
    best_lag = int(lags[idx])
    # Determine whether cc[k] corresponds to a leading or lagging output by direct check on 0.4 s snippet
    return {
        "best_lag_samples_at_8k": best_lag,
        "best_lag_ms": round(best_lag / 8.0, 2),
        "normalized_correlation": round(float(vals[idx]), 5),
        "zero_lag_correlation": round(float(cc[0]), 5),
        "samples_compared_at_8k": n,
        "method": "FFT cross-correlation of 8 kHz mono output vs loudnorm-only original speech (wav).",
    }


def run_qc(video: Path, job_dir: Path, config: dict, plan: dict,
           speech_norm_wav: Path | None = None, caption_coverage: dict | None = None) -> dict:
    video = Path(video)
    job_dir = Path(job_dir)
    speech_norm_wav = speech_norm_wav or (job_dir / "work" / "speech_norm.wav")
    facts = probe_facts(video)
    dec = full_decode(video)
    lm = luma_motion(video)
    bd = blackdetect(video)
    fd = freezedetect(video)
    ld = loudness(video)
    align = speech_alignment(video, speech_norm_wav)
    v = facts["video"]
    a = facts["audio"]
    fps = float(eval(v.get("avg_frame_rate") or "0/1", {"__builtins__": {}}, {}))
    nframes = int(v.get("nb_frames") or 0)
    expected_frames = int(config["frame_count"])
    checks = {
        "resolution_720x1280": v.get("width") == config["width"] and v.get("height") == config["height"],
        "fps_30": abs(fps - float(config["fps"])) < 0.01,
        "frame_count_624": nframes == expected_frames,
        "duration_20_8s": abs(facts["duration_s"] - expected_frames / float(config["fps"])) <= 0.15,
        "h264_yuv420p": v.get("codec_name") == "h264" and v.get("pix_fmt") == "yuv420p",
        "aac_48k_stereo": a.get("codec_name") == "aac" and int(a.get("sample_rate") or 0) == 48000
                          and int(a.get("channels") or 0) == 2,
        "full_decode_clean": dec["clean"],
        "no_black_frames": lm["frames_below_pix_th_0_10"] == 0 and bd["count"] == 0,
        "no_long_freezes": fd["count"] == 0,
        "loudness_in_target_band": ld["integrated_lufs"] is not None
                                   and -18.0 <= ld["integrated_lufs"] <= -14.0,
        "true_peak_safe": ld["true_peak_dbfs"] is not None and ld["true_peak_dbfs"] <= -1.0,
        "speech_alignment_within_50ms": abs(align["best_lag_ms"]) <= 50.0
                                        and align["normalized_correlation"] >= 0.90,
        "five_broll_inserts": len(plan.get("broll_inserts", [])) == 5,
        "white_banner_hook_present": any(s["id"] == "hook_white_banner" for s in plan.get("scenes", [])),
        "transitions_present": len(plan.get("transitions", [])) >= 7,
    }
    if caption_coverage is not None:
        checks["captions_100pct_coverage"] = caption_coverage.get("frames_without_caption") == 0
        checks["captions_max_2_lines"] = caption_coverage.get("max_lines", 0) <= 2
        checks["captions_within_width"] = not caption_coverage.get("cues_exceeding_width")
    report = {
        "schema": "podcast-editor-qc-v1",
        "video": str(video),
        "probe": facts,
        "full_decode": dec,
        "luma_and_motion": lm,
        "blackdetect": bd,
        "freezedetect": fd,
        "loudness": ld,
        "speech_alignment": align,
        "caption_coverage": caption_coverage,
        "plan_counts": {
            "scenes": len(plan.get("scenes", [])),
            "broll_inserts": len(plan.get("broll_inserts", [])),
            "transitions": len(plan.get("transitions", [])),
            "diagonal_wipes": sum("wipe" in t.get("type", "") for t in plan.get("transitions", [])),
            "hard_cuts": sum("hard_cut" in t.get("type", "") for t in plan.get("transitions", [])),
            "curtain_reveals": sum("curtain" in t.get("type", "") for t in plan.get("transitions", [])),
        },
        "checks": checks,
        "all_checks_pass": all(checks.values()),
    }
    return report
