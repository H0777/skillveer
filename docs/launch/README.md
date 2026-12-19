# SkillVeer · Press kit and community guide

[Interactive demo](https://h0777.github.io/skillveer/#demo) · [تجربة بالعربية](https://h0777.github.io/skillveer/ar/#demo) · [Source](https://github.com/H0777/skillveer) · [Release kit](https://github.com/H0777/skillveer/releases/tag/v0.3.0)

[![SkillVeer social card](../assets/social.png)](https://h0777.github.io/skillveer/assets/social.png)

## What it does · نبذة عن المشروع

SkillVeer is an open-source Python CLI for reviewing AI agent skills locally. Scan an unpacked skill before running it, replay tool requests against an approved policy, or enable project alerts inside Codex.

أداة مفتوحة المصدر لفحص مهارات وكلاء البرمجة محليًا. افحص حزمة المهارة قبل استخدامها، وقارن طلبات الأدوات باتفاق تحدده، أو فعّل التنبيهات الحية داخل مشروع Codex.

- [SVG mark](../assets/mark.svg) · [README banner](../assets/banner.png) · [Social image, 1280 × 640](../assets/social.png)
- [15-second Windows replay](../assets/codex.gif) · [Text description and verification steps](../codex.md)
- The animation reconstructs a Windows 11 test of Codex CLI 0.163.0 with identifiers removed. The interactive browser demo illustrates a separate read-only policy using fixed inputs.
- Codex hooks alert on all shell requests, including reads. They do not block requests, prove success or identify the skill that caused an action. Keep private logs out of examples.

## X

> A read-only review turns into a patch request. What would you want to know before it runs? SkillVeer shows live alerts in Codex and scans agent skills locally. Try three sample requests without installing anything. https://h0777.github.io/skillveer/#demo

> طلبت من وكيل البرمجة مراجعة الكود فقط، ثم طلب تعديل ملف. متى تحب تعرف؟ ينبهك SkillVeer قبل التعديل في Codex ويفحص المهارات محليًا. جرّب ثلاثة طلبات بالعربية دون تثبيت. https://h0777.github.io/skillveer/ar/#demo

## LinkedIn

> A patch can succeed and still break a read-only agreement. That distinction shaped SkillVeer, an open-source tool for reviewing AI agent skills.
>
> Try the same file twice in the demo. A read matches the policy. A write triggers an alert. Then move the read to a file outside the allowed directory and see why the result changes.
>
> The Windows replay shows a separate workflow. After a one-time hook review, Codex reports project requests directly. Permissions stay with the host. Which signal would help you review a real change?
>
> https://h0777.github.io/skillveer/#demo

> قد ينجح تعديل الملف رغم أن المهمة التي طلبتها كانت القراءة فقط. لهذا يفصل SkillVeer بين سؤالين. هل الطلب ضمن الاتفاق؟ وماذا حدث عند التنفيذ؟
>
> جرّب قراءة ملف ثم تعديله في العرض التفاعلي. غيّر الطلب إلى قراءة ملف خارج المجلد المسموح وشاهد كيف يتغير سبب التنبيه. وفي Codex يمكنك بعد إعداد المشروع تلقّي التنبيهات مباشرة. يبقى قرار السماح بالتنفيذ لدى البرنامج المضيف.
>
> ما التنبيه الذي سيساعدك فعلًا أثناء مراجعة الكود؟
>
> https://h0777.github.io/skillveer/ar/#demo

## Developer communities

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

[Download and verify the starter kit](https://github.com/H0777/skillveer/releases/tag/v0.3.0). Extract it outside your projects, open that directory and use Python 3.9 or later. On Windows, replace `python3` with `py -3`.

```sh
python3 -ISB skillveer.pyz watch --policy examples/review.json --events examples/match.jsonl
python3 -ISB skillveer.pyz watch --policy examples/review.json --events examples/drift.jsonl
```

The first trace requests a read inside `src/`. The second adds a write to the same file. Both requests in the second trace have successful results, yet the process exits with code 1. The agreement permits only the read. You can reproduce this without opening any project files.

Now try a third case in the [demo](https://h0777.github.io/skillveer/#demo). Select **Read .env**. This policy rejects that request because the file is outside `src/`. A secret inside the allowed directory needs a separate rule. See the [sensitive-path example](https://github.com/H0777/skillveer/blob/main/examples/web-v2.json).

Live [Codex project hooks](https://github.com/H0777/skillveer/blob/main/docs/codex.md) take a more conservative approach. They flag a shell command without trying to infer what it will read. They can report that Codex sent a response, while verification of the outcome belongs to the host.

### Product Hunt

- **Name** — SkillVeer
- **Tagline** — Scan AI agent skills locally and see live Codex alerts
- **Description** — Review an unpacked skill before use. Compare tool requests to a read-only policy or enable project-wide alerts in Codex. Try three requests in English or Arabic, then replay the examples offline on Windows, macOS or Linux.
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

- [SkillVeer](https://github.com/H0777/skillveer) — Local Python CLI for scanning agent skill packages, replaying tool requests against a policy and receiving live project alerts in Codex. MIT.

## Sharing responsibly · المشاركة

Choose a single relevant community, tailor the example, and collect questions before sharing elsewhere. Use [synthetic examples](../../examples/) and follow the [reporting policy](../../SECURITY.md). Keep install counts and votes organic.

اختر مجتمعًا مناسبًا وشارك تجربة واحدة تناسبه. استخدم أمثلة اصطناعية، وتجنّب نشر سجلاتك أو سجلات الآخرين. راجع الأسئلة المتكررة وحسّن الدليل قبل التوسّع في النشر.
