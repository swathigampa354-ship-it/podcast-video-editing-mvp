#!/usr/bin/env python3
"""Phase 2 read-only inventory: environment, source media, references, pipeline, errors, weak points."""
import json, os, subprocess, hashlib, platform, datetime, re, pathlib, sys

ROOT = pathlib.Path.home() / 'podcast-video-investigation'
P2 = ROOT / 'phase2'
PROJ = P2 / 'project_extracted/video-project'
REF = P2 / 'reference_analysis'
DL = pathlib.Path('/storage/emulated/0/Download')

def sha256(p, limit=None):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while True:
            b = f.read(1024 * 1024)
            if not b: break
            h.update(b)
            if limit and f.tell() >= limit: break
    return h.hexdigest()

def run(cmd, timeout=60):
    try:
        r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout)
        return {'exit': r.returncode, 'stdout': r.stdout.strip(), 'stderr': r.stderr.strip()}
    except Exception as e:
        return {'exit': None, 'error': str(e)}

def ffprobe(p):
    r = run(['ffprobe', '-v', 'error', '-show_entries',
             'format=filename,format_name,format_long_name,duration,size,bit_rate,start_time:format_tags:stream=index,codec_type,codec_name,profile,codec_tag_string,width,height,pix_fmt,r_frame_rate,avg_frame_rate,nb_frames,sample_rate,channels,channel_layout,bit_rate:stream_tags', '-of', 'json', str(p)])
    if r['exit'] != 0:
        return {'error': r.get('stderr') or r.get('error')}
    d = json.loads(r['stdout'])
    fmt = d.get('format', {})
    streams = d.get('streams', [])
    v = next((s for s in streams if s.get('codec_type') == 'video'), None)
    a = next((s for s in streams if s.get('codec_type') == 'audio'), None)
    return {'path': str(p), 'bytes': int(fmt['size']) if fmt.get('size') else p.stat().st_size,
            'sha256': sha256(p), 'format': fmt.get('format_name'), 'duration_s': float(fmt['duration']) if fmt.get('duration') else None,
            'bit_rate_bps': int(fmt['bit_rate']) if fmt.get('bit_rate') else None, 'format_tags': fmt.get('tags', {}),
            'video': ({k: v.get(k) for k in ('codec_name','profile','codec_tag_string','width','height','pix_fmt','r_frame_rate','avg_frame_rate','nb_frames','bit_rate')} | {'tags': v.get('tags', {})}) if v else None,
            'audio': ({k: a.get(k) for k in ('codec_name','profile','codec_tag_string','sample_rate','channels','channel_layout','bit_rate')} | {'tags': a.get('tags', {})}) if a else None}

# Environment
py_versions = {}
for mod in ['PIL', 'numpy', 'cv2', 'soundfile', 'scipy', 'imageio_ffmpeg', 'yaml', 'fontTools']:
    try:
        m = __import__(mod)
        py_versions[mod] = getattr(m, '__version__', 'present')
    except Exception as e:
        py_versions[mod] = 'MISSING: ' + type(e).__name__

env = {
    'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'platform': platform.platform(), 'machine': platform.machine(), 'python': sys.version.split()[0],
    'cpu_count': os.cpu_count(),
    'meminfo': {},
    'disk_home': run(['df', '-h', str(pathlib.Path.home())])['stdout'],
    'node': run(['node', '--version'])['stdout'], 'npm': run(['npm', '--version'])['stdout'],
    'git': run(['git', '--version'])['stdout'], 'java': (run(['java', '-version'])['stderr'].splitlines() or [''])[0],
    'rea': run(['rea', '--version'])['stdout'], 'rea_agents': run(['rea-agents', '--version'])['stdout'],
    'opencode': run(['opencode', '--version'])['stdout'],
    'ffmpeg': run(['ffmpeg', '-version'])['stdout'].splitlines()[0],
    'ffprobe': run(['ffprobe', '-version'])['stdout'].splitlines()[0],
    'ffmpeg_license_note': (run(['ffmpeg', '-L'])['stdout'].splitlines() or [''])[0],
    'python_packages': py_versions,
}
for line in pathlib.Path('/proc/meminfo').read_text().splitlines()[:5]:
    k, v = line.split(':', 1)
    env['meminfo'][k] = v.strip()
