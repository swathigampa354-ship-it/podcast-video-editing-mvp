# Phase 3 — REA Evidence, Architecture, Required Functions and License Review

Generated: 2026-12-24 (UTC). Scope: installed REA 7.2.0, the extracted `video-project` archive, the supplied MetroMedia reference analysis ZIP, the style playbook, and the 18 s reference renders. All REA calls were read-only or wrote only new evidence files inside `~/podcast-video-investigation/phase3/`. No target was executed, patched, or modified.

## 1. REA evidence collected on this host

Host limitation (confirmed by `rea doctor --json`, exit 1): Android/Termux `aarch64` is not a fully verified REA host. Node check passes, configured OpenCode scope is healthy, but `environment_healthy=false`; Ghidra, Hopper, IDA registration, JADX and Kuna providers are unavailable. Therefore REA was used through its working local providers: artifact/directory/ZIP inventory, printable strings, byte entropy, MCP catalog/prompts, and JSON evidence envelopes. Native deep decompilation/dynamic instrumentation is not available and is not claimed. `rea-video 0.1.0` produced the supplied reference report but is **not** a command in installed `rea 7.2.0`.

| Evidence | REA tool/command | Target | Result / evidence ID | Saved file |
|---|---|---|---|---|
| Directory inventory | MCP `inspect_artifact` (`detail=complete`) | `phase2/project_extracted/video-project` | 254 graph nodes, 339 occurrences, 338 edges; root SHA-256 `9dfb4807731957515695a80399657bac30b0c09376de6eb841fc6a449fac3e28`; `ev_4eeacbd996ee7f8abee724944c07418945d27cd0d32c22a9dd7e25cb1185445c` | `mcp_project_directory_inventory.json` (560 KB) |
| Reference ZIP inventory | MCP `inspect_artifact` (`detail=complete`) | `MetroMedia-REA-Video-Analysis.zip` | 120 nodes, 119 edges; root SHA-256 `54992f1140496a2a2dab7fb59ea828fb2a52205ec36c204f4ee04fe5e84fb23a`; `ev_43656f5c675164a6eaccffdfcad3743874e5ee693f74adeea7ee51e212212d1b` | `mcp_reference_zip_inventory.json` (213 KB) |
| Captions strings | MCP `inspect_file_strings` (`min_length=3`) | `edits/voice-agents-editorial-v2/captions.srt` | 40 UTF-8 runs, 0 UTF-16LE; file SHA-256 `fc637ebc…`; `ev_4935582a0f4d2ef0a55a35673fdd79b9f6056cbe3dcb7310b24c463ba677e9c9` | `mcp_captions_strings.json` |
| Renderer strings | CLI `rea inspect-file-strings` | `source/render_editorial_v2.py` | 396 strings examined/complete view; parent evidence `ev_d4c093ec9f32f6f8e73acd73a8704c14ee69e04cc0b8915be467afa4b378a8be`; view `ev_8ed7c00540dbac3a8177e1425f20d9466afefe170d5563a213a7b4a720096ee0` | `mcp_render_script_strings.json` |
| Raw source entropy | MCP + CLI `inspect_byte_entropy` | `assets/raw.mp4` | 1,101,889 bytes; file entropy 7.9791; one high-entropy run at offset 20,480 length 1,081,344 (compressed MP4 payload); SHA-256 `818291ad7087a70457b2439442d4eec2f0142625558300c197fc6ce8acfd2b21`; `ev_2fb3f321d05cf16b010d15c992c911da80d5b63c1b707b955b8daf3fd821e6b1` | `mcp_raw_entropy.json`, `rea_raw_entropy.json` |
| Polished reference entropy | MCP `inspect_byte_entropy` | `MetroMedia-Editorial-Podcast-Polished.mp4` | Parent evidence `ev_92f9638c85c3d92d6e0d39acc21dc76cc257451c76b3123e1b2acd6b49ca49c7`; SHA-256 `126d90093b4e56fa64b2896ad2e53e50eeb03124767f754121b49a7349809f25`; result returned as retained summary (72,005-byte complete evidence over default 32 KB budget) | `mcp_polished_entropy.json` |
| Playbook strings | MCP `inspect_file_strings` (`min_length=8`) | `reference_analysis/EDIT_STYLE_PLAYBOOK.txt` | 31 UTF-8 strings, 0 UTF-16LE; SHA-256 `9d642529254a9faae5ce9d09cbf073f5cdbb15a315b16ffbc6815f5204b6b15a`; `ev_451b2e5ab83137dacc8a2899813f7ac4bb05c2da740a1cbd54c6e76928e3fc2c` | `mcp_playbook_strings.json` |
| MP4 direct artifact open | CLI `rea inspect-artifact` | `assets/raw.mp4` and polished MP4 | Rejected as `unsupported_target` / `unsupported binary format` (`ftypisom` leading bytes). REA remediation: use byte entropy / file strings; technical media probing must use FFmpeg/ffprobe. | `rea_raw_artifact.json`, `rea_polished_artifact.json` |
| Evidence-output file write | CLI `--evidence_output` | paths under `phase3/` | Failed with `execution_failure: Evidence file could not be accessed (io)` even though normal Node/Python file writes succeed. MCP results were therefore saved directly by the local stdio client; no evidence content was lost. | `rea_mcp_manifest.json`, `entropy_err.txt` |

