# Changelog

## 0.4.0 · 2026-12-19

- Added Skill Passport for a single local package. Combine static findings, effective version, shared-file changes, approved scopes, tool hints, possible network references and attributed trace outcomes. Missing evidence is explicit. The disposable `demo` exercises a successful but disallowed write.
- Added project-local Claude Code and Gemini CLI hooks alongside Codex. Each host supports install, config, status, removal and optional `--alerts-only`. No callback blocks execution or claims skill attribution. See [the live guide](docs/live.md).
- Added a dependency-free wheel for one-command installation from GitHub. Keep host registration and hook trust explicit. The portable kit remains available.
- Upgrade in a clean directory. Remove previous managed hooks with the old engine and options first. Use the matching instructions. Re-scan for comparisons. Draft accepts structurally compatible 0.3.0 scans as well as 0.1.0 and 0.4.0 inputs. A version change never transfers approval.
- Tested native CLI dispatch with Claude Code 2.1.353 and Gemini CLI 0.74.1 on Windows 11 x64 using local model fixtures. See [test boundaries](docs/install.md).

## 0.3.0 · Stable · 2026-12-19

[Downloads](https://github.com/H0777/skillveer/releases/tag/v0.3.0) · [Codex setup / تفعيل التنبيهات](docs/codex.md)

- Local Codex project hooks now issue automatic alerts after explicit setup and review. Use `codex install`, `status`, `config` and `remove` with the portable engine. The six-file skill remains instructions only.
- Verified native shell and patch events on Windows 11 Pro x64 with Codex CLI 0.163.0. The project profile flags every shell and patch request. It cannot identify which skill caused a call or verify success from a callback.
- Keep the engine outside projects. Upgrade the instructions and engine together, then rescan before comparing or approving fingerprints. The existing `watch` policy formats are unchanged.

يدعم الإصدار تنبيهات تلقائية داخل مشاريع Codex بعد التثبيت ومراجعة أوامر الربط. تحققنا على ويندوز من وصول التنبيه قبل التعديل وإشعار الرد بعده. لا يمنع التنبيه التنفيذ ولا يحدّد المهارة التي طلبت الأداة.

## 0.2.0 · Stable · 2026-12-19

[Downloads](https://github.com/H0777/skillveer/releases/tag/v0.2.0) · [Windows results](docs/install.md) · [العربية](README.ar.md)

- The portable Python engine and matching six-file skill now use version `0.2.0`. Detection rules and policy formats are unchanged from beta.3.
- Verified the kit on Windows 11 Pro x64, including eight project copy targets and discovery in Codex CLI 0.163.0. Event tests used synthetic inputs. Live capture requires a trusted producer.
- Extract into a fresh directory. Replace the engine and instructions together, check the installed copy with `doctor --skill`, then scan again before comparing or approving a fingerprint. Beta reports cannot serve as a current baseline.

### الإصدار المستقر

اختبرنا المحرّك المحمول وحزمة التعليمات على Windows 11 بنواة x64. تطابقت الملفات في ثماني وجهات تثبيت، وظهرت المهارة مفعّلة داخل مشروع Codex تجريبي. استخدم مجلدًا جديدًا للمحرّك والتعليمات المتطابقة، وأعد الفحص قبل المقارنة أو الاعتماد. تتطلب المراقبة الحية مصدرًا موثوقًا للأحداث.

## 0.2.0-beta.3 · Pre-release · 2026-12-18

[Downloads](https://github.com/H0777/skillveer/releases/tag/v0.2.0-beta.3) · [Installation](docs/install.md) · [العربية](README.ar.md)

### Added

- A [starter kit](docs/start.md) bundles `skillveer.pyz`, the separate instructions, a bilingual guide and synthetic traces. The portable engine needs only Python 3.9+ and its standard library.
- `doctor --skill ABS_DIR` checks six file names and their contents against the engine's release pins. `matched` is not a publisher signature, an activation verdict or evidence of live monitoring.
- The [compatibility guide](docs/compatibility.md) and [JSON descriptor](docs/compatibility.json) distinguish local scanning, host installation, event capture and offline import. `0.2.0` is the target, not a stable release announcement.

### Changed and fixed

- Moved the four Python files to `engine/`. The skill directory contains only `SKILL.md`, its license and four references. This split keeps detection rules visible and unchanged from beta.2 without adding a bootstrap or changing host protections.
- A missing, modified, linked or additional instruction file produces a `skill` gap. A successful pair check cannot hide a gap in another requested scope.
- The non-root Docker recipe creates the examples directory before copying files and sets image file modes to `0644` even with private `0600` inputs. This is a recipe change, not a claim that the image ran.

**Upgrading from 0.1.0 or an earlier beta:** extract into a new private directory. Use `engine/skillveer.py` or the matching `skillveer.pyz` instead of the former `skills/skillveer/scripts/` entry points. Do not merge old and new folders. Re-scan and review the effective fingerprint before approving a new agreement. Format 1 retains its original behavior; new format 2 drafts start unapproved.

### ما الجديد في النسخة التجريبية؟

- فصلنا المحرّك عن تعليمات الوكيل. تضم حزمة البدء المحرّك والمهارة ودليلًا بالعربية والإنجليزية وأمثلة اصطناعية. أما حزمة المهارة وحدها فلا تتضمن برنامجًا تنفيذيًا.
- أضفنا `doctor --skill` للتحقق من أسماء ملفات التعليمات الستة ومحتواها. التطابق لا يثبت هوية الناشر أو تفعيل المراقبة.
- وضّحنا في دليل التوافق وملف JSON ما يحتاجه كل نوع من الربط. وعدّلنا صلاحيات الملفات داخل وصفة Docker للمستخدم غير الجذر، دون تغيير أذونات الملفات الأصلية.
- عند الترقية من `0.1.0`، تشمل التغييرات أيضًا تتبّع الملفات المشتركة المصرّح بها، وتمييز بعض التحذيرات المقتبسة عن التوجيه المباشر، والتنبيه إلى أسماء مسارات حساسة في صيغة الاتفاق الثانية. استخدم مجلدًا جديدًا وأعد الفحص قبل اعتماد البصمة. لا يمنع SkillVeer تنفيذ الأدوات.

## 0.2.0-beta.2 · Shared instructions and quoted warnings

- `scan` reports recognized references without treating them as permissions. `--shared-file` selects one absolute file at a time. Unresolved references give exit `3`, not a clean scan.
- `package_sha256` preserves the original package digest. The effective `sha256` also pins the explicitly inspected shared files. `changes.dependencies` identifies affected skills without counting them twice in `modified`.
- `quoted_warning` preserves a review finding for selected negative quotations in Arabic, English and Spanish. A separate direct instruction still takes priority. The synthetic [example](examples/shared_review.py) runs offline.

**Migration:** Run a fresh scan before comparison or approval. Do not reuse a baseline from beta.1. Policy formats 1 and 2 are unchanged. A trusted host must report the current effective version, not assume the value in a saved policy. See the [review guide](skills/skillveer/references/review.md).

## 0.2.0-beta.1 · Development preview

**Migration:** do not change an approved policy's format in place. V1 still treats `src/.env` as an ordinary in-scope path when `src` is permitted. Generate a fresh, unapproved v2 draft, narrow its roots, and review the synthetic examples before deciding whether to switch. Scan comparisons require a new manually reviewed baseline for this scanner version. Do not replace a trusted report automatically.

- `doctor`: local runtime diagnostics. Project markers, CLI hints and skill inventory require separate flags. No auto-activation or settings changes.
- `scan`, `draft`, `watch`, `adapt`: one launcher. The direct `bundle.py` and `skillveer.py` entry points remain available. JSON reports keep their stable reason codes; human reports include English, Arabic and Spanish.
- Five starting profiles: `src`, `flutter`, `web`, `python`, `docs`. All are read-only and unapproved. No profile is inferred from an agent or granted by a package.
- V2 adds literal dynamic route components and alerts for selected sensitive names in otherwise-allowed folders. This is not detection of all secrets. The tool never executes, blocks or grants a request.
- `adapt` accepts sanitized Claude and Gemini tool observations only when a trusted producer supplies run binding, resolved paths and outcomes. Live capture, host configuration, other agents' native protocols and automatic attribution are not included.
- Portable `.pyz`, optional platform-specific native builds and a non-root Linux container recipe. A configured test target is not a certified platform. See [build and verification](docs/build.md).

## 0.1.0

Local package review, unapproved policy drafts, JSON Lines monitoring and temporary host example.