env['ffmpeg_configuration'] = next((l for l in run(['ffmpeg', '-version'])['stdout'].splitlines() if l.startswith('configuration:')), '')

# Key media
media_paths = {
    'project_raw': PROJ / 'assets/raw.mp4',
    'project_style_ref_v1': PROJ / 'assets/style-reference.mp4',
    'project_style_ref_v2': PROJ / 'assets/style-reference-v2.mp4',
    'project_v1_render': PROJ / 'edits/voice-agents-9x16/voice-agents-9x16.mp4',
    'project_v2_editorial_render': PROJ / 'edits/voice-agents-editorial-v2/voice-agents-editorial-v2.mp4',
    'project_v3_morph_render': PROJ / 'edits/voice-agents-morph-v3/voice-agents-morph-v3.mp4',
    'project_voice_normalized': PROJ / 'analysis/voice-normalized.wav',
    'project_raw_audio': PROJ / 'analysis/raw-audio.wav',
    'project_original_bed': PROJ / 'analysis/original-bed.wav',
    'project_final_audio': PROJ / 'analysis/final-audio.wav',
    'project_visuals': PROJ / 'analysis/visuals.mp4',
    'ref_polished': DL / 'MetroMedia-Editorial-Podcast-Polished.mp4',
    'ref_01_white_banner': DL / '01-White-Banner.mp4',
    'ref_02_warm_grunge': DL / '02-Warm-Grunge.mp4',
    'ref_03_revenue_scorecard': DL / '03-Revenue-Scorecard.mp4',
    'ref_04_ipo_question': DL / '04-IPO-Question-First.mp4',
    'ref_05_customer_decision': DL / '05-Customer-Decision-First.mp4',
    'seal_metromedia_source_96s': DL / 'Seal/Video by metromedia.house [Dg3Bctwocj_].mp4',
    'seal_metromedia_source_84s': DL / 'Seal/Video by metromedia.house [DhDnRoxxzit].mp4',
}
media = {k: ffprobe(p) for k, p in media_paths.items() if p.exists()}
# extra file facts
for k in ['ref_polished', 'ref_01_white_banner', 'ref_02_warm_grunge', 'ref_03_revenue_scorecard', 'ref_04_ipo_question', 'ref_05_customer_decision']:
    p = media_paths[k]
    media[k]['path'] = str(p)

# Archive originals (read-only facts)
archives = {}
for p in sorted(DL.glob('workspace-01a14*.zip')) + sorted(DL.glob('workspace-01a14816*.zip')) + [DL / 'MetroMedia-REA-Video-Analysis.zip', DL / 'workspace-01a0332b-08bb-7f98-9d05-14e1f7417105.zip']:
    if p.exists() and p not in archives:
        archives[str(p)] = {'bytes': p.stat().st_size, 'sha256': sha256(p), 'mtime_utc': datetime.datetime.fromtimestamp(p.stat().st_mtime, datetime.timezone.utc).isoformat()}
# dedupe
archives = {k: v for k, v in archives.items()}

# Transcript + SRT
transcript = json.loads((PROJ / 'analysis/transcript.json').read_text())
words = [w for s in transcript['segments'] for w in s.get('words', [])]
srt = (PROJ / 'edits/voice-agents-editorial-v2/captions.srt').read_text()
srt_blocks = re.split(r'\n\s*\n', srt.strip())
cues = []
for b in srt_blocks:
    lines = b.splitlines()
    if len(lines) >= 3 and '-->' in lines[1]:
        st, en = [x.strip() for x in lines[1].split('-->')]
        def sec(x):
            h, m, rest = x.split(':'); s, ms = rest.split(',')
            return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000
        cues.append({'index': int(lines[0]), 'start': sec(st), 'end': sec(en), 'text': ' '.join(lines[2:])})
