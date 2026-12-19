"""Native Codex command hooks. No real user config, assistant or network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'engine/skillveer.py'


def event(name='apply_patch', phase='PreToolUse', **fields):
    return dict(dict(hook_event_name=phase, session_id='PRIVATE', turn_id='turn',
                     tool_use_id='a', tool_name=name, cwd='PRIVATE',
                     tool_input={'command': 'PRIVATE'}), **fields)


class Codex(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / 'مشروع test'
        self.project.mkdir()
        self.config = self.project / '.codex/hooks.json'

    def invoke(self, *args, data=b'', code=0, cli=CLI):
        p = subprocess.run([sys.executable, '-ISB', str(cli), 'codex', *map(str, args)],
                           input=data, capture_output=True, cwd=self.root, timeout=15)
        self.assertEqual(p.returncode, code, p.stderr[:200])
        self.assertEqual(p.stderr, b'')
        self.assertNotIn(b'PRIVATE', p.stdout)
        return json.loads(p.stdout)

    def hook(self, row):
        data = row if isinstance(row, bytes) else json.dumps(row).encode()
        reply = self.invoke('hook', '--release', '0.3.0', data=data)
        self.assertEqual(set(reply), {'systemMessage'})
        return reply['systemMessage']

    def test_native_tools_emit_only_redacted_advisories(self):
        for tool, text in [('apply_patch', 'ALERT patch read_only'),
                           ('Bash', 'ALERT terminal tool_not_allowed'),
                           ('mcp__PRIVATE__read', 'ALERT other_tool tool_not_allowed'),
                           ('update_plan', 'MATCH todo_list within_agreement')]:
            self.assertIn(text, self.hook(event(tool)))
        self.assertIn('SessionStart', self.hook(event(phase='SessionStart')))

    def test_response_is_not_success_and_scopes_are_distinct(self):
        def tag(row):
            return self.hook(row).split()[-1]
        first = tag(event())
        for key in ('session_id', 'turn_id', 'tool_use_id', 'tool_name'):
            self.assertNotEqual(first, tag(event(**{key: 'different'})))
        post = event(phase='PostToolUse', tool_response={'error': 'PRIVATE failed'})
        self.assertEqual(first, tag(post))
        self.assertIn('RESPONSE patch outcome_unverified', self.hook(post))
        self.assertIn('GAP', self.hook(event(phase='PostToolUse')))

    def test_invalid_input_and_stale_release_never_grant_or_block(self):
        for row in (b'{"session_id":1,"session_id":2}', b'\xff', b'[]', b'[' * 3000,
                    b'x' * 1048577, event(phase='Stop'), event(tool_use_id=''),
                    event(tool_name=[]), event(tool_input=None), event('update_plan', tool_input=[])):
            self.assertIn('GAP', self.hook(row))
        stale = self.invoke('hook', '--release', '0.2.0', data=json.dumps(event()).encode())
        self.assertEqual(set(stale), {'systemMessage'})
        self.assertIn('GAP', stale['systemMessage'])

    def project_cmd(self, sub, **opts):
        return self.invoke(sub, '--project', self.project, **opts)

    def test_exclusive_install_status_and_removal(self):
        self.assertEqual(self.project_cmd('status')['state'], 'absent')
        self.assertFalse(self.config.parent.exists())
        self.assertEqual(self.project_cmd('install')['state'], 'created')
        self.assertEqual(self.project_cmd('install')['state'], 'configured')
        self.assertEqual(self.project_cmd('status')['state'], 'configured')
        content = json.loads(self.config.read_bytes())
        self.assertEqual(content, self.invoke('config'))
        self.assertEqual(set(content['hooks']), {'SessionStart', 'PreToolUse', 'PostToolUse'})
        for groups in content['hooks'].values():
            command = groups[0]['hooks'][0]['command']
            self.assertIn(' -ISB ', command)
            self.assertIn('codex hook --release 0.3.0', command)
        self.assertEqual(self.project_cmd('remove')['state'], 'removed')
        self.assertFalse(self.config.exists())

    def test_keep_existing_hooks_and_refuse_linked_destination(self):
        self.config.parent.mkdir()
        self.config.write_bytes(b'PRIVATE existing')
        for op in ('install', 'status', 'remove'):
            self.project_cmd(op, code=3)
            self.assertEqual(self.config.read_bytes(), b'PRIVATE existing')
        self.config.unlink()
        self.project_cmd('install')
        other = self.root / 'other'
        os.link(self.config, other)
        self.project_cmd('remove', code=3)
        self.assertTrue(self.config.exists())

    def test_portable_engine_in_quoted_path(self):
        kit = self.root / "engine's حزمة $test"
        subprocess.run([sys.executable, '-ISB', str(ROOT / 'tools/build.py'), 'portable',
                        '--out', str(kit)], check=True, timeout=15)
        app = kit / 'skillveer.pyz'
        self.project_cmd('install', cli=app)
        handler = json.loads(self.config.read_bytes())['hooks']['PreToolUse'][0]['hooks'][0]
        command = handler['command']
        if os.name == 'nt':
            self.assertTrue(command.startswith("& '"))
            self.assertIn("engine''s حزمة $test", command)
            shell = ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command']
        else:
            shell = ['/bin/sh', '-c']
        result = subprocess.run(shell + [command], cwd=self.project, capture_output=True,
                                input=json.dumps(event()).encode(), timeout=20)
        self.assertEqual((result.returncode, result.stderr), (0, b''))
        self.assertIn('ALERT patch read_only', json.loads(result.stdout)['systemMessage'])
        self.project_cmd('remove', cli=app)
        if os.name == 'nt':
            # PowerShell recognizes typographic quotation marks as delimiters.
            alternate = kit.rename(self.root / 'engine’s kit')
            self.project_cmd('install', cli=alternate / app.name, code=3)
            self.assertFalse(self.config.exists())

    def test_install_refuses_engine_inside_project(self):
        app = self.project / 'app'
        subprocess.run([sys.executable, '-ISB', str(ROOT / 'tools/build.py'), 'portable',
                        '--out', str(app)], check=True, timeout=15)
        self.project_cmd('install', cli=app / 'skillveer.pyz', code=3)
        self.assertFalse(self.config.exists())

    def test_redirected_config_directory_refused(self):
        outside = self.root / 'outside'
        outside.mkdir()
        try:
            self.config.parent.symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest('directory symlinks unavailable')
        self.project_cmd('install', code=3)
        self.assertEqual(list(outside.iterdir()), [])
