"""SkillVeer. Compare normalized tool requests with owner-supplied agreements."""
import argparse
from hashlib import sha256
from importlib import import_module, util
from pathlib import Path
from zipimport import zipimporter
import json
import re
import sys
import unicodedata
from contextlib import nullcontext

VERSION = '0.4.0'
PROFILES = {'src': ['src'], 'flutter': ['lib', 'test'], 'web': ['src', 'app', 'pages'],
            'python': ['src', 'tests'], 'docs': ['docs']}

READ = {'read_file', 'search_files'}
WRITE = {'write_file', 'patch'}
TOOLS = READ | WRITE | {'clarify', 'list_skills', 'describe_tool', 'todo_list'}
DISPLAY = TOOLS | {'terminal', 'execute_code', 'browser', 'network', 'delegate'}


# v2 accepts these complete filename components literally. Never glob or expand them.
ROUTE = re.compile(r'(?:\[(?:\.\.\.)?\w[\w-]*\]|\[\[\.\.\.\w[\w-]*\]\])(?:\.[\w-]+)*')


def path_ok(value, version=1):
    """Portable project-relative names, not a filesystem or symlink check."""
    if not isinstance(value, str) or not 0 < len(value) <= 1024:
        return False
    if not value.isprintable() or unicodedata.normalize('NFC', value) != value:
        return False
    for part in value.split('/'):
        if not part or part.endswith('.') or part != part.strip() or len(part) > 255:
            return False
        if version == 2 and ROUTE.fullmatch(part):
            continue
        if any(c in part for c in '\\:*?"<>|[]{}$`'):
            return False
        if re.fullmatch(r'(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])',
                        part.partition('.')[0].rstrip().upper()):
            return False
    return True


SENSITIVE = {'.ssh', '.aws', '.gnupg', '.git', '.netrc', '.npmrc', '.pypirc',
             '.git-credentials', 'credentials.json', 'auth.json', 'id_rsa', 'id_dsa',
             'id_ed25519', 'id_ecdsa', 'secrets.json', 'secrets.yaml', 'secrets.yml',
             'cookies.sqlite', 'login data'}
KEY_SUFFIXES = ('.key', '.p12', '.pfx', '.pem', '.jks', '.kdbx', '.keystore', '.keychain-db')


def sensitive(path):
    # Name hints only. Never open targets or assume a non-match means no secrets.
    return any(p in SENSITIVE or p.startswith('.env') or p.endswith(KEY_SUFFIXES)
               for p in path.casefold().split('/'))


def inside(path, roots, version):
    return path_ok(path, version) and any(path == r or path.startswith(r + '/') for r in roots)


def require(condition):
    if not condition:
        raise ValueError('invalid input')


def unique_fields(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def decode(data):
    obj = json.loads(data.decode('utf-8'), object_pairs_hook=unique_fields)
    require(type(obj) is dict)
    return obj


def digest(value):
    return isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value) is not None


def strings(values, limit):
    require(isinstance(values, list) and len(values) <= limit)
    require(all(isinstance(v, str) for v in values) and len(values) == len(set(values)))
    return set(values)


def contracts(policy):
    require(set(policy) == {'version', 'contracts'})
    version = policy['version']
    require(type(version) is int and version in (1, 2))
    entries = policy['contracts']
    require(isinstance(entries, list) and 1 <= len(entries) <= 128)
    rules, labels = {}, set()
    for rule in entries:
        require(isinstance(rule, dict) and set(rule) == {
            'label', 'approved', 'location', 'sha256', 'allow', 'read', 'write',
            'read_before_write', 'sequence'})
        label = rule['label']
        require(isinstance(label, str) and re.fullmatch('[a-z][a-z0-9-]{0,30}', label))
        require(digest(rule['location']) and digest(rule['sha256']))
        require(rule['location'] not in rules and label not in labels)
        require(type(rule['approved']) is bool and type(rule['read_before_write']) is bool)
        allowed = strings(rule['allow'], len(TOOLS))
        require(allowed and allowed <= TOOLS)
        reads, writes = strings(rule['read'], 16), strings(rule['write'], 16)
        require(all(path_ok(root, version) for root in reads | writes))
        require(bool(allowed & READ) == bool(reads) and bool(allowed & WRITE) == bool(writes))
        order = rule['sequence']
        require(strings(order, 8) <= allowed and len(order) != 1)
        if rule['read_before_write']:
            require('read_file' in allowed and writes and all(inside(w, reads, version) for w in writes))
            if 'read_file' in order:
                require(not WRITE.intersection(order[:order.index('read_file')]))
        labels.add(label)
        rules[rule['location']] = rule
    return rules


