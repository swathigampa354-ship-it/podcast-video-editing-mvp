#!/usr/bin/env node
// Minimal stdio MCP client for local REA evidence collection (Phase 3).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const OUT = path.resolve(path.dirname(new URL(import.meta.url).pathname));
const HOME = process.env.HOME;
const PROJECT = path.join(HOME, 'podcast-video-investigation/phase2/project_extracted/video-project');
const REF_ZIP = '/storage/emulated/0/Download/MetroMedia-REA-Video-Analysis.zip';
const POLISHED = '/storage/emulated/0/Download/MetroMedia-Editorial-Podcast-Polished.mp4';
const SRT = path.join(PROJECT, 'edits/voice-agents-editorial-v2/captions.srt');
const SCRIPT = path.join(PROJECT, 'source/render_editorial_v2.py');
const PLAYBOOK = path.join(HOME, 'podcast-video-investigation/phase2/reference_analysis/EDIT_STYLE_PLAYBOOK.txt');

const calls = [
  { label: 'project_directory_inventory', name: 'inspect_artifact', args: { path: PROJECT, detail: 'complete' } },
  { label: 'reference_zip_inventory', name: 'inspect_artifact', args: { path: REF_ZIP, detail: 'complete' } },
  { label: 'captions_strings', name: 'inspect_file_strings', args: { path: SRT, min_length: 3 } },
  { label: 'render_script_strings', name: 'inspect_file_strings', args: { path: SCRIPT, min_length: 6, offset: 0, length: 24000 } },
  { label: 'raw_entropy', name: 'inspect_byte_entropy', args: { path: path.join(PROJECT, 'assets/raw.mp4') } },
  { label: 'polished_entropy', name: 'inspect_byte_entropy', args: { path: POLISHED } },
  { label: 'playbook_strings', name: 'inspect_file_strings', args: { path: PLAYBOOK, min_length: 8 } },
];

const child = spawn(path.join(HOME, '.local/bin/rea'), ['mcp'], { stdio: ['pipe', 'pipe', 'pipe'] });
let buf = '';
let nextId = 1;
const pending = new Map();
child.stdout.setEncoding('utf8');
child.stdout.on('data', chunk => {
  buf += chunk;
  let idx;
  while ((idx = buf.indexOf('\n')) >= 0) {
    const line = buf.slice(0, idx).trim();
    buf = buf.slice(idx + 1);
    if (!line) continue;
    let msg;
    try { msg = JSON.parse(line); } catch { continue; }
    if (msg.id != null && pending.has(msg.id)) {
      pending.get(msg.id)(msg);
      pending.delete(msg.id);
    }
  }
});
child.stderr.on('data', () => {});
function send(method, params, notification=false) {
  const id = notification ? undefined : nextId++;
  const msg = { jsonrpc: '2.0', method, ...(notification ? {} : { id }), ...(params !== undefined ? { params } : {}) };
  child.stdin.write(JSON.stringify(msg) + '\n');
  if (notification) return Promise.resolve();
  return new Promise((resolve, reject) => {
    pending.set(id, resolve);
    setTimeout(() => { if (pending.has(id)) { pending.delete(id); reject(new Error('timeout ' + method)); } }, 110000);
  });
}
function unwrap(resp) {
  if (resp.error) return { error: resp.error };
  const result = resp.result || {};
  // Prefer structuredContent if present; otherwise parse first text content JSON.
  if (result.structuredContent) return result.structuredContent;
  const textItem = (result.content || []).find(x => x.type === 'text');
  if (textItem) {
    try { return JSON.parse(textItem.text); } catch { return { text: textItem.text, isError: result.isError }; }
  }
  return result;
}
(async () => {
  const init = await send('initialize', { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'phase3-evidence', version: '1.0' } });
  await send('notifications/initialized', {});
  const list = await send('tools/list', {});
  fs.writeFileSync(path.join(OUT, 'rea_mcp_tools_list.json'), JSON.stringify(list.result, null, 2));
  const manifest = { initialized: init.result?.serverInfo || null, calls: [] };
  for (const c of calls) {
    const t0 = Date.now();
    try {
      const resp = await send('tools/call', { name: c.name, arguments: c.args });
      const val = unwrap(resp);
      const outPath = path.join(OUT, `mcp_${c.label}.json`);
      fs.writeFileSync(outPath, JSON.stringify(val, null, 2));
      manifest.calls.push({ label: c.label, tool: c.name, args: c.args, elapsed_ms: Date.now() - t0, result_keys: val && typeof val === 'object' ? Object.keys(val) : [], evidence_id: val?.evidence_id || val?.normalized_result?.parent_evidence_id || null, bytes: fs.statSync(outPath).size, isError: resp.result?.isError || !!val?.error || !!val?.code });
      console.error('saved', c.label, fs.statSync(outPath).size);
    } catch (e) {
      manifest.calls.push({ label: c.label, tool: c.name, args: c.args, error: String(e) });
      console.error('FAILED', c.label, String(e));
    }
  }
  fs.writeFileSync(path.join(OUT, 'rea_mcp_manifest.json'), JSON.stringify(manifest, null, 2));
  child.kill();
  process.exit(0);
})().catch(e => { console.error(e); child.kill(); process.exit(1); });
