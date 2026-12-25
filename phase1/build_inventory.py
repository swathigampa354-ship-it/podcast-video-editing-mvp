#!/usr/bin/env python3
"""Build the complete Phase 1 REA feature inventory from installed artifacts."""
import json, re, hashlib, os, platform, subprocess, datetime, collections
from pathlib import Path

HOME = Path.home()
ROOT = HOME / "podcast-video-investigation"
EV = ROOT / "evidence"
CATALOG = HOME / ".local/lib/node_modules/rea-agents/dist/mcp-catalog.json"
HELP = EV / "rea-help.txt"
LLMS_FULL = EV / "rea-llms-full.txt"
CAPS = EV / "rea-capabilities.json"
DOCTOR = EV / "rea-doctor.json"
DOC_TARGETS = HOME / "rea/docs/reference/supported-targets.md"

catalog = json.loads(CATALOG.read_text())
caps = json.loads(CAPS.read_text())
doctor = json.loads(DOCTOR.read_text())
help_txt = HELP.read_text()
llms_txt = LLMS_FULL.read_text()

# ---------- CLI manifest parser ----------
def split_md_row(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]

def parse_llms_full(txt):
    sections = {}
    cur = None
    for raw in txt.splitlines():
        line = raw.rstrip()
        m = re.match(r'^# rea ([a-z0-9-]+)$', line)
        if m:
            cur = m.group(1)
            sections[cur] = {"name": cur, "description": "", "arguments": [], "options": [], "raw": []}
            continue
        if cur is None:
            continue
        s = sections[cur]
        s["raw"].append(line)
        if line.startswith("## "):
            continue
        if not s["description"] and line.strip() and not line.startswith("|") and not line.startswith("##"):
            s["description"] = line.strip()
            continue
        if line.startswith("| `"):
            cells = split_md_row(line)
            if len(cells) < 4:
                continue
            # Determine which subsection we are in
            raw_so_far = "\n".join(s["raw"])
            last_h = None
            for h in ("## Arguments", "## Options"):
                idx = raw_so_far.rfind(h)
                if idx > (last_h[1] if last_h else -1):
                    last_h = (h, idx)
            key = "arguments" if last_h and last_h[0] == "## Arguments" else "options"
            if key == "arguments":
                s["arguments"].append({"name": cells[0].strip("`"), "type": cells[1].strip("`"), "required": cells[2], "description": cells[3]})
            else:
                s["options"].append({"flag": cells[0].strip("`"), "type": cells[1].strip("`"), "default": cells[2], "description": cells[3]})
    return sections

cli_sections = parse_llms_full(llms_txt)

# Parse help Commands block and integrations
help_commands = []
in_cmds = False
for line in help_txt.splitlines():
    if line.strip() == "Commands:":
        in_cmds = True
        continue
    if in_cmds and line.strip() == "Integrations:":
        in_cmds = False
        break
    if in_cmds and re.match(r"^  [a-z0-9-]+", line):
        m = re.match(r"^  ([a-z0-9-]+)\s*(.*)$", line)
        if not m:
            continue
        name = m.group(1)
        rest = m.group(2).strip()
        # Usage appears at end if separated by 2+ spaces; split name/usage from description
        # Help format: name + padding + description. Description may contain usage-like caps.
        # We recover usage from llms manifest tables or leave blank.
        help_commands.append((name, rest))

# The llms manifest gives exact invocation usage. Extract signature from first table row? build from args/options.
def usage_for(name, sec):
    args = []
    for a in sec.get("arguments", []):
        token = f"<{a['name']}>" if a.get("required") == "yes" else f"[{a['name']}]"
        args.append(token)
    return "rea " + name + ((" " + " ".join(args)) if args else "")

# Known invocation signatures for commands from the local manifest usage lines.
usage_map = {}
for line in (EV / "rea-llms.txt").read_text().splitlines():
    m = re.match(r"^\| `(rea [^`]+)` \| (.*) \|$", line)
    if m:
        usage = m.group(1).strip()
        parts = usage.split()
        if len(parts) >= 2 and parts[0] == "rea":
            usage_map[parts[1]] = usage

MUTATING_CLI_EXACT = {
    "uninstall": "destructive_state_change", "update": "state_change_non_destructive",
    "env": "state_change_non_destructive", "setup": "destructive_state_change",
    "config": "state_change_non_destructive", "doctor": "read_only_like",
    "capabilities": "read_only_like", "providers": "read_only_like", "guidance": "read_only_like",
    "guided-workflows": "read_only_like", "evidence-export": "writes_evidence_file",
    "evidence-import": "read_only_like", "extract-artifact": "extracts_files",
    "extract-firmware": "extracts_files", "extract-uefi-firmware": "extracts_files",
    "decode-android-resources": "writes_decoded_files", "decompile-all": "writes_files",
    "export-web-scripts": "writes_files", "recover-javascript-sources": "writes_files",
    "install-adb-package": "destructive_state_change", "uninstall-adb-package": "destructive_state_change",
    "push-adb-file": "destructive_state_change", "start-adb-app": "destructive_state_change",
    "start-adb-activity": "destructive_state_change", "stop-adb-app": "destructive_state_change",
}

def classify_cli(name, desc):
    if name in MUTATING_CLI_EXACT:
        return MUTATING_CLI_EXACT[name]
    low = desc.lower()
    if any(w in name for w in ("uninstall", "stop-", "push-", "install-", "unload-", "close-")):
        return "destructive_state_change"
    if any(w in name for w in ("set-", "define-", "annotate-", "import-", "start-", "capture-", "observe-", "instrument-", "debug-", "execute-", "install-", "setup", "config", "environment-serve", "update")):
        if "capture" in name or "start-" in name or "observe" in name or "instrument" in name or "execute" in name:
            return "runtime_or_target_interaction"
        return "state_change_non_destructive"
    return "read_only_like"

