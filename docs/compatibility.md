# SkillVeer 0.4.0 · أسس التوافق | Compatibility plan

**نطاق الإصدار المستقر هو المحرّك المحمول.** راجع [نتائج الاختبارات](install.md) لمعرفة البيئات التي اختُبرت فعليًا. اختر طريقة الربط حسب ما يتيحه المضيف، حتى لو لم يرد اسمه في قائمة المثبّتات. يصف [ملف التوافق](compatibility.json) المتطلبات فقط. لا يشغّل أوامر ولا يمنح إذنًا ولا يثبت أن منصة معيّنة قد اختُبرت.

## ما الذي تحتاجه؟

| المتاح لديك | ما يمكنك استخدامه | ما لا نستنتجه |
| --- | --- | --- |
| Python 3.9 أو أحدث ومكتبة Python القياسية | المصدر أو `skillveer.pyz` للفحص المحلي وإعداد مسودة. لا تحتاج إلى وكيل أو حساب أو شبكة. | لغة المشروع لا تحدد صلاحيات القراءة. المسودة غير معتمدة. |
| مضيف يقبل `SKILL.md` ومراجعه | ثبّت التعليمات وحدها بموافقة المضيف. ليجري الوكيل فحصًا يحتاج إلى محرّك مطابق راجعه المالك، وإذن تشغيل ونطاق محدد. | ظهور المهارة لا يعني أن المحرّك موجود أو أن المراقبة تعمل. |
| مشروع موثوق في Claude Code أو Gemini CLI أو Codex | [تنبيهات المشروع](live.md) بعد مراجعة المالك | لا يثبت الحدث هوية المهارة أو نجاح التنفيذ. |
| مصدر موثوق يربط الطلبات ونتائجها بالنسخة المحمّلة | يقارن `watch` الأحداث الموحّدة باتفاق اعتمده المالك، من ملف أو تدفّق. | من دون المصدر لا يمكن الحكم على سلوك الوكيل. غياب الأحداث ليس نجاحًا. |
| أحداث منقّحة من مصدر موثوق بصيغة `claude` أو `gemini` | يقارن `adapt` البيانات المحدّدة في [دليل الاستيراد](../skills/skillveer/references/hooks.md) باتفاق اعتمده المالك. | لا تُرسل المحادثات الخام. الاستيراد ليس ربطًا حيًا. |

**مثال:** وكيل جديد يسمح بتشغيل المحرّك ولا يرسل أحداث الأدوات. يمكنه فحص مجلد وافق عليه المالك وإعداد مسودة، لكن لا يصح وصف نشاطه بأنه مراقَب. إذا رفض المضيف مكوّنًا، توقّف ولا تستخدم مسارًا آخر لتجاوز الرفض.

## حدود النسخة المستقرة

- يستهدف المصدر والملف المحمول Linux وmacOS وWindows. تبقى حاوية Docker والبرامج التنفيذية الخاصة بكل معمارية ومسارات التثبيت وتكاملات الوكلاء خيارات مستقلة. لا يتوقف إصدار المحرّك على تجربة كل خيار.
- ثبات الواجهة يعني الحفاظ على معاني الأوامر وصيغ الاتفاق ونتائج JSON. تبقى صيغة الاتفاق الأولى بمعناها الأصلي، وتبدأ المسودات الجديدة بالصيغة الثانية دون اعتماد. لا تنقل الموافقة إلى بصمة مختلفة.
- ميّز بين **مستهدف** بحسب المتطلبات، و**متحقّق منه** بدليل يخص النسخة والبيئة والخطوة نفسها، و**قيد معروف** تصفه بوضوح. عدم التجربة لا يعني الفشل أو النجاح. راجع [نتائج التثبيت السابقة](install.md) منفصلة عن هذه الخطة.

## Integration by capability

The stable `0.4.0` interface covers the portable engine. See [observed results](install.md) for the environments tested. A new host can use any applicable row below without a host-specific importer. The [JSON descriptor](compatibility.json) is data for integrators, not an installer, a policy or a runtime input. Paths identify files relative to the source tree or, for `kit_entry`, the extracted kit. Never use the descriptor to select a trusted executable.

| Capability | Interface | Boundary |
| --- | --- | --- |
| Local Python 3.9+ and standard library | Source or `.pyz`: `doctor`, `scan`, `draft`, `passport`, `demo` | No host, network or account required. A draft is never approval. |
| Host accepts the instruction directory | Install only `skills/skillveer`. Agent execution needs a matching, independently trusted engine, permission and an explicit scope. | Discovery, permission to run and event capture are separate. Stop on refusal. |
| Claude Code, Gemini CLI or Codex with trusted project hooks | [Project alerts](live.md) use native callbacks. | No skill attribution or verified outcomes. |
| Trusted producer and owner-approved agreement | `watch` accepts normalized UTF-8 JSON Lines from a file or stdin. | No events means no behavioral evidence. A replay does not demonstrate live capture. |
| Trusted, sanitized `claude` or `gemini` observations and agreement | `adapt` accepts only the documented [offline projections](../skills/skillveer/references/hooks.md). | Not raw logs, a live hook or proof that a host is connected. |

For example, a host that permits the CLI but emits no tool events can still review a package. To add observation, follow the [event contract](../skills/skillveer/references/events.md): bind each `load` to the observed location and effective digest, correlate each request and result by `(run, call)`, then close the run. Resolve project-relative paths at the host. Never invent results or grant permission from a match.

The portable target covers Linux, macOS and Windows. Native binaries, Docker, installers and live adapters have independent scopes. A full platform or host trial matrix is **not a prerequisite** for the portable release. Preserve existing CLI and JSON meanings, format 1 policy behavior and unapproved format 2 drafts. A changed fingerprint does not inherit approval.

Use **targeted** for a design goal, **verified** only for the exact version, environment and step observed, and **known limitation** for a documented restriction. Keep [observed results](install.md) separate. A copied directory is not an activated agent. No release label overrides [host permissions or engine integrity](../SECURITY.md).