MCP session manifest: `rea_mcp_manifest.json`; the client is `mcp_evidence.mjs` (JSON-RPC over `rea mcp` stdio). Live tool list captured to `rea_mcp_tools_list.json`.

## 2. Target architecture and modules (extracted `video-project`)

### 2.1 Facts from source, inventory and strings

- **Project type:** file-based custom Python + Pillow + NumPy + OpenCV + FFmpeg vertical motion-graphics pipeline; no web app, no package entry point, no tests directory at project root. Not deployed.
- **Entry points:** `source/transcribe.py` (Whisper word timing), `source/render.py` / `render_editorial_v2.py` / `render_morph_v3.py` (`--stills` and `--render` argparse modes), `source/audio.py` / `audio_editorial_v2.py` / `audio_morph_v3.py` (script-run audio builders), and portable skill `video-editing-skill/scripts/edit.py` with subcommands `inspect`, `transcribe`, `validate-plan`, `stills`, `render`, `qc`.
- **Data directories:** `assets/raw.mp4` + style refs + `fonts/`; `analysis/` (transcript, audio intermediates, scene plans, contacts/frames, delivery/QC JSONs); `edits/voice-agents-{9x16,editorial-v2,morph-v3}/` (MP4, poster, captions.srt, README); `video-editing-skill/` (SKILL.md, references, templates, tests, build manifest, portable ZIP); `ai-work-session/` (project context, decisions, errors, verification, session archive).
- **Renderer architecture (`render_editorial_v2.py`, 453 lines):** constants `W,H,FPS=1080,1920,30`, `DURATION=21.37`, `CUTS=[2.98,4.905,7.98,12.54,15.52,18.66]`; `Source` wraps `cv2.VideoCapture` and samples raw frames by index; cached text layers/fonts via Pillow; `panel`, `circle_video`, grid/quote/audience vector scene functions; captions are composed from transcript word timestamps with fixed word slots and orange cursor; raw RGB frames are piped to `imageio_ffmpeg`/FFmpeg. Cache path is hardcoded to `/home/user/.cache/video-project-editorial-v2`.
- **Audio architecture (`audio_editorial_v2.py`, 57 lines):** normalizes raw speech (`highpass=f=65,loudnorm=I=-16:TP=-1.8:LRA=9`, 48 kHz stereo) via FFmpeg; adds original synthesized transition ticks/air/payoff tones via NumPy/SciPy; no music bed in editorial-v2; caps peak at 0.93; writes 24-bit stereo WAV.
- **Portable skill architecture:** `SKILL.md` requires inspect → word timings → meaning-led plan → stills → render → QC → actual encoded-file visual review. `scripts/edit.py` supports inspect/transcribe/validate-plan/stills/render/qc, source-fingerprint-bound plans, all-frame text/logo geometry, and audio alignment QC. `TEST_REPORT.md` records 641/641 V2 frames effectively identical (mean RGB error 5e-9) and 1,282/1,282 V3 frames identical on historical Python 3.13/FFmpeg 7.0.2; negative tests cover source hash, wrong transcript, safe bounds, scene gaps, etc. Those are historical tests on a different host, not rerun here.
- **Limits found by REA/source inspection:** project source has no LICENSE/COPYING file at root (only font OFL notices); `video-editing-skill/TEST_REPORT.md` lists unverified items (unrelated footage, fresh ASR, arbitrary languages, moving-logo tracking, HDR/VFR, all OS/Python versions). Scripts import `cv2`, `soundfile`, `scipy`, `imageio_ffmpeg`, all absent in current Python 3.14.10 host.

