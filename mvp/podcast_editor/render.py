"""Streaming frame rendering, audio mixing, FFmpeg encoding, preview and mux."""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from PIL import Image

from .audio import build_audio
from .scenes import SceneRenderer
from .util import sha256_file

SRC_W, SRC_H = 640, 360
SRC_FRAME_BYTES = SRC_W * SRC_H * 3


class SourceStream:
    """Sequential raw RGB24 source decode at exact output FPS (one frame in RAM)."""

    def __init__(self, path: Path, fps: int, log_path: Path):
        self.path = Path(path)
        self.fps = int(fps)
        self.log = open(log_path, "wb")
        self.proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-i", str(self.path),
             "-vf", f"fps={self.fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE, stderr=self.log,
        )
        self.count = 0

    def read(self):
        buf = self.proc.stdout.read(SRC_FRAME_BYTES)
        if len(buf) < SRC_FRAME_BYTES:
            return None
        self.count += 1
        return Image.frombytes("RGB", (SRC_W, SRC_H), buf)

    def close(self):
        try:
            self.proc.stdout.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=10)
        except Exception:
            self.proc.kill()
        self.log.close()


def extract_source_frame(path: Path, t: float) -> Image.Image:
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.4f}", "-i", str(path),
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if r.returncode != 0 or len(r.stdout) < SRC_FRAME_BYTES:
        return Image.new("RGB", (SRC_W, SRC_H), (24, 28, 36))
    return Image.frombytes("RGB", (SRC_W, SRC_H), r.stdout[:SRC_FRAME_BYTES])


def _encode_frames(cmd: list[str], frames, expected: int, log_path: Path) -> dict:
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
        t0 = time.monotonic()
        written = 0
        try:
            for frame in frames:
                assert frame.mode == "RGB" and frame.size == (720, 1280)
                proc.stdin.write(frame.tobytes())
                written += 1
            proc.stdin.close()
            rc = proc.wait(timeout=600)
        except Exception:
            proc.kill()
            raise
        elapsed = time.monotonic() - t0
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed ({rc}); see {log_path}: {log_path.read_bytes()[-1500:]!r}")
    return {"frames_written": written, "expected_frames": expected, "encode_seconds": round(elapsed, 2),
            "frames_per_second": round(written / max(elapsed, 1e-3), 2), "ffmpeg_cmd": cmd}


def encode_video(frames, config: dict, out_path: Path, log_path: Path) -> dict:
    w, h, fps = int(config["width"]), int(config["height"]), int(config["fps"])
    threads = int(config.get("x264_threads", 4))
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-an",
        "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-c:v", "libx264", "-preset", str(config.get("preset", "medium")),
        "-crf", str(int(config.get("crf", 18))), "-profile:v", "high", "-level", "4.0",
        "-g", "60", "-keyint_min", "30", "-bf", "2", "-refs", "3",
        "-x264-params", f"threads={threads}:lookahead-threads=1:sliced-threads=0",
        "-threads", str(threads),
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-fflags", "+bitexact", "-flags:v", "+bitexact", "-map_metadata", "-1",
        "-movflags", "+faststart", str(out_path),
    ]
    return _encode_frames(cmd, frames, int(config["frame_count"]), log_path)


def encode_preview(frames, config: dict, mix_wav: Path, out_path: Path, log_path: Path) -> dict:
    pv = config.get("preview", {"duration_s": 4.0, "width": 360, "height": 640, "fps": 15})
    n = int(round(float(pv["duration_s"]) * int(config["fps"])))
    threads = int(config.get("x264_threads", 4))
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{config['width']}x{config['height']}",
        "-r", str(config["fps"]), "-i", "-",
        "-i", str(mix_wav),
        "-map", "0:v:0", "-map", "1:a:0", "-t", str(float(pv["duration_s"])),
        "-vf", f"fps={pv['fps']},scale={pv['width']}:{pv['height']}:flags=lanczos,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-profile:v", "high",
        "-x264-params", f"threads={threads}:lookahead-threads=1:sliced-threads=0",
        "-threads", str(threads),
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact",
        "-map_metadata", "-1", "-movflags", "+faststart", str(out_path),
    ]
    return _encode_frames(cmd, frames, n, log_path)


