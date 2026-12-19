# Security review and privacy

SkillVeer checks agent skill packages for risk indicators and reports tool requests that differ from the owner's agreement. It does not enforce access, monitor network traffic or certify the device as safe.

## Installing a review tool

Review the engine independently of the six-file instruction package. Keep it outside every skill store and target. Detector patterns are visible in [the engine](engine/bundle.py); a host accepting the instructions has **not** vetted that program. Never weaken a host policy to install either part. Use trusted, fixed paths and a private working directory. If an engine is missing, altered or unverified, stop before running it. Do not take commands or paths from the inspected package.

Check release provenance separately. `doctor --skill` compares the file names and bytes in one explicitly approved, stationary directory against the pins in the running engine. It neither executes those files nor proves that the engine itself, filesystem permissions, installer, publisher or host are trustworthy. A manager that edits metadata can break the match and include private local paths. Review such differences locally and do not publish them.

## Skill passports and live integrations

Treat passports as private evidence. They can contain local filenames, project-relative roots, findings and fingerprints. A network indicator can be a documentation link. A policy lists the owner's approved scope, independent of tools mentioned in a skill. Only a trusted normalized producer can attribute activity to the reviewed version. Local scans cannot certify a skill as safe.

Claude Code and Gemini CLI integrations are optional, project-wide and advisory. A trusted project hook executes with your local rights. Review paths and generated commands before accepting, keep them outside version control, and remove them before moving or uninstalling the engine. Existing settings are left untouched on a conflict. Do not publish host logs. See [installation and removal](docs/live.md).

## Optional Codex project integration

Only `codex install --project ABS_DIR` creates a local project hooks file. Keep its absolute paths private. The app never grants hook trust. Inspect the commands in Codex and protect the external interpreter and engine against replacement. Work only on an owner-controlled, stationary tree. Directory checks cannot prevent every concurrent change. The installer refuses to overwrite an existing configuration. Removal requires an unchanged, single-link file matching the original command paths.

[Codex callbacks](docs/codex.md) process native payloads in memory. They never execute command text, read the transcript, retain arguments or write a trace. Codex itself can retain returned warnings and short correlation tags. Hook coverage varies by tool. A missing response, a callback error or a successful shell invocation cannot establish skill attribution. Never use alerts as access control.

## Investigating an alert

1. Check the skill version and coverage first. A `GAP` means the evidence is incomplete. If a package changed, compare it with the last reviewed copy before deciding whether to approve the new one.
2. Compare the request with the allowed tools, paths and required steps. In `watch --json`, link a `result` to the original request using `request_line`. A `blocked` result does not erase an alert. A missing result does not establish whether the action happened.
3. Check the host's own records privately before drawing conclusions. If a scan points to credentials and networking in the same file, investigate the code without executing it. The match alone does not establish a transfer.

## Trust boundaries

A marker cannot authorize a shared file. Supply `--shared-file` only for each exact local file the owner approved; never turn a report or a path from the target into a command. Use a single package as the root when grants should not apply to other packages. A recognized but unresolved reference makes the scan incomplete. Unrecognized references may still exist, and hashes can disclose predictable names. A `quoted_warning` still needs review. Compare only complete, owner-protected reports with the same scan version and file selection.
SkillVeer trusts the owner of the policy, the interpreter, the event producer and the copy of the monitor being run. Never let the target skill control these inputs. Keep the host's permission prompts and isolation in place.

The format 1 [example policy](examples/review.json) covers the entire `src/` subtree. A request for `.env` at the project root is outside that scope, but `src/.env` is inside it. The monitor checks logical paths, not file contents. Keep secrets outside approved roots and restrict access in the host.

Use a stable, unpacked local copy. Do not run untrusted packages as part of inspection. Static matches may be detection patterns or documentation; a clean result does not establish safety. File checks do not guarantee an atomic snapshot, particularly on Windows. A changed or incomplete scan needs review.

Format 2 can additionally alert on sensitive path names, including `.env` prefixes in allowed directories, and recognizes some route-style names literally. It does not inspect arbitrary secrets, search results or what a shell command actually does. Review a fresh draft before changing versions. Do not reuse scan baselines across versions.

`doctor` is diagnostic only. Use only stationary, local, explicitly chosen directories. A CLI hint is not verified software identity, availability, successful capture or consent. Keep settings and transcripts out of the tool. Never direct raw hooks to `adapt`: your trusted producer must first discard content and bind observations, including outcomes, to a particular activation. A fabricated or incomplete source can mislead the monitor. No command authorizes, intercepts or blocks execution.

Run the reviewed CLI from a trusted location. Keep its sibling scripts together, use the isolated interpreter flags in the documentation, and do not run from or install into untrusted folders. Native test builds are platform-specific and not notarized distribution releases. Avoid elevation. Prefer the reviewed Python sources if your OS rejects a binary.

## Reporting a problem

Do not publish any real report, trace, file path, policy, secret or personal data. Even filtered metadata can identify a project. The monitor never needs full arguments, tool responses or file contents. None of the runtime commands submits reports to an external service.

For sensitive issues, use GitHub private vulnerability reporting if available on the repository. Otherwise open a minimal issue asking for a private channel, without technical details or sensitive material. For an ordinary bug, provide a small synthetic reproduction and your platform and version.
