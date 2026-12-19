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

let task = 'replay';
let os = 'win';
let reset;
const copyText = text('Copy', 'نسخ');
const tasks = {
  replay: ['watch --policy examples/review.json --events examples/drift.jsonl',
           el('#instruction').textContent, 'docs/start.md'],
  scan: ['scan --root ', text('Replace the sample path with a local unpacked skill you have permission to review. A scan inspects files without running their scripts.',
       'استبدل المسار بمجلد مهارة محلية تملك إذن فحصها بعد فكّ الضغط. يقرأ المحرّك الملفات دون تشغيل سكربتاتها.'), 'skills/skillveer/references/review.md'],
  codex: ['codex install --project ', text('Replace the path with your project. Keep the kit outside it. Review the three entries in /hooks and start a new session. Existing hook files are preserved.',
       'استبدل المسار بمشروعك واحتفظ بالحزمة خارجه. راجع التعريفات الثلاثة في ‎/hooks‎ ثم افتح جلسة جديدة. يحتفظ المثبّت بملفات الربط الموجودة.'), 'docs/codex.md']
};
function render() {
  const [args, hint, guide] = tasks[task];
  const win = os === 'win';
  const path = task === 'replay' ? '' : '"' + (win ? 'C:\\Work\\' : '/home/user/') +
    (task === 'scan' ? 'my-skill' : 'project') + '"';
  el('#cmd').textContent = (win ? 'py -3' : 'python3') + ' -ISB skillveer.pyz ' + args + path +
    (ar && task !== 'codex' ? ' --lang ar' : '');
  el('#instruction').textContent = hint;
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
