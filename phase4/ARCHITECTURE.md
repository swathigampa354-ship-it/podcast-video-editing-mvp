# Phase 4 — Implemented Architecture and Pipeline Notes

This document describes the clean-room isolated MVP as implemented under `mvp/`. It is intentionally lean: **Pillow + NumPy + system FFmpeg/ffprobe only**, with original speech timing preserved and source-derived/code-rendered inserts instead of third-party stock footage.

## 1. Design constraints

- Output: vertical 9:16 **720×1280**, **30 fps**, **624 frames = 20.8 s**.
- Host: Android/Termux aarch64, 8 cores, ~2.4 GiB available RAM, no GPU, FFmpeg 9.1, Python 3.14.10, Pillow 13.0.0, NumPy 2.5.5.
- Do not run the historical project scripts unchanged (hardcoded `/home/user/...` paths; missing `cv2`, `soundfile`, `scipy`, `imageio_ffmpeg`).
- Preserve original dialogue timing and order; verify with cross-correlation QC.
- Keep all new work inside `~/podcast-video-investigation/`; never modify source archives, existing renders, or production files.
- No reference-branded footage/audio; all B-roll inserts are code-rendered/source-derived and labeled as explanatory inserts.
- Deterministic rendering: fixed seeds, fixed thread counts, bitexact flags, metadata stripped.

## 2. Package modules (`mvp/podcast_editor/`)

| Module | Responsibility |
|---|---|
| `util.py` | Atomic JSON writes, FFmpeg/ffprobe subprocess helpers, ffprobe JSON parsing, SHA-256 hashing |
| `plan.py` | Load and strictly validate `job/plan.json`: schema, frame-contiguous scenes, seconds/frame consistency, source/transcript/SRT hash binding, 4–5 B-roll inserts, required white-banner hook, transitions, audio cues |
| `captions.py` | Parse `transcript.json` (79 words) and `captions.srt` (20 cues); assert token equality with transcript; explicit balanced 2-line breaks; word-timed active-word highlighting; coverage/width QC; SRT export |
| `fonts.py` | Load bundled OFL fonts (Inter, Instrument Serif, Barlow/Barlow Condensed, Geist/Geist Mono) with caching |
| `graphics.py` | Pillow/NumPy drawing helpers: rounded panels, text fitting, safe areas, paper/dark textures, deterministic grain, circles/arcs/lines |
| `scenes.py` | `SceneRenderer`: scene dispatch, A-roll wide/split/crop/circular PIP treatments, white-banner hook, 5 code-rendered B-roll inserts, kinetic typography, progress/orange rule motif, transitions, caption bar compositing |
| `audio.py` | FFmpeg highpass+loudnorm speech normalization; deterministic NumPy synthesis of ambient pad/pulse/pluck bed, sidechain ducking, whooshes/ticks/payoff SFX, peak-safe mix to 16-bit 48 kHz stereo WAV |
| `render.py` | Sequential raw RGB24 source decode at 30 fps (one frame in RAM), streaming frame generation, libx264 video encode, preview encode (4 s, 360×640, 15 fps), audio+video mux with AAC 192k 48 kHz stereo + faststart; stills extraction |
| `qc.py` | ffprobe facts, full decode, luma/motion stats, blackdetect, freezedetect, ebur128 loudness/true peak, speech alignment by FFT cross-correlation against normalized original speech, plan/caption checks |
| `cli.py` | `podcast-editor` CLI: `inspect`, `validate-plan`, `captions`, `stills`, `render`, `qc` with `--job`, `--config`, `--plan`, `--skip-source-hash` |
| `__main__.py`, `__init__.py` | Module entry point and package metadata |
| `tools/monitor_render.py` | Runs a render under `/proc` process-tree polling; records wall time, CPU time/percent, peak RSS, MemAvailable samples, child exit codes |

## 3. Data contracts

### `job/config.json` (`podcast-editor-config-v1`)
- Canvas/fps/frame count: 720×1280, 30 fps, 624 frames.
- Encoding: CRF 18, preset `medium`, x264 threads 4, bitexact on, metadata stripped, `movflags +faststart`.
- Deterministic seeds: paper 7, dark 19, bed 2026, SFX 4242; grain is a seeded 6-frame cycle on dark backgrounds.
- Captions: 46 pt Inter (min 34), max width 632 px, bottom margin 44 px, dark bar `rgb(12,13,16)` at high alpha, near-white text, amber active word.
- Audio: synthesized bed target RMS −34 dBFS pre-duck, duck depth 0.78, max peak −1.8 dBFS.
- Preview: 4.0 s, 360×640, 15 fps.

