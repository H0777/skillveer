# SkillVeer 0.4.0 · Live alerts and skill passports

## إعداد تنبيهات المشروع

ثبّت المحرّك في مكان موثوق خارج المشروع. اختر أمرًا واحدًا بحسب الوكيل من الأمثلة أدناه واستبدل المسار بمجلد مشروع محلي تملكه. افحص الأوامر في ملف الإعدادات الناتج وراجع طلبات الثقة داخل الوكيل. افتح جلسة جديدة. اختبر قراءة ملف تجريبي اسمه `sample.pem` يحتوي على نص عادي فقط. توقّع `ALERT read sensitive_path` في Claude Code وGemini CLI ثم إشعار الاستجابة عند ورودها. لا تستخدم مفتاحًا حقيقيًا.

التنبيهات تخص المشروع كله. لا يربط الخطاف الطلب بمهارة بعينها ولا يوقف التنفيذ. غياب التنبيه لا يثبت سلامة العملية. استخدم `--alerts-only` لإخفاء إشعارات القراءة العادية والاستجابة مع إبقاء التنبيهات وفجوات التغطية. استخدم الخيار نفسه عند فحص الإعداد أو إزالته. عند التعارض يحتفظ المثبّت بالملف الموجود. لا ترفع إعداداتك إلى Git لأنها تتضمن مسارات محلية.

## Choose one host

Use an owner-controlled Python 3.9+ installation outside the project. These examples use the installed CLI. From the extracted kit replace `skillveer` with `py -3 -ISB .\skillveer.pyz` on Windows or `python3 -ISB ./skillveer.pyz` on macOS and Linux. Use an absolute project directory on a local disk. Do not use a home directory, filesystem root, network share or linked folder.

```powershell
skillveer claude install --project "C:\Work\demo"
skillveer gemini install --project "C:\Work\demo"
skillveer codex install --project "C:\Work\demo"
```

| Command | Project file | Native callbacks |
| --- | --- | --- |
| `claude` | `.claude/settings.local.json` | SessionStart, PreToolUse, PostToolUse, PostToolUseFailure |
| `gemini` | `.gemini/settings.json` | SessionStart, BeforeTool, AfterTool |
| `codex` | `.codex/hooks.json` | SessionStart, PreToolUse, PostToolUse |

Inspect the installed commands before trusting them through the host's normal controls. Restart the session. Keep machine-specific files private. On Windows use a host version supporting PowerShell command hooks. Respect any host or organization refusal. Review the [Claude Code reference](https://code.claude.com/docs/en/hooks), [Gemini CLI reference](https://geminicli.com/docs/hooks/reference/) and [Codex guide](codex.md).

If the installer reports `conflict`, it made no replacement. Run `skillveer claude config` (or the matching host) to inspect the proposed definitions. If you choose to merge manually, preserve unrelated keys and existing hooks and avoid duplicates. The manager deliberately recognizes only its own exact file. Manual integrations also require manual removal. Keep the interpreter and engine paths stable. Remove the old configuration with the original version and options before upgrading or uninstalling.

```powershell
skillveer claude install --project "C:\Work\demo" --alerts-only
skillveer claude status --project "C:\Work\demo" --alerts-only
skillveer claude remove --project "C:\Work\demo" --alerts-only
```

Use the same mode for all three commands. `configured` confirms the file on disk. Verify execution independently with a synthetic request. In a new trusted test project for Claude Code or Gemini CLI, put ordinary dummy text in `sample.pem` and ask the host to use its native single-file read tool. Check for `ALERT read sensitive_path` before the read. In normal mode a later response is labeled `outcome_unverified`. Host output modes can display notices differently. Terminal calls, writes, network tools and unknown tools are flagged. Reading an ordinary filename is a notice with unverified scope. Name checks do not resolve links or inspect file contents. Codex retains its separate fixed review profile. Quiet mode hides routine reads, matches and responses. Failure notices and gaps remain visible.

The handler returns a warning or an empty JSON object. No permission or block decision is sent. The host determines whether a tool runs and which events are delivered. Commands, paths, tool results and transcripts are never added to the notice. A new process handles each event. It keeps no request database and cannot prove completeness or skill attribution. The 1 MiB input limit, malformed data and stale hook versions produce generic gaps. Claude Code supplies a tool-use identifier. Gemini CLI notices do not invent one. Existing host logging and retention rules apply.

## جواز أمان المهارة

يعرض `skillveer demo --lang ar` مثالًا مؤقتًا. لفحص مهارة حقيقية اختر مجلدًا واحدًا. أضف اتفاقًا معتمدًا وسجل أحداث موثوقًا فقط عند توفرهما. استخدم تقرير فحص سابقًا من النطاق وإصدار المحرّك نفسيهما للمقارنة. لا يفترض الجواز أن الصلاحيات المعلنة مُنحت أو أن رابطًا في الملف دليل على إرسال البيانات. احتفظ بالنتيجة محليًا.

## Build a passport

```powershell
skillveer demo
skillveer passport --root "C:\Skills\review" --lang ar
skillveer passport --root "C:\Skills\review" --compare "C:\Private\prior.json" --policy "C:\Private\policy.json" --events "C:\Private\events.jsonl" --json
```

- Use one stationary unpacked skill directory. For a shared reference, review it first and explicitly grant one exact absolute `--shared-file` per file. Keep the baseline, policy and events outside the skill.
- `--compare` accepts a complete trusted `scan --json` report from this release with identical scope. Save it as UTF-8 JSON before changes, never as a passport. The effective fingerprint includes reviewed shared dependencies.
- `--policy` accepts an owner-reviewed agreement. An unapproved, changed or unmatched skill gets a gap. Only a matching approved contract exposes its tools and project-relative read/write scopes. Single-line `allowed-tools` hints recognize a limited vocabulary. They are neither a complete permission manifest nor a grant.
- `--events` needs that policy and a trusted normalized JSON Lines trace. Never submit raw logs. Only the selected skill can contribute evidence. Observed violations, reported results and incomplete coverage are separate. A project notice alone cannot populate a skill passport.
- `urgent` marks an urgent scan finding or a policy violation. `review` marks a finding or a changed baseline. `unknown` indicates missing required evidence. `no_match` means no rule matched the supplied evidence. Network indicators include documentation URLs and never prove transfer. Check the coverage fields even with exit 0. Reports can contain local metadata, relative paths and digests. Keep them private.
- Exit codes are 0 for no flagged finding, 1 for review, 2 for invalid use and 3 for gaps. The synthetic `demo` returns 0 when its expected violation is reproduced. It never writes to a real project.