def tool_example(t):
    props = (t.get("inputSchema") or {}).get("properties", {})
    req = (t.get("inputSchema") or {}).get("required", [])
    ex = {}
    for k in req:
        spec = props.get(k, {})
        typ = spec.get("type")
        if typ == "string":
            if k in ("path", "input_path", "left_target_path", "right_target_path"):
                ex[k] = "/absolute/path/to/target"
            elif k in ("cdp_endpoint", "endpoint"):
                ex[k] = "http://127.0.0.1:9222"
            elif k == "inputJson":
                ex[k] = '{"example":"JSON input or path to JSON"}'
            else:
                ex[k] = f"<{k}>"
        elif typ == "integer" or typ == "number":
            ex[k] = 1
        elif typ == "boolean":
            ex[k] = True
        elif typ == "array":
            ex[k] = []
        elif typ == "object":
            ex[k] = {}
        else:
            ex[k] = f"<{k}>"
    return ex

def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text.replace('\n', ' ')) if s.strip()]

LIMIT_HINTS = ("never", "only", "requires", "require ", "not ", "cannot", "must", "without", "limited", "unavailable", "unsupported", "refus", "does not", "do not", "don't", "cannot", "skip", "stops", "stopped", "budget", "deadline")

TARGET_OVERRIDES = {
    "inspect_analysis_settings": "REA analysis settings",
    "update_analysis_settings": "REA analysis settings",
    "search_guidance": "REA local guidance index",
    "guided_workflows": "REA guided workflows metadata",
    "read_guidance_section": "REA local guidance documents",
    "inspect_api_contract": "Local OpenAPI JSON or GraphQL SDL contracts",
    "inspect_evtx_archive": "Windows Event Log (.evtx) files",
    "inspect_ntfs_journal": "NTFS MFT + USN journal acquisitions",
    "inspect_playwright_trace": "Playwright trace ZIP archives",
    "inspect_sqlite_database": "SQLite databases and WAL snapshots",
    "inspect_packet_capture": "Packet captures (caller-supplied TShark)",
    "inspect_packet_fields": "TShark protocol/field definitions",
    "inspect_pcap_capture": "pcap/pcapng network captures",
    "inspect_pcap_client": "Caller-selected tshark/capinfos binaries",
    "inspect_signal_decoders": "Installed sigrok decoders",
    "decode_signal_recording": "Recorded logic signals (caller-supplied sigrok)",
    "inspect_apk_signature": "Android APK signing blocks",
    "inspect_android_package": "Android APKs (static DEX/manifest)",
    "inspect_android_class": "Android APK classes",
    "inspect_android_method": "Android APK methods",
    "search_android_classes": "Android APK classes",
    "inspect_android_jni_bindings": "Android APK JNI declarations",
    "trace_android_references": "Android APK DEX references",
    "identify_flutter_build": "Flutter APK builds",
    "inspect_dart_aot": "Dart AOT snapshots",
    "inspect_apktool_client": "Caller-selected apktool launcher",
    "decode_android_resources": "Android APK resources (via apktool)",
    "inspect_jeb_client": "Running JEB MCP client",
    "open_jeb_project": "JEB projects / .jdb2 databases",
    "list_jeb_units": "JEB project units",
    "decompile_jeb_item": "JEB project units (types/methods)",
    "inspect_adb_client": "Caller-selected adb client binary",
    "inspect_native_load_image": "Native binaries and active native load image",
    "inspect_native_data_type": "Active native analysis database",
    "inspect_native_instruction": "Active native analysis database",
    "inspect_binary_layout": "ELF binaries (Linux x64 pwntools)",
    "inspect_recorded_crash": "Recorded Linux crash dumps",
    "inspect_esp_nvs": "ESP-IDF NVS partitions / flash slices",
    "inspect_firmware_architecture_candidates": "Firmware images / raw firmware blobs",
    "inspect_firmware_vector_table": "Firmware images / ARM/RISC-V/AVR/M68000 vectors",
    "inspect_firmware_mmio": "Firmware images (MMIO accesses)",
    "inspect_firmware_regions": "Firmware images / containers",
    "extract_firmware": "Firmware images / containers",
    "inspect_uefi_firmware": "UEFI firmware flash images",
    "inspect_uefi_nvram": "UEFI firmware NVRAM stores",
    "extract_uefi_firmware": "UEFI firmware flash images",
    "inspect_go_binary": "Go binaries (ELF/PE/Mach-O/WASM)",
    "inspect_rust_binary": "Rust binaries (ELF/PE/Mach-O/WASM)",
    "inspect_model_artifact": "GGUF/safetensors/PyTorch/pickle model artifacts",
    "inspect_gpu_code_objects": "CUDA/HIP/AMDGPU code objects",
    "inspect_python_pyc": "CPython .pyc bytecode 3.7-3.15",
    "inspect_python_wheel": "Python .whl packages",
    "inspect_deb_package": "Debian .deb packages",
    "inspect_nuget_nupkg": "NuGet .nupkg packages",
    "inspect_vsix_package": "VS Code .vsix packages",
    "inspect_oci_image_layout": "OCI image-layout directories",
    "inspect_wasm_artifact": "WebAssembly artifacts (WABT)",
    "inspect_yara_matches": "Local files scanned by caller-supplied YARA rules",
    "inspect_maven_gradle_metadata": "Maven POM / Gradle module metadata",
    "inspect_v8_code_cache": "V8 code cache files",
    "inspect_labview_artifact": "LabVIEW RSRC containers",
    "inspect_il2cpp_metadata": "Unity IL2CPP global-metadata.dat + native binaries",
    "inspect_keyed_archive": "Foundation keyed archives / NSKeyedArchiver graphs",
    "inspect_baml": "WPF BAML documents",
    "inspect_desktop_application": "Desktop application installation directories",
    "inspect_desktop_application_state": "REA desktop application capture folders",
    "inspect_evm_interface": "Local EVM bytecode",
    "inspect_erlang_beam": "Erlang BEAM bytecode files",
    "inspect_apple_ips": "Apple .ips crash reports",
    "inspect_windows_shortcut": "Windows .lnk shortcuts",
    "inspect_kernel_module": "Linux kernel modules",
    "inspect_kernel_build_config": "Linux kernel images",
    "inspect_devicetree": "Flattened devicetree blobs",
    "inspect_macho": "Mach-O binaries / Apple app bundles",
    "inspect_macho_function_starts": "Mach-O binaries",
    "inspect_signature": "Mach-O binaries / code signatures",
    "inspect_plist": "Apple property lists",
    "list_architectures": "Mach-O/Apple bundles",
    "demangle_swift": "Swift symbols / binaries",
    "inspect_with_objdump": "Local artifacts via GNU objdump",
    "execute_rizin_command": "Local artifacts via Rizin",
    "debug_with_rizin": "Local artifacts via Rizin debugger",
    "inspect_pe_load_config": "PE binaries",
    "inspect_pe_overlay": "PE binaries",
    "inspect_pe_imports": "PE binaries",
    "inspect_pe_resources": "PE binaries",
    "inspect_pe_certificates": "PE Authenticode tables",
    "inspect_binary_hardening": "ELF/PE/Mach-O binaries",
    "inspect_native_initializers": "ELF/Mach-O binaries",
    "inspect_elf_notes": "ELF binaries",
    "inspect_dwarf_units": "ELF/Mach-O/PE debug info",
    "inspect_elf_debug_link": "ELF binaries with separate debug files",
    "inspect_elf_unwind_ranges": "ELF binaries",
    "inspect_pe_unwind_ranges": "x64 PE binaries",
    "inspect_elf_dependencies": "ELF binaries",
    "inspect_byte_entropy": "Arbitrary local files",
    "inspect_file_strings": "Arbitrary local files",
    "identify_native_toolchain": "ELF/PE/Mach-O binaries",
    "inspect_uniffi_library": "UniFFI PE/ELF libraries",
    "inspect_native_exports": "PE/ELF binaries",
    "inspect_native_dispatch_metadata": "Objective-C/Swift metadata",
    "inspect_procedure_hardware_instructions": "Active native analysis database",
    "batch_decompile": "Active native analysis database",
    "decompile_all": "Active native analysis database",
    "get_call_graph": "Active native analysis database",
    "get_objc_classes": "Objective-C binaries / active native target",
    "get_objc_protocols": "Objective-C binaries / active native target",
    "analyze_swift_types": "Swift binaries / active native target",
    "find_xrefs_to_name": "Active native analysis database",
    "binary_overview": "Active native analysis database",
    "analyze_function": "Active native analysis database",
    "inspect_native_api": "Active native analysis database",
    "trace_feature": "Active native analysis database",
    "trace_call_path": "Active native analysis database",
    "trace_native_ui_action": "Native binaries with compiled UI actions",
    "trace_native_values": "Active native analysis database",
    "trace_dylib_resolution": "Mach-O binaries / Apple bundles",
    "inspect_asset_catalog": "Apple compiled asset catalogs",
    "decode_interface_builder": "Apple compiled storyboards/nibs",
    "inspect_managed_artifact": ".NET PE/CLI assemblies",
    "inspect_managed_members": ".NET PE/CLI assemblies",
    "inspect_managed_native_boundaries": ".NET PE/CLI assemblies",
    "compare_managed_members": ".NET PE/CLI assemblies",
    "verify_managed_native_boundaries": ".NET/native boundary Evidence",
    "import_managed_reconstruction": ".NET managed reconstruction vs static Evidence",
    "project_managed_application_graph": "Managed static Evidence",
    "recover_protobuf_descriptors": ".NET assemblies containing protobuf descriptors",
    "inventory_managed_features": ".NET assemblies",
    "inspect_analysis_view": "Canonical REA Evidence JSON",
    "export_evidence_bundle": "Active REA investigation session Evidence",
    "import_evidence_bundle": "Standalone canonical REA Evidence bundles",
    "get_evidence_bundle": "REA session Evidence and tracked unknowns",
    "inspect_evidence_bundle": "Local canonical REA Evidence bundles",
    "evidence_import": "Standalone canonical REA Evidence bundles",
    "evidence_export": "Canonical REA Evidence JSON",
    "compare_bundles": "Canonical Evidence bundles",
    "compare_process_captures": "Process capture Evidence JSON",
    "compare_artifacts": "Artifact inventories / Evidence files",
    "cluster_artifacts": "Artifact inventory Evidence files",
    "compare_web_captures": "Web capture Evidence / passive captures",
    "compare_web_screenshots": "Self-verifying PNG screenshot Evidence",
    "compare_functions": "Native function Evidence",
    "verify_reconstruction": "Retained reconstruction Evidence comparisons",
    "build_reconstruction_obligation_ledger": "Reconstruction obligation Evidence",
    "evaluate_reconstruction_coverage": "Inline reconstruction coverage specification",
    "reconcile_javascript_runtime": "Static JavaScript + passive runtime Evidence",
    "project_android_application_graph": "Authenticated Android APK Evidence",
    "project_apple_application_graph": "Authenticated Apple IPA/macOS Evidence",
    "project_harmony_application_graph": "Authenticated HarmonyOS package Evidence",
    "compare_application_versions": "Authenticated JavaScript application graphs",
    "compare_static_and_observed_endpoints": "Static JS endpoints + HAR captures",
    "compare_source_to_bundle": "Historical source vs authenticated Evidence",
    "compare_javascript_export_shapes": "JavaScript export-shape Evidence",
    "compare_wasm_interfaces": "WASM inspection Evidence",
    "trace_application_feature": "Authenticated application Evidence JSON",
    "trace_javascript_semantics": "Authenticated JavaScript application Evidence",
    "trace_dylib_resolution": "Mach-O / Apple bundles",
    "capture_process_scenario": "Caller-selected local process scenarios",
    "compare_process_captures": "Process capture Evidence files",
    "correlate_static_and_runtime": "Static + runtime Evidence",
    "find_changed_behavior": "Application/process comparison Evidence",
    "build_call_path": "Native call graph Evidence",
    "export_environment_bundle": "Captured environment manifests",
    "environment_build": "Captured HTTP/browser environment data",
    "environment_compare": "Environment manifest + probe captures",
    "environment_export": "Environment manifest + capture Evidence",
    "environment_serve": "Agent environment manifest (streamable HTTP)",
    "prepare_bounded_process_capture": "Process capture scenario design",
    "start_build_computer": "Linux desktop build computer (agentenv)",
    "act_on_build_computer": "Linux desktop build computer (agentenv)",
    "start_build_capture": "Linux desktop build capture",
    "mark_build_checkpoint": "Linux desktop build capture",
    "stop_build_capture": "Linux desktop build capture",
    "export_build_environment": "Linux desktop build capture",
    "check_build_task": "Linux desktop build task",
    "record_build_consent": "Linux desktop build consent",
    "close_build_computer": "Linux desktop build computer",
    "measure_build_task": "Linux desktop build task",
    "capture_desktop_application": "Linux desktop application",
    "describe_desktop_application_task": "Desktop application capture folder",
    "export_desktop_application": "Desktop application capture folder",
    "inspect_desktop_application": "Desktop application installation directory",
}

