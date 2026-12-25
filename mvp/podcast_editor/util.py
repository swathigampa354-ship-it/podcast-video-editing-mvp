"""Shared small utilities: hashing, subprocess helpers, easing, atomic I/O."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, *, cwd=None, timeout=None, check=False, input_data=None):
    r = subprocess.run(
        cmd, cwd=cwd, timeout=timeout, check=False, input=input_data,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    out = r.stdout.decode("utf-8", errors="replace") if isinstance(r.stdout, bytes) else r.stdout
    err = r.stderr.decode("utf-8", errors="replace") if isinstance(r.stderr, bytes) else r.stderr
    if check and r.returncode != 0:
        raise RuntimeError(f"Command failed ({r.returncode}): {cmd}\nSTDOUT:\n{out}\nSTDERR:\n{err}")
    return {"exit": r.returncode, "stdout": out, "stderr": err}


def ffprobe_json(path: Path) -> dict:
    r = run([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)
    ])
    if r["exit"] != 0:
        raise RuntimeError(f"ffprobe failed for {path}: {r['stderr']}")
    return json.loads(r["stdout"])


def atomic_write_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def atomic_write_json(path: Path, data):
    atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def lerp(a, b, p):
    return a + (b - a) * p


def ease_out_cubic(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3


def ease_out_quint(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 5


def ease_in_out(x):
    x = clamp(x)
    return x * x * (3.0 - 2.0 * x)


def ease_out_back(x, s=1.35):
    x = clamp(x)
    x1 = x - 1.0
    return 1.0 + (s + 1.0) * x1 ** 3 + s * x1 ** 2


def progress(t, start, duration):
    if duration <= 0:
        return 1.0 if t >= start else 0.0
    return clamp((t - start) / duration)


def parse_fraction(s: str) -> float:
    if not s:
        return 0.0
    if "/" in s:
        a, b = s.split("/", 1)
        return float(a) / float(b) if float(b) else 0.0
    return float(s)
