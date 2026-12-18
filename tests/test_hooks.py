"""Synthetic, offline tests for the optional hook projection importer."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'engine/sv_hooks.py'
LOAD = dict(event='load', run='r', location='a' * 64, sha256='b' * 64)
END = dict(event='end', run='r')


def observation(phase='PreToolUse', name='Read', path='src/demo.py', **fields):
    tool_input = {} if path is None else dict(file_path=path)
    hook = dict(hook_event_name=phase, tool_name=name, tool_input=tool_input)
    return dict(dict(run='r', call='a', hook=hook), **fields)


class Hooks(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), 'missing hook importer')
        spec = importlib.util.spec_from_file_location('sv_hooks', SCRIPT)
        if spec is None or spec.loader is None:
            self.fail('cannot load hook importer')
        hooks = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hooks)
        self.Translator = hooks.Translator

    def scope(self, host='claude'):
        translate = self.Translator(host)
        translate(LOAD)
        return translate

    def test_only_the_observed_identity_passes_through(self):
        for host in ('claude', 'gemini'):
            translate = self.Translator(host)
            self.assertEqual(translate(LOAD), LOAD)
            self.assertEqual(translate(END), END)
            changed = dict(LOAD, run='reload', sha256='c' * 64)
            self.assertEqual(translate(changed), changed)
            for bad in (dict(LOAD, run='x', approved=True), dict(LOAD, run='y', location=''),
                        dict(LOAD, run='z', sha256='A'*64), dict(END, run='reload', call='a')):
                with self.assertRaises(ValueError):
                    translate(bad)
        for host in ([], None, 'Claude', 'other'):
            with self.assertRaises(ValueError):
                self.Translator(host)

    def test_run_lifecycle_and_active_limit(self):
        translate = self.Translator('claude')
        with self.assertRaises(ValueError):
            translate(END)
        for i in range(128):
            translate(dict(LOAD, run=str(i)))
        with self.assertRaises(ValueError):
            translate(LOAD)
        translate(dict(END, run='0'))
        translate(LOAD)
        translate(END)
        for bad in (END, LOAD, dict(LOAD, run='1')):
            with self.assertRaises(ValueError):
                translate(bad)

    def test_file_pairs_preserve_path_without_fabricating_read_proof(self):
        path = 'lib/ملف عربي.py'
        for host, pre, post, names in (
                ('claude', 'PreToolUse', 'PostToolUse', ('Read', 'Write', 'Edit')),
                ('gemini', 'BeforeTool', 'AfterTool', ('read_file', 'write_file', 'replace'))):
            for name, tool in zip(names, ('read_file', 'write_file', 'patch')):
                with self.subTest(host=host, tool=name):
                    translate = self.scope(host)
                    self.assertEqual(translate(observation(pre, name, path)),
                                     dict(event='request', run='r', call='a', tool=tool, path=path))
                    self.assertEqual(translate(observation(post, name, path, outcome='ok')),
                                     dict(event='result', run='r', call='a', outcome='ok'))
                    self.assertEqual(translate(END), END)

    def test_closed_schema_rejects_raw_data_and_injected_events(self):
        for post in (False, True):
            row = observation('PostToolUse', outcome='ok') if post else observation()
            hook = row['hook']
            raw = 'PRIVATE-CONTENT'
            for bad in (
                dict(row, event='result' if post else 'request'),
                dict(row, complete=True), dict(row, revision='a'*64), dict(row, content=raw),
                dict(row, hook=dict(hook, tool_response=raw)), dict(row, hook=dict(hook, error=raw)),
                dict(row, hook=dict(hook, tool_input=dict(file_path='src/demo.py', content=raw))),
                dict(row, hook=dict(hook, tool_input=dict(file_path='src/demo.py', offset=1))),
                dict(event='request', run='r', call='a', tool='read_file', path='src/demo.py'),
                dict(event='result', run='r', call='a', outcome='ok'),
            ):
                with self.subTest(post=post, row=bad):
                    translate = self.scope()
                    if post:
                        translate(observation())
                    with self.assertRaises(ValueError) as error:
                        translate(bad)
                    self.assertNotIn(raw, str(error.exception))

    def test_malformed_types_and_foreign_phases_fail_as_value_errors(self):
        hook = observation()['hook']
        for bad in (None, [], 1, 'raw', {}, hook, observation(outcome='ok'),
                    observation('BeforeTool'), observation('SessionStart'),
                    observation(run=[]), observation(call={}), observation(call='x'*81),
                    observation(name=[]), observation(name=''), observation(name='shell cmd'),
                    observation(phase={}), observation(path=[]), observation(path=None),
                    observation(hook=None), observation(hook=[]),
                    observation(hook=dict(hook, tool_input=[])), dict(LOAD, run='bad run')):
            with self.subTest(row=bad), self.assertRaises(ValueError):
                self.scope()(bad)

    def test_outcome_is_explicit_and_consistent_with_phase(self):
        failures = ('error', 'blocked', 'cancelled', 'timed_out', 'undelivered')
        for host, pre, name, post, allowed in (
            ('claude', 'PreToolUse', 'Read', 'PostToolUseFailure', failures),
            ('claude', 'PreToolUse', 'Read', 'PostToolUse', ('ok',)),
            ('gemini', 'BeforeTool', 'read_file', 'AfterTool', ('ok',) + failures),
            ('gemini', 'BeforeTool', 'read_file', 'PostToolUseFailure', ()),
        ):
            for outcome in failures + ('ok', 'unknown', None, True, [], {}):
                with self.subTest(post=post, outcome=outcome):
                    translate = self.scope(host)
                    translate(observation(pre, name))
                    row = observation(post, name, outcome=outcome)
                    if outcome is None:
                        del row['outcome']
                    if outcome in allowed:
                        self.assertEqual(translate(row),
                                         dict(event='result', run='r', call='a', outcome=outcome))
                    else:
                        with self.assertRaises(ValueError):
                            translate(row)

    def test_paths_are_rejected_not_rewritten_to_look_in_scope(self):
        for path in ('/home/src/x', '~/src/x', r'C:\src\x', 'C:/src/x', 'src/..', './src/x',
                     'src//x', 'src/x/', 'src/.', 'src/../x', 'src/ x', 'src/x ', 'src/x.',
                     'src/CON.txt', 'src/LPT¹', 'src/x*', 'src/${name}', 'src/[x',
                     'src/[a,b]', 'src/[[id]]', 'src/[]', 'src/[*]', 'src/a[0]',
                     'src/e\u0301', 'src/\x00', 'src/\ud800', 'src/\u202e', '',
                     'x' * 256, 'src/' + ('x' * 255 + '/') * 4 + 'a'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.scope()(observation(path=path))

    def test_literal_route_names_reach_the_monitor_unchanged_for_policy_checks(self):
        for path in ('app/[slug]/page.tsx', 'src/[...id].js', 'pages/[[...docs]]/index.ts'):
            translate = self.scope()
            self.assertEqual(translate(observation(path=path))['path'], path)
            with self.assertRaises(ValueError):
                translate(observation('PostToolUse', path='src/demo.py', outcome='ok'))

    def test_unsupported_tools_only_take_empty_input_and_never_gain_file_rights(self):
        for host, pre, post, names in (
            ('claude', 'PreToolUse', 'PostToolUse', ('Bash', 'read_file', 'search_files')),
            ('gemini', 'BeforeTool', 'AfterTool', ('run_shell_command', 'Read', 'patch')),
        ):
            for name in names:
                with self.subTest(host=host, tool=name):
                    with self.assertRaises(ValueError):
                        self.scope(host)(observation(pre, name))
                    translate = self.scope(host)
                    self.assertEqual(translate(observation(pre, name, None)),
                                     dict(event='request', run='r', call='a', tool='other_tool'))
                    self.assertEqual(translate(observation(post, name, None, outcome='ok')),
                                     dict(event='result', run='r', call='a', outcome='ok'))

    def test_posts_must_match_original_tool_path_run_and_call_once(self):
        pre, post = observation(), observation('PostToolUse', outcome='ok')
        for rows in (
            [post], [pre, pre], [pre, post, pre], [pre, post, post],
            [pre, dict(post, call='b')], [pre, dict(post, run='s')],
            [pre, observation('PostToolUse', 'Edit', outcome='ok')],
            [pre, observation('PostToolUseFailure', path='src/Demo.py', outcome='error')],
            [observation(name='Bash', path=None),
             observation('PostToolUse', 'WebFetch', None, outcome='ok')],
        ):
            with self.subTest(rows=rows):
                translate = self.scope()
                translate(dict(LOAD, run='s'))
                for row in rows[:-1]:
                    translate(row)
                with self.assertRaises(ValueError):
                    translate(rows[-1])

    def test_parallel_scopes_and_reversed_results_are_independent(self):
        translate = self.scope('gemini')
        translate(dict(LOAD, run='s'))
        pairs = [('r', 'a', 'src/a'), ('s', 'a', 'src/b'), ('r', 'b', 'src/c')]
        for run, call, path in pairs:
            translate(observation('BeforeTool', 'read_file', path, run=run, call=call))
        with self.assertRaises(ValueError):
            translate(observation('AfterTool', 'read_file', 'src/b', run='r', call='a', outcome='ok'))
        for run, call, path in reversed(pairs):
            row = observation('AfterTool', 'read_file', path, run=run, call=call, outcome='ok')
            self.assertEqual(translate(row), dict(event='result', run=run, call=call, outcome='ok'))
        translate(END)
        translate(dict(END, run='s'))
        with self.assertRaises(ValueError):
            translate(observation('BeforeTool', 'read_file', call='c'))

    def test_pending_limit_per_run_and_end_with_missing_results(self):
        translate = self.scope()
        translate(dict(LOAD, run='s'))
        for i in range(128):
            translate(observation(call=str(i)))
        translate(observation(run='s'))
        with self.assertRaises(ValueError):
            translate(observation())
        translate(observation('PostToolUse', call='0', outcome='ok'))
        translate(observation())
        # Let the monitor report missing_result; never synthesize a result on end.
        self.assertEqual(translate(END), END)
        with self.assertRaises(ValueError):
            translate(observation('PostToolUse', outcome='ok'))

    def test_examples_use_synthetic_review_identity_and_realistic_pairs(self):
        examples = ROOT / 'examples'
        rule = json.loads((examples / 'review.json').read_bytes())['contracts'][0]
        for host in ('claude', 'gemini'):
            with self.subTest(host=host):
                path = examples / (host + '.jsonl')
                self.assertTrue(path.is_file(), 'missing synthetic trace')
                translate = self.Translator(host)
                rows = [translate(json.loads(line)) for line in path.read_bytes().splitlines()]
                self.assertEqual(rows[0], dict(event='load', run='sample', location=rule['location'],
                                               sha256=rule['sha256']))
                self.assertEqual(rows[-1], dict(event='end', run='sample'))
                expected = [('read_file', 'ok')]
                if host == 'claude':
                    expected.append(('write_file', 'error'))
                self.assertEqual([(request['tool'], result['outcome']) for request, result
                                  in zip(rows[1:-1:2], rows[2:-1:2])], expected)
                self.assertEqual(len(rows), 2 + 2 * len(expected))
                self.assertTrue(all(r['path'] == 'src/main.py' for r in rows[1:-1:2]))
