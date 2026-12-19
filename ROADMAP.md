# SkillVeer roadmap · خارطة الطريق

[Version 0.3.0](https://github.com/H0777/skillveer/releases/tag/v0.3.0) ships a local scanner, trace replay and opt-in [Codex project hooks](docs/codex.md). Claude Code and Gemini CLI support currently covers [sanitized observations](skills/skillveer/references/hooks.md) supplied by a host.

يدعم الإصدار الحالي الفحص المحلي وإعادة قراءة الأحداث والربط المباشر بمشاريع Codex بعد موافقة المستخدم. يحتاج Claude Code وGemini CLI حاليًا إلى مصدر يرسل أحداثًا منقّحة.

## Proposed milestones · مراحل مقترحة

These are candidates for discussion. Version numbers and order may change. No release dates are committed.

هذه أفكار قيد الدراسة. قد تتغيّر الأولويات وأرقام الإصدارات حسب نتائج الاختبار وملاحظات المستخدمين.

| Target | What would make it useful | الهدف |
| --- | --- | --- |
| 0.4 | Pilot native Claude Code and Gemini CLI hooks where the host supports them. Verify requests, responses and missing callbacks in disposable projects. | تجربة ربط مباشر مع Claude Code وGemini CLI والتحقق من حدود التغطية. |
| 0.5 | Show local alerts in VS Code with the reason, source and a clear way to disable them. | عرض التنبيهات وأسبابها ومصدرها داخل VS Code مع خيار تعطيلها. |
| 0.6 | Explore a local dashboard for reviewing alerts and gaps without storing raw tool arguments or responses. | لوحة محلية لمراجعة التنبيهات وفجوات التغطية دون حفظ مدخلات الأدوات وردودها الخام. |
| 0.7 | Provide a GitHub Action for reviewing changed skill packages with minimal permissions and synthetic test cases. | فحص المهارات المتغيّرة عبر GitHub Actions بصلاحيات محدودة وأمثلة اختبار اصطناعية. |
| 0.8 | Evaluate versioned pip and npm distribution with verifiable artifacts, upgrade instructions and uninstall tests. | دراسة توزيع حزم قابلة للتحقّق عبر pip وnpm واختبار الترقية والإزالة. |
| 1.0 | Stabilize event formats and compatibility guarantees. Document migrations and publish reproducible installation checks for supported systems. | تثبيت صيغ الأحداث وحدود التوافق وتوثيق الترقية والتحقّق من التثبيت لكل نظام مدعوم. |

## Shape the next release · شارك في تحديد الأولويات

[Open an issue](https://github.com/H0777/skillveer/issues/new/choose) with the host, OS, a synthetic example and the signal you expected. Which decision would that signal help you make? Follow the [security policy](SECURITY.md) for sensitive reports.

اذكر في [طلبك](https://github.com/H0777/skillveer/issues/new/choose) اسم الوكيل ونظام التشغيل ومثالًا اصطناعيًا والقرار الذي سيساعدك التنبيه على اتخاذه. اتّبع [سياسة الأمان](SECURITY.md) للمعلومات الحساسة.
