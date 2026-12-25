# Phase 2 — Environment, Media and Existing Pipeline Inventory

Generated: 2026-12-24T12:04:46.482676+00:00  
Isolation root: `/data/data/com.termux/files/home/podcast-video-investigation` (all inspection copies and new files live here; production files/archives are untouched).

## 1. Host and tool versions

| Item | Observed |
|---|---|
| platform | `Android-15-aarch64-64bit` |
| machine | `aarch64` |
| python | `3.14.10` |
| cpu_count | `8` |
| node | `v24.24.0` |
| npm | `12.2.3` |
| git | `git version 2.56.1` |
| java | `openjdk version "21.0.13.1" 2026-11-17` |
| rea | `7.2.0` |
| rea_agents | `7.2.0` |
| opencode | `opencode v2.6.1` |
| ffmpeg | `ffmpeg version 9.1 Copyright (c) 2000-2026 the FFmpeg developers` |
| ffprobe | `ffprobe version 9.1 Copyright (c) 2007-2026 the FFmpeg developers` |
| RAM | `7765152 kB` total, `2569648 kB` available |
| Disk | `Filesystem       Size Used Avail Use% Mounted on
/dev/block/dm-77 106G  97G  8.9G  92% /data/user/0` |
| Python packages | `PIL=13.0.0`, `numpy=2.5.5`, `cv2=MISSING: ModuleNotFoundError`, `soundfile=MISSING: ModuleNotFoundError`, `scipy=MISSING: ModuleNotFoundError`, `imageio_ffmpeg=MISSING: ModuleNotFoundError`, `yaml=MISSING: ModuleNotFoundError`, `fontTools=MISSING: ModuleNotFoundError` |
| FFmpeg license/config | `ffmpeg is free software; you can redistribute it and/or modify`; configuration flags include GPL libraries: `True` |

Missing from current Python: `cv2`, `soundfile`, `scipy`, `imageio_ffmpeg`. The existing project scripts import them and cannot run unchanged; the MVP therefore uses an isolated Pillow + NumPy + FFmpeg implementation (no extra package install needed).

## 2. Absolute paths of inspected material

- Isolated task root: `/data/data/com.termux/files/home/podcast-video-investigation`
- Extracted project (304 entries): `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project`
- Source project archive (untouched): `/storage/emulated/0/Download/workspace-01a14816-462a-7a23-9810-66e1007c7a73.zip` — 126859914 bytes
- Extracted reference analysis: `/data/data/com.termux/files/home/podcast-video-investigation/phase2/reference_analysis` (source: `/storage/emulated/0/Download/MetroMedia-REA-Video-Analysis.zip`)
- Style playbook copy: `/data/data/com.termux/files/home/podcast-video-investigation/phase2/reference_analysis/EDIT_STYLE_PLAYBOOK.txt` (also stale copy `/storage/emulated/0/Download/.trashed-1800620102-EDIT_STYLE_PLAYBOOK.txt`)
- Reference renders: `/storage/emulated/0/Download/MetroMedia-Editorial-Podcast-Polished.mp4`, `/storage/emulated/0/Download/01-White-Banner.mp4`, `/storage/emulated/0/Download/02-Warm-Grunge.mp4`, `/storage/emulated/0/Download/03-Revenue-Scorecard.mp4`, `/storage/emulated/0/Download/04-IPO-Question-First.mp4`, `/storage/emulated/0/Download/05-Customer-Decision-First.mp4`
- Contact sheets (1 fps references): `/data/data/com.termux/files/home/podcast-video-investigation/phase2/contact_refs`
- Probed raw frames: `/data/data/com.termux/files/home/podcast-video-investigation/phase2/frames_probe`

## 3. Probed media (format, duration, resolution, FPS, codecs, audio, size, SHA-256)

