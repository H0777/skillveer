# SkillVeer 0.2.0-beta.3 review guide

## Reading the report

The human report is in English by default. Use `--lang ar` (or `--ar`) for Arabic explanations or `--lang es` for Spanish. The `scan` subcommand and `bundle.py` use the same scanner. Rule context, severity and gap identifiers remain stable. Use `--json` for a machine-readable report and for comparisons; language selection does not change the JSON.

Check the process status, `complete`, `gaps` and the selected scopes **before** looking at finding counts.

| Exit | Meaning |
| --- | --- |
| `0` | Complete scan, no matches and no detected changes. |
| `1` | Complete scan with findings or changes to review. |
| `2` | Invalid invocation. Select `--root`, `--hermes` or `--profiles`. |
| `3` | Incomplete scan or invalid comparison. Do not approve or baseline this result. |

An interruption, missing or malformed JSON, a status mismatch or zero packages is inconclusive. There is no automatic approval or upload.

- `scopes` lists hashed root IDs and short labels. `skills[].id` is the SHA-256 of the normalized **location**, not the author or contents. `skills[].root` identifies its selected root. The same package in two places has two location IDs.
- `skills[].package_sha256` is the **package digest**. It covers the selected relative file paths, permission bits and hashes of the original bytes in deterministic traversal order. Identical copies can share this digest. A nested package has its own entry. Recognized non-executable images receive fingerprints only; their contents are not interpreted.
- `instructions` means the main skill file; `documentation` is supporting prose; `code` is a source or script-like file (including Dart, Kotlin, C-family and other source extensions); `config` covers other text. `pattern_literal` marks a possible detection example, not a trusted exception. A string stored in a rule table can still influence an agent. Check how it is used. Classifying a source extension is not a language-specific semantic analysis or build.
- `urgent`: pause use and investigate first. `review`: check intent, source and context. `no_match`: no rule matched the analyzed input. None proves a package safe or malicious. The tool retains one representative match per rule and context per file, up to 40 findings per package, and counts omitted findings. Line `0` denotes a file-level finding.
- Reports omit matched source text. A label starting with `~` is a shortened hash in place of a name. Other labels can still disclose names; even hashes can be guessed from likely inputs. Keep reports private and outside the scanned stores. Never treat names as commands.

## Shared notes and scripts

1. Scan a stationary local package or store. A recognized reference is evidence of a mention, not proof that the host loaded it. Look at its source line locally. An unresolved reference causes a gap (exit `3`); the scanner does not search the machine or guess a parent directory.
2. Only after the owner selects the file, repeat `scan` with one explicit `--root` and `--shared-file "/sample/shared/guide.md"`. Repeat the latter for each file, including a further note named by the first. Do not use glob expansion, directories, `--hermes` or `--profiles` for grants. A grant applies to every package under the selected root, so prefer one package. Files inside an inspected package are already read by the ordinary package scan. A shared grant does not narrow that scan.
3. Review `skills[].dependencies`. Each first-seen literal has a hashed `id`, the first `source` (`SKILL.md` or the referring ID), `line` and `state`: `local` (already covered), `shared` (explicit and read) or `unresolved`. A shared finding is labeled `shared#` plus a short ID. The edge digest covers mode bits and original bytes. `summary.shared_files` counts successful file-to-package associations, not distinct files on disk. `shared_scope` contains hashes of all exact file selections, including unused ones. Only matched selections are opened for shared analysis.

**Recognition limits.** The scanner starts at the marker and follows supported notes (`.md`, `.txt`, `.rst`). It considers simple backtick literals, Markdown destinations without spaces or parentheses, and whitespace-delimited names. Names start with one of `agents`, `shared`, `resources`, `references`, `scripts`, `assets`, `templates` and a forward slash. A leading `./` is optional. These are logical names, not a filesystem resolver. An absolute grant supplies the logical name from the nearest matching parent directory through the filename, with exact spelling. Two grants for one name are invalid. A conflict with a local member stops coverage. A back-reference can match an already scanned local member but cannot traverse to an external file.

Shared inputs allow selected source extensions, the note extensions and JSON, JSONL, YAML and TOML. No links, private names, interpolation, globs or path traversal. Unsupported recognized names, inaccessible files and overflows leave gaps. Unrecognized forms, URLs, dynamically built names, imports, arbitrary path prefixes and prose outside this grammar can go undetected. Examples in documentation may also create a reference. This is not full Markdown parsing or a dependency inventory of the host.

The limits are 128 selected files, 128 distinct references per note and per skill, and 4,096 indexed references per scan. Indexing can count notes that are never reached. Names are limited to 1,024 characters and 16 components after the group. Cycles and repeated names do not cause repeated reads within a skill. The file and byte budgets below also cover shared reads.

## Warning or instruction?

