"""Build an offline CLI in a new directory. Never install, publish or update anything."""
import argparse
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'engine'
MODULES = ('bundle', 'sv_doctor', 'sv_hooks', 'sv_codex')


def portable(out):
    files = {'__main__.py': SCRIPTS / 'skillveer.py', 'LICENSE': ROOT / 'LICENSE'}
    files.update({name + '.py': SCRIPTS / (name + '.py') for name in MODULES})
    with ZipFile(out / 'skillveer.pyz', 'x') as z:
        for name, path in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, path.read_bytes())


def check_kit():
    # Only the independently reviewed engine is executed, not the instructions.
    import json
    import subprocess
    p = subprocess.run([sys.executable, '-ISB', str(SCRIPTS / 'skillveer.py'), 'doctor',
                        '--skill', str(ROOT / 'skills/skillveer'), '--json'],
                       capture_output=True, timeout=30)
    if p.returncode or p.stderr or json.loads(p.stdout).get('skill') != 'matched':
        raise SystemExit('instruction package does not match this engine')


def kit(out):
    """Package two independent items, never an executable inside the skill."""
    from shutil import copyfile
    portable(out)
    docs = ('SKILL.md', 'LICENSE', 'references/doctor.md', 'references/review.md',
            'references/events.md', 'references/hooks.md')
    files = {name: ROOT / name for name in ('LICENSE', 'examples/review.json',
                                              'examples/match.jsonl', 'examples/drift.jsonl')}
    files['START-HERE.md'] = ROOT / 'docs/start.md'
    files['codex.md'] = ROOT / 'docs/codex.md'
    for doc in docs:
        name = 'skills/skillveer/' + doc
        files[name] = ROOT / name
    for name, source in files.items():
        if source.resolve() != source or not source.is_file() or source.stat().st_nlink != 1:
            raise SystemExit('expected a clean source checkout')
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, target)


def native(out):
    # Only run from a clean, hash-pinned build venv; never install from this script.
    from importlib.metadata import distribution
    from shutil import copyfile
    import subprocess
    import sysconfig
    from tempfile import TemporaryDirectory

    py = distribution('pyinstaller')
    notice = next(f for f in py.files if f.name == 'COPYING.txt')
    candidates = [Path(sysconfig.get_path('stdlib')) / 'LICENSE.txt',
                  Path(sys.base_prefix) / 'LICENSE.txt', Path(sys.base_prefix) / 'LICENSE']
    license_file = next((p for p in candidates if p.is_file()), None)
    if not license_file:
        raise SystemExit('Python runtime license missing; review this interpreter before distributing.')
    copyfile(license_file, out / 'LICENSE-Python.txt')
    copyfile(py.locate_file(notice), out / 'COPYING-PyInstaller.txt')
    copyfile(ROOT / 'LICENSE', out / 'LICENSE')
    with TemporaryDirectory() as tmp:
        command = [sys.executable, '-IB', '-m', 'PyInstaller', '--onefile', '--noupx',
                   '--name', 'skillveer', '--distpath', str(out), '--specpath', tmp,
                   '--workpath', str(Path(tmp) / 'work'), '--paths', str(SCRIPTS)]
        for name in MODULES:
            command.extend(['--hidden-import', name])
        subprocess.run(command + [str(SCRIPTS / 'skillveer.py')], cwd=tmp, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('kind', choices=('portable', 'kit', 'native'))
    parser.add_argument('--out', type=Path, required=True, help='new directory; never reused')
    args = parser.parse_args()
    if args.kind == 'native':
        from importlib.util import find_spec
        if (sys.prefix == sys.base_prefix or sys.version_info[:2] != (3, 14)
                or not sys.flags.isolated or sys.flags.no_site or find_spec('PyInstaller') is None):
            parser.error('use a dedicated build environment: CPython 3.14 venv, -IB and locked wheels')
    if args.kind == 'kit':
        check_kit()
    dest = args.out.absolute()
    try:
        dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    except OSError:
        parser.error('choose a new writable output directory')
    if args.kind == 'native':
        native(dest)
    elif args.kind == 'kit':
        kit(dest)
    else:
        portable(dest)


if __name__ == '__main__':
    sys.exit(main())
