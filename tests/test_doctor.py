"""Standalone doctor contract: isolated interpreters, synthetic local inputs only."""
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'engine/sv_doctor.py'
SPEC = importlib.util.spec_from_file_location('sv_doctor', SCRIPT)
assert SPEC and SPEC.loader
doctor = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(doctor)


class Doctor(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / 'PRIVATE-home'
        self.project = self.root / 'PRIVATE-project'
        self.bin = self.root / 'PRIVATE-bin'
        for path in (self.home, self.project, self.bin):
            path.mkdir()
        self.env = {key: os.environ[key] for key in ('SystemRoot', 'WINDIR') if key in os.environ}
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home), PATH=str(self.bin))

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, '-ISB', str(SCRIPT), *map(str, args)],
                                cwd=self.project, env=self.env, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, code, (result.stdout[:500], result.stderr[:300]))
        self.assertFalse(result.stderr)
        self.assertNotIn(b'PRIVATE', result.stdout)
        return result.stdout.decode('utf-8')

    def report(self, *args, code=0):
        data = json.loads(self.cli('--json', *args, code=code))
        self.assertEqual(data['exit'], code)
        self.assertEqual(data['monitoring'], 'unverified')
        self.assertEqual(data['version'], '0.2.0-beta.3')
        return data

    def test_default_only_reports_runtime(self):
        (self.project / 'pyproject.toml').touch()
        (self.home / 'SKILL.md').touch()
        (self.bin / 'codex').touch(mode=0o755)
        data = self.report()
        self.assertEqual(data['python'], '.'.join(map(str, sys.version_info[:3])))
        self.assertIs(data['isolated'], True)
        self.assertEqual(data['projects'], [])
        self.assertNotIn('agents', data)
        self.assertNotIn('skills', data)

    def test_runtime_names_the_platform_and_states_observation_limits(self):
        expected = {'darwin': 'macOS', 'win32': 'Windows', 'linux': 'Linux'}.get(sys.platform, 'other')
        data = self.report()
        self.assertEqual(data.get('system'), expected)
        self.assertEqual(data.get('event_source'), 'host_required')
        self.assertEqual(data.get('offline_imports'), ['claude', 'gemini'])
        self.assertIs(data.get('blocking'), False)
        for lang, no_capture, no_block in [('en', 'Unreported', 'does not block'),
                                           ('ar', 'لا يرصد', 'لا يمنع'),
                                           ('es', 'no observa', 'no bloquea')]:
            text = self.cli('--lang', lang)
            for label in (expected, no_capture, no_block, 'adapt', 'claude', 'gemini'):
                self.assertIn(label, text)
        self.assertNotIn('agents', data)

    def test_project_uses_only_immediate_regular_marker_names(self):
        for name in ('pubspec.yaml', 'requirements.txt', 'pyproject.toml', 'package.json',
                     'next.config.mjs', 'go.mod', 'Cargo.toml', 'build.gradle.kts', 'pom.xml',
                     'composer.json', 'PRIVATE-service.csproj', 'Package.swift', 'CMakeLists.txt'):
            (self.project / name).write_bytes(b'\xffPRIVATE-content is not a manifest')
        (self.project / 'Gemfile').mkdir()
        (self.project / 'Gemfile' / 'mix.exs').touch()
        expected = sorted(['Flutter/Dart', 'Python', 'Node.js', 'Next.js', 'Go', 'Rust',
                           'Gradle', 'Maven', 'PHP', '.NET', 'Swift', 'CMake'])
        for path in (self.project, '.'):
            self.assertEqual(self.report('--project', path)['projects'], expected)

    def test_unsafe_or_unavailable_project_is_incomplete(self):
        (self.home / 'go.mod').touch()
        for path in (self.home, self.project / '..' / self.project.name, self.home / 'go.mod',
                     self.root / 'PRIVATE-missing', '', 'x/' * 100 + 'PRIVATE-dir'):
            data = self.report('--project', path, code=3)
            self.assertEqual(data['projects'], [])
            self.assertEqual(data['gaps'], ['project'])

    def test_home_guard_handles_equivalent_unicode_spellings(self):
        home = self.root / 'PRIVATE-café'
        home.mkdir()
        (home / 'Cargo.toml').touch()
        alternate = str(self.root / 'PRIVATE-CAFE\u0301')
        self.env.update(HOME=alternate, USERPROFILE=alternate)
        self.assertEqual(self.report('--project', home, code=3)['projects'], [])

    def test_nonlocal_and_device_syntax_rejected_before_lookup(self):
        # Exercise only the lexical guard, never an actual share, device or system folder.
        for path in (self.root.anchor, '//host/share', r'\\host\share', r'\\?\C:\path',
                     r'\\.\pipe\path', 'https://host/share', '/dev/fd/1', '/proc/self/fd',
                     '/net/host/share', 'dir/../file', r'dir\..\file', 'C:relative',
                     'folder/CON.txt', 'folder/lpt1', 'folder/nul', 'file:stream', 'path. '):
            with self.subTest(path=path), self.assertRaises(ValueError):
                doctor.local_path(path)

    def link(self, path, target):
        try:
            path.symlink_to(target, target_is_directory=target.is_dir())
        except (NotImplementedError, OSError):
            self.skipTest('creating symlinks unavailable')

    def test_links_are_refused_in_roots_ancestors_and_entries(self):
        (self.project / 'Cargo.toml').touch()
        child = self.project / 'child'
        child.mkdir()
        alias = self.root / 'PRIVATE-alias'
        self.link(alias, self.project)
        for path in (alias, alias / 'child'):
            self.assertEqual(self.report('--project', path, code=3)['projects'], [])
        for name in ('package.json', 'PRIVATE-unrelated'):
            link = self.project / name
            self.link(link, self.project / 'Cargo.toml')
            self.assertEqual(self.report('--project', '.', code=3)['projects'], [])
            link.unlink()

    def test_entry_budget_never_yields_partial_labels(self):
        (self.project / 'Gemfile').touch()
        for n in range(1024):
            (self.project / str(n)).touch()
        self.assertEqual(self.report('--project', '.', code=3)['projects'], [])

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'requires FIFO support')
    def test_special_marker_is_refused_without_opening_it(self):
        os.mkfifo(self.project / 'go.mod')
        self.assertEqual(self.report('--project', '.', code=3)['projects'], [])

    def test_skills_root_counts_only_the_selected_level_and_its_children(self):
        store = self.home / 'PRIVATE-store'
        package = store / 'PRIVATE-package'
        deep = package / 'PRIVATE-nested'
        deep.mkdir(parents=True)
        (deep / 'SKILL.md').touch()
        self.assertEqual(self.report('--skills-root', store)['skills'], 0)
        (package / 'SKILL.md').write_bytes(b'\xffPRIVATE-instructions')
        self.assertEqual(self.report('--skills-root', store)['skills'], 1)
        (store / 'SKILL.md').touch()
        (self.project / 'mix.exs').touch()
        data = self.report('--project', '.', '--skills-root', store)
        self.assertEqual(data['skills'], 2)
        self.assertEqual(data['projects'], ['Elixir'])

    def test_unsafe_skill_marker_or_scope_omits_count_but_preserves_other_checks(self):
        (self.project / 'package.json').touch()
        package = self.bin / 'PRIVATE-skill'
        package.mkdir()
        self.link(package / 'SKILL.md', self.project / 'package.json')
        for path in (self.bin, self.home, self.root, self.root / 'PRIVATE-missing'):
            data = self.report('--project', '.', '--skills-root', path, code=3)
            self.assertEqual(data['gaps'], ['skills-root'])
            self.assertEqual(data['projects'], ['Node.js'])
            self.assertNotIn('skills', data)

    def test_agents_are_executable_name_hints_only(self):
        hosts = ['Hermes', 'Codex', 'Claude', 'Gemini', 'OpenCode', 'Cursor', 'Copilot', 'Cline']
        self.assertEqual(self.report('--agents')['agents'], [])
        (self.bin / ('cursor-agent.exe' if os.name == 'nt' else 'cursor-agent')).touch(mode=0o755)
        self.assertEqual(self.report('--agents')['agents'], ['Cursor'])
        for host in hosts + ['PRIVATE-other']:
            path = self.bin / (host.lower() + ('.cmd' if os.name == 'nt' else ''))
            path.write_bytes(b'@echo ran>PRIVATE-ran\r\n' if os.name == 'nt'
                             else b'#!/bin/sh\n: > PRIVATE-ran\n')
            path.chmod(0o755)
        self.assertEqual(self.report('--agents')['agents'], sorted(hosts))
        if os.name == 'posix':
            (self.bin / 'hermes').chmod(0o644)
            self.assertEqual(self.report('--agents')['agents'], sorted(hosts[1:]))
        self.assertFalse((self.project / 'PRIVATE-ran').exists())

    def test_agents_bound_path_and_never_search_relative_or_home_entries(self):
        suffix = '.exe' if os.name == 'nt' else ''
        (self.project / ('codex' + suffix)).touch(mode=0o755)
        (self.home / ('gemini' + suffix)).touch(mode=0o755)
        (self.bin / ('claude' + suffix)).touch(mode=0o755)
        self.env['PATH'] = os.pathsep.join(('.', str(self.home), '', str(self.bin)))
        data = self.report('--agents', code=3)
        self.assertEqual(data.get('agents'), ['Claude'])
        self.assertEqual(data['gaps'], ['agents'])
        for raw in ('', os.pathsep.join([str(self.bin)] * 65)):
            self.env['PATH'] = raw
            self.assertEqual(self.report('--agents', code=3)['agents'], [])

    def test_linked_commands_never_count_as_hints(self):
        target = self.project / 'PRIVATE-host'
        target.touch(mode=0o755)
        self.link(self.bin / ('claude.exe' if os.name == 'nt' else 'claude'), target)
        self.assertEqual(self.report('--agents', code=3).get('agents'), [])
        (self.bin / ('gemini.exe' if os.name == 'nt' else 'gemini')).touch(mode=0o755)
        self.assertEqual(self.report('--agents', code=3)['agents'], ['Gemini'])

    def test_readable_doctor_distinguishes_hints_from_monitoring(self):
        plain = self.cli()
        for text in ('SkillVeer 0.2.0-beta.3', 'Python', 'Monitoring: unverified',
                     'watch requires trusted events', 'scan', 'review', 'draft'):
            self.assertIn(text, plain)
        (self.project / 'pubspec.yaml').touch()
        (self.bin / 'SKILL.md').touch()
        full = self.cli('--agents', '--skills-root', self.bin, '--project', '.')
        for text in ('Flutter/Dart', 'CLI', 'not proof of installation', 'SKILL.md: 1'):
            self.assertIn(text, full)
            self.assertNotIn(text, plain)
        gap = self.cli('--project', self.home, code=3)
        self.assertIn('Incomplete: project', gap)
        self.assertNotIn('draft', gap)

    def test_language_switches_change_instructions_not_json(self):
        self.assertEqual(self.cli('--lang', 'en'), self.cli())
        self.assertEqual(self.cli('--lang', 'ar'), self.cli('--ar'))
        for lang, notice, trust, retry in [('ar', 'المراقبة', 'موثوقة', 'غير مكتمل'),
                                           ('es', 'Supervisión', 'confianza', 'Incompleto')]:
            text = self.cli('--lang', lang, '--agents', '--project', '.')
            for word in (notice, trust, 'watch', 'scan', 'draft'):
                self.assertIn(word, text)
            gap = self.cli('--lang', lang, '--skills-root', self.home, code=3)
            self.assertIn(retry, gap)
            self.assertEqual(self.report('--lang', lang), self.report())

    def test_dispatcher_can_call_main_with_a_list_including_help(self):
        for flags in (['--json'], ['--help']):
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                try:
                    status = doctor.main(flags)
                except SystemExit:
                    self.fail('doctor must return a status to its dispatcher')
            self.assertEqual(status, 0)
            self.assertEqual(err.getvalue(), '')
            if flags == ['--help']:
                for text in ('--project', '--agents', '--skills-root', 'runtime', 'PATH'):
                    self.assertIn(text, out.getvalue())
            else:
                self.assertEqual(json.loads(out.getvalue())['monitoring'], 'unverified')

    def test_usage_never_echoes_values_or_silently_replaces_a_scope(self):
        for flags in [('--lang', 'PRIVATE-value'), ('--pro', 'PRIVATE-path'), ('--project',),
                      ('--lang', 'es', '--ar'), ('--PRIVATE-option',),
                      ('--project', self.home, '--project=.'),
                      ('--skills-root', self.home, '--skills-root', self.bin)]:
            self.assertEqual(self.report(*flags, code=2)['gaps'], ['usage'])
        self.assertIn('--help', self.cli('PRIVATE-bad', code=2))


if __name__ == '__main__':
    unittest.main()