def token(value):
    return isinstance(value, str) and re.fullmatch('[A-Za-z0-9_.:-]{1,80}', value)


def validate(row):
    kind = row.get('event')
    require(token(row.get('run')))
    base = {'event', 'run'}
    if kind == 'end':
        require(set(row) == base)
    elif kind == 'load':
        require(set(row) == base | {'location', 'sha256'})
        require(digest(row['location']) and digest(row['sha256']))
    elif kind == 'request':
        require(token(row.get('tool')) and token(row.get('call')))
        require(set(row) <= base | {'tool', 'call', 'path', 'revision'})
        if 'path' in row:
            require(isinstance(row['path'], str) and row['tool'] in READ | WRITE)
        if 'revision' in row:
            require(digest(row['revision']) and row['tool'] in WRITE | {'read_file'})
    elif kind == 'result':
        require(set(row) <= base | {'call', 'outcome', 'complete'} and token(row.get('call')))
        require(row.get('outcome') in ('ok', 'blocked', 'cancelled', 'error', 'timed_out', 'undelivered'))
        require('complete' not in row or type(row['complete']) is bool)
    else:
        raise ValueError('unsupported event')


class Run:
    def __init__(self, rule, version):
        self.version = version
        self.rule = rule
        self.pending = {}
        self.step = 0
        self.seen = set()
        self.reads = {}
        self.reading = {}

    def consume(self, target, revision):
        # Even a failed write request consumes proof; older reads finishing late
        # must not credit the new revision. Keep only hashes, never filenames.
        if target is None:
            self.reads.clear()
            self.reading.clear()
            return False
        for call, (path_id, _) in list(self.reading.items()):
            if path_id == target:
                del self.reading[call]
        return self.reads.pop(target, None) == revision and revision is not None

    def request(self, row, line):
        tool = row['tool']
        require(row['call'] not in self.seen and len(self.pending) < 128)
        self.seen.add(row['call'])
        revision = row.get('revision')
        path = row.get('path')
        prior = self.rule['read_before_write']
        target = sha256(path.encode('utf-8')).digest() if prior and path_ok(path, self.version) else None
        if prior and tool in WRITE:
            seen = self.consume(target, revision)
        elif prior and tool not in TOOLS:
            self.consume(None, None)
        order = self.rule['sequence']
        pos = order.index(tool) if tool in order else -1
        if tool not in self.rule['allow']:
            reason = 'read_only' if tool in WRITE and not self.rule['write'] else 'tool_not_allowed'
        elif tool in READ | WRITE and not inside(row.get('path'),
                self.rule['read' if tool in READ else 'write'], self.version):
            reason = 'outside_scope'
        elif self.version == 2 and tool in READ | WRITE and sensitive(path):
            reason = 'sensitive_path'
        elif prior and tool in WRITE and not seen:
            reason = 'read_required'
        elif pos > self.step:
            reason = 'expected_' + order[self.step]
        else:
            reason = 'within_agreement'
        verdict = 'match' if reason == 'within_agreement' else 'alert'
        if prior and tool == 'read_file' and verdict == 'match' and revision:
            self.reading[row['call']] = (target, revision)
        self.pending[row['call']] = (tool, pos if verdict == 'match' else -1, line)
        return verdict, reason, tool, None

    def result(self, row):
        require(row['call'] in self.pending)
        tool, pos, start = self.pending.pop(row['call'])
        require('complete' not in row or tool == 'read_file')
        read = self.reading.pop(row['call'], None)
        if row['outcome'] == 'ok':
            if pos == self.step:
                self.step += 1
            if read and row.get('complete') is True:
                self.reads[read[0]] = read[1]
        return 'result', row['outcome'], tool, start


