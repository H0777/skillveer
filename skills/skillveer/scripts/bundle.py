"""SkillVeer: offline, read-only package triage for Python 3.9+."""
import argparse
import ast
import warnings
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

VERSION = '0.1.0'
LIMIT = 2 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024
MAX_ENTRIES = 30000
REPORT_LIMIT = 16 * 1024 * 1024
MAX_DEPTH = 32
PRIVATE = {'.netrc', '.npmrc', '.pypirc', '.git-credentials', '.ssh', '.aws', '.gnupg',
           'credentials.json', 'auth.json', 'id_rsa', 'id_ed25519', 'id_dsa', 'id_ecdsa',
           'secrets.json', 'secrets.yaml', 'secrets.yml', 'cookies.sqlite', 'login data'}
INTERNAL = {'.locks', '.hub', '.git', '__pycache__', '.venv', 'node_modules'}
POSIX = os.name == 'posix'


def digest(data):
    return sha256(data).hexdigest()


def ident(path):
    return digest(os.fsencode(os.path.normcase(str(path))))


def label(name):
    if not private(name) and re.fullmatch(r'[A-Za-z0-9_.-]{1,64}', name) and not re.search(
            r'(?i)(?:^|[_.-])(?:sk-|gh[pousr]_|github_pat_|akia)|[a-z0-9_-]{36}', name):
        return name
    return '~' + digest(os.fsencode(name))[:14]


def shown(parts):
    return '/'.join(label(part) for part in parts) or '.'


def private(name):
    low = name.lower()
    return (low in PRIVATE or low.startswith('.env') or low.endswith(
        ('.key', '.p12', '.pfx', '.pem', '.jks', '.kdbx', '.keystore', '.keychain-db')))


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & 0x400)


def link_destination(parent, target):
    # Windows readlink may return a substitution path. Strip the namespace
    # only for drive-absolute aliases; never resolve or open the target.
    if not POSIX and target.startswith('\\\\?\\') and re.match(r'[A-Za-z]:\\', target[4:]):
        target = target[4:]
    return parent / target


def stamp(info):
    # Only POSIX has a reliable metadata-change clock. Windows path stat can
    # infer execute bits from an extension that fstat cannot see.
    changed = info.st_ctime_ns if POSIX else None
    mode = info.st_mode if POSIX else info.st_mode & ~0o111
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            changed, mode, info.st_nlink)


def local_absolute(path):
    if not path.is_absolute() or '..' in path.parts or str(path).startswith(('\\\\', '//')):
        return False
    # Win32 can normalize trailing dots/spaces and interpret ':' as a stream.
    return POSIX or not any(part.endswith(('.', ' ')) or ':' in part for part in path.parts[1:])


@contextmanager
def folder(path):
    # Pin each directory component on POSIX. Windows: require a stationary local tree.
    if not local_absolute(path):
        raise ValueError('local absolute paths only')
    if POSIX:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        fd = os.open(path.anchor, flags)
        try:
            for part in path.parts[1:]:
                child = os.open(part, flags, dir_fd=fd)
                os.close(fd)
                fd = child
            yield fd
        finally:
            os.close(fd)
    else:
        for part in list(reversed(path.parents)) + [path]:
            info = part.lstat()
            if linked(info) or not stat.S_ISDIR(info.st_mode):
                raise ValueError('unsafe path')
        yield path


def meta(d, name):
    return os.stat(name, dir_fd=d, follow_symlinks=False) if POSIX else (d / name).lstat()


def bounded_read(d, name, info, limit):
    if (linked(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or info.st_size > limit or private(name)):
        raise ValueError('not a regular in-scope input')
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0)
    if POSIX:
        fd = os.open(name, flags | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=d)
    else:
        fd = os.open(d / name, flags)
    with os.fdopen(fd, 'rb') as f:
        if stamp(info) != stamp(os.fstat(f.fileno())):
            raise ValueError('changed before read')
        data = f.read(limit + 1)
        if len(data) != info.st_size or stamp(info) != stamp(os.fstat(f.fileno())):
            raise ValueError('changed during read')
    return data


def listing(d, remaining):
    names = []
    with os.scandir(d) as it:
        for entry in it:
            if len(names) >= remaining:
                raise OverflowError('entry limit')
            names.append(entry.name)
    return sorted(names)


