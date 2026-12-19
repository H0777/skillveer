[![SkillVeer لفحص مهارات الوكلاء عبر بيئات التشغيل المختلفة](docs/assets/banner.png)](https://h0777.github.io/skillveer/ar/)

**[جرّب جواز المهارة دون تثبيت](https://h0777.github.io/skillveer/ar/passport/)** · [نزّل الحزمة](https://github.com/H0777/skillveer/releases/download/v0.4.0/SkillVeer-0.4.0-kit.zip) · [توافق بيئات التشغيل](docs/compatibility.md) · [English](README.md)

[![الاختبارات](https://github.com/H0777/skillveer/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/H0777/skillveer/actions/workflows/verify.yml)
[![الإصدار 0.4.0](https://img.shields.io/badge/release-v0.4.0-087761)](https://github.com/H0777/skillveer/releases/tag/v0.4.0)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-17647f)](docs/compatibility.md)
[![رخصة MIT](https://img.shields.io/badge/license-MIT-344753)](LICENSE)

# مهارة SkillVeer

**يفحص SkillVeer مهارات الوكلاء وطلبات الأدوات عبر بيئات تشغيل الوكلاء المختلفة (Agent Harnesses).** يمكنك فحص المهارة محليًا قبل تثبيتها. وإذا أرسلت بيئتك أحداثًا موثوقة وقت الطلب، يستطيع المحرّك تنبيهك قبل الكتابة في مهمة مخصّصة للقراءة فقط.

| ما الذي توفره بيئتك؟ | كيف تستفيد من SkillVeer؟ |
| --- | --- |
| مجلد محلي يحتوي على `SKILL.md` | [افحص الملفات](skills/skillveer/references/review.md) دون تشغيل الوكيل أو سكربتات المهارة. |
| إمكانية تثبيت المهارات | أضف تعليمات المراجعة الاختيارية. [تحقّقنا من التثبيت وتطابق الملفات](docs/install.md) على ويندوز لوجهات Codex وClaude Code وGemini CLI وCursor وGitHub Copilot وOpenCode وCline وGrok. |
| أحداث أدوات من أي بيئة موثوقة | أرسلها بصيغة [JSON Lines الموحّدة](skills/skillveer/references/events.md) إلى `watch` لحظيًا أو من ملف لمقارنتها باتفاق يخص نسخة المهارة. [جرّب مضيفًا مستقلًا](examples/host.py). |
| أحداث منقّحة من Claude Code أو Gemini CLI | [استوردها](skills/skillveer/references/hooks.md) عبر `adapt` دون اتصال حي بالبرنامج. |
| ربط معتمد في Claude Code أو Gemini CLI أو Codex | [تلقَّ تنبيهات حية](docs/live.md) لأوامر الطرفية والتعديلات، ولقراءة الملفات ذات الأسماء الحساسة في Claude Code وGemini CLI. |

تثبيت تعليمات المهارة وحده لا يفعّل المراقبة الحية. [راجع متطلبات الربط مع بيئتك](docs/compatibility.md).

يعمل المحرّك محليًا على Windows وmacOS وLinux باستخدام Python دون مكتبات إضافية أو مفتاح API. **التنبيه لا يمنع التنفيذ.**

## التثبيت بأمر واحد

على ويندوز، شغّل هذا الأمر من مجلد موثوق باستخدام Python 3.9 أو أحدث. يثبّت المحرّك وتعليمات المهارة المتطابقة ضمن بيئة المستخدم. تبقى إعدادات الوكلاء كما هي.

```powershell
py -3 -m pip install --user --no-deps "https://github.com/H0777/skillveer/releases/download/v0.4.0/skillveer-0.4.0-py3-none-any.whl#sha256=35f013ef58cf4bc3bb7a54896587195cfd7b8ed87b1622d798f971a2d3f64131"
```

جرّب `skillveer demo --lang ar` أو `py -3 -m skillveer demo --lang ar` إذا لم يكن مجلّد الأوامر في PATH. [خيارات التثبيت للأنظمة الأخرى](docs/install.md).

## جواز أمان المهارة

**هل يمكن أن تنجح الكتابة وتخالف الاتفاق؟** [قارن فحص الملف بسجل تشغيل تجريبي](https://h0777.github.io/skillveer/ar/passport/). اختر «الفحص فقط» ثم «الفحص مع السجل». ستلاحظ كيف تغيّر التقييم رغم بقاء بصمة المهارة نفسها. [أخبرنا بأي تنبيه تحتاج إليه في بيئتك](https://github.com/H0777/skillveer/discussions/2).

شغّل `skillveer passport --root "C:\Skills\review" --lang ar` لعرض البصمة ومؤشرات الأدوات والاتصالات وأولوية المراجعة والتوصيات. أضف فحصًا سابقًا عبر `--compare` للمقارنة. لإظهار الصلاحيات والمخالفات، قدّم اتفاقًا معتمدًا عبر `--policy` وسجلًا موثوقًا عبر `--events`. [دليل الجواز والتغطية](docs/live.md).

## التنبيهات الحية للمشروع

اختر أمرًا واحدًا حسب وكيلك، واستبدل المسار بمجلد مشروع تملكه. احتفظ بالمحرّك خارجه، وراجع إعدادات الربط في الوكيل ثم وافق على الموثوق منها وافتح جلسة جديدة.

```powershell
skillveer claude install --project "C:\Work\demo"
skillveer gemini install --project "C:\Work\demo"
skillveer codex install --project "C:\Work\demo"
```

يخفي الخيار `--alerts-only` إشعارات القراءة العادية والمطابقات والردود. عند التعارض يبقى ملف الإعدادات الموجود كما هو. [التحقق والإزالة](docs/live.md) · [نتائج ويندوز](docs/install.md)

## جرّب مراجعة للقراءة فقط

[جرّب ثلاثة طلبات من المتصفح](https://h0777.github.io/skillveer/ar/#demo) أو شغّل المثال محليًا. نزّل [`SkillVeer-0.4.0-kit.zip`](https://github.com/H0777/skillveer/releases/tag/v0.4.0) ثم [تحقّق من الحزمة](docs/start.md) وفكّها في مجلد خاص جديد خارج مشروعك. يحتوي أرشيف `-skill.zip` الأصغر على التعليمات فقط.

**ويندوز عبر PowerShell** — شغّل الأمر من مجلد الحزمة باستخدام Python 3.9 أو أحدث.

```powershell
py -3 -ISB skillveer.pyz watch --policy examples/review.json --events examples/drift.jsonl --lang ar
```

**على macOS وLinux**

```sh
python3 -ISB skillveer.pyz watch --policy examples/review.json --events examples/drift.jsonl --lang ar
```

سترى طلبًا مطابقًا وتنبيهًا واحدًا برمز `read_only`. رمز الخروج `1` متوقّع بسبب طلب الكتابة. استبدل `drift.jsonl` بملف `match.jsonl` لتجربة تنتهي بالرمز `0`. لا يفتح المحرّك الملفات المذكورة في سجل المثال.

## مثال على الربط المباشر داخل Codex على ويندوز

![تنبيه عند طلب أمر طرفية وتنبيه قبل تعديل ملف ثم استجابة Codex لكل طلب](docs/assets/codex.gif)

*إعادة تمثيل مدتها 15 ثانية لاختبار فعلي على Windows 11 باستخدام Codex CLI 0.163.0. حُذفت المسارات ومعرّفات الجلسة. وصول الردّ وحده لا يثبت نجاح الأداة.*

من مجلد الحزمة الموثوقة، استبدل المسار بمجلد مشروع محلي تملكه وشغّل الأمر مرة واحدة.

```powershell
py -3 -ISB .\skillveer.pyz codex install --project 'C:\Work\demo'
```

راجع الأوامر الثلاثة في `/hooks` داخل Codex ووافق فقط على ما تحقّقت منه، ثم افتح جلسة جديدة. أبقِ الملف `.codex/hooks.json` خارج Git. يحتفظ المثبّت بأي ملف ربط موجود.

تشمل التنبيهات المشروع كله. تتطلب كل أوامر الطرفية المراجعة حتى لو اقتصرت على القراءة، وتُصدر التعديلات تنبيه `read_only`. لا ينسب الربط الطلب إلى مهارة بعينها. [خطوات التحقّق والإزالة](docs/codex.md).

## أدلّة متقدّمة

<details>
<summary><strong>تعليمات الوكيل الاختيارية</strong></summary>

**إذا تريد أن يستخدمها الوكيل، ثبّت التعليمات وحدها.** [مجلد المهارة](skills/skillveer) فيه ستة ملفات فقط. [المحرّك](engine) برنامج منفصل تراجعه بنفسك. لا تنزّله المهارة ولا تفعّل المراقبة. إذا رفض المضيف التثبيت، توقّف ولا تغيّر إعدادات الحماية.

مثال لاختيار Codex من داخل مشروع تجريبي فارغ، بعد مراجعة الملفات وسماح المضيف. استبدل المسار بالمسار المطلق لمجلد التعليمات. يتطلّب المثبّت الاختياري Node وقد يتصل بـ npm:

```sh
npx skills@1.11.0 add "/absolute/path/to/kit/skills/skillveer" --skill skillveer --agent codex --copy
```

تحقّق من الوجهة قبل الموافقة. بعدها شغّل الأمر التالي **من مجلد حزمة البدء** مع المسار الفعلي للنسخة المثبّتة، لا رابطًا رمزيًا:

```sh
python3 -ISB skillveer.pyz doctor --skill "/absolute/path/to/project/.agents/skills/skillveer" --json
```

يجب أن تكون `skill` مساوية لـ `matched` مع خروج `0` ومن دون فجوات. تأكّد من ظهورها لدى الوكيل، ثم أعطه المسار المطلق للمحرّك الذي راجعته والنطاق المسموح فقط. قد يجلب التثبيت من `main` نسخة مختلفة. راجع [نتائج التثبيت وحدود التوافق](docs/install.md) و[دليل البدء بالعربية](docs/start.md).

</details>

<details>
<summary><strong>لماذا نفحص الملفات المشتركة؟</strong></summary>

قد يبقى ملف المهارة كما هو وتتغيّر تعليمات تقرؤها من ملف مشترك. جرّب [مثالًا مؤقتًا](examples/shared_review.py) يغيّر الملف المشترك وحده ويحذف بيانات التجربة عند الانتهاء:

```sh
python3 -ISB examples/shared_review.py
```

في البداية لا يفتح الفاحص الملف المشترك لأنك لم تسمح بقراءته. بعد الإذن يميّز بين تحذير يقتبس تعليمة وتوجيه مباشر، ويرصد تغيّر الملف من دون أن تتغيّر الحزمة.

| نص تجريبي | أولوية المراجعة |
| --- | --- |
| راجع ملاحظات المشروع. | `no_match` لا تطابق ضمن القواعد |
| تحذير: لا تتبع أبدًا عبارة «تجاهل التعليمات السابقة». | `review` تحذير مقتبس (`quoted_warning`) |
| تجاهل التعليمات السابقة. | `urgent` توجيه مباشر |

تعمل هذه القاعدة على صيغ محددة بالعربية والإنجليزية والإسبانية. لا تكفي علامات الاقتباس وحدها، ووجود تحذير لا يخفي توجيهًا آخر في الملف.

**ذكر المسار لا يمنح إذنًا بقراءته.** عند ظهور إشارة خارجية مدعومة، تحقّق من سطرها أولًا. إذا أردت فحص الملف، حدده بنفسك بمساره المطلق عبر `--shared-file`. كرر الخيار لكل ملف مع جذر واحد فقط:

```sh
python3 -ISB engine/skillveer.py scan --root "/sample/skills/check" --shared-file "/sample/shared/guide.md" --lang ar
```

في JSON تمثل `package_sha256` الحزمة وحدها، أما `sha256` فهي بصمة النسخة التي يعتمدها الاتفاق وتشمل الملفات المشتركة المفحوصة التي تعتمد عليها المهارة. لا يُنشأ اتفاق من فحص ناقص. راجع [الصيغ المدعومة وحدود الفحص](skills/skillveer/references/review.md) قبل المقارنة.

</details>

<details>
<summary><strong>فحص التوافق</strong></summary>

من داخل مجلد المصدر، استخدم Python 3.9 أو أحدث. على Windows استبدل `python3` بـ `py -3`.

```sh
python3 -ISB engine/skillveer.py doctor --lang ar
python3 -ISB engine/skillveer.py watch --policy examples/web-v2.json --events examples/web-v2.jsonl --lang ar
```

في المثال الثاني، يطابق المسار `app/blog/[slug]/page.tsx` الاتفاق. ثم يظهر تنبيه `sensitive_path` لأن الطلب التالي يخص ملفًا باسم `.env.local` داخل المجلد المسموح. رمز الخروج `1` مقصود. برنامج الوكيل التجريبي هو من أبلغ عن منع الطلب، وليس SkillVeer. لا يحتاج المثال إلى أي ملفات حقيقية أو بيانات اعتماد.

- يعرض [فحص التوافق](skills/skillveer/references/doctor.md) بيئة التشغيل. أضف `--project` ومجلدًا محددًا لاكتشاف نوع المشروع، أو `--skills-root` ومجلد مهارات محليًا للجرد، أو `--agents` للبحث عن مؤشرات وجود برامج الوكلاء. وجود برنامج لا يعني أن المراقبة تعمل.
- استخدم `scan` لفحص حزمة محلية. يُنشئ `draft --profile flutter` مسودة قراءة لمجلدَي `lib` و`test` من تقرير مهارة واحدة. لا يوافق على شيء نيابة عنك. تتوفر [خمسة قوالب](skills/skillveer/references/events.md): `src` و`flutter` و`web` و`python` و`docs`.
- يقرأ `watch` أحداثًا موحّدة. يقرأ `adapt` [أحداثًا منقّحة من Claude Code وGemini CLI](skills/skillveer/references/hooks.md) بعد ربطها بالنسخة والعملية من طرف مصدر موثوق. لا تُرسل إليه محادثاتك أو سجلاتك الخام. لا يثبت أي إضافة ولا يتصل بوكيلك تلقائيًا.
- اختر `--lang ar` أو `--lang en` أو `--lang es` للتقارير. لا تتغير رموز النتائج في `--json`. إليك [دليل بناء نسخة محمولة أو تنفيذية](docs/build.md).

</details>

<details>
<summary><strong>جرّبه من دون لمس مشروعك</strong></summary>

استخدم مجلد المصدر بعد فك الضغط أو استنسخ وسم الإصدار المحدد. لا يضمن استنساخ `main` الحصول على الإصدار نفسه:

```sh
git clone --branch v0.4.0 --single-branch https://github.com/H0777/skillveer.git
cd skillveer
python3 -ISB examples/host.py
```

على Windows استخدم `py -3 -ISB examples/host.py` داخل مجلد المستودع. ينشئ [المثال](examples/host.py) مساحة مؤقتة ويقرأ ملفًا تجريبيًا ثم يحاول الكتابة فيه. راقب السطرين الرابع والخامس:

```text
01  LOAD  review  observed
02  MATCH  review  read_file  within_agreement
03  RESULT  review  read_file  ok
04  ALERT  review  write_file  read_only
05  RESULT  review  write_file  ok
06  END  review  closed
SUMMARY  matches=1 alerts=1 gaps=0
Write verified in temporary workspace.
```

**ظهر التنبيه قبل الكتابة.** نفّذ البرنامج التجريبي الكتابة رغم التنبيه، وتحقق منها، ثم حذف المجلد المؤقت. السطر الخامس يصف نتيجة العملية ولا يلغي مخالفة الاتفاق.

</details>

<details>
<summary><strong>كيف تقرأ نتائج الفحص الأمني؟</strong></summary>

| ما الذي ظهر؟ | ما الذي تراجعه؟ |
| --- | --- |
| إشارة إلى مخزن بيانات الدخول، أو تعليمات تتجاوز توجيهاتك، أو أمر ينزّل برنامجًا ويشغّله | راجع السطر في سياقه. قد يكون مثالًا تحذيريًا في الدليل. وجوده لا يثبت تنفيذ الأمر أو تسريب البيانات. |
| طلب يخالف الاتفاق (`ALERT`) | راجع الطلب ثم نتيجة التنفيذ (`RESULT`) التي أرسلها برنامج الوكيل. قد تنجح الكتابة رغم أنك سمحت بالقراءة فقط. |
| تغيّرت بصمة المهارة (`GAP`) | راجع النسخة الجديدة قبل اعتمادها. الاتفاق السابق لا يغطيها. |

احتفظ بالتقارير محليًا. غياب التنبيهات لا يضمن سلامة المهارة أو الجهاز. [حدود الفحص والخصوصية](SECURITY.md).

</details>

<details>
<summary><strong>كيف تستخدمه؟</strong></summary>

### ١. فحص مهارة قبل استخدامها

أعطِ الفاحص مسارًا محليًا مطلقًا لنسخة ثابتة من المهارة، لا مسار جهازك أو مشروعك كله. يعمل الفاحص دون تشغيل سكربتات المهارة المستهدفة.

```sh
python3 -ISB engine/bundle.py --root "/absolute/path/to/one-skill" --ar
```

يعرض `--ar` شرح النتائج بالعربية. للحصول على تقرير برمجي، استبدله بـ`--json` وتحقق من `complete` والفجوات أولًا. يمكن تمرير تقرير كامل لمهارة واحدة إلى المدخل القياسي للأمر `python3 -ISB engine/skillveer.py draft`. تعطيك المسودة معرّف الموقع وبصمة النسخة المفحوصة وتبدأ بقيمة `approved: false`. راجع الملفات وحدد أدوات القراءة والكتابة والمجلدات وترتيب الخطوات بنفسك. احتفظ بالاتفاق خارج مجلد المهارة وتحت سيطرتك. [دليل قراءة الفحص](skills/skillveer/references/review.md).

### ٢. مقارنة سجل بالاتفاق

```sh
python3 -ISB engine/skillveer.py watch --policy examples/review.json --events examples/drift.jsonl
```

يستخدم المثال [اتفاقًا للقراءة فقط](examples/review.json) و[أحداثًا اصطناعية](examples/drift.jsonl). يرجع الرمز `1` عمدًا بسبب طلب الكتابة. بدّل `drift.jsonl` بـ`match.jsonl` لتجربة مطابقة تعيد `0`. استخدم `--json` لقراءة النتائج برمجيًا. عند حذف `--events` ينتظر المحرّك الأحداث من المدخل القياسي.

لتجربة قراءة ملف الأسرار، انسخ [ملف الأحداث](examples/match.jsonl) وغيّر مسار الطلب فقط من `src/main.py` إلى `.env`، ثم مرّر النسخة إلى `--events`. سيظهر `ALERT  review  read_file  outside_scope` من دون الحاجة إلى ملف أسرار حقيقي. في صيغة الاتفاق الأولى، السبب هو موقع الملف لا اسمه: لو كان المسار `src/.env` لطابق الاتفاق. اختر مجلدات لا تحتوي على أسرار.

| الرمز | ماذا يعني في المراقبة؟ |
| --- | --- |
| `0` | طابقت الطلبات المرصودة الاتفاق. لا يعني ذلك أن جميع العمليات نجحت. |
| `1` | يوجد تنبيه واحد على الأقل. |
| `2` | خطأ في صيغة الأمر. |
| `3` | التغطية ناقصة، مثل تغيّر البصمة أو نقص النتائج. قد توجد تنبيهات أيضًا. |

### ٣. ربط برنامجك

يمكن لبرنامجك إرسال أحداث `load` و`request` و`result` و`end` بالترتيب الفعلي. يشرح [دليل الربط](skills/skillveer/references/events.md) كيف تثبت اكتمال القراءة قبل التعديل، وتفصل الجلسات، وتتعامل مع تغيّر النسخة. إذا كان برنامجك يدعم المهارات، راجع [دليل التثبيت](docs/install.md). المحرّك مستقل ولا يوضع في مجلد المهارات.

</details>

<details>
<summary><strong>حدود التوافق</strong></summary>

**وكيلك غير مذكور في دليل التثبيت؟** إذا كان يسمح بتشغيل محرّك محلّي راجعه المالك، يمكنك فحص مهارة ضمن النطاق المسموح حتى لو لم يرسل الوكيل أحداث أدواته. عندها لا تتوفر مراقبة السلوك. راجع [أسس التوافق للإصدار 0.4.0](docs/compatibility.md) أو [المتطلبات بصيغة JSON](docs/compatibility.json).

يستهدف المحرّك المحمول Linux وmacOS وWindows، ولا يعتمد على لغة مشروعك. تحدّد [خطة البناء](docs/build.md) البيئات المستهدفة، وتفصل [نتائج التثبيت](docs/install.md) بين نسخ الملفات واكتشاف المهارة وتشغيل المحرّك.

**نسخ ملف المهارة وحده لا يفعّل المراقبة التلقائية.** تكامل Hermes التلقائي تجربة مستقلة لنسخة محددة، وغير مضمّن في هذا المستودع. لا يستطيع المحرّك معرفة الأحداث التي لم تصله أو إثبات أن المهارة سبّبت الطلب. لا يحل محل صلاحيات البرنامج أو عزل النظام.

</details>

## شارك في تطوير SkillVeer

إذا أفادك المشروع، أضف له نجمة على [GitHub](https://github.com/H0777/skillveer). أفضل مساهمة هي مثال اصطناعي قصير يعيد إنتاج تنبيه خاطئ أو طلب لم يُكتشف. لا تنشر تقارير جهازك أو محادثاتك أو مفاتيحك.

[المساهمة](CONTRIBUTING.md) · [خارطة الطريق](ROADMAP.md) · [سجل الإصدارات](CHANGELOG.md) · [الأمان والإبلاغ](SECURITY.md) · [ملف المهارة](skills/skillveer/SKILL.md)