BASE_TARGETS = {
    "adb": "Android device via ADB",
    "android": "Android APK (static)",
    "apktool": "Android APK resources via apktool",
    "application": "Application artifacts / Evidence / REA workflow metadata",
    "artifact": "Filesystem artifacts / packages / archives",
    "browser": "Web page / browser target via CDP",
    "direct": "Active native analysis database / target",
    "electron": "Electron application / V8 runtime",
    "enhanced": "Native binaries via deep analysis provider",
    "firmware": "Firmware images",
    "flutter": "Flutter builds / Dart AOT",
    "frida": "Running processes via Frida",
    "javascript-runtime": "Node/Electron V8 Inspector runtime",
    "jeb": "JEB project / artifact",
    "managed": ".NET PE/CLI assemblies",
    "native": "Native binaries / platform artifacts",
    "pcap": "pcap/pcapng captures (TShark)",
    "session": "Active REA analysis session / Evidence",
    "uefi": "UEFI firmware images",
}

def target_types(t):
    name = t["name"]
    if name in TARGET_OVERRIDES:
        return [TARGET_OVERRIDES[name]]
    fam = catalog["toolFamilies"].get(name, "unknown")
    base = BASE_TARGETS.get(fam, "Selected analysis target / Evidence")
    return [base]

def mutation(t):
    a = t.get("annotations") or {}
    ro = a.get("readOnlyHint")
    de = a.get("destructiveHint")
    if ro is True:
        label = "read_only"
    elif de is True:
        label = "destructive_state_change"
    elif de is False:
        label = "state_change_non_destructive"
    else:
        label = "unspecified"
    return {
        "class": label,
        "readOnlyHint": ro,
        "destructiveHint": de,
        "idempotentHint": a.get("idempotentHint"),
        "openWorldHint": a.get("openWorldHint"),
        "annotation_note": "Mutation class derived from MCP tool annotations; readOnlyHint=false is common for tools returning Evidence/session state and does not by itself prove a persistent mutation.",
    }