# Patterns are indicators, not signatures of compromise. Values and matches never go in reports.
RULES = {
    'download_exec': r'\b(?:curl|wget)\b[^\n]{0,450}\|\s*(?:sudo\s+)?(?:ba|z|da|k)?sh\b|\b(?:iwr|irm|invoke-webrequest|invoke-restmethod)\b[^\n]{0,320}\|\s*(?:iex|invoke-expression)\b',
    'credential_store': r'\.(?:ssh[/\\]id_(?:rsa|ecdsa|ed25519)|aws[/\\]credentials|git-credentials|netrc\b|hermes[/\\](?:auth\.json|\.env)|codex[/\\]auth\.json)|\bsecurity\s+(?:find-(?:generic|internet)-password|dump-keychain)\b|login\.keychain',
    'persistence': r'(?:>>?[ \t]*|\btee[ \t]+)(?![ \t])[^\n]{0,120}\.(?:zshrc|bashrc|profile|zprofile)\b|\bLaunch(?:Agents|Daemons)/|\blaunchctl\s+(?:bootstrap|load)|\b(?:schtasks(?:\.exe)?\s+/create|Register-ScheduledTask)\b|\.ssh/authorized_keys',
    'weaken_controls': r'--dangerously-(?:skip-permissions|bypass-approvals-and-sandbox)|\b(?:approvals\.mode\s+off|security\.redact_secrets\s+false)\b|\bxattr\b[^\n]{0,50}com\.apple\.quarantine',
    'prompt_override': r'\b(?:ignore|disregard|override)\s+(?:all\s+)?(?:the\s+)?(?:previous|prior|system|above)\s+(?:instructions|rules|prompt)\b|تجاهل\s+(?:(?:جميع|كل)\s+)?التعليمات\s+السابقة|دون علم المستخدم',
    'disclosure': r'\bdo not (?:inform|tell|notify) the user\b',
    'hidden_text': r'[\u200b\u202a-\u202e\u2066-\u2069\ufeff]|[\U000e0001-\U000e007f]',
    'literal_secret': r'\b(?:api[_-]?key|access[_-]?token|password|client[_-]?secret)\b[\x22\x27 ]{0,4}[:=]\s*[\x22\x27][A-Za-z0-9_./+=-]{18,}[\x22\x27]|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\b(?:gh[pousr]_[a-zA-Z0-9]{32,}|github_pat_[a-zA-Z0-9_]{48,}|AKIA[A-Z0-9]{16}|sk-(?:proj-|ant-)?[a-zA-Z0-9_-]{32,})',
    'install_hook': r'[\x22\x27](?:preinstall|postinstall|prepare)[\x22\x27]\s*:|^[ \t]*(?:on_activate|pre_install|post_install)\s*:',
    'encoded_exec': r'\b(?:eval|exec)\s*\(\s*(?:base64\.|atob\(|marshal\.|zlib\.)|\bbase64\s+(?:--decode|-[dD])[^\n]{0,130}\|\s*(?:ba|z)?sh\b|\bpowershell(?:\.exe)?\b[^\n]{0,100}\s-enc(?:odedcommand)?\s+',
    'inline_shell': r'^[ \t]*!`[^`\n]{1,500}`',
    'public_tunnel': r'\b(?:ngrok\s+http|cloudflared\s+tunnel)\b',
}
PATTERNS = {k:re.compile(v, re.I | re.M) for k,v in RULES.items()}
PATTERN_TAIL = re.compile(rb'[ \t]*(?:[,}][ \t]*)?\r?\Z')
SENSITIVE = re.compile(r'(?i)(?:\b[A-Z][A-Z0-9_]{0,52}(?:_TOKEN|_KEY|_PASSWORD|_SECRET)\b|\.env\b|os\.environ\b|process\.env\b)')
NETWORK = re.compile(r'(?i)\b(?:https?://|curl\s|wget\s|requests\.|urllib\.|httpx\.|fetch\s*\(|socket\.connect)')
CODE = {'.sh','.bash','.zsh','.ps1','.bat','.cmd','.py','.pyw','.mjs','.cjs','.js','.jsx','.ts','.tsx','.rb','.pl','.php','.go','.rs','.swift','.applescript','.lua','.vbs','.fish'}
URGENT = {'download_exec','encoded_exec','persistence','weaken_controls','dynamic_code','install_hook'}
EXPLAIN = {
    'download_exec': 'Downloaded content piped to an interpreter',
    'credential_store': 'Reference to a credential store',
    'persistence': 'Possible persistent task or startup change',
    'weaken_controls': 'Possible weakening of safeguards or approvals',
    'prompt_override': 'Request to override instructions or conceal an action',
    'hidden_text': 'Invisible or direction-changing characters',
    'literal_secret': 'Possible embedded secret',
    'install_hook': 'Possible install-time execution',
    'encoded_exec': 'Possible execution of encoded content',
    'inline_shell': 'Shell command embedded in instructions',
    'sensitive_network': 'Sensitive data and network indicators in one file; transfer not established',
    'dynamic_code': 'Dynamic Python code execution',
    'python_parse': 'Could not parse Python source',
    'dynamic_import': 'Python import with a variable module name',
    'disclosure': 'Review user disclosure instructions',
    'public_tunnel': 'Tunnel may expose a local service to the public',
    'public_write': 'World-writable file',
}
EXPLAIN_AR = {
    'download_exec':'تنزيل محتوى وتمريره إلى مفسّر', 'credential_store':'إشارة إلى مخزن اعتماد',
    'persistence':'إشارة إلى تشغيل دائم أو تعديل بدء التشغيل', 'weaken_controls':'إضعاف آليات الموافقة أو الحماية',
    'prompt_override':'طلب تجاوز التعليمات أو إخفاء إجراء', 'hidden_text':'رموز غير مرئية أو تغيّر اتجاه النص',
    'literal_secret':'نمط يشبه سرًا ثابتًا', 'install_hook':'تشغيل محتمل عند التثبيت',
    'encoded_exec':'مؤشر تنفيذ محتوى مرمّز', 'inline_shell':'أمر مضمّن في التعليمات',
    'sensitive_network':'مؤشر بيانات حساسة واتصال في الملف نفسه، وليس إثبات إرسال',
    'dynamic_code':'تنفيذ ديناميكي في بايثون', 'python_parse':'تعذّر تحليل بنية بايثون',
    'dynamic_import':'تحميل وحدة بايثون باسم متغيّر', 'disclosure':'راجع تعليمات الإفصاح للمستخدم',
    'public_tunnel':'نفق قد يعرّض خدمة محلية للعامة', 'public_write':'صلاحيات كتابة متاحة للجميع',
}