| Key | Path | Duration (s) | Video | FPS | Audio | Bytes | SHA-256 (short) |
|---|---|---:|---|---|---|---:|---|
| project_raw | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/assets/raw.mp4` | 20.73542 | h264/Main 640x360 yuv420p frames=620 | 30000/1001 | aac 44100 Hz 2 ch 128053 bps | 1,101,889 | `818291ad7087a704…` |
| project_style_ref_v1 | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/assets/style-reference.mp4` | 56.819229 | h264/Main 360x480 yuv420p frames=1703 | 30/1 | aac 44100 Hz 2 ch 128058 bps | 4,317,118 | `f28b2c71e31c611e…` |
| project_style_ref_v2 | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/assets/style-reference-v2.mp4` | 34.271995 | h264/High 720x1218 yuvj420p frames=1030 | 1030000000/34266999 | aac 44100 Hz 2 ch 125673 bps | 27,117,601 | `b99467aeaf8fb16c…` |
| project_v1_render | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/edits/voice-agents-9x16/voice-agents-9x16.mp4` | 21.366667 | h264/High 1080x1920 yuv420p frames=641 | 30/1 | aac 48000 Hz 2 ch 191282 bps | 10,688,724 | `91a6133425a322dc…` |
| project_v2_editorial_render | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/edits/voice-agents-editorial-v2/voice-agents-editorial-v2.mp4` | 21.366667 | h264/High 1080x1920 yuv420p frames=641 | 30/1 | aac 48000 Hz 2 ch 188049 bps | 4,415,601 | `3bb67faa8dca609d…` |
| project_v3_morph_render | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/edits/voice-agents-morph-v3/voice-agents-morph-v3.mp4` | 21.366667 | h264/High 1080x1920 yuv420p frames=1282 | 60/1 | aac 48000 Hz 2 ch 187729 bps | 5,902,296 | `1257620122fe793e…` |
| project_voice_normalized | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/analysis/voice-normalized.wav` | 20.735417 | none | n/a | pcm_f32le 48000 Hz 2 ch 3072000 bps | 7,962,638 | `131d0eefc1cf0cf1…` |
| project_raw_audio | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/analysis/raw-audio.wav` | 20.735438 | none | n/a | pcm_s16le 16000 Hz 1 ch 256000 bps | 663,758 | `354d7cb353d28135…` |
| project_original_bed | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/analysis/original-bed.wav` | 21.37 | none | n/a | pcm_s24le 48000 Hz 2 ch 2304000 bps | 6,154,604 | `80e260ad5ae9f2a9…` |
| project_final_audio | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/analysis/final-audio.wav` | 21.37 | none | n/a | pcm_s24le 48000 Hz 2 ch 2304000 bps | 6,154,604 | `c630867fef88c78f…` |
| project_visuals | `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/analysis/visuals.mp4` | 21.366667 | h264/High 1080x1920 yuv420p frames=641 | 30/1 | none | 10,161,180 | `e3c916d720e4c8e2…` |
| ref_polished | `/storage/emulated/0/Download/MetroMedia-Editorial-Podcast-Polished.mp4` | 18.112 | h264/High 720x1280 yuv420p frames=543 | 30/1 | aac 48000 Hz 2 ch 197612 bps | 5,748,271 | `126d90093b4e56fa…` |
| ref_01_white_banner | `/storage/emulated/0/Download/01-White-Banner.mp4` | 18.1 | h264/High 720x1280 yuv420p frames=543 | 30/1 | aac 48000 Hz 2 ch 161761 bps | 3,156,238 | `96fef607af81dfa3…` |
| ref_02_warm_grunge | `/storage/emulated/0/Download/02-Warm-Grunge.mp4` | 18.1 | h264/High 720x1280 yuv420p frames=543 | 30/1 | aac 48000 Hz 2 ch 161761 bps | 18,905,438 | `2a9bbf38832b6270…` |
| ref_03_revenue_scorecard | `/storage/emulated/0/Download/03-Revenue-Scorecard.mp4` | 18.1 | h264/High 720x1280 yuv420p frames=543 | 30/1 | aac 48000 Hz 2 ch 161761 bps | 2,624,752 | `a3e255ac8da04604…` |
| ref_04_ipo_question | `/storage/emulated/0/Download/04-IPO-Question-First.mp4` | 18.1 | h264/High 720x1280 yuv420p frames=543 | 30/1 | aac 48000 Hz 2 ch 165254 bps | 2,888,680 | `b3331a14a7ad6f2e…` |
| ref_05_customer_decision | `/storage/emulated/0/Download/05-Customer-Decision-First.mp4` | 18.1 | h264/High 720x1280 yuv420p frames=543 | 30/1 | aac 48000 Hz 2 ch 164862 bps | 2,938,372 | `e0f482208c4d5ba6…` |
| seal_metromedia_source_96s | `/storage/emulated/0/Download/Seal/Video by metromedia.house [Dg3Bctwocj_].mp4` | 96.267007 | h264/High 1276x720 yuv420p frames=2306 | 3071592/128111 | aac 44100 Hz 2 ch 73380 bps | 11,926,686 | `7ab1e81fbc1512f6…` |
| seal_metromedia_source_84s | `/storage/emulated/0/Download/Seal/Video by metromedia.house [DhDnRoxxzit].mp4` | 84.03 | h264/High 1276x718 yuv420p frames=2099 | 25/1 | aac 44100 Hz 2 ch 70613 bps | 11,915,407 | `3587c03493498e2f…` |