def norm(s): return re.sub(r'[^a-z0-9]', '', s.lower())
caption_check = {
    'transcript_language': transcript.get('language'), 'transcript_duration_s': transcript.get('duration'),
    'segment_count': len(transcript['segments']), 'word_count': len(words),
    'first_word': words[0], 'last_word': words[-1],
    'srt_cue_count': len(cues), 'srt_cues': cues,
    'srt_vs_transcript_concat_match': norm(''.join(c['text'] for c in cues)) == norm(''.join(w['word'] for w in words)),
    'srt_span_s': [cues[0]['start'], cues[-1]['end']],
    'low_confidence_words_below_0_7': [{'word': w['word'], 'start': w['start'], 'probability': w.get('probability')} for w in words if w.get('probability', 1) < 0.7],
    'human_proofreading_recorded': False,
    'known_whisper_note': 'Project E09 records that the platform transcript included "very early on" while the saved Whisper transcript omits "very"; historical captions were not altered. No independent listening proofreading was performed for this MVP.',
}

# Source code / pipeline summary
scripts = {}
for p in sorted((PROJ / 'source').glob('*.py')):
    txt = p.read_text(errors='replace')
    scripts[p.name] = {'bytes': p.stat().st_size, 'sha256': sha256(p), 'lines': len(txt.splitlines()),
                       'docstring': (txt.split('"""')[1].strip()[:500] if '"""' in txt else ''),
                       'imports': sorted(set(re.findall(r'^(?:import|from)\s+([a-zA-Z0-9_]+)', txt, re.M))),
                       'hardcoded_tmp_or_home_paths': sorted(set(re.findall(r"['\"](/home/[^'\"]+|/tmp/[^'\"]+)['\"]", txt)))}
skill_files = {}
for rel in ['SKILL.md', 'README.md', 'TEST_REPORT.md', 'templates/editorial-preset.json', 'templates/new-job.plan.example.json', 'requirements.txt', 'requirements-tested.txt', 'scripts/edit.py']:
    p = PROJ / 'video-editing-skill' / rel
    if p.exists():
        txt = p.read_text(errors='replace')
        skill_files[rel] = {'bytes': p.stat().st_size, 'sha256': sha256(p), 'lines': len(txt.splitlines())}
preset = json.loads((PROJ / 'video-editing-skill/templates/editorial-preset.json').read_text())

fonts = []
for p in sorted((PROJ / 'assets/fonts').iterdir()):
    if p.suffix.lower() in ('.ttf', '.otf', '.txt'):
        txt = p.read_text(errors='replace') if p.suffix.lower() == '.txt' else ''
        fonts.append({'file': p.name, 'bytes': p.stat().st_size, 'sha256': sha256(p), 'kind': 'license' if p.suffix.lower() == '.txt' else 'font',
                      'license_line': next((l.strip() for l in txt.splitlines() if 'Copyright' in l or 'SIL Open Font License' in l), '')[:180]})

# Reference playbook + analysis facts
playbook_path = REF / 'EDIT_STYLE_PLAYBOOK.txt'
playbook_text = playbook_path.read_text() if playbook_path.exists() else ''
breakdown = json.loads((REF / 'breakdown.json').read_text()) if (REF / 'breakdown.json').exists() else None
ref_meta = {}
if breakdown:
    ref_meta['top_keys'] = list(breakdown.keys())[:30]
    for k in ['video', 'summary', 'rhythm', 'shots', 'audio']:
        if k in breakdown:
            v = breakdown[k]
            ref_meta[k + '_type'] = type(v).__name__
            if isinstance(v, (str, int, float, bool)): ref_meta[k] = v
            elif isinstance(v, list): ref_meta[k + '_count'] = len(v)
            elif isinstance(v, dict): ref_meta[k + '_keys'] = list(v.keys())[:20]
# pull key summary values safely
def deep_find(obj, keys, max_depth=4):
    found = {}
    if max_depth < 0: return found
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in keys and isinstance(v, (str, int, float, bool)):
                found.setdefault(k, v)
            if isinstance(v, (dict, list)):
                for kk, vv in deep_find(v, keys, max_depth - 1).items(): found.setdefault(kk, vv)
    elif isinstance(obj, list):
        for it in obj[:5]:
            for kk, vv in deep_find(it, keys, max_depth - 1).items(): found.setdefault(kk, vv)
    return found
