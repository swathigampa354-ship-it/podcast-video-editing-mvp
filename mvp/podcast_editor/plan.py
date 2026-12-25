"""Job plan loading and strict validation (no gaps, source-bound, 5 B-roll inserts)."""
from __future__ import annotations

import json
from pathlib import Path
from .util import sha256_file

FPS = 30
FRAME_COUNT = 624
DURATION_S = FRAME_COUNT / FPS


def load_plan(path: Path, job_dir: Path, config: dict, verify_source: bool = True) -> dict:
    plan = json.loads(Path(path).read_text())
    errors = validate_plan(plan, job_dir, config, verify_source=verify_source)
    if errors:
        raise ValueError("Plan validation failed:\n- " + "\n- ".join(errors))
    return plan


def validate_plan(plan: dict, job_dir: Path, config: dict, verify_source: bool = True) -> list[str]:
    errors: list[str] = []
    if plan.get("schema") != "podcast-editor-plan-v1":
        errors.append("schema must be podcast-editor-plan-v1")
    fps = int(config["fps"])
    total_frames = int(config["frame_count"])
    duration = total_frames / fps
    if plan.get("duration_s") is not None and abs(float(plan["duration_s"]) - duration) > 1e-4:
        errors.append(f"plan duration_s {plan.get('duration_s')} != config duration {duration}")
    scenes = plan.get("scenes", [])
    if not scenes:
        errors.append("no scenes")
        return errors
    # frame-contiguous scenes
    prev_end = 0
    for i, s in enumerate(scenes):
        sf, ef = s.get("start_frame"), s.get("end_frame")
        if not isinstance(sf, int) or not isinstance(ef, int):
            errors.append(f"scene {i} {s.get('id')} missing integer start_frame/end_frame")
            continue
        if sf != prev_end:
            errors.append(f"scene {s.get('id')} start_frame {sf} != previous end_frame {prev_end} (gap/overlap)")
        if ef <= sf:
            errors.append(f"scene {s.get('id')} non-positive length {sf}..{ef}")
        if abs(float(s.get("start", -1)) - sf / fps) > 1e-3 or abs(float(s.get("end", -1)) - ef / fps) > 1e-3:
            errors.append(f"scene {s.get('id')} seconds/frame mismatch")
        prev_end = ef
    if prev_end != total_frames:
        errors.append(f"last scene end_frame {prev_end} != expected {total_frames}")
    # B-roll inserts: 4-5 per 20 s; this plan expects exactly 5
    brolls = plan.get("broll_inserts", [])
    broll_scene_ids = {s["id"] for s in scenes if s.get("kind") == "broll"}
    if not (4 <= len(brolls) <= 5):
        errors.append(f"expected 4-5 B-roll inserts per ~20 s, got {len(brolls)}")
    for b in brolls:
        if b.get("scene_id") not in broll_scene_ids:
            errors.append(f"broll insert {b.get('id')} does not reference a broll scene")
        if b.get("end_frame", 0) <= b.get("start_frame", 0):
            errors.append(f"broll insert {b.get('id')} invalid range")
        if not b.get("label") or not b.get("topic") or not b.get("provenance"):
            errors.append(f"broll insert {b.get('id')} missing label/topic/provenance")
    if sum(1 for s in scenes if s.get("kind") == "broll") != len(brolls):
        errors.append("number of broll scenes != broll_inserts entries")
    # required hook
    hook_scenes = [s for s in scenes if s["id"] == "hook_white_banner"]
    if not hook_scenes or hook_scenes[0].get("kind") != "aroll":
        errors.append("hook_white_banner A-roll scene is required")
    # source binding
    src = plan.get("source", {})
    src_path = job_dir / src.get("video", "")
    if not src_path.exists():
        errors.append(f"source video missing: {src_path}")
    elif verify_source:
        actual = sha256_file(src_path)
        expected = src.get("sha256")
        if not expected or actual != expected:
            errors.append(f"source sha256 mismatch: expected {expected}, actual {actual}")
    for key in ("transcript", "captions_srt"):
        p = job_dir / src.get(key, "")
        if not p.exists():
            errors.append(f"missing source {key}: {p}")
    # transitions reference existing scenes
    scene_ids = [s["id"] for s in scenes]
    for tr in plan.get("transitions", []):
        if tr.get("from") not in scene_ids or tr.get("to") not in scene_ids:
            errors.append(f"transition references unknown scene: {tr}")
        if not (0 <= int(tr.get("frame", -1)) < total_frames):
            errors.append(f"transition frame out of range: {tr}")
    if not plan.get("audio_cues", {}).get("whooshes"):
        errors.append("audio_cues.whooshes missing")
    return errors


def scene_for_frame(plan: dict, frame_index: int) -> dict:
    for s in plan["scenes"]:
        if s["start_frame"] <= frame_index < s["end_frame"]:
            return s
    raise IndexError(f"no scene for frame {frame_index}")