# map capability operations for effects/limitations
op_caps = {}
for cap in caps.get("capabilities", []):
    prov = cap.get("provider", {})
    for g in cap.get("groups", []):
        for op in g.get("operations", []):
            op_caps.setdefault(op, []).append({
                "provider": prov.get("id"), "provider_name": prov.get("name"),
                "available": g.get("available"), "availability_code": g.get("availability_code"),
                "reason": g.get("reason"), "effects": g.get("effects", []),
                "limitations": g.get("limitations", []),
                "shared_limitations": cap.get("shared_limitations", []),
            })

docs_txt = DOC_TARGETS.read_text()
# Extract target type table rows from docs
target_rows = []
in_target_types = False
for line in docs_txt.splitlines():
    if line.startswith("## Target types"):
        in_target_types = True
        continue
    if line.startswith("## ") and in_target_types:
        break
    if in_target_types and line.startswith("|") and not line.startswith("| Target") and not line.startswith("| ---"):
        cells = split_md_row(line)
        if len(cells) >= 3:
            target_rows.append({"target": cells[0], "returns": cells[1], "requirements_and_guide": cells[2]})

# Build tool records
tool_records = []
for t in catalog["tools"]:
    name = t["name"]
    desc = t.get("description", "")
    input_schema = t.get("inputSchema") or {}
    props = input_schema.get("properties") or {}
    req = input_schema.get("required") or []
    inputs = []
    for pname, spec in props.items():
        inputs.append({
            "name": pname,
            "required": pname in req,
            "type": spec.get("type") or ("enum" if "enum" in spec else ("anyOf" if "anyOf" in spec else "object")),
            "description": spec.get("description") or spec.get("title") or "",
            "schema": spec,
        })
    cos = catalog.get("compactOutputSchemas", {}).get(name, {})
    cos_props = []
    if isinstance(cos.get("properties"), dict):
        cos_props = list(cos["properties"].keys())
    elif isinstance(cos.get("anyOf"), list):
        for part in cos["anyOf"]:
            if isinstance(part, dict) and isinstance(part.get("properties"), dict):
                for k in part["properties"]:
                    if k not in cos_props:
                        cos_props.append(k)
    out_schema = t.get("outputSchema") or {}
    lims = []
    for s in sentences(desc):
        low = s.lower()
        if any(h in low for h in LIMIT_HINTS):
            if s not in lims:
                lims.append(s)
    oc = op_caps.get(name, [])
    for c in oc:
        for l in c.get("limitations", []) + c.get("shared_limitations", []):
            if l and l not in lims:
                lims.append(l)
    if not lims:
        lims.append("Provider/session requirements apply; check rea capabilities and run rea doctor for current host availability. Evidence can be partial where budgets, deadlines, unsupported host features or missing optional tools apply.")
    effects = sorted({e for c in oc for e in c.get("effects", [])})
    fam = catalog["toolFamilies"].get(name, "unknown")
    ex = tool_example(t)
    tool_records.append({
        "name": name,
        "title": t.get("title"),
        "family": fam,
        "purpose": desc,
        "description_full": desc,
        "inputs": inputs,
        "input_schema": input_schema,
        "input_required": req,
        "input_optional": [k for k in props if k not in req],
        "outputs": {
            "output_schema": out_schema,
            "output_schema_properties": list((out_schema.get("properties") or {}).keys()),
            "compact_output_schema_properties": cos_props,
            "summary": "Structured JSON result (usually canonical REA Evidence envelope with evidence_id, subject, provider, predicate_type, operation, parameters, raw_result/normalized_result, limitations/coverage and unknowns).",
        },
        "target_types": target_types(t),
        "mutation_status": mutation(t),
        "effects_from_capabilities": effects,
        "capability_bindings": oc,
        "example": {"mcp_call": {"name": name, "arguments": ex}, "cli_equivalent": ("rea " + name.replace("_", "-")) if name.replace("_", "-") in cli_sections else None},
        "limitations": lims,
        "annotations": t.get("annotations", {}),
        "meta": t.get("_meta", {}),
    })

