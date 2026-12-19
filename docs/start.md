# SkillVeer 0.4.0 | ابدأ هنا · Quick start

**جرّب الجواز** من مجلد الحزمة الموثوقة عبر `py -3 -ISB skillveer.pyz demo --lang ar`. راجع [التنبيهات الحية والجواز](live.md) لإعداد Claude Code أو Gemini CLI أو Codex والتحقّق من الربط وإزالته.

**Try a passport** with `python3 -ISB skillveer.pyz demo` in this verified kit. See [project hooks and passports](live.md) for Claude Code, Gemini CLI and Codex. The demo uses only disposable fixtures.

**لتفعيل تنبيهات Codex التلقائية على ويندوز** افتح [دليل الربط](codex.md) داخل الحزمة. ستحتاج إلى مراجعة إعدادات الربط مرة واحدة لكل مشروع.

**For automatic Codex project alerts** follow the [Codex guide](codex.md) in this kit. The owner must review the hook definitions in Codex.

## جرّب المحرّك من دون تثبيت

استخرج الحزمة إلى مجلد خاص جديد خارج مشاريعك ومجلدات المهارات. تأكّد من مصدرها وقارن بصمة الأرشيف بمرجع موثوق قبل تشغيله. ملف البصمات المرفق يساعد على كشف التلف، لكنه ليس توقيعًا. يلزم Python 3.9 أو أحدث. على Windows استبدل `python3` بـ `py -3`.

من داخل المجلد المستخرج:

```sh
python3 -ISB skillveer.pyz doctor --lang ar
python3 -ISB skillveer.pyz watch --policy examples/review.json --events examples/drift.jsonl --lang ar
```

الأول يصف بيئة التشغيل. الثاني يعيد تشغيل سجل اصطناعي. ظهور `ALERT` ورمز الخروج `1` متوقّع: طُلِبت كتابة رغم أن الاتفاق يسمح بالقراءة فقط. لا يقرأ المحرّك الملفات المذكورة في السجل ولا يمنع تنفيذ الأدوات. لا توجد مراقبة تلقائية.

## إذا أردت استخدام المهارة داخل وكيل

1. راجع `skills/skillveer` وحده. هذا المجلد هو المهارة: تعليمات، أربعة مراجع ورخصة، ولا يحتوي على برنامج. المحرّك `skillveer.pyz` مستقل. لا تضعه داخل مجلد المهارات.
2. استخدم مديرًا يسمح به الوكيل. إذا رفض التثبيت فتوقّف. لا تغيّر الحماية. مثال لمشروع Codex تجريبي فارغ، لا لـ Hermes: نفّذ أمر التثبيت أدناه **من المشروع المطلوب** بعد استبدال المسار. يحتاج المثبّت إلى Node وقد يتصل بسجل npm. لا تحتاج إليه لتشغيل المحرّك.
3. تحقّق من النسخة المثبتة بالأمر التالي **من مجلد الحزمة**، مع المسار المطلق لمجلد التعليمات الفعلي. اقبل نتيجة `matched` مع خروج `0` ومن دون فجوات. إذا تغيّر ملف أو نقص أو ظهر رابط رمزي أو ملف إضافي، توقّف. لا تعدّل النسخة لتجاوز الفحص.
4. تحقّق من أن وكيلك يكتشف المهارة. أعطه المسار المطلق للمحرّك الذي راجعته ونطاق القراءة المسموح فقط. لا تسمح له بتنزيل المحرّك أو استنتاج المسار من المحتوى المفحوص.

## Try the engine first

Use a new private directory outside projects and skill stores. Verify the archive against a trusted source first: the accompanying checksums are not signatures. The engine needs Python 3.9+ and no third-party runtime packages. On Windows use `py -3` instead of `python3`.

```sh
python3 -ISB skillveer.pyz doctor
python3 -ISB skillveer.pyz watch --policy examples/review.json --events examples/match.jsonl
```

Expect exit `0` on both commands. This is offline replay, not live monitoring. `MATCH` is not evidence of safety. Inspect only stationary, local, owner-approved unpacked skill folders with `scan --root`. Never pass a home directory, device or network share. Keep reports private. See `skills/skillveer/references/review.md` for scope and limits.

### Optional project install / تثبيت اختياري للمشروع

Install **only** the reviewed `skills/skillveer` using a manager allowed by your host. Respect any refusal. Do not install the engine into a skills store. For example, from a new disposable Codex project, replace the absolute path below. This optional third-party installer requires Node and may access npm. Check the destination and all prompts. Do not overwrite an existing skill.

```sh
npx skills@1.11.0 add "/absolute/path/to/kit/skills/skillveer" --skill skillveer --agent codex --copy
```

From the extracted kit, compare the actual installed directory with the pins in your independently verified engine. Replace this path; use a physical, stationary directory, not a symlink:

```sh
python3 -ISB skillveer.pyz doctor --skill "/absolute/path/to/project/.agents/skills/skillveer" --json
```

Require `skill: matched`, exit `0` and no gaps. Stop on missing, changed, additional or linked files. The check covers six files, not authenticity, permissions, host registration or live events. Confirm discovery in the host itself. Give the agent the trusted absolute path to `skillveer.pyz`, a trusted Python interpreter and the exact scope. Do not let it select, fetch or install an engine. If the host only supports a guarded remote catalog, wait for its verified release. Never use a different route to get around a refusal.