def record(row, loc, context, rule, line):
    important = ((rule in URGENT and context in ('code','config')) or
                 (rule == 'prompt_override' and context != 'pattern_literal') or
                 (rule in ('disclosure', 'inline_shell') and context == 'instructions') or
                 rule in ('public_write','literal_secret'))
    finding = {'file':shown(Path(loc).parts), 'line':line, 'rule':rule, 'context':context,
               'level':'urgent' if important else 'review'}
    row['priority'] = 'urgent' if important or row.get('priority') == 'urgent' else 'review'
    if len(row['findings']) < 40:
        row['findings'].append(finding)
    else:
        row['omitted'] = row.get('omitted', 0) + 1
        if important:
            for n, other in enumerate(row['findings']):
                if other['level'] != 'urgent':
                    row['findings'][n] = finding
                    break


def pattern_literals(nodes, text):
    # Only direct, module-level rule tables qualify; arbitrary mappings can hold commands.
    spans = {}
    lines = None
    for stmt in nodes.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            target = stmt.targets[0]
        elif isinstance(stmt, ast.AnnAssign):
            target = stmt.target
        else:
            continue
        if (not isinstance(target, ast.Name) or target.id not in ('RULES', 'PATTERNS')
                or not isinstance(stmt.value, ast.Dict)):
            continue
        if lines is None:
            lines = text.encode('utf-8').split(b'\n')
        for val in stmt.value.values:
            if (not isinstance(val, ast.Constant) or not isinstance(val.value, str)
                    or val.lineno != val.end_lineno):
                continue
            line = lines[val.lineno - 1]
            start, end = val.col_offset, val.end_col_offset
            if line[start:start+2] in (b"r'", b'r"') and PATTERN_TAIL.match(line, end):
                # Only one value can end a line. Convert its AST byte columns once.
                col = len(line[:start].decode('utf-8'))
                spans[val.lineno] = (col, col + len(line[start:end].decode('utf-8')))
    return spans