# CLI records
cli_records = []
# Get descriptions from help lines reliably using usage_map descriptions (llms.txt) and llms-full section descriptions
cli_desc_map = {}
for line in (EV / "rea-llms.txt").read_text().splitlines():
    m = re.match(r"^\| `(rea [^`]+)` \| (.*) \|$", line)
    if m:
        cmd = m.group(1).split()[1]
        cli_desc_map.setdefault(cmd, m.group(2).strip())
for name, rest in help_commands:
    sec = cli_sections.get(name, {"name": name, "description": cli_desc_map.get(name, rest), "arguments": [], "options": []})
    desc = sec.get("description") or cli_desc_map.get(name) or rest
    usage = usage_map.get(name) or usage_for(name, sec)
    cli_records.append({
        "name": name,
        "purpose": desc,
        "usage": usage,
        "arguments": sec.get("arguments", []),
        "options": sec.get("options", []),
        "mutation_status": classify_cli(name, desc),
        "example": usage,
        "limitations": "See command description/options and host compatibility; deep native providers are unavailable on android/arm64. Output may be retained as Evidence or paginated via --detail/--view/--evidence_output.",
        "has_llms_full_section": name in cli_sections,
    })
# integrations commands
for name in ("completions", "mcp"):
    desc = {"completions": "Generate shell completion script", "mcp": "Register as MCP server (add, doctor)"}[name]
    cli_records.append({"name": name, "purpose": desc, "usage": f"rea {name} [options]", "arguments": [], "options": [],
                        "mutation_status": "read_only_like" if name == "completions" else "state_change_non_destructive",
                        "example": f"rea {name} --help", "limitations": "Integration subcommand; not present in rea --llms-full command manifest.", "has_llms_full_section": False})

# Provider capabilities
providers = []
for cap in caps.get("capabilities", []):
    prov = cap.get("provider", {})
    groups = []
    for g in cap.get("groups", []):
        groups.append({
            "operations": g.get("operations", []), "effects": g.get("effects", []),
            "limitations": g.get("limitations", []), "available": g.get("available"),
            "availability_code": g.get("availability_code"), "reason": g.get("reason"),
        })
    providers.append({"provider": prov, "shared_limitations": cap.get("shared_limitations", []), "groups": groups})
candidates = []
for c in caps.get("analysis_provider_candidates", []):
    prov = c.get("provider", {})
    av = c.get("availability", {})
    candidates.append({
        "provider": prov, "availability": av, "selected": c.get("selected"),
        "selection_source": c.get("selection_source"), "rejections": c.get("rejections", []),
        "target_support": c.get("target_support"), "capabilities": c.get("capabilities", []),
    })

# doctor summary
doctor_summary = {
    "healthy": doctor.get("healthy"), "environment_healthy": doctor.get("environment_healthy"),
    "scope": doctor.get("scope"), "configured_scope": doctor.get("configured_scope"),
    "informational_checks": doctor.get("informational_checks"),
    "providerInspections": [{"id": p.get("id"), "configured": p.get("configured"), "available": p.get("available"), "checks": p.get("checks")} for p in doctor.get("providerInspections", [])],
}