ref_meta['selected_numbers'] = deep_find(breakdown, {'shots', 'mean_duration', 'median_duration', 'duration', 'fps', 'width', 'height', 'bpm', 'tempo'}, 4) if breakdown else {}
ref_meta['playbook_bytes'] = len(playbook_text)
ref_meta['playbook_sections'] = [l for l in playbook_text.splitlines() if l.isupper() and len(l) > 4][:20]
ref_meta['shot_timeline_csv_exists'] = (REF / 'SHOT_TIMELINE.csv').exists()
ref_meta['report_video_md_exists'] = (REF / 'report/VIDEO.md').exists()
ref_meta['generator'] = {'name': 'rea-video', 'version': '0.1.0', 'note': 'Not present in installed rea 7.2.0 CLI/MCP catalog.'}

# Extract errors from project docs (headings / first sentence)
errors_md = (PROJ / 'ai-work-session/ERRORS_AND_SOLUTIONS.md').read_text()
error_sections = []
for m in re.finditer(r'^## (E\d+ .*)$', errors_md, re.M):
    start = m.start(); nxt = errors_md.find('\n## ', m.end()); nxt = len(errors_md) if nxt < 0 else nxt
    block = errors_md[start:nxt]
    error_sections.append({'heading': m.group(1), 'excerpt': ' '.join(block.split())[:450]})
weak_points = [
    'Source raw.mp4 is only 640x360 (~0.29 Mb/s) upscaled to 1080p/720p; it cannot yield native high-resolution detail.',
    'Extracted project renderers have hardcoded /home/user/.cache paths and imports (cv2, soundfile, scipy, imageio_ffmpeg) not installed in the current host Python 3.14 environment.',
    'No original project/source for MetroMedia-Editorial-Podcast-Polished.mp4 or 01-05 was found in local archives; those are finished reference renders using different interview content and third-party-looking B-roll that must not be reused.',
    'No licensed third-party music or stock B-roll files were located; extracted project used original synthesized SFX/bed and original footage only.',
    'ASR transcript has low-confidence tokens (e.g., "because," 0.49) and E09 notes an unaltered omitted word relative to a platform transcript; human proofreading is not recorded.',
    'Font OFL licenses permit use/embedding but require keeping copyright/license text; extracted OFL files contain a trailing space fixed via archive-local gitattributes.',
    'REA host android/arm64 lacks deep native providers (Ghidra/Hopper/IDA/Kuna/JADX); rea doctor environment is unhealthy, rea-video 0.1.0 is external/not in installed catalog.',
    '`inspect_artifact` returns unsupported binary format for MP4; media technical validation therefore uses ffprobe/ffmpeg while REA covers directory/zip inventories, strings, entropy and evidence bundles.',
    'FFmpeg on Termux is GPL-enabled (check configuration) and x264/libx265 are GPL; distribution/network-use obligations should be reviewed if the renderer is redistributed.',
    'Project test report says no full reference-video reuse and historical render verification passed, but V1/V2/V3 are 21.37s padded variants; a fresh reproducible low-memory pipeline was not verified on this Android host before this task.',
]

