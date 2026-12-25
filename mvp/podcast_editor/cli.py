"""Command-line interface for the isolated podcast-video MVP."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .captions import load_captions
from .plan import load_plan
from .qc import run_qc
from .render import render_job, render_stills
from .util import atomic_write_json, ffprobe_json, sha256_file

DEFAULT_JOB = Path(__file__).resolve().parent.parent / "job"


def _load_cfg(args):
    job = Path(args.job).resolve()
    cfg_path = Path(args.config).resolve() if args.config else job / "config.json"
    plan_path = Path(args.plan).resolve() if args.plan else job / "plan.json"
    config = json.loads(cfg_path.read_text())
    plan = load_plan(plan_path, job, config, verify_source=not getattr(args, "skip_source_hash", False))
    return job, config, plan, cfg_path, plan_path


def _cmd_inspect(args):
    job, config, plan, cfg_path, plan_path = _load_cfg(args)
    src = job / plan["source"]["video"]
    probe = ffprobe_json(src)
    cap = load_captions(job / plan["source"]["transcript"], job / plan["source"]["captions_srt"])
    out = {
        "job": str(job), "config": str(cfg_path), "plan": str(plan_path),
        "source": {
            "path": str(src), "sha256": sha256_file(src),
            "sha256_matches_plan": sha256_file(src) == plan["source"]["sha256"],
            "format": probe.get("format"), "streams": [
                {k: s.get(k) for k in ("codec_type", "codec_name", "profile", "width", "height",
                                       "pix_fmt", "r_frame_rate", "avg_frame_rate", "nb_frames",
                                       "duration", "sample_rate", "channels", "bit_rate")}
                for s in probe.get("streams", [])
            ],
        },
        "captions": {"words": len(cap["words"]), "cues": len(cap["cues"]), "language": cap["language"]},
        "plan_counts": {
            "scenes": len(plan["scenes"]), "broll_inserts": len(plan["broll_inserts"]),
            "transitions": len(plan["transitions"]),
        },
        "output_target": {"width": config["width"], "height": config["height"],
                          "fps": config["fps"], "frames": config["frame_count"],
                          "duration_s": config["frame_count"] / config["fps"]},
    }
    print(json.dumps(out, indent=2))
    return 0


def _cmd_validate_plan(args):
    job, config, plan, *_ = _load_cfg(args)
    print(json.dumps({"valid": True, "scenes": [s["id"] for s in plan["scenes"]],
                      "broll_inserts": len(plan["broll_inserts"]),
                      "transitions": len(plan["transitions"]),
                      "job": str(job)}, indent=2))
    return 0


def _cmd_captions(args):
    job, config, plan, *_ = _load_cfg(args)
    from .scenes import SceneRenderer
    r = SceneRenderer(job, config, plan)
    qc = r.captions.coverage_qc()
    srt = r.captions.export_srt()
    if args.export_srt:
        p = Path(args.export_srt).resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(srt)
    print(json.dumps({**qc, "exported_srt": str(Path(args.export_srt).resolve()) if args.export_srt else None}, indent=2))
    return 0


def _cmd_stills(args):
    job, config, plan, *_ = _load_cfg(args)
    times = [float(x.strip()) for x in args.times.split(",") if x.strip()]
    out = Path(args.out_dir).resolve() if args.out_dir else job / "stills"
    rep = render_stills(job, config, plan, times, out)
    if args.report:
        atomic_write_json(Path(args.report), {k: v for k, v in rep.items() if k != "srt_export"})
    print(json.dumps({"count": rep["count"], "out": str(out),
                      "frames": [f["path"] for f in rep["frames"]]}, indent=2))
    return 0


def _cmd_render(args):
    job, config, plan, *_ = _load_cfg(args)
    out = Path(args.out).resolve() if args.out else None
    rep = render_job(job, config, plan, mode=args.mode, out_path=out)
    if args.report:
        atomic_write_json(Path(args.report), rep)
    print(json.dumps({k: v for k, v in rep.items() if k != "encoding"}, indent=2))
    return 0


def _cmd_qc(args):
    job, config, plan, *_ = _load_cfg(args)
    video = Path(args.video).resolve() if args.video else (job / "out" / "voice-agents-editorial-mvp.mp4")
    rep = run_qc(video, job, config, plan)
    if args.report:
        atomic_write_json(Path(args.report), rep)
    print(json.dumps(rep, indent=2))
    return 0 if rep["all_checks_pass"] else 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="podcast-editor", description="Deterministic isolated 720x1280 30fps podcast editor")
    p.add_argument("--job", default=str(DEFAULT_JOB))
    p.add_argument("--config")
    p.add_argument("--plan")
    p.add_argument("--skip-source-hash", action="store_true")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("inspect", help="Probe authorized source, hashes, captions and plan counts").set_defaults(func=_cmd_inspect)
    sub.add_parser("validate-plan", help="Validate frame-contiguous, source-bound job plan").set_defaults(func=_cmd_validate_plan)
    c = sub.add_parser("captions", help="Validate line-broken captions and export SRT")
    c.add_argument("--export-srt")
    c.set_defaults(func=_cmd_captions)
    s = sub.add_parser("stills", help="Render selected frames for visual review")
    s.add_argument("--times", required=True, help="Comma-separated seconds")
    s.add_argument("--out-dir")
    s.add_argument("--report")
    s.set_defaults(func=_cmd_stills)
    r = sub.add_parser("render", help="Render preview or final MP4")
    r.add_argument("--mode", choices=("preview", "final"), default="final")
    r.add_argument("--out")
    r.add_argument("--report")
    r.set_defaults(func=_cmd_render)
    q = sub.add_parser("qc", help="Full technical QC of rendered MP4")
    q.add_argument("--video")
    q.add_argument("--report")
    q.set_defaults(func=_cmd_qc)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)