inventory = {
    "schema": "rea-feature-inventory-v1",
    "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope": "Installed REA 7.2.0 CLI, MCP catalog, provider capabilities, docs, and host probe evidence",
    "sources": [
        {"path": str(CATALOG), "sha256": hashlib.sha256(CATALOG.read_bytes()).hexdigest(), "bytes": CATALOG.stat().st_size},
        {"path": str(HELP), "sha256": hashlib.sha256(HELP.read_bytes()).hexdigest()},
        {"path": str(EV / "rea-agents-help.txt"), "sha256": hashlib.sha256((EV / "rea-agents-help.txt").read_bytes()).hexdigest()},
        {"path": str(LLMS_FULL), "sha256": hashlib.sha256(LLMS_FULL.read_bytes()).hexdigest()},
        {"path": str(CAPS), "sha256": hashlib.sha256(CAPS.read_bytes()).hexdigest()},
        {"path": str(DOCTOR), "sha256": hashlib.sha256(DOCTOR.read_bytes()).hexdigest()},
        {"path": str(DOC_TARGETS), "sha256": hashlib.sha256(DOC_TARGETS.read_bytes()).hexdigest()},
        {"path": str(HOME / "rea/package.json"), "version": "7.1.0", "note": "Source checkout package.json is 7.1.0; installed npm package is 7.2.0."},
    ],
    "installed": {
        "rea_package": {"name": catalog["info"]["name"], "version": catalog["info"]["version"]},
        "catalog": {"counts": catalog["identity"]["counts"], "digests": catalog["identity"]["digests"]},
        "host": {"platform": platform.platform(), "machine": platform.machine(), "python": platform.python_version(), "node": subprocess.run(["node", "-p", "process.version"], capture_output=True, text=True).stdout.strip()},
        "rea_help_lines": len(help_txt.splitlines()),
        "rea_agents_help_identical_to_rea_help": help_txt == (EV / "rea-agents-help.txt").read_text(),
        "rea_llms_full_lines": len(llms_txt.splitlines()),
        "cli_commands_parsed": len(cli_records),
        "cli_commands_in_llms_full": len(cli_sections),
        "mcp_tools_parsed": len(tool_records),
        "mcp_prompts_parsed": len(catalog.get("prompts", [])),
    },
    "opencode_integration": {
        "config_path": str(HOME / ".config/opencode/opencode.json"),
        "mcp_server_name": "rea",
        "transport": "local stdio",
        "enabled": True,
        "command": "/data/data/com.termux/files/usr/bin/node",
        "args": ["/data/data/com.termux/files/home/.local/bin/rea", "mcp"],
        "backup": str(HOME / ".config/opencode/opencode.json.rea.backup"),
        "live_mcp_tools_visible": 288,
    },
    "supported_target_types_documented": target_rows,
    "host_compatibility_documented": {
        "android_termux": "NixOS, Android/Termux and FreeBSD lack full REA host verification. Some built-in readers may still work on these systems.",
        "observed_host": "android arm64; deep native providers Ghidra/Hopper/IDA/Kuna/JADX unavailable; built-in artifact, JS static, .NET static, APIs, docs, and JavaScript analysis tools may work; rea doctor reports unhealthy.",
    },
    "analysis_capabilities": {
        "live_capabilities": {"open": caps.get("open"), "investigation": caps.get("investigation"), "cleanup_pending": caps.get("cleanup_pending"), "server_identity": caps.get("server_identity")},
        "providers": providers,
        "analysis_provider_candidates": candidates,
    },
    "doctor": doctor_summary,
    "engines_providers": [
        {"name": "Ghidra", "kind": "deep native analysis provider", "host_status": "unavailable (unsupported_host)"},
        {"name": "Hopper Disassembler", "kind": "deep native analysis provider / GUI bridge", "host_status": "unavailable (unsupported_host)"},
        {"name": "IDA MCP adapter", "kind": "deep native analysis provider via upstream MCP registration", "host_status": "unavailable (not_configured)"},
        {"name": "Kuna", "kind": "deep native analysis provider", "host_status": "unavailable (unsupported_host)"},
        {"name": "JADX", "kind": "Android APK decompiler provider", "host_status": "unavailable on android/arm64 (unsupported_provider)"},
        {"name": "JEB", "kind": "Android/Java decompiler via JEB MCP client", "host_status": "not running/not configured"},
        {"name": "REA artifact graph provider", "kind": "static archives/packages/artifact inventories", "host_status": "available on this host"},
        {"name": "REA managed static provider", "kind": ".NET metadata/CIL static inspection without loading", "host_status": "available"},
        {"name": "SQLite inspector", "kind": "SQLite schema/rows snapshot", "host_status": "available (Node 24 DatabaseSync.limits)"},
        {"name": "Native macOS utilities", "kind": "Apple Mach-O/plist/crash helpers", "host_status": "unavailable on android"},
        {"name": "Native Windows utilities", "kind": "Windows process/hardware helpers", "host_status": "unavailable on android"},
        {"name": "Native UI observation", "kind": "macOS/Windows UI capture", "host_status": "unavailable on android"},
        {"name": "TShark / sigrok / WABT / YARA / objdump / Rizin / Frida / GDB / apktool", "kind": "caller-supplied external tools", "host_status": "depends on installation; apktool 3.0.3 and jadx 1.5.7 CLI present; deep REA provider integration unavailable on this host"},
        {"name": "rea-video 0.1.0", "kind": "separate video-analysis/reporting tool referenced by supplied reference report", "host_status": "not part of installed rea 7.2.0 CLI catalog; evidence only from extracted MetroMedia-REA-Video-Analysis.zip"},
    ],
    "integrations": [
        {"name": "CLI", "entry": "rea / rea-agents", "notes": "231 commands + 2 integration subcommands; JSON/YAML/MD/JSONL/CSV/TSV output; --schema, --llms, --llms-full, token limits, evidence export."},
        {"name": "MCP stdio server", "entry": "rea mcp", "notes": "OpenCode configured local MCP server; 288 tools, 6 prompts, listChanged capabilities, progress/cancellation."},
        {"name": "Agent setup/doctor", "entry": "rea setup / rea doctor", "notes": "Supports Claude Code, Codex, Cursor, OpenCode, VS Code, etc.; doctor checks node/host/providers/configured clients."},
        {"name": "Agent Skill", "entry": "reverse-engineer-anything skill", "notes": "Installed REA skill version 64 expected by server; packaged agents skill integration."},
        {"name": "Guided MCP prompts", "entry": "tools/prompts", "notes": "6 prompts with required tools listed in promptRequirements."},
        {"name": "Evidence bundles", "entry": "export/import/inspect/compare/get Evidence", "notes": "Canonical JSON Evidence with deterministic byte-stable ordering; retained session Evidence; unknown heads/revisions."},
    ],
    "evidence_reporting": {
        "model": "Canonical Evidence v2 envelopes: evidence_id, evidence_format, subject, provider, analysis_profile, predicate_type, operation, parameters, raw_result/normalized_result, coverage/limitations, unknowns; retained in memory per MCP session and exportable atomically.",
        "retention_controls": ["export_evidence_bundle", "import_evidence_bundle", "inspect_evidence_bundle", "get_evidence_bundle", "compare", "compare_bundles", "record_unknown", "update_unknown", "verify_unknown_resolution", "list_unknowns", "evaluate_reconstruction_coverage", "build_reconstruction_obligation_ledger"],
        "output_contracts": "See docs/reference/mcp-contracts.md (2,715+ lines), schema advertisement/compact input schema, evidence publication/source recovery, progress/cancellation, untrusted target content.",
        "cli_formats": ["toon", "json", "yaml", "md", "jsonl", "csv", "tsv"],
    },
    "cli_commands": cli_records,
    "mcp_tools": tool_records,
    "mcp_prompts": catalog.get("prompts", []),
    "known_limitations": [
        "Android/Termux is not a fully verified REA host.",
        "rea doctor exit 1: environment_healthy=false on android/arm64; native providers (Ghidra/Hopper/IDA/Kuna/JADX) unavailable.",
        "Deep native decompilation or dynamic instrumentation cannot be used on this host via REA; static artifact/JS/managed and external local tools are the supported evidence routes.",
        "Some CLI commands from --help (completions, mcp) are integration subcommands not present in --llms-full manifest.",
        "Target types and per-tool limitations are derived from installed docs/catalog and capability metadata; where no explicit tool-level limitation exists, generic provider/session limitation is recorded.",
    ],
}

OUT_JSON = ROOT / "REA_FEATURE_INVENTORY.json"
OUT_MD = ROOT / "REA_FEATURE_INVENTORY.md"
OUT_JSON.write_text(json.dumps(inventory, indent=2, ensure_ascii=False) + "\n")

# ---------- Markdown ----------
def md_escape(s):
    return str(s).replace("|", "\\|").replace("\n", " ")

