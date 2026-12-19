# Codex · تنبيهات المشروع المباشرة | Live project alerts

## التفعيل على ويندوز

1. استخرج حزمة `0.4.0` في مجلد خاص ثابت خارج المشروع ومجلدات المهارات. تحقّق من مصدرها ومن مفسّر Python. افتح PowerShell داخل مجلد الحزمة واستبدل مسار المثال بمسار مشروع محلي تملكه.
2. نفّذ أمر التثبيت أدناه مرة واحدة. يضيف ملفًا محليًا واحدًا هو `.codex/hooks.json`. لا ترفعه إلى Git لأنه يتضمن مسارات جهازك. إذا وجدت إعدادات سابقة راجع قسم التعارض أدناه.
3. افتح المشروع في Codex. راجع أوامر الربط الثلاثة في `/hooks` ووافق على الأوامر التي تحققت منها فقط. إذا منع المضيف الربط، توقّف. افتح جلسة جديدة للتحقق. ستصل التنبيهات تلقائيًا دون تشغيل `watch` أو خدمة منفصلة.
4. جرّب طلب تعديل ملف تجريبي بواسطة `apply_patch`. توقّع `ALERT patch read_only` قبل التعديل، ثم إشعار الردّ إن أرسله المضيف. التنبيه لا يمنع التعديل. تعامل مع غياب التنبيهات كغياب للدليل.

```powershell
$project = 'C:\Work\demo'
py -3 -ISB .\skillveer.pyz codex install --project $project
py -3 -ISB .\skillveer.pyz codex status --project $project
```

**حدود المراقبة.** تخص التنبيهات المشروع كله. لا تكشف هوية المهارة التي تسببّت في الطلب. تُصنّف أوامر الطرفية كمراجعة مطلوبة حتى عندما تقرأ ملفًا فقط. لا يثبت إشعار الردّ نجاح الأداة. لا تحفظ الإضافة سجلًا محليًا مستقلًا ولا ترسل الأوامر أو المخرجات إلى خدمة خارجية.

**التعارض والإزالة.** عند ظهور `conflict` تبقى إعداداتك كما هي. يعرض `codex config` التعريفات لتراجعها وتدمجها بنفسك عند الحاجة، مع تجنّب التكرار. استخدم أمر الإزالة في آخر الصفحة مع نفس الحزمة والمفسّر. إذا دمجت الإعدادات يدويًا فأزل تعريفات SkillVeer وحدها.

## One-time setup

Use a verified Python 3.9+ installation and a fixed, owner-controlled copy of the portable archive outside the monitored project. Run the commands above from the kit. On POSIX substitute `python3 -ISB ./skillveer.pyz` and use an absolute local project path. Source users can substitute `engine/skillveer.py`. Keep the engine and interpreter protected from project writes. Do not use a network share, linked directory, home directory or filesystem root.

`install` creates a project-local `.codex/hooks.json` with three synchronous command hooks. It can create the `.codex` directory. Keep the file private and out of commits. Inspect the exact commands in Codex CLI with `/hooks`, review the project and each hook using normal Codex trust controls, then start a fresh session. Respect host refusal. Installing the instruction package is independent. No listener, service, transcript reader or manually started event producer is needed.

See [Codex hook review](https://developers.openai.com/codex/hooks/#review-and-trust-hooks) and [tool coverage](https://developers.openai.com/codex/hooks/#tool-coverage). Codex skips untrusted or changed hooks. The Windows configuration expects PowerShell. Other command shells may require separate setup. Confirm the interpreter and engine paths before trusting any definition, including after upgrades.

| Observation | Meaning |
| --- | --- |
| `SessionStart` | The startup callback ran. Check a native tool separately. |
| `MATCH todo_list` or `MATCH clarify` | The fixed review profile permits `update_plan` and `request_user_input`. |
| `ALERT patch read_only` | Codex requested `apply_patch`. The hook cannot block it. |
| `ALERT terminal tool_not_allowed` | All shell requests, including reads, require review. No command parsing or path inference. |
| `ALERT delegate` or `ALERT other_tool` | Delegation or an unrecognized tool, including MCP tools, requires review. |
| `RESPONSE … outcome_unverified` | Codex delivered a post-tool callback. Compare the short tag with the request. Failures can also produce responses. |
| `GAP` or missing callback | Check hook status, version, tool coverage and event size. Never infer success. |

The handler returns only a Codex `systemMessage`. It sees the native payload in memory, discards arguments and responses, and derives a short correlation tag from session, turn, call and tool identifiers. Each invocation is independent. It keeps no pending-call database, so it cannot diagnose every missing response. Input over 1 MiB, malformed events and version mismatches produce a generic gap. Codex controls retention of its own messages. Each callback starts Python and adds latency. Do not publish raw events or private logs.

The fixed project profile uses SkillVeer's request checks without manufacturing a skill activation. It cannot bind a skill fingerprint, resolve file access, attest to a complete read, or enforce workflow order. For those checks use `watch` with a trusted producer and reviewed policy. Hosted tools and other calls outside the hook stream are invisible. `doctor` remains conservative.

## Status, conflicts and upgrades

- `created` or `configured` refers to the exact file only. Trust and execution are unverified. `absent` means there is no such project file. Other hook sources can still apply.
- `conflict` or `unavailable` returns exit 3. Never overwrite a different file. Review `codex config` locally to merge only the three handlers into existing settings if needed. Check other sources such as inline TOML for duplicates. Merged files require manual removal of only the SkillVeer entries.
- For an unchanged installation, run the following command with the original interpreter and engine before moving or upgrading. It leaves the directory and unrelated files in place. Restart Codex and check `/hooks` again. Install the new copy and review the new definitions separately.

```powershell
py -3 -ISB .\skillveer.pyz codex remove --project $project
```

## Windows verification

On Windows 11 Pro x64 with CPython 3.12.10 and Codex CLI 0.163.0, the local App Server loaded the project hooks from the kit in a path with Arabic characters and a space. The test approved only the three reviewed hashes for the test process. No dynamic tools or forwarding script supplied events. A native PowerShell read and a native patch both raised pre-tool alerts. The test checked the file before and after the patch and matched both post-tool tags. After removal a fresh hook listing returned zero project hooks. These observations cover this local CLI setup. Desktop UI, remote orchestration and other host versions were not exercised.