inventory = {
    'schema': 'podcast-video-phase2-inventory-v1',
    'generated_at_utc': env['observed_utc'],
    'isolation_root': str(ROOT),
    'environment': env,
    'archive_originals_read_only': archives,
    'extracted_project': {
        'extracted_path': str(PROJ),
        'source_archive': str(DL / 'workspace-01a14816-462a-7a23-9810-66e1007c7a73.zip'),
        'archive_policy': 'Original archives were never modified; extraction was read-only into phase2/project_extracted.',
        'readme_path': str(PROJ / 'README.md'),
        'kind': 'File-based custom Python/Pillow/NumPy/OpenCV/FFmpeg vertical motion-graphics project (not a deployed podcast web app)',
        'content_topic': '20.7s interview about startups going international, early investment, and building voice agents for people, businesses, developers, and governments.',
        'source_video_attribution': 'Project README/metadata: assets/raw.mp4 is from youtube FcvFNbcCL98; speakers unidentified/not asserted; original order/timing speech kept.',
        'source_scripts': scripts,
        'portable_skill_files': skill_files,
        'editorial_preset': preset,
        'fonts': fonts,
        'deliverables_prior': [
            {'folder': 'edits/voice-agents-9x16', 'style': 'Red/lime sports edit', 'fps': 30, 'frames': 641, 'bytes': 10688724},
            {'folder': 'edits/voice-agents-editorial-v2', 'style': 'Black/orange/cream editorial', 'fps': 30, 'frames': 641, 'bytes': 4415601},
            {'folder': 'edits/voice-agents-morph-v3', 'style': 'Off-white/black/cobalt morph', 'fps': 60, 'frames': 1282, 'bytes': 5902296},
        ],
        'documented_pipeline_stages': [
            '1. Acquisition: public Filebin/HTTP download with session cookie and MP4 ftyp signature validation (blocked YouTube routes documented).',
            '2. Speech timing: transcribe.py extracts 16k mono WAV and runs faster-whisper base.en CPU int8 with word timestamps (SoundFile array workaround).',
            '3. Scene planning: Markdown plans map speech anchors to visuals, motion, sound; editorial-v2 plan has 6 master beats.',
            '4. Visual rendering: Pillow text/masks/vector drawing + OpenCV source sampling/resizing + NumPy geometry -> raw RGB pipe to FFmpeg libx264; visuals.mp4 intermediate.',
            '5. Audio: normalize original narration highpass 65 Hz + loudnorm I=-16:TP=-1.8:LRA=9; add synthesized SFX/quiet original bed; SoundFile/SciPy stereo WAV.',
            '6. Mux: copy H.264 visual stream, AAC 192k 48k stereo, +faststart, -shortest.',
            '7. Validation: full decode, OpenCV frame/FPS checks, voice cross-correlation lag, loudness/true-peak checks, public byte checks.',
            '8. Delivery: GitHub REST/archive pushes preserving prior versions.',
        ],
        'documented_errors': error_sections,
        'weak_points': weak_points,
    },
    'media_assets': media,
    'captions_and_transcript': caption_check,
    'reference_style': {
        'playbook_path': str(playbook_path),
        'analysis_extracted_path': str(REF),
        'analysis_archive_original': str(DL / 'MetroMedia-REA-Video-Analysis.zip'),
        'source_reference_video': str(DL / 'Seal/Video by metromedia.house [Dg3Bctwocj_].mp4'),
        'analysis_generator': ref_meta.get('generator'),
        'facts': ref_meta,
        'source_project_for_polished_01_05_found': False,
        'source_search_performed': 'Scanned central directories of 105 unique workspace-*.zip archives for MetroMedia/North Star/White-Banner/Revenue-Scorecard/IPO-Question/Customer-Decision/EDIT_STYLE/Podcast-Polished names: 0 hits.',
        'reference_renders_note': 'MetroMedia-Editorial-Podcast-Polished.mp4 and 01..05 are completed 18.1s 720x1280 30fps podcast edits about a different interview ("top 10% customers / 80% revenue / North Star framework"). Their source project/assets were not located. They are used only as visual/style references; their footage/audio/branding are not reused.',
        'seal_sources_note': 'Dg3Bctwocj_ (96.267s, 1276x720) matches the REA Video playbook source; DhDnRoxxzit (84.03s, 1276x718) is chess/startup/Tesla/Stripe/Amazon content. Neither is the 18s interview source and neither is reused in the MVP.',
    },
    'additional_video_zips_inventory': {
        'workspace-01a0332b-08bb-7f98-9d05-14e1f7417105.zip': 'captik captions product research + PRD (no render pipeline).',
        'workspace-01a14816-...zip': 'Extracted video-project pipeline (MVP source).',
        'workspace-01a144f4-...zip / workspace-01a144b5-...zip': 'Related/duplicate earlier snapshots of the same video-project archive; not extracted/modified.',
        'MetroMedia-REA-Video-Analysis.zip': 'Extracted reference analysis bundle from rea-video 0.1.0 (119 entries, 96 shots).',
    },
    'phase2_conclusions': {
        'primary_mvp_source': str(PROJ / 'assets/raw.mp4'),
        'primary_mvp_source_reason': 'Only located real ~20s source with original dialogue, word-timed transcript and reviewed captions; license/provenance documented in extracted project README (public YouTube source; user-supplied archive); no existing source project located for MetroMedia 18s interview.',
        'captions_source': str(PROJ / 'edits/voice-agents-editorial-v2/captions.srt'),
        'transcript_source': str(PROJ / 'analysis/transcript.json'),
        'fonts_source': str(PROJ / 'assets/fonts'),
        'style_references': [str(DL / 'MetroMedia-Editorial-Podcast-Polished.mp4'), str(DL / '01-White-Banner.mp4'), str(playbook_path)],
        'b_roll_strategy': 'No licensed third-party stock B-roll or music located. MVP will use 5 original code-rendered, speech-timed explanatory B-roll inserts plus source-derived PIP/crops from raw.mp4 and original synthesized music/SFX; disclosed as illustrative, not stock footage.',
    },
}
(P2 / 'PHASE2_INVENTORY.json').write_text(json.dumps(inventory, indent=2, ensure_ascii=False) + '\n')