### 2.2 Reference analysis architecture

- `MetroMedia-REA-Video-Analysis.zip` contains `EDIT_STYLE_PLAYBOOK.txt`, `SHOT_TIMELINE.csv`, `overview.jpg`, `shots-01..04.jpg`, `report/VIDEO.md`, `report/breakdown.json`, `report/video/*.md`, storyboard/audio waveform and per-shot data. `rea-video 0.1.0` detected 96 shots (mean 1.002 s, median 0.667 s; 67 under 1 s, 89 under 2 s) with inferred transitions `{cut:67, flash:7, blur:6, fade:6, glitch:3, wipe:2, start/slide/whip/jump/zoom:1 each}`. Inferred made-with percentages and 103.4 BPM are signal/visual heuristics, not proven provenance or audio listening.
- The 18 s renders (`MetroMedia-Editorial-Podcast-Polished.mp4`, `01`–`05`) are **different content** (a podcast interview about top 10% customers / 80% revenue / North Star framework), 720×1280 30 fps, 543 frames, H.264 High + AAC 48 kHz stereo, encoder `Lavf61.7.103`. No source project/assets for them were found in the 105 local workspace ZIP central directories scanned. They are style references only.

## 3. Required editing functions — existing support vs. MVP requirement

| Required function | Existing project evidence (fact) | Gap for this task | MVP implementation decision |
|---|---|---|---|
| Source inspection/probe | `edit.py inspect` (heuristic cut candidates), OpenCV metadata, ffprobe in docs | Cannot run `edit.py` (missing deps) | Own `inspect` command using ffprobe + JSON report; read source SHA-256, fps, duration, frame count |
| Original dialogue preservation | Renderers sample raw frame at output time; audio normalizes raw speech with no time stretch | Must verify objectively | Stream raw frames sequentially in sync; audio from raw.mp4 via FFmpeg highpass+loudnorm; verify sample alignment by cross-correlation and no reorder/time stretch |
| Accurate line-broken captions | transcript.json (79 words) + 20 reviewed SRT cues; word-by-word reveal in renderers | Need own caption engine; ASR uncertainty | Parse supplied SRT + word timestamps; assert token equality with transcript; explicit balanced 2-line breaks; animated per-word reveal; dark high-contrast caption bar; export SRT; note no human proofreading record |
| White-banner hook | Reference 01-White-Banner uses white top banner + headline + speaker + captions; playbook recommends cold open 0–2 s | Not in extracted project style | Scene 0: white top banner headline “STARTUPS SPEND YEARS / BEFORE GOING GLOBAL” over wide A-roll + kinetic hook type + captions, 0–2.26 s |
| A-roll editing/crops | `Source.get(t)` frame sampling; `panel`/`circle_video` helpers; editorial plan uses original wide/split interview | Hardcoded 1080p/cv2 | Own Pillow panel/circle crop functions from streaming source frames; full-width split-screen panels and circular PIPs; 360p upscale disclosed |
| 4–5 relevant B-roll inserts per 20 s | Reference polished cut uses rapid relevant B-roll; extracted project uses only original source + vector diagrams; no licensed stock B-roll found | No licensed external B-roll assets | 5 speech-timed, code-rendered explanatory B-roll inserts (2.26–4.905, 5.68–7.36, 7.98–10.68, 12.54–15.04, 16.60–20.80 s) with original vector/type graphics + source PIP; labeled “EXPLANATORY INSERT”; no third-party footage |
| Match cuts | Extracted renderer cuts at speech anchors and source cut 4.905; reference uses hard cuts/object continuity | Need explicit log/verification | Cuts aligned to speech word boundaries and the real source cut at 4.905 s; continuous orange rule/progress motif, circular PIP-to-card cuts, 5 deliberate wipe/slide transitions, no empty/black frames |
| Editorial motion graphics | Pillow cached text layers, vector icons, grids, quote plates, audience icons, timeline plan | Reimplement without cv2 | Kinetic typography, calendar/timeline wait graphic, effort crate/ramp diagram, early-bet evidence board, product→market network, audience cards→voice waveform payoff |
| Clean transitions | Reference playbook: hard cuts, short wipes/fades, no error-like flashes; extracted renderer uses matte sweeps | Need ensure no black frames | Hard cuts at scene boundaries + 4–5 frame orange wipe/underline transition (content always present underneath); progress line continuity; zero black frames verified |
| Quiet ducked music | Editorial-v2 has no bed; playbook says music below dialogue; reference audio has music | No licensed music file located | Original deterministic synthesized ambient bed (sine/pad/noise, no samples), ~-34 dBFS pre-duck, RMS-envelope sidechain ducking under speech, fade-out; documented as original |
| SFX | `audio_editorial_v2.py` synthesizes ticks/air/payoff tones | Port to numpy-only | Synthesized soft whooshes at B-roll cuts, ticks at key words, restrained two-tone payoff at 19.74/20.02 s; low gain |
| Optional grain/grunge | Reference 02-Warm-Grunge; polished uses film-like texture | Not present in extracted editorial-v2 | Deterministic low-alpha grain tile on B-roll/source panels, configurable `grain_enabled`/`grain_strength`; no random per-run state |
| Preview/final render | `--stills`, `--render`, cached frames; no explicit preview mode | Need isolated CLI | CLI `render --mode preview|final`; preview = first 4.0 s, 360×640, 15 fps; final = 624 frames 720×1280 30 fps H.264/AAC; stills for scene boundaries |
| FFmpeg validation | Historical full-decode + loudness/peak/correlation checks | Not runnable | Own `qc` command: ffprobe stream facts, full decode, frame/PTS continuity, blackdetect, loudness/true-peak, speech alignment/correlation, caption coverage, plan/B-roll counts, file hashes |
| Logs/resource monitoring | Project docs list historical QC JSONs; no active monitor | Need measured current host | Structured JSON logs + `tools/monitor_render.py` polling `/proc` process tree for wall time, peak RSS, CPU time/percent, MemAvailable samples |
| Deterministic rerender | Historical V2/V3 replay tests; not current host | Need test current pipeline | Fixed seeds, fixed thread counts, fixed bitexact flags, rerender to separate output; compare whole-file SHA-256 and, if container metadata differs, decoded frame/audio MD5 |
| CPU-only / low-memory | Existing pipeline uses CPU int8 Whisper/OpenCV/Pillow | Current host 8 cores / 2.4 GiB available / no NVIDIA GPU | No GPU, no model download, no cv2; streaming source decode (1 frame in RAM), Pillow+NumPy frame render, 4-thread x264, peak memory target < 1 GiB |
| CLI/config/folder structure/rollback | Existing project is hardcoded scripts + Markdown plans | No config/CLI/rollback | New `podcast_editor` package + JSON config + JSON job plan + CLI subcommands + job folder + atomic temp outputs + backup/rollback strategy |

