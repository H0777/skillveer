# Compatibility doctor · SkillVeer 0.2.0-beta.3

Use the owner-verified CLI outside the inspected package. These examples are for a human in a trusted source checkout with Python 3.9 or newer. For agent use, substitute the absolute invocation agreed with the owner as explained in SKILL.md:

```sh
python3 -ISB engine/skillveer.py doctor
```

The standalone equivalent is `python3 -ISB engine/sv_doctor.py`. On Windows replace `python3` with `py -3`. With no scope flags, doctor reports the runtime without inspecting a project, agent commands or skill stores. It does not install anything, change settings, run hosts or start monitoring.

## Choose what to inspect

Use only stationary, offline local folders. Replace the example paths before running. Each check is optional; combine them in one invocation if useful.

```sh
python3 -ISB engine/skillveer.py doctor --skill "<absolute-instructions-directory>" --json
python3 -ISB engine/skillveer.py doctor --project ./demo --lang es
python3 -ISB engine/skillveer.py doctor --skills-root ./review-copy --ar
python3 -ISB engine/skillveer.py doctor --agents --json
```

- `--skill DIR` is a separate, explicit **file-content** check. Choose one physical, absolute path to the installed SkillVeer instructions, not a store, repository root or arbitrary target. It compares the exact names and SHA-256 of `SKILL.md`, `LICENSE` and the four Markdown references with the pins in this engine. No path from those files is followed. Use a stationary local copy only. A missing, edited, linked, added or different-version member, a different line ending or an unreadable copy means `exit: 3` and a `skill` gap. Stop and inspect the discrepancy. Never edit an installation or remove an extra file just to obtain a match.
- `skill: matched` with exit 0 confirms the requested layout and file bytes only. This does not attest to the publisher, permissions, engine integrity, host registration or monitoring. The field is absent unless the check succeeds. With no independent trust in the engine, do not run it even for this check.
- `--project DIR` checks immediate regular filenames only. For example, `pubspec.yaml` suggests **Flutter/Dart**, not necessarily Flutter. `package.json` and `next.config.mjs` together yield **Node.js** and **Next.js**. Other labels include `.NET`, `CMake`, `Elixir`, `Go`, `Gradle`, `Maven`, `PHP`, `Python`, `Ruby`, `Rust` and `Swift`. No manifest parsing, dependency checks or recursive search.
- `--skills-root DIR` counts regular `SKILL.md` markers in the selected folder and its immediate child folders. Child checks use the filesystem's lookup rules for that one name. No package contents or names appear in the report. A count is not a scan.
- `--agents` checks fixed command names on `PATH`: `hermes`, `codex`, `claude`, `gemini`, `opencode`, `cursor` or `cursor-agent`, `copilot` and `cline`. It checks execute bits on POSIX or `.exe`, `.cmd`, `.bat` and `.com` on Windows. These are **hints**, not proof of installation, identity, permissions or integration. A missing hint does not establish absence.
- `--lang en` (default), `--lang ar` (also `--ar`) or `--lang es` selects the human report. `--json` keeps the same keys and labels in every language.

## Results and limits

`0` means the requested checks completed, **not** that anything is trusted. `2` means invalid arguments. `3` means incomplete: check `gaps` for the affected scope, for example `project` for a missing directory. A supplied path that does not exist differs from omitting the required argument after a flag (`2`).

JSON includes `version`, sorted `projects`, `monitoring` (always `unverified`), `gaps` and the numeric `exit`. Runtime reports include `system` (macOS, Linux, Windows or other), `python` and `isolated` (Python's `-I` flag). `event_source: host_required` and `blocking: false` describe the limits of observation. `offline_imports` names the formats in the complete distribution, not detected agents, installed hooks or an integrity check. `projects` is empty when no project was requested, no names matched or the check failed. Check `gaps` first. `skills` is a count only after a completed store check. `agents` can retain hints from accessible locations even if another lookup failed. No raw input paths or discovered filenames are returned. Keep even this metadata private.

- Apart from the six files explicitly selected with `--skill`, doctor checks metadata only. It does not parse host settings or look for credentials. It uses `HOME` (`USERPROFILE` on Windows) to exclude the home itself. Filesystem roots, `..`, UNC and device paths, symlinks, reparse points and special entries are refused. POSIX uses no-follow directory descriptors. Windows checks components on fixed or RAM drives; those checks are not atomic. Avoid network mounts and automounted paths, including in `PATH`: a local-looking mount cannot always be distinguished from a local disk.
- Each selected folder has a 1,024-entry limit. Paths are limited to 4,096 input characters and 64 components including the anchor. `--agents` accepts at most 64 `PATH` entries and 16,384 characters total. Use absolute directory entries; empty, relative, missing or unsafe entries make the result incomplete.

## Next step

Run [scan](review.md) on one unpacked skill. Review the findings and the unapproved `draft` before deciding whether to approve it. [watch](events.md) requires trusted events from the host; doctor cannot verify their source or coverage.

**العربية:** استخدم `--ar`. يقارن `--skill` ملفات التعليمات الستة بالمحرّك الموثوق بإذن صريح، ولا يثبت تفعيل المهارة. افحص مهارة واحدة باستخدام `scan` ثم راجع المسودة التي ينشئها `draft` قبل اعتمادها. يتطلب `watch` أحداثًا موثوقة من المضيف، ولا يؤكد هذا الفحص تشغيل المراقبة.

**Español:** Usa `--lang es`. Con permiso explícito, `--skill` compara los seis archivos con el motor verificado. No confirma la activación. Examina una habilidad con `scan` y revisa el borrador generado por `draft` antes de aprobarlo. `watch` requiere eventos de confianza del agente anfitrión. Este diagnóstico no confirma que haya supervisión.
