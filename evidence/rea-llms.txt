# rea

Reverse engineer anything from your terminal or agent.

| Command | Description |
|---------|-------------|
| `rea address-to-file-offset <path> <address>` | Map one analysis address to a file offset; memory bytes may differ and ranges may not be contiguous |
| `rea analyze <path>` | Get an overview of an app |
| `rea analyze-javascript-application <path>` | Statically reconstruct a local JavaScript/Electron application |
| `rea analyze-web-bundle <endpoint> <targetId>` | Capture and statically analyze a page bundle, defaulting to the selected target origin |
| `rea annotate-native-function <path> <procedure>` | Edit function annotations and return refreshed analysis. In Ghidra ephemeral mode the edit is discarded when this command exits. REA_GHIDRA_CHECKPOINT_DIR keeps edits only for stock ELF/PE/Mach-O imports on Linux/macOS without analysis overrides; otherwise use one MCP session for dependent edits and reads |
| `rea audit-release-exposure <path>` | Report what static analysis of a shipped artifact recovers. Reads the selected path. When the selection is a file, the parent directory is listed for sibling .pdb, .dSYM, .debug, and .map debug companions. |
| `rea build-reconstruction-obligation-ledger <inputJson>` | Generate a deterministic Evidence-backed reconstruction obligation ledger page |
| `rea capabilities` | List provider capabilities and side effects |
| `rea capture-adb-screen <serial>` | Capture one screen frame as a digested PNG |
| `rea capture-browser-scenario <inputJson>` | Run one bounded Playwright browser scenario and return Evidence |
| `rea capture-desktop-application` | Launch a Linux desktop application, watch it while it is used and record its windows and state at checkpoints read from stdin |
| `rea capture-electron-scenario <inputJson>` | Run one owned Electron scenario with cancellable actions |
| `rea capture-native-ui-scenario <path>` | Run declarative AX actions or waits in one exact native application window |
| `rea capture-process <scenario>` | Capture one caller-selected process scenario |
| `rea capture-web-screenshot <endpoint> <targetId>` | Capture one visible page viewport within the supplied origin scope |
| `rea cluster-artifacts` | Cluster artifact inventory Evidence files and retain complete results |
| `rea collect-adb-bugreport <serial>` | Collect and digest one device-generated bugreport archive |
| `rea compare <left> <right>` | Compare two canonical Evidence bundles by record identity; use compare-artifacts for artifact inventory contents |
| `rea compare-application-versions <inputJson>` | Compare two authenticated JavaScript Application Graph versions |
| `rea compare-artifacts <inputJson>` | Compare two artifact inventories, including FIT and legacy uImage firmware components, named as {left, right}: complete Evidence, {kind:"evidence-file",path,evidence_id?}, or {kind:"path",path} to inventory a file or directory in place. Pass --evidence_output to publish the comparison and both source inventories as a canonical bundle. A one-shot command retains no session Evidence for retained-evidence references. |
| `rea compare-javascript-export-shapes <inputJson>` | Compare exact static JavaScript export return shapes without execution |
| `rea compare-managed-members <leftPath> <rightPath>` | Compare managed PE/CLI member inventories by exact declared type, name, and signature; names alone never form a match |
| `rea compare-process-captures <left> <right> [traceSpec]` | Compare two process capture Evidence JSON files |
| `rea compare-source-to-bundle <inputJson>` | Compare historical source (inline graph or reference {kind:file,path}) with authenticated application Evidence. Save the complete JSON to query with inspect-analysis-view. |
| `rea compare-static-and-observed-endpoints <inputJson>` | Compare static JavaScript endpoints and HAR Evidence JSON offline; --detail summary with --evidence_output saves full facts for selected inspect-analysis-view pages |
| `rea compare-wasm-interfaces <inputJson>` | Compare core WASM interfaces from two exact inspection Evidence records |
| `rea compare-web-captures <beforeJson> <afterJson>` | Compare two normalized passive captures or recorded browser scenarios |
| `rea compare-web-screenshots <beforeJson> <afterJson>` | Compare two self-verifying PNG artifact JSON values |
| `rea config ` | Show or persist provider settings in the user config file |
| `rea cutter-command <sessionId> <expectedGeneration> <command>` | Execute one Rizin command in a selected live Cutter instance |
| `rea debug-with-gdb <command>` | Run one unrestricted GDB console command in an ephemeral MI session; provide an inferior TTY so a live target can be safely detached |
| `rea debug-with-rizin <path> <command>` | Run one unrestricted Rizin debugger command in an ephemeral session |
| `rea decode-android-resources <path>` | Decode one APK's manifest, metadata, and string resources with apktool |
| `rea decode-interface-builder <path>` | Decode compiled storyboard and nib archives from an app bundle |
| `rea decode-signal-recording <path>` | Decode an existing signal recording with caller-supplied sigrok |
| `rea decompile <path> [address]` | Read one part of an app as code. Supply at least one of the positional address or --procedure. Alternatively, use --file-offset alone. Equal positional and --procedure values are accepted; conflicts fail. With Ghidra, a space-qualified address such as ram:0x... avoids file-offset fallback; inspect-native-load-image reports the observed default space. |
| `rea decompile-all <path>` | Write every function's pseudocode into a directory and return a manifest |
| `rea decompile-jeb-item <itemAddress> <itemKind>` | Decompile one JEB type or method to engine pseudo-code |
| `rea define-native-data-types <path> <declarations>` | Add C struct, union, enum and typedef definitions to the analysis database. In Ghidra ephemeral mode they are discarded when this command exits; REA_GHIDRA_CHECKPOINT_DIR keeps them under the same conditions as function annotations |
| `rea demangle-swift <path> <symbols...>` | Demangle Swift symbols without Hopper |
| `rea describe-desktop-application-task <capture>` | Describe how a desktop application capture's files changed from the seed checkpoint to the end, with suggested checks and a task draft to complete for export-desktop-application --task |
| `rea discover-webmcp-tools <endpoint> <targetId>` | Passively discover page-declared WebMCP tools |
| `rea doctor` | Check whether REA is ready |
| `rea environment-build <capture> [directory]` | Build an agent environment bundle from a recorded capture in one offline step: inspect a HAR (or read capture Evidence), project the environment manifest, derive the state, report which tools the environment answers from state, which replay and why each write is withheld, then write the bundle environment-export writes |
| `rea environment-compare <manifest>` | Compare an environment with probe captures of the application it was captured from: each probe is one call sequence recorded against a freshly reset application, answered by the environment from a reset state, with agreement reported per step, tool and probe |
| `rea environment-export <manifest> <directory>` | Export an environment manifest and its capture Evidence as an agent environment bundle folder the agentenv framework runs with agent-env run |
| `rea environment-serve <manifest>` | Serve an environment manifest as an agent environment over streamable HTTP until SIGINT or SIGTERM: read tools, and write tools whose effect the capture confirmed, answer from the state the capture observed, derived at startup, or every tool replays retained capture records with --replay-only or when the state is unavailable |
| `rea evaluate-reconstruction-coverage <inputJson>` | Evaluate inline fail-closed reconstruction coverage |
| `rea evidence-export <source> <output>` | Validate and atomically export canonical Evidence JSON |
| `rea evidence-import <path>` | Validate a standalone Evidence bundle and count records and Unknown revisions; does not retain them in an MCP session |
| `rea execute-rizin-command <path> <command>` | Execute one Rizin command against a local artifact |
| `rea export-desktop-application <capture> <directory>` | Export a desktop application capture folder as an agentenv computer app bundle: class, env.toml, skill and seed |
| `rea export-web-scripts [capturePath] <outputDirectory>` | Export retained website scripts into an absent directory for static JavaScript analysis |
| `rea extract-artifact <path>` | Extract all or selected regular artifact contents safely; DMG extraction is unavailable |
| `rea extract-firmware <path> <outputDirectory>` | Extract selected firmware bytes and return verified files and provenance |
| `rea extract-uefi-firmware <path> <outputDirectory>` | Extract selected UEFI firmware bytes with provenance and decode gaps |
| `rea function <path> [address]` | Analyze one complete function with evidence. Supply at least one of the positional address or --procedure. Equal values are accepted; conflicts fail. |
| `rea guidance ` | Search or read the installed REA workflow guidance |
| `rea guided-workflows` | List or render REA's existing guided workflows |
| `rea identify-flutter-build <path>` | Identify a Flutter build's Dart snapshot hash and engine facts by pure APK parsing |
| `rea identify-native-toolchain <path>` | Identify a Nim, Zig, GHC, OCaml, D or Fortran toolchain from markers in the image |
| `rea import-managed-reconstruction <inputJson>` | Import decompiler-produced managed reconstruction against exact static member evidence |
| `rea import-reference-source <root>` | Import a source tree as historical reference only |
| `rea inspect <path>` | Inspect an app overview with evidence |
| `rea inspect-adb-client` | Inspect the caller-selected adb client without contacting devices |
| `rea inspect-adb-device <serial>` | Inspect one device's build identity through a fixed getprop whitelist |
| `rea inspect-adb-display <serial>` | Report the display's declared size and density |
| `rea inspect-adb-package <serial> <package>` | Inspect one installed package's version, installer, and flags through dumpsys |
| `rea inspect-adb-window <serial>` | Report the window manager's current focus declarations |
| `rea inspect-analysis-view <inputJson>` | Project a selected view of completed Evidence JSON for a supported analysis operation. For inventory rows, use --format csv or --format tsv with --filter-output normalized_result.items and --columns logical_path,artifact_id (if those fields are included in the view). |
| `rea inspect-android-class <path> <className>` | Inspect one exact APK class's member inventory |
| `rea inspect-android-jni-bindings <path>` | Link raw DEX native declarations to static JNI export/table candidates without executing the APK |
| `rea inspect-android-method <path> <className> <methodName>` | Decompile one APK method with explicit overload selection |
| `rea inspect-android-package <path>` | Inspect APK declarations and decoded manifest without executing it |
| `rea inspect-api-contract <path>` | Inspect local OpenAPI JSON or GraphQL SDL declarations and field bindings offline |
| `rea inspect-apk-signature <path>` | Inspect declared APK signing schemes, signers and content digests |
| `rea inspect-apktool-client` | Inspect the caller-selected apktool launcher without decoding anything |
| `rea inspect-apple-ips <path>` | Inspect an Apple .ips crash report without executing a target |
| `rea inspect-artifact <path>` | Inspect one artifact and return all available observations and next probes |
| `rea inspect-asset-catalog <path>` | Inspect compiled Apple asset catalog metadata |
| `rea inspect-baml <path>` | Inspect a WPF BAML document's element tree, bindings and resource references without loading WPF |
| `rea inspect-binary-hardening <path>` | Inspect ELF, PE, and Mach-O hardening without executing the image |
| `rea inspect-binary-layout <path>` | Inspect ELF file/linked layout without executing the selected object; Linux x64 with caller-supplied pwntools only |
| `rea inspect-byte-entropy <path>` | Inspect file-wide and block byte entropy without executing the file |
| `rea inspect-dart-aot <path>` | Inspect one ABI's Dart AOT snapshot: sections, headers, and the string pool |
| `rea inspect-deb-package <path>` | Inspect a local Debian .deb without installing it or running maintainer scripts |
| `rea inspect-desktop-application <path>` | Identify desktop runtime candidates from bounded directory and header observations |
| `rea inspect-desktop-application-state <capture>` | Read a desktop application capture folder into the application's state: roles, typed JSON views of each version and kinds of change |
| `rea inspect-devicetree <path>` | Inspect a flattened devicetree blob without executing it |
| `rea inspect-dwarf-units <path>` | Inspect DWARF compile units without executing the image |
| `rea inspect-electron-fuses <path>` | Inspect packaged Electron fuse bytes without launching the application |
| `rea inspect-electron-page <endpoint> <targetId>` | Passively inspect one Electron file page |
| `rea inspect-elf-debug-link <path>` | Inspect ELF separate debug-file linkage without executing the image |
| `rea inspect-elf-dependencies <path>` | Inspect ELF needed libraries and required symbol versions without executing the image |
| `rea inspect-elf-notes <path>` | Inspect ELF PT_NOTE and SHT_NOTE identities without executing the image |
| `rea inspect-elf-unwind-ranges <path>` | Inspect ELF unwind function ranges without executing the image |
| `rea inspect-erlang-beam <path>` | Inspect Erlang BEAM atoms, exports, imports and Code header without executing bytecode |
| `rea inspect-esp-nvs <path>` | Decode an ESP-IDF v1/v2 Non-Volatile Storage (NVS) partition or flash slice without executing it |
| `rea inspect-evidence-bundle <inputJson>` | Inspect a local Evidence bundle completely, as optionally paged discovery metadata, as a page of selected complete records, or as direct-link and retained-closure membership and direct referrers. |
| `rea inspect-evm-interface <path> <encoding>` | Infer interface candidates from explicit local EVM bytecode |
| `rea inspect-evtx-archive <path>` | Inspect the records of a local Windows Event Log (.evtx) file offline |
| `rea inspect-file-strings <path>` | List printable strings in any local file without executing it |
| `rea inspect-firmware-architecture-candidates <path>` | Propose CPU architecture, endianness, and Cortex-M load-base candidates for a firmware blob without opening a disassembler |
| `rea inspect-firmware-mmio <path>` | Find MMIO peripheral addresses accessed by ARM, Xtensa, RISC-V, MIPS32, PowerPC, or ARM64 firmware without executing code |
| `rea inspect-firmware-regions <path>` | Inspect firmware signature candidates without extracting them |
| `rea inspect-firmware-vector-table <path>` | Decode an ARM M-profile, ARM A/R, RISC-V mtvec, AVR, or M68000 interrupt/exception vector table without executing it |
| `rea inspect-go-binary <path>` | Inspect embedded Go compiler, modules, build settings and optional static (ptr, len) string literals without target execution |
| `rea inspect-gpu-code-objects <path>` | Inspect embedded CUDA/HIP targets and selected static kernel metadata |
| `rea inspect-il2cpp-metadata <path>` | Inventory IL2CPP global-metadata.dat names, owners and string literals, optionally linking method addresses from the native binary |
| `rea inspect-jeb-client` | Inspect the running JEB MCP client without opening a target |
| `rea inspect-kernel-build-config <path>` | Inspect a Linux kernel image's version banner and embedded build config without executing it |
| `rea inspect-kernel-module <path>` | Inspect Linux kernel module metadata without executing the module |
| `rea inspect-keyed-archive <path> [archive]` | Inspect a Foundation keyed archive as an object-reference graph |
| `rea inspect-labview-artifact <path>` | Inspect a LabVIEW RSRC container (VI/CTL/LLB or LabVIEW-built PE) without executing it |
| `rea inspect-macho <path>` | Run inspect_macho without launching Hopper |
| `rea inspect-macho-function-starts <path>` | List Mach-O function starts and data-in-code entries without executing the image |
| `rea inspect-managed-artifact <path>` | Inspect PE/CLI identity without loading target code |
| `rea inspect-managed-members <path>` | Inspect PE/CLI metadata members, signatures, CIL anchors, and ldstr string literals without loading target code |
| `rea inspect-managed-native-boundaries <path>` | Inspect PE/CLI PInvoke and native implementation boundary declarations without loading target code |
| `rea inspect-maven-gradle-metadata <path>` | Inspect a Maven POM or Gradle module-metadata document without running Maven or Gradle |
| `rea inspect-model-artifact <path>` | Inspect GGUF, safetensors, PyTorch checkpoint or pickle declarations without loading weights or unpickling |
| `rea inspect-native-api <path> [address]` | Reconstruct one native function API boundary with evidence. Supply at least one of the positional address or --procedure. Equal values are accepted; conflicts fail. |
| `rea inspect-native-data-type <path>` | Inspect one recovered database type or typed data object. Supply exactly one of --type or --address. |
| `rea inspect-native-dispatch-metadata <path>` | Inspect typed Objective-C and Swift dispatch metadata |
| `rea inspect-native-exports <path>` | Inspect PE or ELF image's export table without executing it |
| `rea inspect-native-initializers <path>` | List ELF and Mach-O initializer and finalizer functions without executing the image |
| `rea inspect-native-instruction <path> <address>` | Inspect a code or data address, its containing Ghidra listing object, and typed incoming references where supported |
| `rea inspect-native-load-image <path>` | Inspect native load observations and supported snapshot verification |
| `rea inspect-ntfs-journal <mftPath> <journalPath>` | Inspect paired offline NTFS MFT and USN journal acquisitions |
| `rea inspect-nuget-nupkg <path>` | Inspect NuGet .nupkg identity, dependency groups and ZIP contents without restore or network |
| `rea inspect-oci-image-layout <path>` | Inspect an OCI image-layout directory: indexes, manifests, config, layers and blob digests, without decompressing layers or contacting a registry |
| `rea inspect-packet-capture <path>` | Inspect an existing packet capture with caller-supplied TShark |
| `rea inspect-packet-fields` | Search installed TShark protocol and field definitions |
| `rea inspect-pcap-capture <path>` | Inspect one pcap/pcapng capture: endpoints, DNS, TLS SNI, and protocol distribution |
| `rea inspect-pcap-client` | Inspect the caller-selected tshark and capinfos binaries without reading a capture |
| `rea inspect-pe-certificates <path>` | Inspect PE Authenticode certificate table identities without verifying signatures |
| `rea inspect-pe-imports <path>` | Inspect PE import and delay-load table identities without executing the image |
| `rea inspect-pe-load-config <path>` | Inspect PE TLS callbacks and load configuration without executing the image |
| `rea inspect-pe-overlay <path>` | Report bytes appended after a PE image, including a certificate-table split |
| `rea inspect-pe-resources <path>` | Inspect PE resource identities, payload ranges, hashes and icon-group relationships |
| `rea inspect-pe-unwind-ranges <path>` | Inspect x64 PE exception-directory function ranges without executing the image |
| `rea inspect-playwright-trace <path>` | Inventory local saved Playwright v10 trace ZIP events offline without launching a browser |
| `rea inspect-plist <path>` | Parse app plist metadata without launching Hopper |
| `rea inspect-procedure-hardware-instructions <path> [address]` | Extract non-MMIO hardware instructions (system registers, CSRs, port I/O, barriers) from one procedure. Supply at least one of the positional address or --procedure. Equal values are accepted; conflicts fail. |
| `rea inspect-python-pyc <path>` | Inspect a supported CPython 3.7–3.15 pyc header and marshal code objects without executing bytecode |
| `rea inspect-python-wheel <path>` | Inspect Python wheel metadata, tags, entry points and RECORD digests without installing or network |
| `rea inspect-recorded-crash <path>` | Inspect supplied core registers/signals and optional debugger mapping evidence |
| `rea inspect-rust-binary <path>` | Inspect an embedded cargo-auditable Rust dependency list without target execution |
| `rea inspect-signal-decoders` | Search installed sigrok decoders or selected decoder help |
| `rea inspect-signature <path>` | Run inspect_signature without launching Hopper |
| `rea inspect-sqlite-database <path>` | Inspect SQLite schema and optional ordinary-table rows from a local snapshot |
| `rea inspect-uefi-firmware <path>` | Map UEFI firmware volumes, FFS files and sections of a flash image |
| `rea inspect-uefi-nvram <path>` | Map AMI NVAR and EDK2 / OVMF variable stores of a flash image |
| `rea inspect-uniffi-library <path>` | Recover a UniFFI library's objects, methods, functions and checksums from its exports without loading it |
| `rea inspect-v8-code-cache <path>` | Inspect a V8 code cache header and its embedded printable byte patterns without executing it |
| `rea inspect-vsix-package <path>` | Inspect VS Code .vsix identity, activation, contributes and ZIP contents without install or network |
| `rea inspect-wasm-artifact <path>` | Inspect an explicit local WASM artifact with WABT |
| `rea inspect-web-event-listeners <endpoint> <targetId> <selector>` | Inspect native listener source locations on the first main-document CSS match |
| `rea inspect-web-network-capture <capturePath> <format>` | Inspect retained HAR, native mitmproxy, Fiddler SAZ or aioquic qlog records without fetching recorded URLs |
| `rea inspect-web-page <endpoint> <targetId>` | Passively inspect one page through CDP, defaulting to its current origin |
| `rea inspect-windows-shortcut <path>` | Inspect a Windows Shell Link (.lnk) without resolving or executing the target |
| `rea inspect-with-objdump <path> <operation>` | Inspect a local artifact using GNU-style objdump arguments and retain the selected command output as Evidence |
| `rea inspect-yara-matches <path>` | Scan a local file with caller-supplied YARA rule files using the installed yara or YARA-X yr command |
| `rea install-adb-package <serial> <apk-path>` | Install one local APK; --replace requests reinstall mode to keep existing app data |
| `rea instructions <path> [address]` | Read every raw instruction without decompiling. Supply at least one of the positional address or --procedure. Equal values are accepted; conflicts fail. |
| `rea instrument-with-frida <mode> <target>` | Run one Frida script against a selected process and detach. Provide exactly one of --script or --script-file. |
| `rea inventory-managed-features <path>` | List a managed assembly's enums, enum arguments and GUID literals without loading it |
| `rea list-adb-devices` | List attached devices with serial, state, transport, and inferred kind |
| `rea list-adb-directory <serial> <device-path>` | List one device directory with kinds, permissions, and sizes |
| `rea list-adb-features <serial>` | List the device's declared hardware and software features |
| `rea list-adb-packages <serial>` | List installed packages on one device with base APK device paths |
| `rea list-adb-processes <serial>` | List running processes exactly as ps -A reports them |
| `rea list-adb-services <serial>` | List the device's binder services and interfaces |
| `rea list-architectures <path>` | Run list_architectures without launching Hopper |
| `rea list-browser-targets <endpoint>` | List page targets from a selected loopback CDP browser, optionally filtered by origin |
| `rea list-cutter-sessions` | List live Cutter instances connected through the REA Python plugin bridge |
| `rea list-electron-targets <endpoint>` | List local file pages exposed by the selected Electron CDP endpoint |
| `rea list-frida-devices` | List local Frida devices and an optional remote endpoint |
| `rea list-frida-processes` | List processes visible through a Frida device |
| `rea list-javascript-runtime-targets <endpoint>` | List Node/Electron V8 Inspector targets |
| `rea list-jeb-units` | List JEB project units by path and type with optional filter |
| `rea list-objdump-architectures` | Capture the selected objdump command response to -i |
| `rea list-procedures <path>` | List every analyzed procedure as list_procedures Evidence, the inventory match-native-functions accepts. search --kind procedures returns a filtered search_procedures result instead. |
| `rea match-native-functions <inputJson>` | Match two observed native function inventories without executing targets |
| `rea observe-javascript-runtime <endpoint> <targetId>` | Passively observe one exact Node/Electron Inspector target |
| `rea observe-native-calls <path> <inputJson>` | Launch a Mach-O under LLDB and record entries into selected functions or Objective-C methods |
| `rea observe-native-ui <path>` | Observe one already-running native application window by PID and window ID |
| `rea observe-web-execution <endpoint> <targetId>` | Observe precise page execution; resets counters and temporarily disables optimization |
| `rea observe-web-session <endpoint> <targetId>` | Observe user-driven page navigation during a chosen window |
| `rea open-jeb-project <path>` | Open or create a JEB project from an artifact or .jdb2 database |
| `rea procedure-references <path> [procedure]` | Inspect incoming or outgoing references for one native procedure. Supply at least one of the positional address or --procedure. Equal values are accepted; conflicts fail. |
| `rea project-android-application-graph <inputJson>` | Project authenticated APK inventory Evidence into an Android application graph |
| `rea project-apple-application-graph <inputJson>` | Project authenticated IPA or macOS app inventory Evidence into an Apple application graph |
| `rea project-harmony-application-graph <inputJson>` | Project authenticated HarmonyOS HAP, HSP, or App Pack inventory Evidence into an application graph |
| `rea project-managed-application-graph <inputJson>` | Project authenticated managed static Evidence into an application graph |
| `rea providers` | List configured analysis providers |
| `rea pull-adb-file <serial> <device-path>` | Pull one device file to a local copy with a SHA-256 digest |
| `rea pull-adb-package <serial> <package>` | Pull one installed package's complete APK set with SHA-256 digests |
| `rea push-adb-file <serial> <local-path> <device-path>` | Push one local file to the device; refuses existing targets without --overwrite |
| `rea read-adb-logcat <serial>` | Read a bounded dump of the device log for one buffer |
| `rea read-adb-setting <serial> <namespace> <key>` | Read one settings value from system, secure, or global |
| `rea read-bytes <path> <address>` | Read provider memory bytes; Ghidra memory may include loader fixups and differ from file bytes |
| `rea reconcile-javascript-runtime <inputJson>` | Reconcile static application and passive runtime Evidence JSON |
| `rea recover-javascript-sources <path> <outputDirectory>` | Recover readable JavaScript modules with source provenance and verified files |
| `rea recover-protobuf-descriptors <path>` | Recover protobuf FileDescriptorProtos and a FileDescriptorSet from a managed assembly without loading it |
| `rea resolve-adb-packages <serial> <query>` | Find installed packages by case-insensitive name substring |
| `rea resolve-native-call-targets <path> <address>` | Resolve one static native call site |
| `rea sample-windows-process <path>` | Sample one already-running Windows PE process read-only by PID (memory, CPU, threads, handles, GDI/USER, modules) |
| `rea search <path> [pattern]` | Search every analyzed string or procedure name. Supply at least one of the positional pattern or --pattern. Equal values are accepted; conflicts fail. |
| `rea search-android-classes <path> <query>` | Search APK class names; empty query inventories all classes |
| `rea search-bytes <path> <pattern>` | Find masked bytes; unbounded searches skip unloaded blocks and overlays |
| `rea search-instructions <path>` | Find analyzed instructions by mnemonic, operand text or immediate value; only disassembled instructions are searched |
| `rea setup` | Configure agent integrations and optional analysis providers |
| `rea start-adb-activity <serial> <action>` | Start an intent with am start (action, URI, component, extras) |
| `rea start-adb-app <serial> <package>` | Start one installed app by resolving and launching its launcher activity |
| `rea stop-adb-app <serial> <package>` | Force-stop every process of one package |
| `rea trace <path> [query]` | Trace a literal feature through analyzed references. Supply at least one of the positional query or --query. Equal values are accepted; conflicts fail. |
| `rea trace-android-references <path> <className>` | Trace APK using nodes for a defined class/method or an externally invoked DEX method |
| `rea trace-application-feature <inputJson>` | Trace a typed seed through authenticated application Evidence JSON |
| `rea trace-dylib-resolution <path>` | Trace dyld load-path resolution for a Mach-O or every executable in an app bundle |
| `rea trace-javascript-semantics <inputJson>` | Trace bounded static semantic relations through authenticated application Evidence |
| `rea trace-native-ui-action <path> <action>` | Trace a compiled UI action selector to its native handler and direct callees |
| `rea trace-native-values <path> <procedure>` | Trace bounded native def-use and call dependencies |
| `rea trace-web-module-imports <manifestPath> <scriptIndex>` | Trace one captured script's native imports to URLs and captured source candidates |
| `rea trace-web-source-location <manifestPath> <scriptIndex> <sourceMapPath> <sourceMapUrl> <line> <column>` | Trace one retained script position through an explicitly selected local source map |
| `rea uninstall` | Remove REA-owned agent configuration and skill files |
| `rea uninstall-adb-package <serial> <package>` | Uninstall one package and its data from the device |
| `rea update` | Update this REA installation and verify the installed release |
| `rea validate-browser-scenario <inputJson>` | Validate one browser scenario without launching or attaching to a browser |
| `rea verify-managed-native-boundaries <inputJson>` | Verify managed P/Invoke declarations against authenticated native Evidence |
| `rea xrefs <path> [address]` | List bounded, untyped references to an analyzed address. For typed incoming references, use inspect-native-instruction at the target address where supported. Supply at least one of the positional address or --address. Equal values are accepted; conflicts fail. |

Run `rea --llms-full` for full manifest. Run `rea <command> --schema` for argument details.
