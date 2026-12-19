# Install and check SkillVeer 0.4.0

[English overview](../README.md) · [العربية](../README.ar.md) · [دليل الحزمة / Starter kit](start.md)

## Install the published wheel · التثبيت بأمر واحد

Windows PowerShell with Python 3.9+ from a trusted directory outside the project, without an active virtual environment.

```powershell
py -3 -m pip install --user --no-deps "https://github.com/H0777/skillveer/releases/download/v0.4.0/skillveer-0.4.0-py3-none-any.whl#sha256=35f013ef58cf4bc3bb7a54896587195cfd7b8ed87b1622d798f971a2d3f64131"
```

With pipx on macOS or Linux use the following command. On Windows you can also use pipx if already installed.

```sh
pipx install "https://github.com/H0777/skillveer/releases/download/v0.4.0/skillveer-0.4.0-py3-none-any.whl#sha256=35f013ef58cf4bc3bb7a54896587195cfd7b8ed87b1622d798f971a2d3f64131"
```

Run `skillveer demo` or `py -3 -m skillveer demo --lang ar` on Windows. A dedicated virtual environment can use `python -m pip install --no-deps` with the same URL. The URL pins the GitHub artifact. No PyPI publication is required. To find the bundled instruction directory, use the installing Python's `-m pip show -f skillveer` and look under `Location` for `skillveer/skills/skillveer`. Do not install the engine inside a skills store. Host registration and hook permissions are separate, explicit choices. Remove managed hooks before switching versions or using `py -3 -m pip uninstall skillveer` or `pipx uninstall skillveer`.

يثبّت الأمر المحرّك وتعليمات المهارة ضمن حزمة Python. لتفعيل تنبيهات المشروع راجع [الربط والإزالة](live.md) واختر الوكيل المطلوب. أزل الربط بالنسخة القديمة قبل الترقية.

## Choose the smallest setup

If your host is not listed, use the [capability guide / أسس التوافق](compatibility.md) to pick a setup. The installation results below apply to the named builds and steps only.

| Goal | Required | Not required |
| --- | --- | --- |
| Scan a local package or replay a trace | Verified `skillveer.pyz` with Python 3.9+, a matching native build, or the six files in `engine/` | A host, Node, credentials or installing a skill |
| Give an agent the review procedure | A host-approved install of `skills/skillveer`, permission to run the separately verified CLI, and a specific scope | A plugin, a service or a download on first use |
| Get live alerts in Claude Code, Gemini CLI or Codex | [Review and enable project hooks](live.md) with the separate CLI | A background service or manual event bridge |
| Compare skill-specific behavior as it happens | A trusted producer of correctly attributed and sanitized events and a reviewed agreement | No capture is bundled; do not substitute raw hook logs |

The instructions follow the Agent Skills layout.[1] The directory is deliberately **not a Python application**. It contains `SKILL.md`, `LICENSE` and four files in `references/`. The source of the standalone scanner, including the rules that recognize sensitive operations, is [visible here](../engine/bundle.py). Host approval of one component is **not** approval of the other. If an owner or host blocks a component, stop. Never change source trust, force installation, or use a different installer to override the decision.

## Use a verified release pair

