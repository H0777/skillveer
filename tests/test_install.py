"""Installation boundaries. Only disposable, offline packages and synthetic data."""
import os
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'skillveer'
ENTRY = ROOT / 'engine' / 'skillveer.py'
PY = [sys.executable, '-ISB']
FILES = {'SKILL.md', 'LICENSE', 'references/review.md', 'references/events.md',
         'references/doctor.md', 'references/hooks.md'}


class Distribution(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve()

    def test_instruction_package_has_no_runtime_or_setup(self):
        entries = list(SKILL.rglob('*'))
        self.assertEqual({f.relative_to(SKILL).as_posix() for f in entries}, FILES | {'references'})
        for f in entries:
            self.assertFalse(f.is_symlink())
            if f.is_file():
                self.assertTrue(f.read_text(encoding='utf-8').strip())
        self.assertEqual({f.name for f in ENTRY.parent.iterdir() if f.is_file()},
                         {'skillveer.py', 'bundle.py', 'sv_hooks.py', 'sv_doctor.py', 'sv_codex.py', 'sv_passport.py'})
        marker = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        for needle in ('scripts/', 'allowed-tools:', 'preprocess:', 'setup:'):
            self.assertNotIn(needle, marker)
        for f in FILES:
            if f.startswith('references/'):
                self.assertIn('(' + f + ')', marker)
        for part in ('instructions only', 'owner', '0.4.0', 'doctor', 'stop'):
            self.assertIn(part, marker.lower())

    def check(self, *args, expected=0):
        p = subprocess.run(PY + [str(ENTRY), 'doctor', '--json', *map(str, args)],
                           cwd=self.tmp, capture_output=True, timeout=15)
        self.assertEqual(p.returncode, expected, p.stderr[:120])
        self.assertEqual(p.stderr, b'')
        self.assertNotIn(b'PRIVATE', p.stdout)
        data = json.loads(p.stdout)
        self.assertEqual(data['exit'], expected)
        self.assertEqual(data['monitoring'], 'unverified')
        return data

    def test_pair_a_separate_installed_copy_only_when_requested(self):
        target = shutil.copytree(SKILL, self.tmp / 'PRIVATE skill')
        self.assertNotIn('skill', self.check())
        self.assertNotIn('skill', self.check('--skills-root', self.tmp))
        result = self.check('--skill', target)
        self.assertEqual((result['skill'], result['gaps'], result['blocking']), ('matched', [], False))
        self.assertEqual(result['version'], '0.4.0')
        self.assertEqual(self.check('--skill', target, '--skill', target, expected=2)['gaps'], ['usage'])

    def test_skill_requires_the_full_flag_and_its_value(self):
        for args in (('--skill',), ('--skil', SKILL)):
            with self.subTest(args=args):
                result = self.check(*args, expected=2)
                self.assertEqual(result['gaps'], ['usage'])
                self.assertNotIn('skill', result)

    def test_valid_pair_does_not_hide_a_gap_in_another_scope(self):
        missing = self.tmp / 'PRIVATE missing'
        for option in ('--project', '--skills-root'):
            with self.subTest(option=option):
                result = self.check('--skill', SKILL, option, missing, expected=3)
                self.assertEqual(result['skill'], 'matched')
                self.assertEqual(result['gaps'], [option[2:]])

    def test_cli_explains_the_pairing_result_without_private_names(self):
        installed = shutil.copytree(SKILL, self.tmp / 'PRIVATE copy')
        for lang, yes, no in (('en', 'Instruction files match', 'Instruction files not verified'),
                              ('ar', 'ملفات التعليمات متطابقة', 'تعذّر التحقق من ملفات التعليمات'),
                              ('es', 'Los archivos de instrucciones coinciden', 'Instrucciones sin verificar')):
            for path, code, note in ((installed, 0, yes), (self.tmp / 'PRIVATE missing', 3, no)):
                p = subprocess.run(PY + [str(ENTRY), 'doctor', '--skill', str(path), '--lang', lang],
                                   capture_output=True, cwd=self.tmp, timeout=15)
                self.assertEqual((p.returncode, p.stderr), (code, b''))
                self.assertNotIn(b'PRIVATE', p.stdout)
                self.assertIn(note, p.stdout.decode('utf-8'))

    def reject(self, path):
        data = self.check('--skill', path, expected=3)
        self.assertEqual(data['gaps'], ['skill'])
        self.assertNotIn('skill', data)

    def test_missing_changed_or_extra_documents_do_not_pair(self):
        target = shutil.copytree(SKILL, self.tmp / 'PRIVATE copy')
        for member in sorted(FILES):
            with self.subTest(member=member):
                path = target / member
                original = path.read_bytes()
                path.unlink()
                self.reject(target)
                path.write_bytes(original[:-1] + b'!')
                self.reject(target)
                path.write_bytes(original)
        ref = target / 'references' / 'doctor.md'
        ref.write_bytes(ref.read_bytes().replace(b'\n', b'\r\n'))
        self.reject(target)
        ref.write_bytes(b'PRIVATE' * 10000)
        self.reject(target)
        shutil.copyfile(SKILL / 'references/doctor.md', ref)
        for name in ('references/PRIVATE.md', 'PRIVATE.txt', 'scripts'):
            extra = target / name
            if name == 'scripts':
                extra.mkdir()
                self.reject(target)
                extra.rmdir()
            else:
                extra.write_bytes(b'PRIVATE')
                self.reject(target)
                extra.unlink()
        self.assertEqual(self.check('--skill', target)['skill'], 'matched')

    def test_unapproved_path_spellings_never_pair(self):
        target = shutil.copytree(SKILL, self.tmp / 'PRIVATE copy')
        for path in (target.name, '.', self.tmp, target / '..' / target.name,
                     target / 'SKILL.md', self.tmp / 'missing', ''):
            self.reject(path)

    def test_linked_documents_and_roots_are_not_followed(self):
        target = shutil.copytree(SKILL, self.tmp / 'PRIVATE copy')
        link = self.tmp / 'PRIVATE link'
        try:
            link.symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest('directory symlinks unavailable')
        self.reject(link)
        ref = target / 'references' / 'events.md'
        ref.unlink()
        ref.symlink_to(SKILL / 'references/events.md')
        self.reject(target)
        shutil.rmtree(target / 'references')
        (target / 'references').symlink_to(SKILL / 'references', target_is_directory=True)
        self.reject(target)

    def test_hard_link_is_not_an_independent_copy(self):
        target = shutil.copytree(SKILL, self.tmp / 'PRIVATE copy')
        try:
            os.link(target / 'SKILL.md', self.tmp / 'PRIVATE second')
        except OSError:
            self.skipTest('hard links unavailable')
        self.reject(target)

    def test_installed_instructions_are_scannable_as_one_offline_package(self):
        target = shutil.copytree(SKILL, self.tmp / 'skillveer')
        p = subprocess.run(PY + [str(ENTRY), 'scan', '--root', str(target), '--json'],
                           capture_output=True, cwd=self.tmp, timeout=15)
        self.assertEqual((p.returncode, p.stderr), (0, b''))
        report = json.loads(p.stdout)
        self.assertEqual((report['complete'], report['summary']['files'], report['gaps']), (True, 6, []))
        skill, = report['skills']
        self.assertEqual([d['state'] for d in skill['dependencies']], ['local'] * 4)

    def test_offline_kit_pairs_and_checks_a_copy_outside_its_tree(self):
        import zipfile
        build = ROOT / 'tools/build.py'
        dest = self.tmp / 'حزمة portable kit'
        cmd = PY + [str(build), 'kit', '--out', str(dest)]
        run = subprocess.run(cmd, capture_output=True, cwd=self.tmp, timeout=25)
        self.assertEqual(run.returncode, 0, run.stderr[:180])
        expected = {'skills/skillveer/' + n for n in FILES}
        expected.update({'LICENSE', 'START-HERE.md', 'codex.md', 'live.md', 'skillveer.pyz',
                         'examples/review.json', 'examples/match.jsonl', 'examples/drift.jsonl'})
        self.assertEqual({p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()}, expected)
        self.assertFalse(any(p.is_symlink() for p in dest.rglob('*')))
        with zipfile.ZipFile(dest / 'skillveer.pyz') as archive:
            self.assertEqual(sorted(archive.namelist()),
                             ['LICENSE', '__main__.py', 'bundle.py', 'sv_codex.py', 'sv_doctor.py', 'sv_hooks.py', 'sv_passport.py'])
        installed = shutil.copytree(dest / 'skills/skillveer', self.tmp / 'PRIVATE مشروع')
        for f in FILES:
            self.assertEqual((installed / f).read_bytes(), (SKILL / f).read_bytes())
        for status in (0, 3):
            p = subprocess.run(PY + [str(dest / 'skillveer.pyz'), 'doctor', '--skill', str(installed), '--json'],
                               capture_output=True, cwd=self.tmp, timeout=25)
            self.assertEqual((p.returncode, p.stderr), (status, b''))
            data = json.loads(p.stdout)
            self.assertEqual(data.get('skill'), 'matched' if status == 0 else None)
            self.assertNotIn(b'PRIVATE', p.stdout)
            (installed / 'references/events.md').write_bytes(b'PRIVATE changed')
        (dest / 'START-HERE.md').write_bytes(b'PRIVATE user edits')
        retry = subprocess.run(cmd, capture_output=True, cwd=self.tmp, timeout=25)
        self.assertEqual(retry.returncode, 2)
        self.assertEqual((dest / 'START-HERE.md').read_bytes(), b'PRIVATE user edits')

    def test_kit_builder_stops_on_a_stale_instruction_pin(self):
        clone = self.tmp / 'clean'
        for folder in ('tools', 'docs', 'engine', 'examples', 'skills'):
            shutil.copytree(ROOT / folder, clone / folder)
        shutil.copyfile(ROOT / 'LICENSE', clone / 'LICENSE')
        (clone / 'skills/skillveer/references/doctor.md').write_bytes(b'PRIVATE altered')
        dest = self.tmp / 'unusable'
        p = subprocess.run(PY + [str(clone / 'tools/build.py'), 'kit', '--out', str(dest)],
                           capture_output=True, cwd=self.tmp, timeout=25)
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse(dest.exists())
        self.assertNotIn(b'PRIVATE', p.stderr + p.stdout)