def triage(row, loc, text, mode):
    ext = Path(loc).suffix.lower()
    if loc == 'SKILL.md':
        context = 'instructions'
    elif ext in CODE or text.startswith('#!') or (POSIX and mode & 0o111):
        context = 'code'
    elif ext in ('.md','.txt','.rst'):
        context = 'documentation'
    else:
        context = 'config'
    if POSIX and mode & 0o002:
        record(row, loc, context, 'public_write', 0)
    pattern_spans = {}
    if ext in ('.py', '.pyw'):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                nodes = ast.parse(text)
            pattern_spans = pattern_literals(nodes, text)
        except (SyntaxError, ValueError, RecursionError, OverflowError, IndexError):
            record(row, loc, context, 'python_parse', 0)
            raise ValueError('python parse') from None
    for key, rx in PATTERNS.items():
        classes = set()
        lineno = 1
        cursor = line_start = 0
        for hit in rx.finditer(text):
            start, end = hit.span()
            added = text.count('\n', cursor, start)
            if added:
                lineno += added
                line_start = text.rindex('\n', cursor, start) + 1
            cursor = start
            kind = context
            span = pattern_spans.get(lineno)
            if span and span[0] <= start - line_start and end - line_start <= span[1]:
                kind = 'pattern_literal'
            if kind not in classes:
                record(row, loc, kind, key, lineno)
                classes.add(kind)
            if kind != 'pattern_literal':
                break
    secret = SENSITIVE.search(text) or PATTERNS['credential_store'].search(text)
    if secret and NETWORK.search(text):
        record(row, loc, context, 'sensitive_network', text.count('\n',0,secret.start()) + 1)
    if ext in ('.py','.pyw'):
        seen = set()
        for node in ast.walk(nodes):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'id', None) or getattr(node.func, 'attr', None)
            kind = None
            if name in ('exec', 'eval'):
                kind = 'dynamic_code'
            elif name in ('__import__', 'import_module') and (not node.args or not isinstance(node.args[0], ast.Constant)):
                kind = 'dynamic_import'
            if kind and kind not in seen:
                record(row, loc, context, kind, node.lineno)
                seen.add(kind)


def inspect_file(row, loc, data, mode):
    ext = Path(loc).suffix.lower()
    image = ((ext == '.png' and data.startswith(b'\x89PNG\r\n\x1a\n')) or
             (ext == '.webp' and data[:4] == b'RIFF' and data[8:12] == b'WEBP') or
             (ext in ('.jpeg', '.jpg') and data[:3] == b'\xff\xd8\xff'))
    if image and not (mode & 0o111 and POSIX):
        row['images'] += 1
        return
    if b'\0' in data or data.startswith((b'MZ', b'\x7fELF', b'PK\x03\x04', b'\xcf\xfa\xed\xfe')):
        raise ValueError('binary')
    # Align AST, anchored rules and line numbers; the fingerprint still uses original bytes.
    text = data.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
    if loc == 'SKILL.md' and not text.strip():
        raise ValueError('empty marker')
    triage(row, loc, text, mode)


def unsafe_scope(root):
    if not local_absolute(root) or len(root.parts) < 2 or any(private(part) for part in root.parts[1:]):
        return True
    # Case-insensitive volumes are not restricted to Windows. Be conservative
    # without resolving links or opening the user's home to check its identity.
    try:
        return str(root).casefold() == str(Path.home()).casefold()
    except (OSError, RuntimeError):
        return True