Captions/transcript: `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/analysis/transcript.json` — language `en`, duration `20.7354375` s, 5 segments / 79 words; captions `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/edits/voice-agents-editorial-v2/captions.srt` — 20 cues, span [0.0, 20.42] s; SRT↔transcript token equality: **True**. Low-confidence words (<0.70): because, (0.49), and (0.14). No human proofreading record exists; project E09 notes a missing “very” relative to a platform transcript, left unchanged.

## 4. Existing project architecture and stages

`/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project` is a **custom file-based Python/Pillow/NumPy/OpenCV/FFmpeg vertical motion-graphics project** (not a deployed web app). Content: 20.7 s two-person interview about startups going international, early investment, and helping people/businesses/developers/governments build voice agents.

- 1. Acquisition: public Filebin/HTTP download with session cookie and MP4 ftyp signature validation (blocked YouTube routes documented).
- 2. Speech timing: transcribe.py extracts 16k mono WAV and runs faster-whisper base.en CPU int8 with word timestamps (SoundFile array workaround).
- 3. Scene planning: Markdown plans map speech anchors to visuals, motion, sound; editorial-v2 plan has 6 master beats.
- 4. Visual rendering: Pillow text/masks/vector drawing + OpenCV source sampling/resizing + NumPy geometry -> raw RGB pipe to FFmpeg libx264; visuals.mp4 intermediate.
- 5. Audio: normalize original narration highpass 65 Hz + loudnorm I=-16:TP=-1.8:LRA=9; add synthesized SFX/quiet original bed; SoundFile/SciPy stereo WAV.
- 6. Mux: copy H.264 visual stream, AAC 192k 48k stereo, +faststart, -shortest.
- 7. Validation: full decode, OpenCV frame/FPS checks, voice cross-correlation lag, loudness/true-peak checks, public byte checks.
- 8. Delivery: GitHub REST/archive pushes preserving prior versions.

### 4.1 Source scripts

| Script | Lines | Imports | Hardcoded paths found | SHA-256 (short) |
|---|---:|---|---|---|
| `source/audio.py` | 124 | imageio_ffmpeg, json, numpy, pathlib, scipy, soundfile | none | `a0f2d5b0812f…` |
| `source/audio_editorial_v2.py` | 57 | imageio_ffmpeg, numpy, pathlib, scipy, shutil, soundfile | /home/user/.cache/video-project-editorial-v2 | `4c5a6c21ec87…` |
| `source/audio_morph_v3.py` | 69 | imageio_ffmpeg, math, numpy, pathlib, scipy, soundfile | /home/user/.cache/video-project-v3 | `e412851f9ae6…` |
| `source/render.py` | 464 | PIL, argparse, cv2, functools, imageio_ffmpeg, numpy, pathlib, soundfile | none | `ace6a6227327…` |
| `source/render_editorial_v2.py` | 453 | PIL, argparse, cv2, functools, imageio_ffmpeg, numpy, pathlib | /home/user/.cache/video-project-editorial-v2 | `166030353546…` |
| `source/render_morph_v3.py` | 506 | PIL, argparse, cv2, functools, imageio_ffmpeg, numpy, pathlib, soundfile | /home/user/.cache/video-project-v3 | `800c40d08fda…` |
| `source/transcribe.py` | 20 | faster_whisper, imageio_ffmpeg, json, pathlib, soundfile | none | `053f599178f4…` |