### `job/plan.json` (`podcast-editor-plan-v1`)
- Source binding: `raw.mp4`, `transcript.json`, `captions.srt` SHA-256 hashes.
- Style policy and palette; reference paths are metadata only and are not read by the renderer.
- 8 frame-contiguous scenes covering 0–624:
  1. `hook_white_banner` (A-roll, 0–68): white top banner headline over wide two-shot.
  2. `broll_years` (68–147): code-rendered timeline bars + globe/plane + live PIP.
  3. `broll_effort` (147–223): effort meter + rising staircase + live PIP; hard cut aligned to real source cut ~4.905 s.
  4. `aroll_for_us` (223–240): interview breath.
  5. `broll_early_bet` (240–358): evidence-board synthesis of three spoken points + live PIP.
  6. `aroll_invested` (358–376): interview beat in speech gap.
  7. `broll_product_market` (376–451): isometric product box → market target map + quoted transcript line + live PIP.
  8. `broll_audience_payoff` (451–624): four speech-triggered audience cards + animated voice waveform payoff + live PIP.
- 5 `broll_inserts` entries with label, topic, provenance, frame bounds.
- 8 transitions: 3 diagonal wipes (5 frames), 4 hard cuts (1 frame, one matched to actual source cut), 1 internal curtain reveal (9 frames at 19.32 s).
- Audio cues: whoosh frames, tick frames, payoff frame.

### Source assets (`job/source/`)
- `raw.mp4`: 640×360, ~20.7 s, H.264 Main + AAC 44.1 kHz stereo; SHA-256 `818291ad…`.
- `transcript.json`: 79 words with word timings; `captions.srt`: 20 cues, token-equal to transcript.
- Disclosed: source is upscaled; one ASR wording note from the historical project is left unchanged because the plan is strictly transcript-bound.

## 4. Render pipeline

1. `cli.py` loads config/plan, verifies source hashes against `plan.json`.
2. `render_job` builds audio first (`audio.build_audio`):
   - FFmpeg decodes `raw.mp4` audio, applies `aresample=48000:async=0,highpass=f=65,loudnorm=I=-16:TP=-1.8:LRA=9`, writes 48 kHz stereo WAV.
   - NumPy builds deterministic ambient bed and SFX; sidechain RMS ducking lowers the bed under speech; mix is peak-limited and faded to avoid clicks; written as 16-bit stereo WAV.
3. FFmpeg decodes source frames sequentially at 30 fps into raw RGB24, one frame at a time (640×360).
4. `SceneRenderer.render_frame(frame_index, source_image)` picks the scene for that frame, builds the 720×1280 RGB frame with Pillow/NumPy, applies any active transition, and composites the caption bar with active-word highlight.
5. Frames are piped to FFmpeg `libx264` (`high` profile, yuv420p, CRF 18, 4 threads, bitexact) to a temporary visuals MP4.
6. `mux_video_audio` copies video and encodes AAC 192k 48 kHz stereo with faststart and stripped metadata into a temporary output; atomic rename to final path.
7. Preview mode renders the first 4 s and scales to 360×640 at 15 fps with AAC 128k.
8. `qc.py` validates probe facts, full decode, black/freeze/loudness/true-peak, speech alignment, plan counts, and (when supplied) caption coverage.

## 5. QC and acceptance gates

Automated gates in `qc_final.json` (`all_checks_pass: true`):
- `resolution_720x1280`, `fps_30`, `frame_count_624`, `duration_20_8s`
- `h264_yuv420p`, `aac_48k_stereo`, `full_decode_clean`
- `no_black_frames`, `no_long_freezes`
- `loudness_in_target_band` (−18 to −14 LUFS), `true_peak_safe` (≤ −1.0 dBFS)
- `speech_alignment_within_50ms` (lag ≤ 50 ms, correlation ≥ 0.90)
- `five_broll_inserts`, `white_banner_hook_present`, `transitions_present`

Caption gates are recorded in `render_final.json` (`caption_coverage`): 624/624 frames covered, 20 cues, max 2 lines, every word token matches transcript, no cue exceeds the 632 px width budget. Speech alignment measured 0.0 ms lag / 0.999 correlation; loudness −15.8 LUFS, true peak −1.8 dBFS. Determinism is checked by rerendering to a separate path and comparing whole-file SHA-256; both runs matched `3df9382b…`.

## 6. Isolation, rollback, and non-goals

- All generated configs, code, logs, stills, and outputs live under the isolated `mvp/` tree; `phase2/project_extracted/` and the original ZIP/renders are untouched.
- Outputs are written to `job/work/` first and atomically renamed only after successful mux, so a failed render does not replace the last good output.
- Non-goals for this MVP: external stock/music licensing, GPU acceleration, 1080p native output, ASR re-transcription, moving-logo tracking, arbitrary language support, or production web UI.