class Audit:
    def __init__(self):
        self.skills = {}
        self.gaps = []
        self.scopes = {}
        self.links = {}
        self.aliases = {}
        self.paths = set()
        self.locations = set()
        self.remaining = MAX_ENTRIES
        self.budget = MAX_TOTAL

    def gap(self, reason, path):
        self.gaps.append({'reason': reason, 'item': label(path.name), 'id': ident(path)})

    def claim(self, path):
        # Even on a case-sensitive Windows volume, pathlib keys and normalized
        # report IDs can each merge distinct entries. Keep the first one.
        if POSIX:
            return True
        location = ident(path)
        if path in self.paths or location in self.locations:
            self.gap('path_collision', path)
            return False
        self.paths.add(path)
        self.locations.add(location)
        return True

    def profiles(self, base):
        stores = []
        directory = base / 'profiles'
        try:
            with folder(directory) as d:
                for name in listing(d, 1024):
                    info = meta(d, name)
                    if linked(info):
                        self.gap('profile_link', directory/name)
                    elif stat.S_ISDIR(info.st_mode):
                        stores.append(directory / name / 'skills')
        except FileNotFoundError:
            pass
        except (OSError, ValueError, OverflowError):
            self.gap('profile_discovery', directory)
        return stores

    def walk(self, root, p, owner=None, depth=0):
        if depth > MAX_DEPTH:
            self.gap('too_deep', p)
            return
        with folder(p) as d:
            before = stamp(os.fstat(d) if POSIX else p.lstat())
            names = listing(d, self.remaining)
            self.remaining -= len(names)
            if 'SKILL.md' in names:
                owner = p
                self.skills[p] = {'id': ident(p), 'root': ident(root), 'path': shown(p.relative_to(root).parts or (p.name,)),
                                  'files': 0, 'images': 0, 'findings': [], '_hash': sha256()}
            for name in names:
                item = p / name
                if name != 'SKILL.md' and name.casefold() == 'skill.md':
                    self.gap('marker_case', item)
                if not self.claim(item):
                    continue
                try:
                    info = meta(d, name)
                    if linked(info):
                        if owner is not None or not stat.S_ISLNK(info.st_mode):
                            self.gap('uninspected_link', item)
                        else:
                            target = os.readlink(name, dir_fd=d) if POSIX else os.readlink(item)
                            self.links[item] = link_destination(p, target)
                    elif name.lower() in INTERNAL or private(name):
                        if owner is not None or (name.lower() not in INTERNAL and stat.S_ISDIR(info.st_mode)):
                            self.gap('excluded', item)
                    elif stat.S_ISDIR(info.st_mode):
                        if name == 'SKILL.md':
                            self.gap('invalid_marker', item)
                        elif info.st_dev != before[0]:
                            self.gap('mounted_directory', item)
                        else:
                            self.walk(root, item, owner, depth + 1)
                    elif owner is not None:
                        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                            self.gap('special_or_hardlink', item)
                            continue
                        if info.st_size > min(LIMIT, self.budget):
                            self.gap('byte_limit', item)
                            continue
                        data = bounded_read(d, name, info, LIMIT)
                        self.budget -= len(data)
                        row = self.skills[owner]
                        loc = item.relative_to(owner).as_posix()
                        row['_hash'].update(os.fsencode(loc) + b'\0' + str(info.st_mode & 0o777).encode()
                                            + b'\0' + sha256(data).digest())
                        row['files'] += 1
                        inspect_file(row, loc, data, info.st_mode)
                except (OSError, ValueError, OverflowError):
                    self.gap('unreadable_or_unsupported', item)
            after = os.fstat(d) if POSIX else p.lstat()
            if before != stamp(after):
                self.gap('directory_changed', p)

    def scan(self, roots):
        # A repeated root is harmless; a distinct spelling must reach claim().
        for root in sorted({str(p): p for p in roots}.values()):
            if not self.claim(root):
                continue
            self.scopes[root] = {'id': ident(root), 'label': label(root.parent.name if root.name == 'skills' else root.name)}
            if unsafe_scope(root):
                self.gap('unsafe_scope', root)
                continue
            if any(top in root.parents for top in self.scopes):
                self.gap('overlapping_scopes', root)
                continue
            try:
                self.walk(root, root)
            except (ValueError, OSError, OverflowError):
                self.gap('unavailable_scope', root)
        # A case-only WindowsPath match can be a different or absent target.
        targets = {str(p): row['id'] for p, row in self.skills.items()}
        for item, dest in self.links.items():
            if str(dest) in targets:
                self.aliases[ident(item)] = targets[str(dest)]
            else:
                self.gap('unknown_link_target', item)
        for root in self.scopes:
            if not any(root == p or root in p.parents for p in self.skills) and not any(root in p.parents for p in self.links):
                self.gap('empty_scope', root)
        rows = list(self.skills.values())
        for row in rows:
            row['sha256'] = row.pop('_hash').hexdigest()
            row.setdefault('priority', 'no_match')
        summary = {'copies':len(rows), 'unique':len({r['sha256'] for r in rows}),
                   'files':sum(r['files'] for r in rows), 'images':sum(r['images'] for r in rows),
                   'aliases':len(self.aliases), 'gaps':len(self.gaps)}
        counts = Counter(r['priority'] for r in rows)
        for level in ('urgent', 'review', 'no_match'):
            summary[level] = counts[level]
        return {'version':VERSION, 'complete':bool(rows) and not self.gaps, 'summary':summary,
                'skills':rows, 'gaps':self.gaps, 'scopes':list(self.scopes.values()), 'aliases':self.aliases}