def mux_video_audio(visuals: Path, mix_wav: Path, out_path: Path, config: dict, duration_s: float) -> dict:
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(visuals), "-i", str(mix_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", str(config.get("audio_bitrate", "192k")),
        "-ar", "48000", "-ac", "2", "-t", f"{duration_s:.6f}",
        "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact",
        "-map_metadata", "-1", "-movflags", "+faststart", str(out_path),
    ]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed ({r.returncode}): {r.stderr.decode(errors='replace')}")
    return {"mux_cmd": cmd, "bytes": out_path.stat().st_size, "sha256": sha256_file(out_path)}


def render_job(job_dir: Path, config: dict, plan: dict, mode: str = "final", out_path: Path | None = None) -> dict:
    job_dir = Path(job_dir)
    work = job_dir / "work"
    out_dir = job_dir / "out"
    work.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = int(config["fps"])
    nframes = int(config["frame_count"])
    duration_s = nframes / fps
    t0 = time.monotonic()
    renderer = SceneRenderer(job_dir, config, plan)
    mix_wav = work / "mix.wav"
    audio_report = build_audio(job_dir, config, plan, mix_wav)
    if mode == "preview":
        target = out_path or (out_dir / "preview_4s.mp4")
        tmp = work / "preview_tmp.mp4"
        source = SourceStream(job_dir / plan["source"]["video"], fps, work / "ffmpeg_source_preview.log")
        last = None
        def gen():
            nonlocal last
            for fi in range(int(round(config["preview"]["duration_s"] * fps))):
                img = source.read()
                if img is None:
                    img = last if last is not None else Image.new("RGB", (SRC_W, SRC_H), (24, 28, 36))
                last = img
                yield renderer.render_frame(fi, img)
        enc = encode_preview(gen(), config, mix_wav, tmp, work / "ffmpeg_preview.log")
        source.close()
        os.replace(tmp, target)
    elif mode == "final":
        target = out_path or (out_dir / "voice-agents-editorial-mvp.mp4")
        tmp = work / "final_tmp.mp4"
        visuals = work / "visuals_final.mp4"
        source = SourceStream(job_dir / plan["source"]["video"], fps, work / "ffmpeg_source_final.log")
        last = None
        def gen():
            nonlocal last
            for fi in range(nframes):
                img = source.read()
                if img is None:
                    img = last if last is not None else Image.new("RGB", (SRC_W, SRC_H), (24, 28, 36))
                last = img
                yield renderer.render_frame(fi, img)
        enc = encode_video(gen(), config, visuals, work / "ffmpeg_video.log")
        source.close()
        mux = mux_video_audio(visuals, mix_wav, tmp, config, duration_s)
        os.replace(tmp, target)
        enc["mux"] = mux
    else:
        raise ValueError(f"Unknown mode: {mode}")
    return {
        "mode": mode, "output": str(target), "bytes": target.stat().st_size,
        "sha256": sha256_file(target), "wall_seconds": round(time.monotonic() - t0, 2),
        "source_frames_decoded": nframes if mode == "final" else int(round(config["preview"]["duration_s"] * fps)),
        "audio": audio_report,
        "caption_coverage": renderer.captions.coverage_qc(),
        "encoding": enc,
    }


def render_stills(job_dir: Path, config: dict, plan: dict, times: list[float], out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    renderer = SceneRenderer(job_dir, config, plan)
    fps = int(config["fps"])
    nframes = int(config["frame_count"])
    files = []
    for t in times:
        fi = max(0, min(nframes - 1, int(round(t * fps))))
        actual_t = fi / fps
        src = extract_source_frame(job_dir / plan["source"]["video"], actual_t)
        frame = renderer.render_frame(fi, src)
        p = out_dir / f"frame_{fi:04d}_{actual_t:06.2f}s.png"
        frame.save(p)
        files.append({"frame": fi, "time_s": actual_t, "path": str(p)})
    return {"frames": files, "count": len(files), "caption_coverage": renderer.captions.coverage_qc(),
            "srt_export": renderer.captions.export_srt()}