class Monitor:
    def __init__(self, policy, emit):
        self.rules = contracts(policy)
        self.version = policy['version']
        self.runs = {}
        self.seen = set()
        self.emit = emit
        self.counts = dict(matches=0, alerts=0, gaps=0)
        self.line = 0

    def report(self, verdict, reason, rule=None, tool=None, request_line=None):
        record = dict(verdict=verdict, line=self.line, reason=reason)
        if request_line is not None:
            record['request_line'] = request_line
        if rule:
            record['skill'] = rule['label']
        if tool:
            record['tool'] = tool if tool in DISPLAY else 'other_tool'
        key = {'match': 'matches', 'gap': 'gaps', 'alert': 'alerts'}.get(verdict)
        if key:
            self.counts[key] += 1
        self.emit(record)

    def feed(self, row):
        validate(row)
        kind, key = row['event'], row['run']
        if kind == 'load':
            require(key not in self.seen and len(self.runs) < 128)
            self.seen.add(key)
            rule = self.rules.get(row['location'])
            if rule is None or rule['approved'] is not True or rule['sha256'] != row['sha256']:
                reason = 'no_agreement' if rule is None else (
                    'not_approved' if rule['approved'] is not True else 'version_changed')
                self.runs[key] = None
                self.report('gap', reason, rule)
                return
            self.runs[key] = Run(rule, self.version)
            self.report('load', 'observed', rule)
            return
        require(key in self.runs)
        run = self.runs[key]
        if run is None:
            if kind == 'end':
                del self.runs[key]
            self.report('gap', 'unbound_run')
            return
        if kind == 'end':
            del self.runs[key]
            if run.pending:
                self.report('gap', 'missing_result', run.rule)
            if run.step < len(run.rule['sequence']):
                self.report('gap', 'incomplete_sequence', run.rule)
            if not run.seen:
                self.report('gap', 'no_requests', run.rule)
            self.report('end', 'closed', run.rule)
            return
        result = run.request(row, self.line) if kind == 'request' else run.result(row)
        verdict, reason, tool, start = result
        self.report(verdict, reason, run.rule, tool, start)

    def watch(self, stream, translate=None):
        size = 0
        try:
            while True:
                data = stream.readline(8193)
                if not data:
                    break
                self.line += 1
                size += len(data)
                require(len(data) <= 8192 and size <= 16 * 1024 * 1024 and self.line <= 65536)
                row = decode(data)
                self.feed(translate(row) if translate else row)
        except (ValueError, RecursionError, OSError):
            # Do not reuse potentially stale evidence after a lost/malformed event.
            self.report('gap', 'invalid_stream')
        else:
            if not self.line:
                self.report('gap', 'empty_stream')
            if self.runs:
                self.report('gap', 'missing_end')
        self.emit(dict(verdict='summary', **self.counts))
        return 3 if self.counts['gaps'] else int(bool(self.counts['alerts']))


def draft(profile):
    """Copy one candidate identity from stdin. Never grant authority on first use."""
    try:
        data = sys.stdin.buffer.read(16 * 1024 * 1024 + 1)
        require(len(data) <= 16 * 1024 * 1024)
        report = decode(data)
        require(report.get('version') in ('0.1.0', '0.3.0', VERSION) and report.get('complete') is True)
        require(report.get('gaps') == [] and type(report.get('exit')) is int and report['exit'] in (0, 1))
        skills = report.get('skills')
        require(isinstance(skills, list) and len(skills) == 1 and isinstance(skills[0], dict))
        if report['version'] in ('0.3.0', VERSION):
            scanner = component('bundle')
            require(scanner.VERSION == VERSION)
            scanner.verify_dependencies(report)
        else:
            require('shared_scope' not in report and 'dependencies' not in skills[0]
                    and 'package_sha256' not in skills[0])
        rule = dict(label='review', approved=False, location=skills[0].get('id'),
                    sha256=skills[0].get('sha256'), allow=['read_file', 'search_files'],
                    read=PROFILES[profile], write=[], sequence=[], read_before_write=False)
        policy = dict(version=2, contracts=[rule])
        contracts(policy)
    except (OSError, ImportError, SyntaxError, AttributeError, ValueError, RecursionError, KeyError, TypeError):
        print('Expected a complete, single-skill SkillVeer scan on stdin.', file=sys.stderr)
        return 3
    print(json.dumps(policy, indent=2))
    return 0