# Markdown report
L = []
w = L.append
w('# Phase 2 — Environment, Media and Existing Pipeline Inventory')
w('')
w(f"Generated: {env['observed_utc']}  ")
w(f"Isolation root: `{ROOT}` (all inspection copies and new files live here; production files/archives are untouched).")
w('')
w('## 1. Host and tool versions')
w('')
w('| Item | Observed |')
w('|---|---|')
for k in ['platform','machine','python','cpu_count','node','npm','git','java','rea','rea_agents','opencode','ffmpeg','ffprobe']:
    w(f"| {k} | `{env.get(k)}` |")
w(f"| RAM | `{env['meminfo'].get('MemTotal')}` total, `{env['meminfo'].get('MemAvailable')}` available |")
w(f"| Disk | `{env['disk_home']}` |")
w(f"| Python packages | " + ', '.join(f'`{k}={v}`' for k, v in py_versions.items()) + ' |')
w(f"| FFmpeg license/config | `{env['ffmpeg_license_note']}`; configuration flags include GPL libraries: `{'--enable-gpl' in env['ffmpeg_configuration']}` |")
w('')
w('Missing from current Python: `cv2`, `soundfile`, `scipy`, `imageio_ffmpeg`. The existing project scripts import them and cannot run unchanged; the MVP therefore uses an isolated Pillow + NumPy + FFmpeg implementation (no extra package install needed).')
w('')
w('## 2. Absolute paths of inspected material')
w('')
w(f"- Isolated task root: `{ROOT}`")
w(f"- Extracted project (304 entries): `{PROJ}`")
w(f"- Source project archive (untouched): `{DL / 'workspace-01a14816-462a-7a23-9810-66e1007c7a73.zip'}` — {archives.get(str(DL / 'workspace-01a14816-462a-7a23-9810-66e1007c7a73.zip'), {}).get('bytes', 'n/a')} bytes")
w(f"- Extracted reference analysis: `{REF}` (source: `{DL / 'MetroMedia-REA-Video-Analysis.zip'}`)")
w(f"- Style playbook copy: `{playbook_path}` (also stale copy `{DL / '.trashed-1800620102-EDIT_STYLE_PLAYBOOK.txt'}`)")
w(f"- Reference renders: `{DL / 'MetroMedia-Editorial-Podcast-Polished.mp4'}`, `{DL / '01-White-Banner.mp4'}`, `{DL / '02-Warm-Grunge.mp4'}`, `{DL / '03-Revenue-Scorecard.mp4'}`, `{DL / '04-IPO-Question-First.mp4'}`, `{DL / '05-Customer-Decision-First.mp4'}`")
w(f"- Contact sheets (1 fps references): `{P2 / 'contact_refs'}`")
w(f"- Probed raw frames: `{P2 / 'frames_probe'}`")
w('')
w('## 3. Probed media (format, duration, resolution, FPS, codecs, audio, size, SHA-256)')
w('')
w('| Key | Path | Duration (s) | Video | FPS | Audio | Bytes | SHA-256 (short) |')
w('|---|---|---:|---|---|---|---:|---|')
for k, m in media.items():
    v = m.get('video') or {}; a = m.get('audio') or {}
    vs = f"{v.get('codec_name')}/{v.get('profile')} {v.get('width')}x{v.get('height')} {v.get('pix_fmt')} frames={v.get('nb_frames')}" if v else 'none'
    fs = v.get('avg_frame_rate') or v.get('r_frame_rate') if v else 'n/a'
    aus = f"{a.get('codec_name')} {a.get('sample_rate')} Hz {a.get('channels')} ch {a.get('bit_rate')} bps" if a else 'none'
    w(f"| {k} | `{m.get('path')}` | {m.get('duration_s')} | {vs} | {fs} | {aus} | {m.get('bytes'):,} | `{m.get('sha256','')[:16]}…` |")
