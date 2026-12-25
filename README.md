# Podcast Video Editing MVP

Isolated, clean-room short-form podcast video editing pipeline built with **Pillow + NumPy + FFmpeg**. This repository contains the Phase 1–7 investigation, redesign, isolated MVP implementation, technical/visual QC, and final deliverables for a **720×1280 30 FPS** vertical video.

The reference renders (`MetroMedia-Editorial-Podcast-Polished.mp4`, `01`–`05`) were used only for style/layout analysis. No reference footage, audio, captions, or branding is reused. No original project source code is copied; the pipeline is a fresh implementation.

## Final deliverables

| Deliverable | Path | Notes |
|---|---|---|
| Final 720×1280 MP4 | [`mvp/job/out/voice-agents-editorial-mvp.mp4`](mvp/job/out/voice-agents-editorial-mvp.mp4) | 720×1280, 30 fps, 624 frames, 20.8 s, H.264 High yuv420p + AAC 48 kHz stereo, 12,822,743 bytes |
| Preview MP4 | [`mvp/job/out/preview_4s.mp4`](mvp/job/out/preview_4s.mp4) | 4 s, 360×640, 15 fps preview |
| Technical QC report | [`mvp/job/logs/qc_final.json`](mvp/job/logs/qc_final.json) | `all_checks_pass: true` |
| Phase 7 manifest | [`phase7/manifest.md`](phase7/manifest.md) | Changed/unchanged files, commands, licenses, resource comparison, errors, recommendation |
| Phase 1 REA inventory | [`REA_FEATURE_INVENTORY.md`](REA_FEATURE_INVENTORY.md), [`REA_FEATURE_INVENTORY.json`](REA_FEATURE_INVENTORY.json) | 233 CLI records, 288 MCP tools, 6 prompts, 80 target-type rows |
| Phase 2 environment/media inventory | [`phase2/PHASE2_INVENTORY.md`](phase2/PHASE2_INVENTORY.md), [`phase2/PHASE2_INVENTORY.json`](phase2/PHASE2_INVENTORY.json) | Host tools, media probes, existing pipeline, captions, gaps |
| Phase 3 REA evidence report | [`phase3/PHASE3_REA_ANALYSIS.md`](phase3/PHASE3_REA_ANALYSIS.md) | REA CLI/MCP evidence, architecture, required functions, license review |
| Zipped deliverables | [`podcast-video-deliverables.zip`](podcast-video-deliverables.zip) | Focused 19-file bundle (14 MB) |

**Final MP4 SHA-256:** `3df9382bc5bb1b2d9b76c867066656180d9eb47b545c9a9ace51188bbf993a9b`

This hash matched across two independent final rerenders, confirming deterministic output on the recorded host.

## Technical QC summary

All checks in [`mvp/job/logs/qc_final.json`](mvp/job/logs/qc_final.json) pass:

- Resolution **720×1280**; frame rate **30 fps**; frame count **624**; duration **20.8 s**
- Video **H.264 High, yuv420p**; audio **AAC LC, 48 kHz stereo**
- Full decode clean (exit 0, no stderr)
- No black frames (`blackdetect` = 0) and no long freezes (`freezedetect` = 0)
- Integrated loudness **−15.8 LUFS** (target −18 to −14); true peak **−1.8 dBFS** (≤ −1.0)
- Speech alignment **0.0 ms lag**, normalized correlation **0.999** against the loudnorm-only original speech
- Five speech-timed B-roll inserts and white-banner hook present in the plan
- Transitions present: 3 diagonal wipes, 4 hard cuts, 1 curtain reveal
- Caption coverage: **624/624 frames** have active captions; **20** cues; max **2 lines**; 100% token match with the transcript (recorded in [`mvp/job/logs/render_final.json`](mvp/job/logs/render_final.json))
- Deterministic rerender SHA-256 matches (`job/logs/resource_rerender.json`, `job/logs/render_rerender.json`)

Visual review stills and contact sheets are in [`mvp/job/stills/`](mvp/job/stills/).

## Pipeline overview

```text
source/raw.mp4 + source/transcript.json + source/captions.srt
        │
        ▼
plan.json validation (frame-contiguous scenes, source hash, 5 B-roll inserts, transitions)
        │
        ├── Streaming raw RGB24 source decode at 30 fps (one source frame in RAM)
        │        └── SceneRenderer: Pillow/NumPy graphics, A-roll crops/PIPs,
        │            code-rendered B-roll inserts, kinetic type, transitions,
        │            line-broken caption bar (word-timed active-word highlight)
        │        └── raw RGB frames → FFmpeg libx264 (deterministic, fixed threads/bitexact)
        │
        ├── Audio: FFmpeg highpass + loudnorm on original speech (timing preserved)
        │        + deterministic synthesized ambient bed (sidechain-ducked)
        │        + deterministic synthesized whooshes/ticks/payoff
        │
        └── Mux H.264 video + AAC 192k 48 kHz stereo, faststart, metadata stripped
                ▼
        QC: ffprobe, full decode, luma/motion, blackdetect, freezedetect,
            ebur128 loudness/true peak, speech cross-correlation, caption coverage
```