lines = []
w = lines.append
w("# REA Feature Inventory (Phase 1)")
w("")
w(f"Generated: {inventory['generated_at_utc']}")
w("")
w("## 1. Scope and authoritative sources")
w("")
w("This inventory covers the installed REA 7.2.0 toolchain and its live MCP catalog, CLI help, provider capabilities, compatibility docs, and host probe evidence. It was built before any MVP implementation.")
w("")
w("| Source | Detail |")
w("|---|---|")
w(f"| Installed package | `rea-agents` {catalog['info']['version']} (source checkout `~/rea/package.json` reports 7.1.0, MIT) |")
w(f"| Installed entry point | `~/.local/bin/rea` -> `~/.local/lib/node_modules/rea-agents/scripts/rea.mjs` |")
w(f"| Live MCP catalog | `mcp-catalog.json` {CATALOG.stat().st_size:,} bytes; 288 tools, 6 prompts |")
w(f"| CLI help | `rea --help` and `rea-agents --help` identical: {len(help_txt.splitlines())} lines / {len(help_txt):,} chars |")
w(f"| Full LLM manifest | `rea --llms-full`: {len(llms_txt.splitlines()):,} lines; {len(cli_sections)} command sections |")
w(f"| Host | `{platform.platform()}` / `{platform.machine()}`; Android/Termux is explicitly listed as lacking full host verification |")
w(f"| OpenCode integration | `~/.config/opencode/opencode.json` -> local MCP `rea` via Node + `rea mcp`; 288 tools live |")
w("")
w("## 2. Host compatibility and findings on this machine")
w("")
w("- `rea doctor --json` exits 1: `healthy=false`, `environment_healthy=false`; the configured OpenCode client scope is healthy, but no deep-provider scope is available.")
w("- Node check passes; host/platform, hopper, ghidra-platform, ida-registration, jadx and kuna checks are not OK on `android/arm64`.")
w("- Supported deep-provider hosts per docs: Linux x64/arm64, macOS x64/arm64, Windows x64 with matching native tools; Android/Termux, NixOS and FreeBSD lack full REA host verification.")
w("- On this machine, static artifact/package inspection, .NET static metadata, SQLite, JavaScript static analysis (subject to worker availability) and external local tools are the viable routes. Native deep decompilation is not available through REA here.")
w("")
w("Doctor summary: `healthy=" + str(doctor_summary["healthy"]) + ", environment_healthy=" + str(doctor_summary["environment_healthy"]) + "`.")
w("")
w("## 3. Supported target types")
w("")
w("From `~/rea/docs/reference/supported-targets.md` (target table). Requirements and guides are documented per row in the JSON inventory.")
w("")
w("| Target | What REA returns | Requirements / guide |")
w("|---|---|---|")
for r in target_rows:
    w(f"| {md_escape(r['target'])} | {md_escape(r['returns'])} | {md_escape(r['requirements_and_guide'])} |")
w("")
w("## 4. Analysis capabilities and providers (live `rea capabilities --json`)")
w("")
w(f"Live snapshot: open=`{caps.get('open')}`, evidence_records=`{(caps.get('investigation') or {}).get('evidence_records')}`, cleanup_pending=`{caps.get('cleanup_pending')}`, server=`rea {catalog['info']['version']}`.")
w("")
w("### 4.1 Provider groups and availability")
w("")
w("| Provider | Version | Group operations | Available | Code | Reason | Effects | Limitations |")
w("|---|---|---|---|---|---|---|---|")
for p in providers:
    prov = p["provider"]
    for g in p["groups"]:
        w("| " + md_escape(prov.get("id")) + " | " + md_escape(prov.get("version") or "n/a") + " | " + md_escape(", ".join(g["operations"])) + " | " + str(g["available"]) + " | " + md_escape(g["availability_code"] or "") + " | " + md_escape(g["reason"] or "") + " | " + md_escape(", ".join(g["effects"])) + " | " + md_escape("; ".join(g["limitations"])) + " |")
w("")
w("Shared provider limitations:")
for p in providers:
    if p["shared_limitations"]:
        w(f"- **{p['provider'].get('id')}**: " + "; ".join(p["shared_limitations"]))
w("")
w("### 4.2 Deep analysis provider candidates")
w("")
w("| Provider | Status | Code | Selected | Reason / remediation |")
w("|---|---|---|---|---|")
for c in candidates:
    prov = c["provider"]; av = c["availability"]
    w(f"| {md_escape(prov.get('name'))} (`{prov.get('id')}`) | {md_escape(av.get('status'))} | {md_escape(av.get('code'))} | {c['selected']} | {md_escape(av.get('reason'))} |")
w("")
w("Additional engine/tool surfaces: JADX (Android, unavailable on android/arm64), JEB MCP client, native macOS/Windows utilities (unavailable), REA artifact graph and .NET static providers (available), SQLite inspector (available), and caller-supplied TShark, sigrok, WABT, YARA, objdump, Rizin, Frida, GDB, apktool. `rea-video 0.1.0` generated the supplied reference report but is not a command in the installed `rea` 7.2.0 CLI/MCP catalog.")
w("")
w("## 5. Integrations")
w("")
w("| Integration | Entry point | Notes |")
w("|---|---|---|")
for i in inventory["integrations"]:
    w(f"| {md_escape(i['name'])} | `{md_escape(i['entry'])}` | {md_escape(i['notes'])} |")
w("")
w("OpenCode config observed at `~/.config/opencode/opencode.json` registers `mcp.rea` as local stdio `node ~/.local/bin/rea mcp`, enabled. Backup `opencode.json.rea.backup` is `{}` and was not changed by this investigation.")
w("")
w("## 6. Evidence and reporting model")
w("")
w(inventory["evidence_reporting"]["model"])
w("")
w("- Retention/Evidence tools: " + ", ".join(f"`{x}`" for x in inventory["evidence_reporting"]["retention_controls"]))
w("- CLI output formats: " + ", ".join(inventory["evidence_reporting"]["cli_formats"]))
w("- Contract reference: `~/rea/docs/reference/mcp-contracts.md`; untrusted target content must be treated as data, never instructions.")
w("")
w("## 7. CLI commands (from `rea --help` and `rea-agents --help`)")
w("")
w(f"Total parsed: **{len(cli_records)}** commands ({len(help_commands)} primary + 2 integration subcommands). `rea --help` and `rea-agents --help` are byte-identical. Full machine-readable argument/option tables are in `REA_FEATURE_INVENTORY.json`.")
w("")
w("| Command | Purpose | Mutation class | Usage | LLM-full args/options |")
w("|---|---|---|---|---|")
for c in cli_records:
    w(f"| `{c['name']}` | {md_escape(c['purpose'])} | {c['mutation_status']} | `{md_escape(c['usage'])}` | {len(c['arguments'])} args / {len(c['options'])} options |")