w('')
w(f"Captions/transcript: `{PROJ / 'analysis/transcript.json'}` — language `{caption_check['transcript_language']}`, duration `{caption_check['transcript_duration_s']}` s, {caption_check['segment_count']} segments / {caption_check['word_count']} words; captions `{PROJ / 'edits/voice-agents-editorial-v2/captions.srt'}` — {caption_check['srt_cue_count']} cues, span {caption_check['srt_span_s']} s; SRT↔transcript token equality: **{caption_check['srt_vs_transcript_concat_match']}**. Low-confidence words (<0.70): " + (', '.join(f"{x['word']} ({x['probability']:.2f})" for x in caption_check['low_confidence_words_below_0_7']) or 'none') + '. No human proofreading record exists; project E09 notes a missing “very” relative to a platform transcript, left unchanged.')
w('')
w('## 4. Existing project architecture and stages')
w('')
w(f"`{PROJ}` is a **custom file-based Python/Pillow/NumPy/OpenCV/FFmpeg vertical motion-graphics project** (not a deployed web app). Content: 20.7 s two-person interview about startups going international, early investment, and helping people/businesses/developers/governments build voice agents.")
w('')
for s in inventory['extracted_project']['documented_pipeline_stages']:
    w(f"- {s}")
w('')
w('### 4.1 Source scripts')
w('')
w('| Script | Lines | Imports | Hardcoded paths found | SHA-256 (short) |')
w('|---|---:|---|---|---|')
for n, s in scripts.items():
    w(f"| `source/{n}` | {s['lines']} | {', '.join(s['imports'])} | {', '.join(s['hardcoded_tmp_or_home_paths']) or 'none'} | `{s['sha256'][:12]}…` |")
w('')
w('### 4.2 Portable skill and preset')
w('')
w('Key files: ' + ', '.join(f'`{k}` ({v["lines"]} lines)' for k, v in skill_files.items()) + '.')
w('')
w('Editorial preset (from `video-editing-skill/templates/editorial-preset.json`):')
w('```json')
w(json.dumps(preset, indent=2))
w('```')
w('')
w('### 4.3 Fonts and licenses')
w('')
w('| Font file | Bytes | Kind | License line |')
w('|---|---:|---|---|')
for f in fonts:
    w(f"| `{f['file']}` | {f['bytes']:,} | {f['kind']} | {f['license_line']} |")
w('')
w('All bundled fonts are SIL Open Font License 1.1 (Geist/Geist Mono, Instrument Serif, Inter, Barlow) with copyright/license files retained. OFL allows use, embedding and redistribution provided copyright/license notices are kept; fonts may not be sold by themselves. No brand fonts or assets were supplied or copied.')
w('')
w('### 4.4 Prior deliverables and reference renders')
w('')
w('| Asset | Duration | Resolution / FPS | Video / Audio | Bytes |')
w('|---|---:|---|---|---:|')
for k in ['project_v1_render','project_v2_editorial_render','project_v3_morph_render','ref_polished','ref_01_white_banner','ref_02_warm_grunge','ref_03_revenue_scorecard','ref_04_ipo_question','ref_05_customer_decision']:
    m = media.get(k, {})
    v = m.get('video') or {}; a = m.get('audio') or {}
    w(f"| `{k}` | {m.get('duration_s')} | {v.get('width')}x{v.get('height')} @ {v.get('avg_frame_rate')} | {v.get('codec_name')} / {a.get('codec_name')} {a.get('sample_rate')} Hz {a.get('channels')} ch | {m.get('bytes',0):,} |")