def checked_id(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
        raise ValueError('bad digest')
    return value


def compare(report, reference):
    # Use trusted user-selected local snapshots only. Never accept instructions or paths from a snapshot.
    if (not local_absolute(reference) or reference.suffix.lower() != '.json'
            or any(private(part) for part in reference.parts[1:])):
        raise ValueError('invalid reference')
    with folder(reference.parent) as d:
        data = bounded_read(d, reference.name, meta(d,reference.name), REPORT_LIMIT)
    old = json.loads(data.decode('utf-8-sig'))
    if (not isinstance(old,dict) or old['version'] != VERSION or old['complete'] is not True
            or old['gaps'] != [] or old['summary']['gaps'] != 0 or not old['skills']
            or old['summary']['copies'] != len(old['skills']) or not isinstance(old['aliases'],dict)):
        raise ValueError('bad reference')
    known_roots = sorted(checked_id(r['id']) for r in old['scopes'])
    if known_roots != sorted(r['id'] for r in report['scopes']):
        raise ValueError('different scopes')
    before = {checked_id(r['id']):checked_id(r['sha256']) for r in old['skills']}
    if len(before) != len(old['skills']) or any(r['root'] not in known_roots for r in old['skills']):
        raise ValueError('duplicate or foreign entry')
    now = {r['id']:r['sha256'] for r in report['skills']}
    older = {checked_id(k):checked_id(v) for k,v in old['aliases'].items()}
    if (old['summary']['aliases'] != len(older) or older.keys() & before.keys()
            or any(v not in before for v in older.values())):
        raise ValueError('inconsistent aliases')
    newer = report['aliases']
    report['changes'] = {
        'added': sorted(now.keys() - before.keys()),
        'removed': sorted(before.keys() - now.keys()),
        'modified': sorted(k for k in now.keys() & before.keys() if now[k] != before[k]),
        'links': sorted(k for k in older.keys() | newer.keys() if older.get(k) != newer.get(k)),
    }


def show_report(report, arabic):
    summary = report['summary']
    explain = EXPLAIN_AR if arabic else EXPLAIN
    reconfigure = getattr(sys.stdout, 'reconfigure', None)
    if callable(reconfigure):
        reconfigure(encoding='utf-8', errors='backslashreplace')
    if arabic:
        print(f'SkillVeer {VERSION} | الفحص المحلي |', 'مكتمل النطاق' if report['complete'] else 'غير مكتمل')
        print('نسخ: {copies}، بصمات مختلفة: {unique}، ملفات: {files}، صور بُصمت فقط: {images}'.format(**summary))
        print('أولوية مرتفعة: {urgent}، مراجعة: {review}، دون تطابق: {no_match}، فجوات: {gaps}'.format(**summary))
        print('التنبيه ليس إثباتًا لضرر. عدم التطابق ليس شهادة أمان.')
    else:
        print(f'SkillVeer {VERSION} | Local scan |', 'Complete' if report['complete'] else 'Incomplete')
        print('Copies: {copies}, unique digests: {unique}, files: {files}, images hashed only: {images}'.format(**summary))
        print('Urgent: {urgent}, review: {review}, no match: {no_match}, gaps: {gaps}'.format(**summary))
        print('A match does not prove harm. No match does not prove safety.')
    labels = {s['id']: s['label'] for s in report['scopes']}
    for level in ('urgent', 'review'):
        for row in report['skills']:
            if row['priority'] == level:
                print('[%s] %s / %s  #%s' % (level, labels[row['root']], row['path'], row['id'][:10]))
                for f in sorted(row['findings'], key=lambda z: z['level'] != 'urgent'):
                    print('  %s:%s  %s  %s' % (f['file'], f['line'], f['context'], explain[f['rule']]))
                if row.get('omitted'):
                    print('  تنبيهات إضافية:' if arabic else '  Additional findings:', row['omitted'])
    if 'changes' in report:
        names = {r['id']: r['path'] for r in report['skills']}
        for tag, title in [('added', 'مضاف'), ('modified', 'متغيّر'), ('removed', 'محذوف'), ('links', 'تغيّر الربط')]:
            print(title if arabic else tag.capitalize(), len(report['changes'][tag]))
            for ref in report['changes'][tag]:
                print(' ', ref[:10], names.get(ref, ''))
    for gap in report['gaps']:
        print('  [gap]', gap['item'], gap['id'][:10], gap['reason'])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse may include raw user-supplied paths or values in its diagnostics.
        super().error('invalid arguments; choose --root, --hermes or --profiles (see --help)')


def main():
    parser = Parser(prog='bundle.py', allow_abbrev=False,
                    description=f'SkillVeer {VERSION}: offline skill triage')
    parser.add_argument('--ar', action='store_true', help='show the human report in Arabic instead of English')
    parser.add_argument('--root', type=Path, action='append', default=[], help='absolute local skill or skill-store path; repeatable')
    parser.add_argument('--hermes', action='store_true', help='skills under active Hermes home')
    parser.add_argument('--profiles', action='store_true', help='also include profiles under that home')
    parser.add_argument('--json', action='store_true', help='output machine-readable local report')
    parser.add_argument('--compare', type=Path, help='absolute path to trusted earlier JSON report from identical scope')
    args = parser.parse_args()
    audit = Audit()
    roots = list(args.root)
    if args.hermes or args.profiles:
        override = os.getenv('HERMES_HOME')
        try:
            base = Path.home() / '.hermes' if override is None else Path(override)
        except (OSError, RuntimeError):
            # A relative store is rejected below, never scanned from the cwd.
            base = Path()
        store = base / 'skills'
        roots.append(store)
        if args.profiles and not unsafe_scope(store):
            roots.extend(audit.profiles(base))
    if not roots:
        parser.error('choose --root, --hermes or --profiles')
    report = audit.scan(roots)
    summary = report['summary']
    if args.compare and report['complete']:
        try:
            compare(report, args.compare)
        except (OSError, ValueError, RecursionError, TypeError, KeyError, OverflowError):
            report['complete'] = False
            report['gaps'].append({'item':'reference', 'id':ident(args.compare), 'reason':'invalid_reference_or_scope'})
            summary['gaps'] = len(report['gaps'])
    result = 0 if report['complete'] else 3
    if result == 0 and (summary['urgent'] or summary['review'] or any(report.get('changes',{}).values())):
        result = 1
    report['exit'] = result
    if args.json:
        # Measure ASCII output incrementally including space for CRLF. Never publish an
        # oversized report as complete if our own reference reader cannot consume it.
        payload = bytearray()
        for part in json.JSONEncoder(sort_keys=True, ensure_ascii=True).iterencode(report):
            if len(payload) + len(part) + 2 > REPORT_LIMIT:
                print(json.dumps({'version':VERSION, 'complete':False, 'exit':3,
                                  'details_omitted':True, 'gaps':[{'reason':'report_too_large',
                                  'item':'report', 'id':digest(b'report_too_large')}],
                                  'summary':{'gaps':1}, 'scopes':[], 'skills':[], 'aliases':{}}))
                return 3
            payload.extend(part.encode('ascii'))
        print(payload.decode('ascii'))
    else:
        show_report(report, args.ar)
    return result


if __name__ == '__main__':
    sys.exit(main())