The implementation uses only Pillow, NumPy, and the system `ffmpeg`/`ffprobe`; it avoids `cv2`, `soundfile`, `scipy`, and `imageio_ffmpeg` (absent on the target host).

## Repository layout

```text
.
├── README.md
├── REA_FEATURE_INVENTORY.md / .json       # Phase 1 REA inventory
├── podcast-video-deliverables.zip         # Focused deliverables bundle
├── evidence/                              # REA help/capabilities/doctor/LLM docs evidence
├── phase1/build_inventory.py              # Phase 1 inventory generator
├── phase2/                                # Phase 2 inventories + reference analysis text
├── phase3/                                # Phase 3 REA analysis + MCP evidence JSON
├── phase4/ARCHITECTURE.md                 # Implemented architecture/pipeline notes
├── phase7/manifest.md                     # Phase 7 final deliverable manifest
└── mvp/
    ├── podcast_editor/                    # Clean-room Python package (12 files incl. __init__/__main__)
    ├── tools/monitor_render.py            # /proc resource monitor wrapper
    └── job/
        ├── config.json, plan.json         # Deterministic render config + source-bound plan
        ├── source/                        # raw.mp4, transcript.json, captions.srt
        ├── fonts/                         # OFL fonts + notices
        ├── out/                           # final MP4 + preview MP4
        ├── logs/                          # QC, render, resource, stills reports
        └── stills/                        # 14 review PNGs + 2 contact sheets
```

## Reproduce / validate

Requirements used on the recorded host: Python 3.14.10, Pillow 13.0.0, NumPy 2.5.5, FFmpeg/ffprobe 9.1 (system binaries are not redistributed here).

```bash
cd mvp

python3 -m podcast_editor inspect
python3 -m podcast_editor validate-plan
python3 -m podcast_editor captions

# 4 s preview
python3 -m podcast_editor render --mode preview \
  --out job/out/preview_4s.mp4 --report job/logs/render_preview.json

# final 720x1280 30 fps render (624 frames, 20.8 s)
python3 -m podcast_editor render --mode final \
  --out job/out/voice-agents-editorial-mvp.mp4 --report job/logs/render_final.json

# technical QC (exit 0 when all checks pass)
python3 -m podcast_editor qc \
  --video job/out/voice-agents-editorial-mvp.mp4 --report job/logs/qc_final.json
```

Resource-monitored final render command used for Phase 7:

```bash
python3 tools/monitor_render.py --report job/logs/resource_final.json -- \
  python3 -m podcast_editor render --mode final \
  --out job/out/voice-agents-editorial-mvp.mp4 --report job/logs/render_final.json
```

Recorded wall time was ~163 s for the monitored final render and ~151 s for an independent rerender, with peak RSS ~411 MiB on an 8-core Android/Termux host with ~2.4 GiB available RAM and no GPU.

## Provenance, rights, and licensing disclosures

- **Source interview (`mvp/job/source/raw.mp4`)**: user-supplied interview clip (640×360, ~20.7 s) with its supplied transcript and reviewed SRT captions. Underlying rights were not independently verified in this task; confirm permission before public/commercial distribution. The 360p source is upscaled to 720×1280; detail is not recovered.
- **Original speech**: preserved in order and timing; audio normalization uses highpass + loudnorm only (no time-stretch/reordering). Speech alignment QC is 0.0 ms lag at correlation 0.999.
- **B-roll**: all five inserts are original code-rendered explanatory graphics + live A-roll PIP. No stock footage, unrelated movie/TV footage, or reference-branded material is used.
- **Music/SFX**: no licensed external music was located. The quiet ambient bed, whooshes, ticks, and payoff tones are original deterministic NumPy synthesis, disclosed as synthesized.
- **Reference style renders**: `MetroMedia-Editorial-Podcast-Polished.mp4` and `01`–`05` were supplied as style references only. No source project/assets for them were found; none of their footage, audio, captions, or branding is reused.
- **Fonts**: SIL Open Font License 1.1 fonts with OFL notice files preserved in `mvp/job/fonts/` (Inter, Instrument Serif, Barlow/Barlow Condensed, Geist/Geist Mono).
- **Code**: clean-room reimplementation. The extracted historical `video-project` had no LICENSE file at its root; no original source code was copied. No license is asserted here for third-party assets; see [`phase7/manifest.md`](phase7/manifest.md) §3 for component-by-component findings.
- **REA**: installed REA 7.2.0 (MIT) was used for static evidence collection only. Deep native providers were unavailable on Android/Termux; see [`phase3/PHASE3_REA_ANALYSIS.md`](phase3/PHASE3_REA_ANALYSIS.md). The REA `--evidence_output` CLI write bug was worked around with the MCP stdio collector and direct JSON writes.

## Known limitations

- Source is 640×360 and upscaled; no detail recovery.
- No licensed external music/stock B-roll; all such material is original synthesized/code-rendered and disclosed.
- No human listening proofreading of captions in this task; the supplied reviewed SRT/transcript was preserved exactly (the historical project notes one ASR wording difference).
- Reference renders are style references only; their footage/audio/branding are not used.
- REA deep native providers are unavailable on this Android/Termux host; analysis relies on working CLI/MCP providers and direct media probes.