## 4. Facts / assumptions / unknowns

### Facts (evidence-backed)

- Installed REA `rea`/`rea-agents` 7.2.0, source checkout 7.1.0, MIT; catalog has 231 CLI commands + 2 integration subcommands, 288 MCP tools, 6 prompts; OpenCode local MCP config works; host provider checks fail on Android/Termux as recorded in `rea-doctor.json` and `rea-capabilities.json`.
- Extracted `video-project` archive contains 254 inventory nodes / 339 occurrences; `raw.mp4` is 640×360 30000/1001 fps, 620 frames, 20.735 s, H.264 Main + AAC 44.1 kHz stereo; transcript 79 words, 20 SRT cues, token equality true; fonts OFL; scripts hardcode `/home/user/.cache/...` and import missing packages.
- Reference analysis ZIP is 120 nodes; playbook facts 96 shots; reference renders are 18.1 s 720×1280 30 fps H.264/AAC with different interview content.
- MP4 direct REA artifact open is unsupported; REA entropy/strings/inventory succeeded as listed in section 1.

### Assumptions (explicitly not verified)

- The supplied `video-project` raw.mp4 is treated as owned/permitted input for this task because it is the user-provided archive source and the extracted README says it was user-supplied via Filebin; underlying YouTube rights/creator permission were not independently verified.
- The 20 reviewed SRT cues/transcript are treated as the best available caption source; no human listening proofreading was performed in this task, and project E09 already notes one platform-vs-Whisper wording difference (“very early on” vs transcript).
- Reference renders are assumed to be user-owned style references (they were supplied in Downloads) but their footage/audio/branding are deliberately not reused.
- Synthesized original music/SFX and code-rendered explanatory B-roll are acceptable substitutes for licensed stock/music because none were located; they are labeled as illustrative inserts, not real stock footage.