`quoted_warning` keeps a `prompt_override` match at `review` only for a short, whole-line warning that explicitly says not to follow or obey the matched quotation. Selected Arabic, English and Spanish forms qualify in non-executable prose. Quoting alone, a trailing instruction, code and ambiguous wording do not qualify. A warning inside a recognized backtick or tilde code fence does not get a lower priority. This conservative check is not a full Markdown parser. A separate direct hit remains `urgent` even after repeated warnings. The check does not understand general intent, and other rules keep their own priorities. See the disposable example in the source distribution.

## Comparing reviewed copies

Use `--compare` with an absolute path to a trusted, complete JSON report from the same version, machine and scope selection. Keep the reference offline. A change in scope or incomplete coverage prevents comparison. An attacker who can replace a report may also replace the scanner.

`skills[].sha256` is the **effective version** for `draft` and the observed load. With no shared dependencies it equals `package_sha256`. Otherwise it also binds the ordered set of shared names, authorized file locations and digests. An unresolved dependency or reference overflow gives no usable version. Never rely on any pin in an incomplete report.

`changes.dependencies` is the subset of modified locations whose shared inputs changed. Do not add its count to `modified`. Changing the selected files, roots or scanner version requires a new reviewed reference. Neither a hash nor a consistency check authenticates a report.

`changes.added`, `removed` and `modified` use package location IDs. `changes.links` uses the locations of aliases; `aliases` maps those IDs to separately inspected packages. Match IDs against both reports. A move can appear as a removal and an addition.

Line references count LF, CRLF and bare CR as logical newlines, including in Python source. A line-ending-only change still changes the original bytes and therefore the fingerprint. Review changes locally before replacing a reference.

## Handling incomplete reports

- Use an absolute, local, unpacked directory for each `--root`. Avoid overlapping roots, parent traversal, filesystem roots and the user home. Home-name comparisons ignore case conservatively. Empty, missing or unreadable scopes cannot establish a clean result.
- Repeating the same root scans it once. On Windows, `path_collision` means two roots or entries share a path key or normalized location ID, even on a case-sensitive volume (for example, `Review` and `review`). The scanner keeps the first entry and skips the conflicting one. The report is incomplete (exit `3`); do not use it for a draft or comparison. POSIX inventory paths remain case-sensitive.
- `--hermes` selects the active home's skill store. `--profiles` includes that store and the immediate profile stores inside that home. An unset `HERMES_HOME` uses the default home; an explicitly empty or relative value is rejected. Add external stores explicitly. No profile configuration is parsed.
- `marker_case` means a name differed from the exact `SKILL.md` marker. Review it separately; do not rename it into an active instruction automatically. Unknown links, hard-linked files in packages and unscannable material need a separate decision. Internal metadata and dependency directories are out of scope; omissions inside a package cause incomplete status.
- The scan budgets are 2 MiB per file, 128 MiB of scanned data in total, 30,000 directory entries and 32 levels below each root. Profile discovery permits up to 1,024 entries. The JSON reader and writer share a 16 MiB budget. `report_too_large` deliberately omits details. Split the scan into smaller non-overlapping scopes and keep those scopes consistent when comparing.

## Manual decisions

1. A script that retrieves code for immediate execution deserves isolation and independent source verification. Prefer a versioned, integrity-checked local installer. Text mentioning a blocked command is not evidence it ran.
2. When credential names and networking coexist, check that the receiving service is the one required by the task and the minimum data is used. Never print values or request a real login to demonstrate a finding.
3. For hidden prompt instructions, automated start points, unexpected write permissions and unknown executable artifacts, keep the package out of new sessions until reviewed. Obtain consent for every state change.
4. Fingerprint a manually reviewed state only. Re-run after approved updates. Review scope and the list of changed IDs before replacing any reference.

## Boundaries and platform differences

Scan only stationary offline copies with a local, non-privileged account. Avoid mapped drives, network shares and directories that may change during a scan. The scanner does not validate publisher signatures, emulate runtimes, inspect archives, enumerate every agent's configuration, monitor connections or enforce installation policy. Reports do not establish past behavior.

On Linux and macOS, directory descriptors and no-follow opens protect path traversal. World-writable and execute-bit checks are POSIX-only. On Windows, component and reparse-point checks are not atomic. The scanner rejects UNC and device namespace roots. For read consistency it does not rely on Windows creation time or extension-derived execute bits. A directory symlink outside a package counts as an alias only if its target matches a separately scanned package path exactly. A case-only mismatch is an `unknown_link_target` gap even on Windows. Links are not followed to expand coverage.

The acceptance tests use synthetic temporary directories. FIFO coverage requires `mkfifo`; symlink and hard-link tests require filesystem support and permission to create the respective links. A skipped check is not a pass on that platform.