### 4.2 Portable skill and preset

Key files: `SKILL.md` (130 lines), `README.md` (35 lines), `TEST_REPORT.md` (67 lines), `templates/editorial-preset.json` (75 lines), `templates/new-job.plan.example.json` (14 lines), `requirements.txt` (9 lines), `requirements-tested.txt` (10 lines), `scripts/edit.py` (416 lines).

Editorial preset (from `video-editing-skill/templates/editorial-preset.json`):
```json
{
  "id": "editorial-v2",
  "output": {
    "width": 1080,
    "height": 1920,
    "fps": 30,
    "video_codec": "libx264",
    "crf": 18,
    "preset": "fast",
    "pixel_format": "yuv420p",
    "color": "bt709",
    "audio_codec": "aac",
    "audio_kbps": 192,
    "audio_hz": 48000
  },
  "palette": {
    "orange": [
      251,
      73,
      8
    ],
    "black": [
      3,
      3,
      3
    ],
    "white": [
      255,
      252,
      244
    ],
    "cream": [
      237,
      234,
      230
    ],
    "ink": [
      11,
      12,
      12
    ]
  },
  "type": {
    "serif": "InstrumentSerif-Regular.ttf",
    "italic": "InstrumentSerif-Italic.ttf",
    "sans": "Inter-Variable.ttf"
  },
  "safe_profiles": {
    "mobile-conservative": [
      0.07,
      0.08,
      0.88,
      0.86
    ],
    "canvas-baseline": [
      0.05,
      0.05,
      0.95,
      0.94
    ]
  },
  "motion": {
    "word_reveal_seconds": 0.065,
    "transition_seconds": 0.14,
    "ease": "1-(1-p)^3",
    "max_default_source_zoom": 1.04
  },
  "audio": {
    "highpass_hz": 65,
    "target_lufs": -16,
    "voice_truepeak_target": -1.8,
    "max_delivered_truepeak": -1.0,
    "background_music": false
  }
}
```

### 4.3 Fonts and licenses

