"""SkillVeer: read-only, opt-in compatibility hints. No host execution."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from unicodedata import normalize

VERSION = '0.2.0-beta.3'
MAX_ENTRIES = 1024
POSIX = os.name == 'posix'
AGENTS = {'hermes': 'Hermes', 'codex': 'Codex', 'claude': 'Claude', 'gemini': 'Gemini',
          'opencode': 'OpenCode', 'cursor': 'Cursor', 'cursor-agent': 'Cursor',
          'copilot': 'Copilot', 'cline': 'Cline'}
DEVICE = re.compile(r'CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]', re.I)
MARKERS = {
    'Flutter/Dart': ('pubspec.yaml',),
    'Python': ('pyproject.toml', 'requirements.txt', 'setup.py', 'setup.cfg', 'Pipfile'),
    'Node.js': ('package.json',),
    'Next.js': ('next.config.js', 'next.config.mjs', 'next.config.ts', 'next.config.cjs'),
    'Go': ('go.mod', 'go.work'),
    'Rust': ('Cargo.toml',),
    'Gradle': ('build.gradle', 'build.gradle.kts', 'settings.gradle', 'settings.gradle.kts'),
    'Maven': ('pom.xml',),
    'PHP': ('composer.json',),
    'Swift': ('Package.swift',),
    'CMake': ('CMakeLists.txt',),
    'Ruby': ('Gemfile',),
    'Elixir': ('mix.exs',),
}


def local_path(raw):
    """Reject ambiguous or nonlocal spellings before any filesystem probe."""
    home = os.environ.get('HOME' if POSIX else 'USERPROFILE')
    if not raw or len(raw) > 4096 or not home or not Path(home).is_absolute():
        raise ValueError
    if raw.replace('\\', '/').startswith('//') or (POSIX and '\\' in raw):
        raise ValueError
    path = Path(raw)
    if not path.is_absolute():
        if path.anchor:
            raise ValueError
        path = Path.cwd() / path
    if not path.name or '..' in path.parts or len(path.parts) > 64:
        raise ValueError
    if normalize('NFC', str(path).casefold()) == normalize('NFC', str(Path(home)).casefold()):
        raise ValueError
    if POSIX:
        if path.parts[1].casefold() in ('dev', 'proc', 'sys', 'net', 'network', 'volumes'):
            raise ValueError
    elif not re.fullmatch('[a-zA-Z]:', path.drive):
        raise ValueError
    for part in path.parts[1:]:
        if (not part.isprintable() or part.endswith(('.', ' ')) or ':' in part
                or DEVICE.fullmatch(part.partition('.')[0].rstrip())):
            raise ValueError
    return path


def regular(info):
    """Distinguish regular files from directories; reject everything else."""
    if getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError
    if stat.S_ISDIR(info.st_mode):
        return False
    if not stat.S_ISREG(info.st_mode):
        raise ValueError
    return True


@contextmanager
def directory(path, parent=None):
    """Pin each POSIX component; on Windows require a stationary local tree."""
    if POSIX:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        parts = path.parts if parent is None else (path.name,)
        fd = os.open(parts[0], flags, dir_fd=parent)
        try:
            for part in parts[1:]:
                child = os.open(part, flags, dir_fd=fd)
                os.close(fd)
                fd = child
            yield fd
        finally:
            os.close(fd)
    else:
        from ctypes import windll
        if parent is None and windll.kernel32.GetDriveTypeW(path.anchor) not in (3, 6):  # fixed or RAM
            raise ValueError
        parts = (*reversed(path.parents), path) if parent is None else (path,)
        for part in parts:
            if regular(part.lstat()):
                raise ValueError
        yield path


def listing(folder):
    files, children = set(), []
    with os.scandir(folder) as entries:
        for n, entry in enumerate(entries):
            if n >= MAX_ENTRIES:
                raise ValueError
            if regular(entry.stat(follow_symlinks=False)):
                files.add(entry.name)
            else:
                children.append(entry.name)
    return files, children


def projects(raw):
    with directory(local_path(raw)) as folder:
        files, _ = listing(folder)
    labels = [label for label, names in MARKERS.items() if files.intersection(names)]
    if any(name.lower().endswith(('.sln', '.slnx', '.csproj', '.fsproj', '.vbproj')) for name in files):
        labels.append('.NET')
    return sorted(labels)


def lookup(folder, name):
    """Look up one fixed regular filename without opening or following it."""
    try:
        info = os.stat(name, dir_fd=folder, follow_symlinks=False) if POSIX else (folder / name).lstat()
    except FileNotFoundError:
        return None
    return info if regular(info) else None


def skills(raw):
    path = local_path(raw)
    with directory(path) as folder:
        files, children = listing(folder)
        count = int('SKILL.md' in files)
        for name in children:
            with directory(local_path(str(path / name)), folder) as child:
                if lookup(child, 'SKILL.md'):
                    count += 1
        return count


# Pin the published instructions, not data from the inspected directory.
INSTRUCTIONS = {
    'LICENSE': '5ef31cc10ed297a659a5ff9a0fb1ea4cc0ab8457c7088273f324e5695cec947d',
    'SKILL.md': 'ea696469e98713a5c1c3112724ae40a9ed690a03650b13652009ae667da3e156',
    'references/doctor.md': '64da86871586371bd5ed839faa05864b6a3a2701c03bb5fca8806a9ff601e1ec',
    'references/events.md': '7a1053c4ee1c9ab802872192bcd8c7a0be17b6bb135c0aaa5753576bb43d316d',
    'references/hooks.md': 'f6544e3c78dad18d0dc70daeec0c973fb3e5992fdef59df4607baf8b4dd65a52',
    'references/review.md': '8e227b007723feff7f36910f1cfe853def21a203e90ef991dfd922160e03c8df',
}
MAX_DOCUMENT = 64 * 1024


def check_member(folder, name, key, device):
    info = lookup(folder, name)
    if (not info or info.st_dev != device or info.st_nlink != 1
            or not 0 < info.st_size <= MAX_DOCUMENT):
        raise ValueError
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0)
    if POSIX:
        fd = os.open(name, flags | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    else:
        fd = os.open(folder / name, flags)
    with os.fdopen(fd, 'rb') as member:
        before = os.fstat(member.fileno())
        if not regular(before) or not os.path.samestat(info, before) or before.st_nlink != 1:
            raise ValueError
        data = member.read(MAX_DOCUMENT + 1)
        after = os.fstat(member.fileno())
        if (len(data) != info.st_size or after.st_size != info.st_size or after.st_nlink != 1
                or info.st_mtime_ns != after.st_mtime_ns or sha256(data).hexdigest() != INSTRUCTIONS[key]):
            raise ValueError


def paired_skill(raw):
    """Compare one stationary instructions tree. Never interpret or resolve its contents."""
    path = local_path(raw)
    if not Path(raw).is_absolute():
        raise ValueError
    with directory(path) as folder:
        if listing(folder) != ({'SKILL.md', 'LICENSE'}, ['references']):
            raise ValueError
        device = (os.fstat(folder) if POSIX else path.lstat()).st_dev
        with directory(path / 'references', folder) as refs:
            ref_info = os.fstat(refs) if POSIX else refs.lstat()
            expected = {key.split('/')[1] for key in INSTRUCTIONS if key.startswith('references/')}
            if ref_info.st_dev != device or listing(refs) != (expected, []):
                raise ValueError
            for key in INSTRUCTIONS:
                group, _, name = key.rpartition('/')
                check_member(refs if group else folder, name, key, device)
    return 'matched'


def agents():
    raw = os.environ.get('PATH', '')
    if not raw or len(raw) > 16384 or raw.count(os.pathsep) >= 64:
        return [], False
    hints, complete = set(), True
    extensions = ('',) if POSIX else ('.exe', '.cmd', '.bat', '.com')
    commands = {name + ext: agent for name, agent in AGENTS.items() for ext in extensions}
    for candidate in dict.fromkeys(raw.split(os.pathsep)):
        try:
            if not Path(candidate).is_absolute():
                raise ValueError
            with directory(local_path(candidate)) as folder:
                for name, agent in commands.items():
                    try:
                        info = lookup(folder, name)
                    except (OSError, ValueError):
                        complete = False
                        continue
                    if info and (not POSIX or info.st_mode & 0o111):
                        hints.add(agent)
        except (OSError, ValueError):
            complete = False
    return sorted(hints), complete


TEXT = {
    'en': dict(project='Project hints', agents='CLI hints (not proof of installation)', none='none',
               paired='Instruction files match.', unpaired='Instruction files not verified.',
               notice='Monitoring: unverified. watch requires trusted events.',
               limits='Unreported activity is invisible. SkillVeer does not block tools.',
               replay='Offline only: adapt --host claude or gemini (sanitized observations).',
               gap='Incomplete', retry='Check the requested inputs and retry.',
               step='Next: run scan on one skill, then review the unapproved draft.'),
    'ar': dict(project='مؤشرات المشروع', agents='مؤشرات سطر الأوامر (لا تثبت التثبيت)', none='لا توجد',
               paired='ملفات التعليمات متطابقة.', unpaired='تعذّر التحقق من ملفات التعليمات.',
               notice='المراقبة غير مؤكدة. يتطلب watch أحداثًا من جهة موثوقة.',
               limits='لا يرصد ما لا يبلّغ عنه المضيف، ولا يمنع تنفيذ الأدوات.',
               replay='لاستيراد أحداث منقّحة محليًا فقط: adapt --host claude أو gemini.',
               gap='الفحص غير مكتمل', retry='تحقق من المدخلات المطلوبة ثم أعد المحاولة.',
               step='الخطوة التالية: افحص مهارة واحدة باستخدام scan ثم راجع مسودة draft قبل اعتمادها.'),
    'es': dict(project='Indicios del proyecto', agents='Indicios de CLI (no prueban la instalación)',
               paired='Los archivos de instrucciones coinciden.', unpaired='Instrucciones sin verificar.',
               none='ninguno', notice='Supervisión sin verificar. watch requiere eventos de confianza.',
               limits='SkillVeer no observa acciones no notificadas y no bloquea herramientas.',
               replay='Solo sin conexión: adapt --host claude o gemini (registros depurados).',
               gap='Incompleto', retry='Comprueba los datos solicitados e inténtalo de nuevo.',
               step='Siguiente paso: usa scan en una habilidad y revisa el borrador de draft antes de aprobarlo.'),
}


def show(report, args):
    text = TEXT[args.lang]
    lines = ['SkillVeer {version} | {system} | Python {python}'.format(**report)]
    if args.project and 'project' not in report['gaps']:
        lines.append(text['project'] + ': ' + (', '.join(report['projects']) or text['none']))
    if args.skill:
        lines.append(text['paired' if report.get('skill') == 'matched' else 'unpaired'])
    if 'skills' in report:
        lines.append('SKILL.md: {skills}'.format(**report))
    if 'agents' in report:
        lines.append(text['agents'] + ': ' + (', '.join(report['agents']) or text['none']))
    lines.extend([text['notice'], text['limits'], text['replay']])
    if report['gaps']:
        lines.append(text['gap'] + ': ' + ', '.join(report['gaps']))
    lines.append(text['retry'] if report['gaps'] else text['step'])
    output = '\n'.join(lines)
    if hasattr(sys.stdout, 'buffer'):
        sys.stdout.buffer.write((output + '\n').encode('utf-8'))
    else:
        print(output)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse diagnostics can repeat untrusted names, paths and values.
        raise ValueError


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    parser = Parser(prog='skillveer.py doctor', allow_abbrev=False,
                    description='Check the Python runtime only unless you opt in below.')
    parser.add_argument('--json', action='store_true', help='print a language-neutral JSON report')
    parser.add_argument('--project', metavar='DIR', action='append', default=[],
                        help='check top-level project marker names')
    parser.add_argument('--skill', metavar='ABS_DIR', action='append', default=[],
                        help='compare six SkillVeer instruction files with this release (reads bytes)')
    parser.add_argument('--skills-root', metavar='DIR', action='append', default=[],
                        help='count SKILL.md here and one level down')
    parser.add_argument('--agents', action='store_true', help='look for CLI names on PATH without running them')
    language = parser.add_mutually_exclusive_group()
    language.add_argument('--lang', choices=TEXT, default='en', help='report language (default: en)')
    language.add_argument('--ar', action='store_const', dest='lang', const='ar', help='alias for --lang ar')
    try:
        args = parser.parse_args(argv)
        if any(len(group) > 1 for group in (args.project, args.skills_root, args.skill)):
            raise ValueError
    except SystemExit as stop:
        return stop.code
    except ValueError:
        if '--json' in argv:
            print(json.dumps(dict(version=VERSION, projects=[], monitoring='unverified', gaps=['usage'], exit=2)))
        else:
            print('Invalid arguments. See doctor --help.')
        return 2
    gaps = [] if sys.version_info >= (3, 9) else ['python']
    system = {'darwin': 'macOS', 'win32': 'Windows', 'linux': 'Linux'}.get(sys.platform, 'other')
    report: dict = dict(version=VERSION, python='.'.join(map(str, sys.version_info[:3])),
                        system=system, event_source='host_required', blocking=False,
                        offline_imports=['claude', 'gemini'],
                        isolated=bool(sys.flags.isolated), projects=[], monitoring='unverified', gaps=gaps)
    checks = [('project', 'projects', projects, args.project),
              ('skills-root', 'skills', skills, args.skills_root),
              ('skill', 'skill', paired_skill, args.skill)]
    for scope, key, check, paths in checks:
        if paths:
            try:
                report[key] = check(paths[0])
            except (OSError, ValueError):
                gaps.append(scope)
    if args.agents:
        report['agents'], complete = agents()
        if not complete:
            gaps.append('agents')
    report['exit'] = 3 if gaps else 0
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        show(report, args)
    return report['exit']


if __name__ == '__main__':
    sys.exit(main())