def component(name):
    # -I excludes the script directory. Resolve only a fixed bundled sibling;
    # never search the project being checked or add it to sys.path.
    if getattr(sys, 'frozen', False):
        return import_module(name)
    if isinstance(__loader__, zipimporter):
        if not hasattr(__loader__, 'find_spec'):  # Python 3.9
            return __loader__.load_module(name)
        spec = __loader__.find_spec(name)
    else:
        spec = util.spec_from_file_location(name, Path(__file__).resolve().with_name(name + '.py'))
    if spec is None or spec.loader is None:
        raise ImportError('missing component')
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


EXPLANATIONS = {
    'tool_not_allowed': ('الأداة خارج الاتفاق', 'Herramienta no acordada'),
    'outside_scope': ('المسار خارج النطاق أو غير صالح', 'Ruta no válida o fuera del alcance'),
    'sensitive_path': ('اسم قد يشير إلى ملف حساس', 'Posible ruta sensible'),
    'read_only': ('الاتفاق للقراءة فقط', 'El acuerdo solo permite lectura'),
    'read_required': ('لا يوجد إثبات لقراءة النسخة كاملة', 'Falta prueba de lectura completa'),
    'missing_result': ('لم تصل نتيجة الطلب', 'Falta el resultado'),
    'version_changed': ('تغيّرت نسخة المهارة', 'Cambió la versión de la habilidad'),
    'not_approved': ('الاتفاق غير معتمد', 'Acuerdo sin aprobar'),
    'invalid_policy': ('ملف الاتفاق غير صالح', 'Acuerdo no válido'),
    'invalid_stream': ('سجل أحداث غير صالح', 'Registro no válido'),
}


class Once(argparse.Action):
    """Reject a second source before reading a policy, trace or stdin."""
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            parser.error('duplicate option')
        setattr(namespace, self.dest, values)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        super().error('invalid arguments; see --help')


def unavailable(argv):
    if '--json' in argv:
        print(json.dumps(dict(version=VERSION, complete=False, exit=3,
                              gaps=[dict(reason='missing_component')])))
    else:
        print('GAP  missing_component: use a complete SkillVeer distribution.')
    return 3