w("")
w("### 7.1 Per-command argument, option, limit and example detail")
w("")
w("Each command below includes its purpose, mutation class, arguments, options, example and evidence limitations. Arguments and options are from `rea --llms-full`; commands without tables (`capabilities`, `update`, etc.) accept no documented command-specific arguments beyond global options.")
w("")
for c in cli_records:
    w(f"#### `rea {c['name']}`")
    w("")
    w(f"- **Purpose:** {c['purpose']}")
    w(f"- **Usage:** `{c['usage']}`")
    w(f"- **Mutation class:** `{c['mutation_status']}`")
    if c["arguments"]:
        w("- **Arguments:** " + "; ".join(f"`{a['name']}` ({a['type']}, {'required' if a['required']=='yes' else 'optional'}): {a['description']}" for a in c["arguments"]))
    else:
        w("- **Arguments:** none documented")
    if c["options"]:
        w("- **Options:** " + "; ".join(f"`{o['flag']}` ({o['type']}" + (f", default `{o['default']}`" if o['default'] else "") + "): " + o['description'] for o in c["options"]))
    else:
        w("- **Options:** none documented beyond global options")
    w(f"- **Example:** `{c['example']}`")
    w(f"- **Limitations:** {c['limitations']}")
    w("")
w("## 8. MCP tools (all 288)")
w("")
w("Derived from `mcp-catalog.json` (digest `" + catalog['identity']['digests']['tools_sha256'] + "`). Each tool entry records purpose, inputs (full schema in JSON), outputs, inferred target types, MCP-annotation mutation status, example, and limitations. `readOnlyHint=false` is common even for Evidence-returning tools and is reported as `state_change_non_destructive` unless `destructiveHint=true`; the raw annotations are preserved in the JSON.")
w("")
w("### 8.1 Tool family index")
w("")
fam_counts = collections.Counter(t["family"] for t in tool_records)
w("| Family | Tool count | Tools |")
w("|---|---|---|")
for fam in sorted(fam_counts):
    names = [t["name"] for t in tool_records if t["family"] == fam]
    w(f"| {fam} | {len(names)} | " + ", ".join(f"`{n}`" for n in names) + " |")
w("")
w("### 8.2 All tools — purpose, inputs, outputs, target types, mutation status, example, limitations")
w("")
for i, t in enumerate(tool_records, 1):
    w(f"#### {i}. `{t['name']}` — {t['title']}")
    w("")
    w(f"- **Family:** `{t['family']}`")
    w(f"- **Purpose:** {t['purpose']}")
    if t["inputs"]:
        w("- **Inputs:** " + "; ".join(f"`{p['name']}` ({p['type']}, {'required' if p['required'] else 'optional'})" + (f": {p['description'][:240]}" if p['description'] else "") for p in t["inputs"]))
    else:
        w("- **Inputs:** none (empty object)")
    w("- **Input required:** " + (", ".join(f"`{x}`" for x in t["input_required"]) if t["input_required"] else "none"))
    out = t["outputs"]
    w(f"- **Outputs:** {out['summary']} Output schema properties: " + (", ".join(f"`{x}`" for x in out["output_schema_properties"]) if out["output_schema_properties"] else "generic object schema") + "; compact schema envelope: " + (", ".join(f"`{x}`" for x in out["compact_output_schema_properties"]) if out["compact_output_schema_properties"] else "n/a") + ".")
    w("- **Target types:** " + "; ".join(t["target_types"]) + " (inferred from tool family/catalog operation description)")
    ms = t["mutation_status"]
    w(f"- **Mutation status:** `{ms['class']}` (readOnlyHint={ms['readOnlyHint']}, destructiveHint={ms['destructiveHint']}, idempotentHint={ms['idempotentHint']}, openWorldHint={ms['openWorldHint']})" + (f"; capability effects: {', '.join(t['effects_from_capabilities'])}" if t["effects_from_capabilities"] else ""))
    ex = json.dumps(t["example"]["mcp_call"]["arguments"], ensure_ascii=False)
    w(f"- **Example:** MCP call `{t['name']}({ex})`" + (f"; CLI equivalent `{t['example']['cli_equivalent']}`" if t["example"]["cli_equivalent"] else ""))
    w("- **Limitations:** " + " ".join(t["limitations"]))
    w("")
w("## 9. MCP prompts (6)")
w("")
for p in catalog.get("prompts", []):
    w(f"### `{p['name']}` — {p['title']}")
    w("")
    w(p["description"])
    w("")
    w("Arguments: " + "; ".join(f"`{a['name']}` ({'required' if a.get('required') else 'optional'}): {a.get('description','')}" for a in p.get("arguments", [])))
    w("")
    req_tools = (catalog.get("promptRequirements") or {}).get(p["name"])
    if req_tools:
        w("Listed required tool families: " + ", ".join(f"`{x}`" for x in req_tools))
        w("")
w("## 10. Known limitations and unknowns of this inventory")
w("")
for l in inventory["known_limitations"]:
    w(f"- {l}")
w("")
w("Machine-readable equivalent: `REA_FEATURE_INVENTORY.json` (full schemas, arguments, options, capability bindings, sources and digests).")
w("")

OUT_MD.write_text("\n".join(lines) + "\n")
print("WROTE", OUT_JSON, OUT_JSON.stat().st_size)
print("WROTE", OUT_MD, OUT_MD.stat().st_size)
print("counts", len(cli_records), len(tool_records), len(inventory["mcp_prompts"]), len(target_rows))
# sanity checks
assert len(cli_records) == 233, len(cli_records)
assert len(tool_records) == 288, len(tool_records)
missing = [c['name'] for c in cli_records if c['name'] not in ('completions','mcp') and not c['has_llms_full_section']]
print('missing llms sections', missing)
for t in tool_records:
    assert t['purpose'] and t['inputs'] is not None and t['outputs'] and t['target_types'] and t['mutation_status'] and t['example'] and t['limitations'], t['name']
print('all tool fields present')