Choose `SkillVeer-0.4.0-kit.zip` from the [tagged release](https://github.com/H0777/skillveer/releases/tag/v0.4.0). It contains the portable engine, the matching instruction directory, a bilingual guide and synthetic examples. For instructions only, choose `SkillVeer-0.4.0-skill.zip`. The source archive contains `engine/` instead of the built `skillveer.pyz`.

1. Verify the origin of the archive first. If supplied separately by a trusted maintainer, compare SHA-256 before extraction. A checksum from the same download is a corruption check, not proof of origin. Do not run an unknown binary just to see what version it prints. Use a new private directory outside the destination and any review targets. Do not overlay older releases.
2. Test the engine with `python3 -ISB skillveer.pyz doctor --json` in the kit, `python3 -ISB engine/skillveer.py doctor --json` in the source tree, or `./skillveer doctor --json` in the macOS test build. On Windows use `py -3` in place of `python3`. Check `version`, `exit` and `gaps`. The standalone engine requires no agent. For a no-install walkthrough see [the quick start](start.md).
3. For a host that permits a project-level install from a local directory, use the approved installer **from the destination project**. Review its version, the selected agent, and the destination before accepting. Never install the whole kit into a skills store. The following is a local directory example with the `skills` CLI.[19] The installer may access npm and create a project lockfile referencing the local source. Keep the lockfile private and out of commits unless reviewed. We tested Node 24.19.0; the tested installer declares Node `>=22.20.0`.

```sh
npx skills@1.11.0 add "/absolute/path/to/kit/skills/skillveer" --skill skillveer --agent codex --copy
```

4. Substitute the real paths, not names taken from inspected content. From the verified kit **outside the project**, compare the actual host copy with the pins in the engine. Do not use a symlink. Recheck if the copy changes:

```sh
python3 -ISB skillveer.pyz doctor --skill "/absolute/path/to/project/.agents/skills/skillveer" --json
```

Require `skill: matched`, exit `0` and `gaps: []`. This opt-in check reads six documents only, not host configuration. It verifies names and bytes, not authenticity, OS permissions, activation or monitoring. A missing or different file, a link, a renamed marker, extra metadata, or a changed line ending may produce `3`. Stop and review; do not edit the files to silence the check. `--skills-root` is a separate marker count; `--agents` only gives PATH hints. See [doctor](../skills/skillveer/references/doctor.md).

5. Check the host's enabled list in a fresh session. Confirm it can read the marker and `references/doctor.md`. Give it the absolute path of the independently trusted engine, an approved Python interpreter if needed, and a single approved folder. A useful first request: “Use SkillVeer only on this test skill. Check the engine version and report coverage and gaps. Do not run anything in the target, install software, or alter settings.” Check the resulting report yourself. A trace is not available unless a trusted producer actually supplies one.

## Windows 11 Pro x64 · 0.4.0

We exercised the real Claude Code 2.1.353 and Gemini CLI 0.74.1 command-line programs in isolated project directories. A local test endpoint supplied deterministic model responses with dummy credentials. Each CLI ran its native file reader against ordinary text in a disposable file named `sample.pem`. Both reported session start, a sensitive-path alert and an unverified post-tool notice. The next model request contained the expected dummy file contents. We checked installation, status and removal. This tests native host dispatch on Windows. It does not exercise a hosted model account, a real credential or every interactive UI. No raw host logs are published.

اختبرنا برنامجي Claude Code وGemini CLI الفعليين على ويندوز باستخدام ردود نموذج محليّة محاكية. نفّذ كل منهما قراءة ملف تجريبي وظهرت تنبيهات الخطافات. لا تعني هذه النتيجة اختبار حسابات سحابية أو جميع أنواع الأدوات.

## Previous Windows 11 Pro x64 results · 0.3.0

Verified [direct Codex project alerts](codex.md) with CLI 0.163.0 and Python 3.12.10. The native shell and patch raised alerts before execution. Removing the configuration cleared all three project hooks on reload.

### Instruction package checks across eight agent harnesses

Using the published `SkillVeer-0.3.0-kit.zip`, we tested each target independently with `skills@1.11.0`, Node 24.19.0 and CPython 3.12.10. Each test copied the local skill into an empty Git project under a separate temporary profile. No global installation was used. The source and destination paths included Arabic characters and spaces.

| Installer targets | Project destination | Verified by the standalone engine |
| --- | --- | --- |
| Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode, Cline | `.agents/skills/skillveer` | All six files matched at each target |
| Claude Code | `.claude/skills/skillveer` | All six files matched |
| Grok | `.grok/skills/skillveer` | All six files matched |

For each copy, `doctor --skill` reported `matched`, the local scan finished with six files and no gaps, and replaying the same bundled synthetic trace produced one expected alert. These checks cover the installer and engine. They do not establish live capture, discovery or a conversation inside each application.

### Event processing without Codex

The [example harness](../examples/host.py) streamed requests to `watch` on Windows. It received a read-only alert before writing to a temporary file and verified the change afterwards. Separately, `adapt` checked the synthetic [Claude Code](../examples/claude.jsonl) and [Gemini CLI](../examples/gemini.jsonl) fixtures with zero gaps. The former raised one expected alert and the latter matched. Both were offline replays.

## Earlier tests · Windows 11 Pro x64 · 0.2.0

Tested with CPython 3.12.10, Node 24.19.0 and `skills@1.11.0`. Each copy used the local kit, a separate disposable profile and an empty Git project. Both source and destination paths included Arabic text and spaces.

| Check | Result |
| --- | --- |
| Project copies for `codex`, `cursor`, `gemini-cli`, `github-copilot`, `opencode`, `cline` | All six targets produced `.agents/skills/skillveer` in their respective projects. |
| Project copies for `claude-code` and `grok` | The installer used `.claude/skills/skillveer` and `.grok/skills/skillveer` respectively. |
| Portable engine against each copy | `doctor --skill` matched all six files. `scan` completed without gaps. Replaying `drift.jsonl` raised one expected alert. |
| Codex CLI 0.163.0 | A fresh local app server listed one enabled, repository-scoped `skillveer` from the installed path with no discovery errors. |

Only Codex discovery was checked. These tests did not run a model conversation or capture live events.

## Earlier tests · 0.2.0-beta.3 · macOS arm64

The `skills@1.11.0` rows describe **copy destinations**, not a successful conversation, live hooks or vendor certification. Each run used its own empty Git workspace and home, with networking and telemetry disabled, a verified local installer cache and an explicit target. The test harness accepted only the predetermined copy in that empty workspace. An independent engine checked the installed bytes, scanned that copy, and replayed the bundled synthetic alert. These are engine checks outside the host.

| Route | Verified locally | Limit |
| --- | --- | --- |
| Hermes Agent 1.0.6 · local Hub stages | Default `community` policy rejected the combined beta.2 and allowed the six-file beta.3. Verified quarantine, installation, lock, listing, marker and four references in an isolated home, then a fresh process. | Local release bytes entered at quarantine, **not** an end-to-end remote beta install. The public identifier was checked separately. No host protections changed. |
| `skills` · `codex`, `cursor`, `gemini-cli`, `github-copilot`, `opencode`, `cline` | Each independently produced `.agents/skills/skillveer` with six identical files. | A shared destination can affect several hosts. Do not run a second install over it. |
| `skills` · `claude-code` | `.claude/skills/skillveer`, six identical files. | Installer and standalone CLI only. |
| `skills` · `grok` | `.grok/skills/skillveer`, six identical files. | Installer and standalone CLI only. |
| `gh` 2.103.3 · `skill install --from-local`[12] | In the Codex trial it rewrote frontmatter and inserted a local source path. `doctor --skill` returned `3` as intended. | Not a byte-preserving install. Do not publish that metadata or treat it as a matching pair. |

## Default-branch installers are not version pins

The short command `npx skills add H0777/skillveer --skill skillveer` follows the public repository and can select a different release. It installs the **instructions** for a split release, not an engine. Review the revision and the manager's destination and copy options. To select this release, use the reviewed files from the tagged kit above where the host permits them, not an unpinned install.

For Hermes, the native Hub workflow is separate.[11] Inspect first with `hermes skills inspect H0777/skillveer/skills/skillveer`. Only after confirming that the resolved revision really contains the intended package, and with owner approval, request `hermes skills install H0777/skillveer/skills/skillveer`. A tag does not change which revision an unpinned identifier selects. Review the host scan. A preview does not verify every file. Stop on refusal. The local Hub test does **not** attest to the remote download of this release.

## Upgrade or remove

Keep the old reviewed release separate. Use a clean destination, do not merge old `scripts/` with the new instructions, and verify the pair again. Update any previously reviewed **source** invocations to `engine/skillveer.py`. Re-scan before comparison and review any new agreement. A policy for an older fingerprint is not approval for this one. Remove only the named skill in the same manager and scope after reviewing local changes. Remove the standalone program separately only if no one else uses it. No global setup, profile rewrite or background process is needed.

## خلاصة نتائج التثبيت

- في الإصدار `0.3.0` على ويندوز، ثبّتنا ملفات التعليمات الستة في مشاريع تجريبية مستقلة لاستهداف Codex وCursor وGemini CLI وGitHub Copilot وOpenCode وCline وClaude Code وGrok. تطابقت الملفات في الوجهات الثماني واكتمل فحصها المحلي دون فجوات. لم نختبر جلسة حية في كل برنامج.
- أرسل [مضيف تجريبي مستقل](../examples/host.py) الأحداث لحظيًا إلى `watch` وحصل على التنبيه قبل الكتابة. واختبرنا `adapt` على عينتين اصطناعيتين من صيغتي Claude Code وGemini CLI دون الاتصال بالبرنامجين.
- اختبرنا أيضًا [تنبيهات Codex المباشرة](codex.md) داخل جلسة فعلية على ويندوز.
- على Windows 11 بنواة x64، تطابقت ملفات الإصدار `0.2.0` الستة في ثماني وجهات تثبيت مستقلة بمسارات عربية. ظهرت المهارة مفعّلة في قائمة Codex CLI 0.163.0 داخل المشروع. لم نختبر محادثة أو مراقبة حية.
- تعود نتائج Hermes و`gh` أدناه إلى اختبارات النسخة التجريبية على macOS.
- وافق فاحص Hermes على حزمة التعليمات المحلية بعد فصل المحرّك. تحققنا من التثبيت والقراءة في بيئة تجريبية، لا من جلب هذا الإصدار من GitHub. وجود وسم للإصدار لا يضمن أن يختاره Hub. تأكّد من النسخة التي يجلبها، وتوقّف إذا رُفضت.
- غيّر `gh` مقدمة الملف وأضاف مسارًا محليًا. رفض فحص التطابق تلك النسخة. لا تنشرها ولا تعدّلها لتبدو متطابقة. احفظ ملفات القفل والتقارير محليًا.
- للمحرّك المستقل لا تحتاج إلى Node أو حساب. للتثبيت الاختياري اتبع [دليل البدء](start.md). المراقبة الحية تحتاج إلى مصدر أحداث موثوق ولا تعمل بمجرد التثبيت.

## Sources

[1] https://agentskills.io/specification
[11] https://hermes-agent.nousresearch.com/docs/user-guide/features/skills
[12] https://cli.github.com/manual/gh_skill_install
[19] https://raw.githubusercontent.com/vercel-labs/skills/main/docs/commands.md
