# SkillVeer roadmap · خارطة الطريق

[Version 0.4.0](https://github.com/H0777/skillveer/releases/tag/v0.4.0) includes [Skill Passport and opt-in hooks](docs/live.md) for Claude Code, Gemini CLI and Codex, plus a one-command wheel install. See [the evidence for each host](docs/install.md).

يضم الإصدار الحالي جواز أمان المهارة والتثبيت بأمر واحد والتنبيهات الحية الاختيارية لمشاريع Claude Code وGemini CLI وCodex.

## Proposed milestones · مراحل مقترحة

These are candidates for discussion. Version numbers and order may change. No release dates are committed.

هذه أفكار قيد الدراسة. قد تتغيّر الأولويات وأرقام الإصدارات حسب نتائج الاختبار وملاحظات المستخدمين.

| Target | What would make it useful | الهدف |
| --- | --- | --- |
| 0.5 | Show local alerts in VS Code with the reason, source and a clear way to disable them. | عرض التنبيهات وأسبابها ومصدرها داخل VS Code مع خيار تعطيلها. |
| 0.6 | Explore a local dashboard for reviewing alerts and gaps without storing raw tool arguments or responses. | لوحة محلية لمراجعة التنبيهات وفجوات التغطية دون حفظ مدخلات الأدوات وردودها الخام. |
| 0.7 | Provide a GitHub Action for reviewing changed skill packages with minimal permissions and synthetic test cases. | فحص المهارات المتغيّرة عبر GitHub Actions بصلاحيات محدودة وأمثلة اختبار اصطناعية. |
| 0.8 | Evaluate PyPI and npm registry distribution with verifiable artifacts, upgrade instructions and uninstall tests. | دراسة توزيع حزم قابلة للتحقّق عبر pip وnpm واختبار الترقية والإزالة. |
| 1.0 | Stabilize event formats and compatibility guarantees. Document migrations and publish reproducible installation checks for supported systems. | تثبيت صيغ الأحداث وحدود التوافق وتوثيق الترقية والتحقّق من التثبيت لكل نظام مدعوم. |

## Shape the next release · شارك في تحديد الأولويات

[Open an issue](https://github.com/H0777/skillveer/issues/new/choose) with the host, OS, a synthetic example and the signal you expected. Which decision would that signal help you make? Follow the [security policy](SECURITY.md) for sensitive reports.

اذكر في [طلبك](https://github.com/H0777/skillveer/issues/new/choose) اسم الوكيل ونظام التشغيل ومثالًا اصطناعيًا والقرار الذي سيساعدك التنبيه على اتخاذه. اتّبع [سياسة الأمان](SECURITY.md) للمعلومات الحساسة.