### Unknowns / unresolved

- Exact source project/assets for `MetroMedia-Editorial-Podcast-Polished.mp4` and `01`–`05` remain unlocated.
- Original project code license is unspecified (no LICENSE file in extracted project); therefore MVP reimplements concepts from scratch rather than copying project code.
- Underlying raw.mp4 public YouTube license/permission and reference media rights are not independently established; no reference or unrelated downloaded footage is reused.
- Historical Python 3.13 / FFmpeg 7.0.2 dependency versions in `requirements-tested.txt` are not installed here; current host uses Python 3.14.10, Pillow 13.0.0, NumPy 2.5.5, FFmpeg 9.1. Fresh MVP validation is reported separately.
- REA deep native providers and `rea-video 0.1.0` remain unavailable/not installed on this host; no native decompilation or REA-video rerun is claimed.

## 5. License and dependency findings

| Component | Version / evidence | License / status | Action / obligation |
|---|---|---|---|
| REA (`rea-agents`) | 7.2.0 installed, 7.1.0 source checkout; `package.json` MIT | MIT | Used as tooling only; no REA code copied into MVP |
| OpenCode | v2.6.1 | Not verified in this task | Not redistributed |
| FFmpeg / ffprobe | 9.1 Termux build, `--enable-gpl --enable-version3 --enable-libx264 --enable-libx265` | GPL v3 (build output); GPL obligations apply to redistribution of the binary/build, not merely to output files in general | MVP invokes system FFmpeg; do not redistribute FFmpeg binary with the repo; note GPL implications if packaging/distributing a bundled binary |
| Pillow | 13.0.0, metadata `MIT-CMU` | HPND / MIT-CMU | Permissive; used as runtime dependency only |
| NumPy | 2.5.5, metadata `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` | BSD-family | Permissive; used as runtime dependency only |
| Fonts: Inter, Instrument Serif, Barlow/Barlow Condensed, Geist/Geist Mono | 9 TTF + 5 OFL files in extracted `assets/fonts` | SIL Open Font License 1.1 with copyright notices | Copy OFL notice files alongside fonts; do not sell fonts alone; embedding in video is permitted; preserve notices |
| Extracted `video-project` source code | No LICENSE/COPYING at project root | Unspecified/unknown | Do not copy original source code; reimplement new pipeline code; source archive left untouched |
| Raw interview clip `assets/raw.mp4` | YouTube metadata `FcvFNbcCL98`, supplied archive | Rights not independently verified | Used only as user-supplied source for this task; disclose provenance; obtain creator permission before commercial publication |
| Reference style renders / playbook / analysis ZIP | Supplied in Downloads; generated by `rea-video 0.1.0`; source metromedia.house video | Rights not independently verified; third-party-looking footage present | Used for style/layout analysis only; no footage, audio, branding, or captions copied into MVP |
| Original synthesized music/SFX and code-rendered B-roll | Generated by MVP code | Original to this project (no third-party samples) | Clearly labeled as synthesized/illustrative; no stock license needed |

Dependency conflicts / gaps: `video-editing-skill/requirements.txt` wants `opencv-python>=4.9`, `soundfile>=0.12`, `scipy>=1.11`, `imageio-ffmpeg>=0.5`, `PyYAML>=6`, `fonttools>=4`; current Python 3.14.10 has none of these (only Pillow 13.0.0 and NumPy 2.5.5). `requirements-tested.txt` pins older versions (NumPy 2.3.5, Pillow 12.3.0, etc.) not available/validated on Python 3.14 here. The MVP avoids those dependencies entirely (Pillow + NumPy + subprocess FFmpeg only), so there is no installed-version conflict. REA `package.json` version differs from source checkout (7.2.0 installed vs 7.1.0 repo); catalog docs/reference match 7.2.0 behavior observed.

## 6. Phase 3 conclusion

REA evidence supports the extracted project's structure and reference style facts but cannot execute its missing-dependency pipeline or native-analyze MP4s on this host. The new MVP will therefore be a clean-room, deterministic, CPU-only, low-memory Pillow + NumPy + FFmpeg pipeline using the user-supplied `raw.mp4`/transcript/captions/fonts, reference style principles, and original code-rendered B-roll/music/SFX. Implementation and validation results are in Phase 4–7 deliverables.