| Font file | Bytes | Kind | License line |
|---|---:|---|---|
| `Barlow-Medium.ttf` | 103,536 | font |  |
| `BarlowCondensed-BlackItalic.ttf` | 112,592 | font |  |
| `BarlowCondensed-SemiBold.ttf` | 109,428 | font |  |
| `Geist-OFL.txt` | 4,387 | license | Copyright 2024 The Geist Project Authors (https://github.com/vercel/geist-font.git) |
| `Geist-Variable.ttf` | 169,056 | font |  |
| `GeistMono-OFL.txt` | 4,387 | license | Copyright 2024 The Geist Project Authors (https://github.com/vercel/geist-font.git) |
| `GeistMono-Variable.ttf` | 171,948 | font |  |
| `InstrumentSerif-Italic.ttf` | 71,592 | font |  |
| `InstrumentSerif-OFL.txt` | 4,405 | license | Copyright 2022 The Instrument Serif Project Authors (https://github.com/Instrument/instrument-serif) |
| `InstrumentSerif-Regular.ttf` | 70,012 | font |  |
| `Inter-OFL.txt` | 4,377 | license | Copyright 2020 The Inter Project Authors (https://github.com/rsms/inter) |
| `Inter-Variable.ttf` | 876,576 | font |  |
| `OFL.txt` | 4,377 | license | Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) |

All bundled fonts are SIL Open Font License 1.1 (Geist/Geist Mono, Instrument Serif, Inter, Barlow) with copyright/license files retained. OFL allows use, embedding and redistribution provided copyright/license notices are kept; fonts may not be sold by themselves. No brand fonts or assets were supplied or copied.

### 4.4 Prior deliverables and reference renders

| Asset | Duration | Resolution / FPS | Video / Audio | Bytes |
|---|---:|---|---|---:|
| `project_v1_render` | 21.366667 | 1080x1920 @ 30/1 | h264 / aac 48000 Hz 2 ch | 10,688,724 |
| `project_v2_editorial_render` | 21.366667 | 1080x1920 @ 30/1 | h264 / aac 48000 Hz 2 ch | 4,415,601 |
| `project_v3_morph_render` | 21.366667 | 1080x1920 @ 60/1 | h264 / aac 48000 Hz 2 ch | 5,902,296 |
| `ref_polished` | 18.112 | 720x1280 @ 30/1 | h264 / aac 48000 Hz 2 ch | 5,748,271 |
| `ref_01_white_banner` | 18.1 | 720x1280 @ 30/1 | h264 / aac 48000 Hz 2 ch | 3,156,238 |
| `ref_02_warm_grunge` | 18.1 | 720x1280 @ 30/1 | h264 / aac 48000 Hz 2 ch | 18,905,438 |
| `ref_03_revenue_scorecard` | 18.1 | 720x1280 @ 30/1 | h264 / aac 48000 Hz 2 ch | 2,624,752 |
| `ref_04_ipo_question` | 18.1 | 720x1280 @ 30/1 | h264 / aac 48000 Hz 2 ch | 2,888,680 |
| `ref_05_customer_decision` | 18.1 | 720x1280 @ 30/1 | h264 / aac 48000 Hz 2 ch | 2,938,372 |

Reference outputs are all **18.100 s, 720×1280, 30/1 FPS, 543 frames, H.264 High yuv420p + AAC LC 48 kHz stereo** (polished 18.112 s, 2.33 Mb/s + 197 kb/s). They depict a different interview (top 10% customers / 80% revenue / North Star framework). **No source project/assets for these renders were found** after scanning the central directories of 105 `workspace-*.zip` archives for matching names (0 hits). They are style references only and their footage/audio/branding will not be reused.

## 5. Reference style analysis facts

- Extracted analysis: `/data/data/com.termux/files/home/podcast-video-investigation/phase2/reference_analysis` — generator `rea-video 0.1.0`, 96 shots, mean 1.002 s / median 0.667 s, 67 shots under 1 s, 89 under 2 s, estimated 103.4 BPM; 80 open questions and inferred made-with percentages are unverified.
- Playbook source: `/storage/emulated/0/Download/Seal/Video by metromedia.house [Dg3Bctwocj_].mp4` (96.267 s, 1276×720, 23.976 fps) is the landscape source analyzed by `rea-video`, not the 18 s vertical interview source.
- Playbook recipe for 15–25 s vertical clips: 0–2 s original cold-open statement; 2–5 s subject-relevant B-roll/crop; 5–8 s masked collage/short fact labels; 8–11 s meaningful cutaways; 11–15 s visual proof board/motion number graphic; 15–20 s strongest conclusion with synced text; 4–5 distinct relevant B-roll inserts; no unrelated movie clips/brand flashes; keep original voice, music below dialogue, captions readable at phone size; deliver 720×1280 H.264/AAC.
- Visible reference polished cut (1 fps contact sheet inspected): off-white/black alternating editorial cards, large bold stat typography, picture cutouts, evidence board/desk diagrams, fast cuts around 1 s, clean transitions, captions centered in lower third. Reference `01-White-Banner` uses a persistent white top banner with headline above a centered speaker crop and captions below.

## 6. Errors found in existing project (historical) and unresolved risks

- **E01 — `pdftotext` absent** — ## E01 — `pdftotext` absent **Original command** ```bash ls -l /home/user/uploads && file '/home/user/uploads/LUMIAI REELS COMMENTS.pdf' && pdftotext -layout '/home/user/uploads/LUMIAI REELS COMMENTS.pdf' - ``` **Observed error** ```text /bin/bash: line 1: pdftotext: command not found exit_code: 127 ``` **Confirmed workaround:** install/import PyMuPDF, iterate `pymupdf.open(...)`, use `page.get_text()` and render page PNGs. The tool output contai
- **E02 — YouTube normal media access blocked** — ## E02 — YouTube normal media access blocked **Commands attempted** ```bash python -m yt_dlp --no-playlist --skip-download --dump-single-json 'https://www.youtube.com/watch?v=FcvFNbcCL98' > /home/user/video-project/analysis/raw-info.json python -m yt_dlp --js-runtimes node --remote-components ejs:github --no-playlist --skip-download --dump-single-json 'https://www.youtube.com/watch?v=Xv_gLzEJY7Q' > /home/user/video-project/analysis/style-info.jso
- **E03 — Browserless authentication worked, YouTube playback did not** — ## E03 — Browserless authentication worked, YouTube playback did not **Read-only proof:** screenshot request to the supplied shared-cloud host returned HTTP 200, exit code 0, `image/png`, PNG signature verified, 88,482 bytes. The newly created test image was deleted; no pre-existing file was deleted. **Approved follow-up:** normal `/function` browser visits to the two supplied YouTube URLs returned HTTP 200 pages but: ```json {"playabilityStatus"
- **E04 — Filebin HTTP 200 contained HTML, not video** — ## E04 — Filebin HTTP 200 contained HTML, not video **First result** ```text raw HTTP 200 content-type text/html; charset=utf-8 bytes 5431 Not MP4. ``` The response was a normal Filebin warning page. Inspection found a `verified` cookie and “Proceed to download” link. A fresh independent request repeated the warning; the solution was to retain the same session and continue normally. **Working approach** ```python s = requests.Session() r = s.get(
- **E05 — Decoder incompatibility during transcription** — ## E05 — Decoder incompatibility during transcription **Observed traceback ending** ```text File "/usr/local/lib/python3.13/site-packages/faster_whisper/transcribe.py", line 876, in transcribe audio = decode_audio(audio, sampling_rate=sampling_rate) File "/usr/local/lib/python3.13/site-packages/faster_whisper/audio.py", line 46, in decode_audio with av.open(input_file, mode="r", metadata_errors="ignore") as container: TypeError: open() got an une
- **E06 — Visual-layout problems fixed before final rendering** — ## E06 — Visual-layout problems fixed before final rendering - V1: small `THE STARTUP QUESTION` label overlapped the oversized GO silhouette. Removed the redundant label. - V1: made the destination globe move to the center and expand, and made product cards emerge from the same anchor rather than unrelated replacements. Increased motivated emphasis zoom and added an actual-time listener cutaway at 11.98–12.54 s. - V2: long rotated audience words 
- **E07 — Missing local Git metadata during archive inspection** — ## E07 — Missing local Git metadata during archive inspection ```text fatal: not a git repository (or any of the parent directories): .git ``` **Cause confirmed:** previous pushes were REST API object/ref operations; no local `.git` checkout had been created. **Confirmed solution:** attach metadata and the index to the existing remote without a worktree checkout. After `git read-tree HEAD` (no `-u`), `git diff --name-status` was empty and pre-exi
- **E08 — Packages, cache and raw terminal history did not survive restoration** — ## E08 — Packages, cache and raw terminal history did not survive restoration Fresh checks found no `.bash_history`/`.zsh_history`, no cached `video-project*` intermediates, and several formerly installed packages absent. Source files, raw input, final media and reports remain. **Resolution for this task:** preserve exact source, relevant inputs, available tool-log text and reports; document dependency/cache gaps. Do not run package installers or
- **E09 — Claims not verified / remaining risks** — ## E09 — Claims not verified / remaining risks - No stock Flick installation, complete reel assembly test, Remotion benchmark, 1,000-output batch, or automated posting was run. A scene render is not the same as 1,000 complete unique reels. - Human proofreading of every ASR word was not recorded. The YouTube transcript included “very early on,” while the saved Whisper transcript omits “very.” Do not silently alter historical captions or quoted fra
- **E10 — Non-fatal H.264 seek warnings during reference sampling** — ## E10 — Non-fatal H.264 seek warnings during reference sampling The successful Filebin/contact-sheet command emitted four `[h264 ...] mmco: unref short failure` warnings while seeking in a reference stream. They did not terminate acquisition or contact-sheet creation. A seek/reference-frame interaction is a possible explanation, not an investigated root cause. Do not reclassify this as a failed final encode: all three historical FFmpeg export de
- **E11 — Initial staged whitespace check flagged original font-license spaces** — ## E11 — Initial staged whitespace check flagged original font-license spaces `git diff --cached --check` returned exit 2 for line 21 of five copied OFL license texts (Geist, Geist Mono, Instrument Serif, Inter and the Barlow-family OFL). The original line ends with a space after `embedded,`. This was not a source-code or archive-content error. To retain byte-exact license evidence, added **archive-local** `.gitattributes` with `references/source

## 7. Weak points and constraints carried into design

- Source raw.mp4 is only 640x360 (~0.29 Mb/s) upscaled to 1080p/720p; it cannot yield native high-resolution detail.
- Extracted project renderers have hardcoded /home/user/.cache paths and imports (cv2, soundfile, scipy, imageio_ffmpeg) not installed in the current host Python 3.14 environment.
- No original project/source for MetroMedia-Editorial-Podcast-Polished.mp4 or 01-05 was found in local archives; those are finished reference renders using different interview content and third-party-looking B-roll that must not be reused.
- No licensed third-party music or stock B-roll files were located; extracted project used original synthesized SFX/bed and original footage only.
- ASR transcript has low-confidence tokens (e.g., "because," 0.49) and E09 notes an unaltered omitted word relative to a platform transcript; human proofreading is not recorded.
- Font OFL licenses permit use/embedding but require keeping copyright/license text; extracted OFL files contain a trailing space fixed via archive-local gitattributes.
- REA host android/arm64 lacks deep native providers (Ghidra/Hopper/IDA/Kuna/JADX); rea doctor environment is unhealthy, rea-video 0.1.0 is external/not in installed catalog.
- `inspect_artifact` returns unsupported binary format for MP4; media technical validation therefore uses ffprobe/ffmpeg while REA covers directory/zip inventories, strings, entropy and evidence bundles.
- FFmpeg on Termux is GPL-enabled (check configuration) and x264/libx265 are GPL; distribution/network-use obligations should be reviewed if the renderer is redistributed.
- Project test report says no full reference-video reuse and historical render verification passed, but V1/V2/V3 are 21.37s padded variants; a fresh reproducible low-memory pipeline was not verified on this Android host before this task.

## 8. Phase 2 decisions

- Primary MVP source: `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/assets/raw.mp4` — the only located real ~20 s source with original dialogue, word-timed transcript, reviewed line-broken captions and stylistic references. Original speech/timing preserved; output is an upscale from 360p (disclosed).
- Captions: `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/edits/voice-agents-editorial-v2/captions.srt` + `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/analysis/transcript.json`; no invented captions, no re-timed speech.
- Fonts: copy `/data/data/com.termux/files/home/podcast-video-investigation/phase2/project_extracted/video-project/assets/fonts` (Inter, Instrument Serif, Barlow/Barlow Condensed, Geist/Geist Mono) with OFL notices into the isolated MVP job.
- Style: white-banner hook from reference 01 + editorial-card/evidence-board/typographic motion language from the polished reference and playbook.
- B-roll/music: no licensed external stock or music located. Use **5 original code-rendered, speech-timed explanatory B-roll inserts** built from vector/shape/type graphics, plus source-derived circular PIP/crops from `raw.mp4`, and **original synthesized quiet ducked music bed + SFX**. Label B-roll honestly as illustrative inserts; no third-party footage, reference branding, downloaded movies/TV or reference audio is reused.

Machine-readable inventory (all paths, ffprobe fields, hashes, cues, scripts, preset, fonts): `/data/data/com.termux/files/home/podcast-video-investigation/phase2/PHASE2_INVENTORY.json`

