# SkillVeer · Press kit and community guide

[Harness compatibility](https://h0777.github.io/skillveer/#harnesses) · [Interactive demo](https://h0777.github.io/skillveer/#demo) · [تجربة بالعربية](https://h0777.github.io/skillveer/ar/#demo) · [Source](https://github.com/H0777/skillveer) · [Release kit](https://github.com/H0777/skillveer/releases/tag/v0.4.0)

## SkillVeer v0.4.0 · Launch kit

**[Compare the two reports](https://h0777.github.io/skillveer/passport/)** · **[قارن التقريرين بالعربية](https://h0777.github.io/skillveer/ar/passport/)** · [Windows notes](https://github.com/H0777/skillveer/releases/tag/v0.4.0) · [Live setup](../live.md)

[![Skill Passport in the browser showing a successful write during a read-only task](../assets/passport-en.png)](https://h0777.github.io/skillveer/passport/)

[English image](https://h0777.github.io/skillveer/assets/passport-en.png) · [صورة المشاركة العربية](https://h0777.github.io/skillveer/assets/passport-ar.png) · [General project card](../assets/social.png)

Both images show the fixed example from `skillveer demo`. Use the caption “SkillVeer 0.4.0 · simulated read-only review” or «جواز المهارة في SkillVeer 0.4.0 · مراجعة تجريبية للقراءة فقط». The screenshots contain synthetic events. They do not show a live agent session.

## What it does · نبذة عن المشروع

SkillVeer is an open-source Python CLI for reviewing agent skills locally. A Skill Passport combines the package fingerprint, scan findings and any approved policy and trusted events you supply. Enable optional project alerts for Claude Code, Gemini CLI or Codex. Other harnesses can stream or replay normalized events.

يفحص SkillVeer مهارات الوكلاء محليًا. يجمع جواز المهارة بين بصمة الملفات ونتائج الفحص وما توفّره من اتفاق معتمد وأحداث موثوقة. تتوفر تنبيهات اختيارية للمشروع في Claude Code وGemini CLI وCodex. ويمكن للبيئات الأخرى إرسال الأحداث بالصيغة الموحّدة مباشرة أو من سجل سابق.

[Windows installation results](../install.md) cover eight destinations for skill files. See [compatibility](../compatibility.md) for differences in event capture. Hooks issue warnings. They cannot attribute a request to a skill or prevent execution.

- [SVG mark](../assets/mark.svg) · [README banner](../assets/banner.png)
- [15-second Windows replay](../assets/codex.gif) · [Verification steps](../codex.md). This separate reconstruction shows the Codex CLI 0.163.0 test with identifiers removed.

## X

> The scan found no issue. The agent still wrote a file during a read-only review in this example. Compare the scan and the tool events in SkillVeer 0.4.0. No uploads or installation. https://h0777.github.io/skillveer/passport/

> طلبت من الوكيل مراجعة الملفات فقط. كيف نجح في تعديل ملف؟ بدّل بين الفحص والسجل في جواز المهارة من SkillVeer 0.4.0. مثال تجريبي بالعربية دون تثبيت أو رفع ملفات. https://h0777.github.io/skillveer/ar/passport/

## LinkedIn

> The file says “Only review source files.” The host reports that a write succeeded. What would you check next?
>
> We built this case into SkillVeer 0.4.0. Open the example and switch from Scan only to Scan + events. The package fingerprint stays the same. The extra evidence reveals a write that violated the agreement.
>
> The local Python CLI also supports optional project alerts for Claude Code, Gemini CLI and Codex. The host still decides whether the request runs.
>
> Try it and let us know what your harness can report before a tool runs. https://h0777.github.io/skillveer/passport/

> التعليمات تطلب مراجعة ملفات المصدر فقط، لكن سجل التشغيل يقول إن تعديل الملف نجح. ماذا ستراجع أولًا؟
>
> جرّب الحالة في SkillVeer 0.4.0. اختر «الفحص فقط» ثم «الفحص مع السجل». ستبقى بصمة المهارة نفسها، وسترى أي طلب خالف الاتفاق.
>
> يمكنك أيضًا تفعيل تنبيهات المشروع في Claude Code وGemini CLI وCodex. يبقى قرار التنفيذ لدى الوكيل.
>
> ما التنبيه الذي تحتاج إليه قبل تشغيل الأداة؟ https://h0777.github.io/skillveer/ar/passport/

## Developer communities

### Agent harness developers

**How does your harness distinguish a tool request from a successful action?**

> I maintain SkillVeer. Its local scanner works before an agent starts. The event interface lets a harness report a skill load, tool request, result and end of run. In a [small working example](https://github.com/H0777/skillveer/blob/main/examples/host.py), the harness receives an alert, performs the write and verifies it. That is a successful write and a policy violation at the same time.
>
> What evidence can your harness supply before a tool runs? Which parts are hard to attribute to the active skill? Synthetic examples only, please.

### Reddit · Codex users

**How do you handle read-only shell commands in a Codex review session?**

> I maintain SkillVeer. Its project hooks flag patches and every shell request, even a simple file read. That makes the boundary easy to explain, but it can get noisy. The Windows test also showed why a post-tool callback and a verified result need separate labels.
>
> Would you prefer a single group of terminal alerts or an individual message for each request? Synthetic examples are welcome. Please leave real commands and logs out of replies.
>
> [Hook behavior and removal](https://github.com/H0777/skillveer/blob/main/docs/codex.md)

Use the maintainer voice only if it applies to you. Check the rules of r/codex or the community you choose before posting. For a Python audience, focus on the [portable standard-library archive](../build.md) and the [disposable host example](../../examples/host.py).

### Show HN · author checklist

Follow the [Show HN guidelines](https://news.ycombinator.com/showhn.html) and [site guidelines](https://news.ycombinator.com/newsguidelines.html). Write the title and story yourself. Use the required Show HN prefix and link to the [runnable project](https://github.com/H0777/skillveer). Explain the problem that prompted you to build it, one observation from the Windows test and one limitation you want to discuss. Be available for questions. Avoid vote requests, automated submissions and minor version announcements.

### DEV Community · short tutorial

**How a successful write can violate a read-only code review**

Start with two questions. Did the agent request an allowed operation? Did the host complete it? A single success indicator cannot answer both.

[Download and verify the starter kit](https://github.com/H0777/skillveer/releases/tag/v0.4.0). Extract it outside your projects, open that directory and use Python 3.9 or later. On Windows, replace `python3` with `py -3`.

```sh
python3 -ISB skillveer.pyz watch --policy examples/review.json --events examples/match.jsonl
python3 -ISB skillveer.pyz watch --policy examples/review.json --events examples/drift.jsonl
```

The first trace requests a read inside `src/`. The second adds a write to the same file. Both requests in the second trace have successful results, yet the process exits with code 1. The agreement permits only the read. You can reproduce this without opening any project files.

Now try a third case in the [demo](https://h0777.github.io/skillveer/#demo). Select **Read .env**. This policy rejects that request because the file is outside `src/`. A secret inside the allowed directory needs a separate rule. See the [sensitive-path example](https://github.com/H0777/skillveer/blob/main/examples/web-v2.json).

Live [Codex project hooks](https://github.com/H0777/skillveer/blob/main/docs/codex.md) take a more conservative approach. They flag a shell command without trying to infer what it will read. They can report that Codex sent a response, while verification of the outcome belongs to the host.

### Product Hunt

- **Name** — SkillVeer
- **Tagline** — Review skills and tool requests across agent harnesses
- **Description** — Scan skills locally. Check trusted tool events from any compatible harness against a policy. Create a Skill Passport or opt into live Claude Code, Gemini CLI and Codex project alerts. Try three requests in English or Arabic, then replay the examples offline on Windows, macOS or Linux.
- **Gallery** — Use the social card, then the Windows replay. Label the browser simulation and live hook reconstruction separately.
- **Discussion prompt** — Which tool requests deserve an immediate alert, and which would you prefer to review later?

### Skills directory and curated lists

The [skill folder](../../skills/skillveer/) contains instructions. The [repository display configuration](../../skills.sh.json) follows the [skills.sh schema](https://skills.sh/docs/customize). A configuration file alone does not guarantee a listing. Review [installer behavior](https://skills.sh/docs) and [our installation guide](../install.md) first.

For a disposable Codex project where the host permits it, the following optional command follows the public repository. It may fetch a different revision from the release. The installer needs Node and network access. Review the destination and do not overwrite an existing installation. Use the local kit method for a specific release.

```sh
npx skills@1.11.0 add H0777/skillveer --skill skillveer --agent codex --copy
```

Install and verify the engine separately. Installing instructions alone does not enable monitoring.

For a relevant Awesome list, check its inclusion criteria and existing entries before proposing a single addition. Disclose your affiliation. Suggested entry follows.

- [SkillVeer](https://github.com/H0777/skillveer) — Local Python CLI for scanning agent skills and checking live or recorded tool requests from compatible harnesses against a policy. MIT.

## Sharing responsibly · المشاركة

Choose a single relevant community, tailor the example, and collect questions before sharing elsewhere. Use [synthetic examples](../../examples/) and follow the [reporting policy](../../SECURITY.md). Keep install counts and votes organic.

اختر مجتمعًا مناسبًا وشارك تجربة واحدة تناسبه. استخدم أمثلة اصطناعية، وتجنّب نشر سجلاتك أو سجلات الآخرين. راجع الأسئلة المتكررة وحسّن الدليل قبل التوسّع في النشر.