w('')
w('Reference outputs are all **18.100 s, 720×1280, 30/1 FPS, 543 frames, H.264 High yuv420p + AAC LC 48 kHz stereo** (polished 18.112 s, 2.33 Mb/s + 197 kb/s). They depict a different interview (top 10% customers / 80% revenue / North Star framework). **No source project/assets for these renders were found** after scanning the central directories of 105 `workspace-*.zip` archives for matching names (0 hits). They are style references only and their footage/audio/branding will not be reused.')
w('')
w('## 5. Reference style analysis facts')
w('')
w(f"- Extracted analysis: `{REF}` — generator `rea-video 0.1.0`, 96 shots, mean 1.002 s / median 0.667 s, 67 shots under 1 s, 89 under 2 s, estimated 103.4 BPM; 80 open questions and inferred made-with percentages are unverified.")
w(f"- Playbook source: `{DL / 'Seal/Video by metromedia.house [Dg3Bctwocj_].mp4'}` (96.267 s, 1276×720, 23.976 fps) is the landscape source analyzed by `rea-video`, not the 18 s vertical interview source.")
w('- Playbook recipe for 15–25 s vertical clips: 0–2 s original cold-open statement; 2–5 s subject-relevant B-roll/crop; 5–8 s masked collage/short fact labels; 8–11 s meaningful cutaways; 11–15 s visual proof board/motion number graphic; 15–20 s strongest conclusion with synced text; 4–5 distinct relevant B-roll inserts; no unrelated movie clips/brand flashes; keep original voice, music below dialogue, captions readable at phone size; deliver 720×1280 H.264/AAC.')
w('- Visible reference polished cut (1 fps contact sheet inspected): off-white/black alternating editorial cards, large bold stat typography, picture cutouts, evidence board/desk diagrams, fast cuts around 1 s, clean transitions, captions centered in lower third. Reference `01-White-Banner` uses a persistent white top banner with headline above a centered speaker crop and captions below.')
w('')
w('## 6. Errors found in existing project (historical) and unresolved risks')
w('')
for e in error_sections:
    w(f"- **{e['heading']}** — {e['excerpt']}")
w('')
w('## 7. Weak points and constraints carried into design')
w('')
for x in weak_points:
    w(f"- {x}")
w('')
w('## 8. Phase 2 decisions')
w('')
w(f"- Primary MVP source: `{PROJ / 'assets/raw.mp4'}` — the only located real ~20 s source with original dialogue, word-timed transcript, reviewed line-broken captions and stylistic references. Original speech/timing preserved; output is an upscale from 360p (disclosed).")
w(f"- Captions: `{PROJ / 'edits/voice-agents-editorial-v2/captions.srt'}` + `{PROJ / 'analysis/transcript.json'}`; no invented captions, no re-timed speech.")
w(f"- Fonts: copy `{PROJ / 'assets/fonts'}` (Inter, Instrument Serif, Barlow/Barlow Condensed, Geist/Geist Mono) with OFL notices into the isolated MVP job.")
w(f"- Style: white-banner hook from reference 01 + editorial-card/evidence-board/typographic motion language from the polished reference and playbook.")
w('- B-roll/music: no licensed external stock or music located. Use **5 original code-rendered, speech-timed explanatory B-roll inserts** built from vector/shape/type graphics, plus source-derived circular PIP/crops from `raw.mp4`, and **original synthesized quiet ducked music bed + SFX**. Label B-roll honestly as illustrative inserts; no third-party footage, reference branding, downloaded movies/TV or reference audio is reused.')
w('')
w(f"Machine-readable inventory (all paths, ffprobe fields, hashes, cues, scripts, preset, fonts): `{P2 / 'PHASE2_INVENTORY.json'}`")
w('')
(P2 / 'PHASE2_INVENTORY.md').write_text('\n'.join(L) + '\n')
print('WROTE', P2 / 'PHASE2_INVENTORY.md', (P2 / 'PHASE2_INVENTORY.md').stat().st_size)
print('WROTE', P2 / 'PHASE2_INVENTORY.json', (P2 / 'PHASE2_INVENTORY.json').stat().st_size)
print('media keys', len(media), 'scripts', len(scripts), 'errors', len(error_sections))
print('srt match', caption_check['srt_vs_transcript_concat_match'], 'cues', caption_check['srt_cue_count'])
print('ref numbers', ref_meta.get('selected_numbers'))