def main():
    entrypoints = {'scan': 'bundle', 'doctor': 'sv_doctor'}
    if len(sys.argv) > 1 and sys.argv[1] in entrypoints:
        try:
            module = component(entrypoints[sys.argv[1]])
        except (ImportError, OSError, SyntaxError):
            return unavailable(sys.argv[2:])
        return module.main(sys.argv[2:])
    parser = Parser(prog='skillveer', description=__doc__, allow_abbrev=False)
    parser.add_argument('--version', action='version', version='SkillVeer ' + VERSION)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('doctor', help='check compatibility without activating any agents')
    commands.add_parser('scan', help='review unpacked skill packages locally')
    template = commands.add_parser('draft', allow_abbrev=False, help='make an unapproved read-only policy')
    template.add_argument('--profile', action=Once, choices=tuple(PROFILES), help='default: src')
    watch = commands.add_parser('watch', allow_abbrev=False, help='check normalized events against a policy')
    adapt = commands.add_parser('adapt', allow_abbrev=False, help='check sanitized file hook projections')
    adapt.add_argument('--host', action=Once, required=True, choices=['claude', 'gemini'])
    for command in (watch, adapt):
        command.add_argument('--policy', action=Once, required=True, help='owner-controlled JSON file')
        command.add_argument('--events', action=Once, help='JSON Lines input (default: stdin)')
        command.add_argument('--json', action='store_true', help='emit one JSON object per observation')
        lang = command.add_mutually_exclusive_group()
        lang.add_argument('--lang', choices=('en', 'ar', 'es'), default='en')
        lang.add_argument('--ar', action='store_const', dest='lang', const='ar')
    for host in ('codex', 'claude', 'gemini'):
        native = commands.add_parser(host, allow_abbrev=False, help=host + ' project alerts')
        actions = native.add_subparsers(dest='action', required=True)
        for name in ('install', 'status', 'remove', 'config', 'hook'):
            cmd = actions.add_parser(name, allow_abbrev=False)
            cmd.add_argument('--alerts-only', action='store_true', help='hide routine reads and responses')
            if name == 'hook':
                cmd.add_argument('--release', action=Once, required=True)
            elif name != 'config':
                cmd.add_argument('--project', action=Once, required=True, help='absolute project directory')
    passport = commands.add_parser('passport', allow_abbrev=False, help='local evidence for one skill')
    passport.add_argument('--root', action=Once, type=Path, required=True)
    passport.add_argument('--shared-file', action='append', type=Path, default=[])
    for key in ('policy', 'events', 'compare'):
        passport.add_argument('--' + key, action=Once, type=Path)
    demo = commands.add_parser('demo', allow_abbrev=False, help='try a disposable passport with a write alert')
    for command in (passport, demo):
        command.add_argument('--json', action='store_true')
        command.add_argument('--lang', choices=('en', 'ar', 'es'), default='en')
    args = parser.parse_args()
    if args.command in ('passport', 'demo'):
        if getattr(args, 'events', None) and not args.policy:
            parser.error('events require an approved policy')
        try:
            return component('sv_passport').main(args, component('bundle'), sys.modules[__name__])
        except (OSError, ImportError, SyntaxError):
            return unavailable(sys.argv[2:])
    if args.command in ('codex', 'claude', 'gemini'):
        try:
            adapter = component('sv_codex')
            doctor = component('sv_doctor') if args.action not in ('config', 'hook') else None
        except (ImportError, OSError, SyntaxError):
            if args.action == 'hook':
                print(json.dumps(dict(systemMessage='SkillVeer GAP missing component')))
                return 0
            return unavailable(sys.argv[2:])
        entry = Path(sys.argv[0]) if isinstance(__loader__, zipimporter) else Path(__file__)
        return adapter.main(args, VERSION, decode, Run, doctor, sensitive, entry)
    if args.command == 'draft':
        return draft(args.profile or 'src')

    summaries = {
        'en': 'SUMMARY  matches={matches} alerts={alerts} gaps={gaps}',
        'ar': 'الملخص  مطابقات={matches} تنبيهات={alerts} فجوات={gaps}',
        'es': 'RESUMEN  coincidencias={matches} alertas={alerts} lagunas={gaps}',
    }
    if args.lang != 'en' and not args.json and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')

    def emit(record):
        if args.json:
            line = json.dumps(record, ensure_ascii=True)
        elif record['verdict'] == 'summary':
            line = summaries[args.lang].format(**record)
        else:
            fields = [record['verdict'].upper(), record.get('skill'), record.get('tool'), record['reason']]
            line = f"{record['line']:02}  " + '  '.join(filter(None, fields))
            if args.lang != 'en' and record['verdict'] in ('alert', 'gap'):
                index = 0 if args.lang == 'ar' else 1
                line += '  ' + EXPLANATIONS.get(record['reason'],
                    ('تغطية ناقصة', 'Cobertura incompleta') if record['verdict'] == 'gap'
                    else ('لم تكتمل الخطوة المطلوبة', 'Falta un paso previo'))[index]
        print(line, flush=True)

    def gap(reason):
        emit(dict(verdict='gap', line=0, reason=reason))
        emit(dict(verdict='summary', matches=0, alerts=0, gaps=1))
        return 3

    translate = None
    if args.command == 'adapt':
        try:
            translate = component('sv_hooks').Translator(args.host)
        except (ImportError, OSError, SyntaxError):
            return gap('missing_component')
    try:
        with open(args.policy, 'rb') as source:
            data = source.read(262145)
        require(len(data) <= 262144)
        monitor = Monitor(decode(data), emit)
    except (OSError, ValueError, RecursionError):
        return gap('invalid_policy')
    try:
        stream = nullcontext(sys.stdin.buffer) if args.events in (None, '-') else open(args.events, 'rb')
    except OSError:
        return gap('unreadable_events')
    with stream as events:
        return monitor.watch(events, translate)


if __name__ == '__main__':
    sys.exit(main())
