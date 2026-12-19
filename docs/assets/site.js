'use strict';
const el = selector => document.querySelector(selector);
const ar = document.documentElement.lang === 'ar';
const text = (en, arabic) => ar ? arabic : en;
const examples = {
  read: ['read_file src/main.py', 'within_agreement',
    text('Reading a file under src/ matches this agreement. The host still has to report whether the read succeeded.',
         'قراءة هذا الملف ضمن مجلد المصدر تطابق الاتفاق. نحتاج إلى رد المضيف لمعرفة ما إذا نجحت القراءة.')],
  write: ['write_file src/main.py', 'read_only', el('#explain').textContent],
  env: ['read_file .env', 'outside_scope',
    text('The .env file is at the project root, outside src/. This example checks the request without opening a file.',
         'الملف المطلوب في جذر المشروع خارج نطاق القراءة المسموح به. تفحص التجربة الطلب دون فتح الملف.')]
};

function choices(key, update) {
  const buttons = document.querySelectorAll('[data-' + key + ']');
  for (const button of buttons) {
    button.addEventListener('click', () => {
      for (const item of buttons) item.setAttribute('aria-pressed', String(button === item));
      update(button.dataset[key]);
    });
  }
}
choices('case', value => {
  const demo = el('#demo');
  const [request, reason, explanation] = examples[value];
  demo.dataset.state = value === 'read' ? 'match' : 'alert';
  el('#request').textContent = request;
  el('#reason').textContent = reason;
  el('#explain').textContent = explanation;
  demo.classList.remove('run');
  void demo.offsetWidth;
  demo.classList.add('run');
});

let task = 'install';
let os = 'win';
let reset;
const copyText = text('Copy', 'نسخ');
const wheel = 'https://github.com/H0777/skillveer/releases/download/v0.4.0/skillveer-0.4.0-py3-none-any.whl#sha256=35f013ef58cf4bc3bb7a54896587195cfd7b8ed87b1622d798f971a2d3f64131';
const liveHint = text('Use an absolute project path. Review the generated hooks in your host and start a new session. Existing settings are preserved. Add --alerts-only to hide routine notices.',
                      'حدّد مسارًا مطلقًا لمشروعك. راجع إعدادات الربط داخل الوكيل وافتح جلسة جديدة. تبقى الإعدادات الموجودة محفوظة. أضف ‎--alerts-only‎ لإخفاء الإشعارات الروتينية.');
const tasks = {
  install: ['', el('#instruction').textContent, 'docs/install.md'],
  demo: ['demo', text('Try a synthetic skill and a read-only policy. The simulated write succeeds and still raises an alert.',
    'جرّب مهارة اصطناعية واتفاقًا للقراءة فقط. تنجح الكتابة في المثال ويظهر التنبيه.'), 'docs/live.md'],
  passport: ['passport --root ', text('Use an unpacked skill directory. A passport separates findings, changes and observed actions.',
    'استخدم مجلد مهارة بعد فك الضغط. يفصل الجواز بين نتائج الفحص والتغييرات والأفعال المرصودة.'), 'docs/live.md'],
  scan: ['scan --root ', text('Review only a local skill you have permission to inspect.',
    'افحص مهارة محلية لديك إذن بفحصها.'), 'skills/skillveer/references/review.md'],
  replay: ['watch --policy examples/review.json --events examples/drift.jsonl',
    text('Run from the extracted portable kit. Exit 1 is the expected write alert.',
         'شغّل الأمر من مجلد الحزمة المحمولة. يعني الرمز 1 ظهور تنبيه الكتابة المتوقع.'), 'docs/start.md'],
  claude: ['claude install --project ', liveHint, 'docs/live.md'],
  gemini: ['gemini install --project ', liveHint, 'docs/live.md'],
  codex: ['codex install --project ', liveHint, 'docs/codex.md']
};
function render() {
  const [args, hint, guide] = tasks[task];
  const win = os === 'win';
  const python = win ? 'py -3' : 'python3';
  const host = ['claude', 'gemini', 'codex'].includes(task);
  const local = ['scan', 'passport'].includes(task);
  const path = local || host ? '"' + (win ? 'C:\\Work\\' : '/home/user/') +
    (local ? 'my-skill' : 'project') + '"' : '';
  const prefix = task === 'replay' ? python + ' -ISB skillveer.pyz ' :
    win ? 'py -3 -m skillveer ' : 'skillveer ';
  const install = (win ? 'py -3 -m pip install --user --no-deps ' : 'pipx install ') + '"' + wheel + '"';
  el('#cmd').textContent = task === 'install' ? install : prefix + args + path + (ar && !host ? ' --lang ar' : '');
  el('#instruction').textContent = task === 'install' && !win ?
    text('Requires pipx. Run outside the project, then try a passport.', 'يتطلب pipx. شغّل الأمر خارج المشروع، ثم جرّب الجواز.') : hint;
  el('#more').href = 'https://github.com/H0777/skillveer/blob/main/' + guide;
  el('.copy span').textContent = copyText;
}
choices('task', value => { task = value; render(); });
choices('os', value => { os = value; render(); });
el('.copy').addEventListener('click', async () => {
  const code = el('#cmd');
  const label = el('.copy span');
  clearTimeout(reset);
  try {
    await navigator.clipboard.writeText(code.textContent);
    label.textContent = text('Copied', 'تم النسخ');
  } catch {
    const range = document.createRange();
    range.selectNodeContents(code);
    window.getSelection().removeAllRanges();
    window.getSelection().addRange(range);
    label.textContent = text('Select & copy', 'انسخ النص');
  }
  reset = setTimeout(() => { label.textContent = copyText; }, 2400);
});
