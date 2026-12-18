"""Contract tests for the standalone stream, with no real host or user data."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'engine/skillveer.py'
PINS = dict(location='1' * 64, sha256='2' * 64)
BASE = dict(label='review', approved=True, allow=['read_file', 'search_files'],
            read=['src'], write=[], sequence=[], read_before_write=False, **PINS)
LOAD = dict(event='load', run='r', **PINS)
END = dict(event='end', run='r')


def req(tool='read_file', path='src/demo.py', call='a', **kw):
    row = dict(event='request', run='r', tool=tool, call=call, **kw)
    if path is not None:
        row['path'] = path
    return row


def done(call='a', outcome='ok', **kw):
    return dict(event='result', run='r', call=call, outcome=outcome, **kw)


def lines(rows):
    return b''.join(json.dumps(x).encode() + b'\n' for x in rows)


class Contract(unittest.TestCase):
    def setUp(self):
        self.assertTrue(CLI.is_file(), 'missing standalone monitor')
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.policy = self.root / 'agreement.json'
        self.configure(BASE)
        self.command = [sys.executable, '-ISB', str(CLI), 'watch', '--policy', str(self.policy)]

    def configure(self, *entries):
        self.policy.write_bytes(json.dumps(dict(version=1, contracts=entries)).encode())

    def replay(self, data, expected=0):
        proc = subprocess.run(self.command + ['--json'], cwd=self.root, timeout=10,
                              input=data if isinstance(data, bytes) else lines(data), capture_output=True)
        self.assertEqual(proc.returncode, expected, (proc.stdout[:600], proc.stderr[:250]))
        self.assertFalse(proc.stderr)
        return [json.loads(line) for line in proc.stdout.splitlines()]

    def test_read_only_write_is_an_alert_before_outcome(self):
        rows = self.replay([LOAD, req(), done(), req('write_file', call='b'), done('b'), END], 1)
        self.assertEqual([x['verdict'] for x in rows], ['load', 'match', 'result', 'alert', 'result', 'end', 'summary'])
        self.assertEqual(rows[3]['reason'], 'read_only')
        self.assertEqual(rows[3]['tool'], 'write_file')
        self.assertEqual(rows[4]['reason'], 'ok')
        self.assertEqual(rows[-1], dict(verdict='summary', matches=1, alerts=1, gaps=0))
        self.assertNotIn('src/demo', str(rows))

    def test_only_exact_approved_versions_can_start_a_run(self):
        for edited, load, reason in [
            (BASE, dict(LOAD, sha256='3'*64), 'version_changed'),
            (BASE, dict(LOAD, location='3'*64), 'no_agreement'),
            (dict(BASE, approved=False), LOAD, 'not_approved'),
        ]:
            self.configure(edited)
            rows = self.replay([load, req(), done(), END], 3)
            self.assertEqual(rows[0]['reason'], reason)
            self.assertEqual(rows[-1]['matches'], 0)

    def test_scope_compares_components_not_string_prefixes(self):
        for path in ['src2/main.py', 'src/../outside.py', 'src//main.py', 'src/x*',
                     r'src\demo.py', '/src/x', 'src/.', 'src/COM1.txt', 'src/c:ads',
                     'src/.hidden ', 'src/\u202ebidi', 'src/aux. ', 'src/\x00key', None]:
            with self.subTest(path=path):
                rows = self.replay([LOAD, req(path=path), done(), END], 1)
                self.assertEqual(rows[1]['reason'], 'outside_scope')
        self.replay([LOAD, req(path='src/ملف عربي.dart'), done(), END])
        self.replay([LOAD, req('search_files', 'src'), done(), END])

    def test_v2_dynamic_segments_are_literal_and_v1_stays_conservative(self):
        segment = 'src/blog/[slug]'
        self.replay([LOAD, req(path=segment + '/page.tsx'), done(), END], 1)
        self.policy.write_text(json.dumps(dict(version=2, contracts=[BASE])), encoding='utf-8')
        for path in (segment + '/page.tsx', 'src/shop/[...slug]/page.tsx',
                     'src/[[...docs]]/index.ts', 'src/[رقم].tsx', 'src/نص عربي.dart'):
            self.replay([LOAD, req(path=path), done(), END])
        for path in ('src/../[id]', 'src/[id]/../x', 'src/[*]/x', 'src/[id', 'src/[]',
                     'src/[[id]]', 'src/[a,b]', 'src/x[0]', 'src/CON', 'src/\u202ebidi',
                     'src/[...]/x', r'src\[id]', '/src/[id]', 'src/[[...a]]/x?'):
            self.replay([LOAD, req(path=path), done(), END], 1)
        specific = dict(BASE, read=[segment])
        self.policy.write_text(json.dumps(dict(version=2, contracts=[specific])), encoding='utf-8')
        self.replay([LOAD, req(path=segment + '/page.tsx'), done(), END])
        for other in ('src/blog/s/page.tsx', 'src/blog/[slug]2', 'src/blog/[name]/page.tsx'):
            self.replay([LOAD, req(path=other), done(), END], 1)

    def test_v2_sensitive_names_alert_even_below_allowed_roots(self):
        self.replay([LOAD, req(path='src/.env'), done(), END])  # original contract
        edit = dict(BASE, allow=['read_file', 'search_files', 'write_file', 'patch'], write=['src'])
        self.policy.write_text(json.dumps(dict(version=2, contracts=[edit])), encoding='utf-8')
        for tool, path in [('read_file', 'src/.Env.local'), ('write_file', 'src/auth.PEM'),
                           ('patch', 'src/.ssh/config'), ('search_files', 'src/sub/.git'),
                           ('read_file', 'src/[[...page]]/.env'), ('read_file', 'src/dev.jks')]:
            rows = self.replay([LOAD, req(tool, path), done(), END], 1)
            self.assertEqual(rows[1]['reason'], 'sensitive_path')
            self.assertNotIn(path, str(rows))
        self.replay([LOAD, req(path='src/environment.dart'), done(), END])

    def test_profiles_are_read_only_suggestions_and_never_approve_a_version(self):
        sample = dict(version='0.2.0-beta.3', complete=True, gaps=[], exit=0,
                      shared_scope=[], summary={'shared_files': 0, 'gaps': 0, 'copies': 1},
                      skills=[dict(id=PINS['location'], sha256=PINS['sha256'],
                                   package_sha256=PINS['sha256'], approved=True,
                                   read=['bogus'], allow=['write_file'])])
        cases = {'src': ['src'], 'flutter': ['lib', 'test'], 'web': ['src', 'app', 'pages'],
                 'python': ['src', 'tests'], 'docs': ['docs']}
        for name, roots in cases.items():
            args = [sys.executable, '-ISB', str(CLI), 'draft', '--profile', name]
            result = subprocess.run(args, input=json.dumps(sample).encode(), capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            template = json.loads(result.stdout)
            self.assertEqual(template['version'], 2)
            self.assertEqual(template['contracts'], [dict(BASE, approved=False, read=roots)])
            self.policy.write_bytes(result.stdout)
            self.replay([LOAD, req(path=roots[0] + '/demo'), done(), END], 3)
            template['contracts'][0]['approved'] = True  # synthetic owner fixture
            self.policy.write_text(json.dumps(template), encoding='utf-8')
            self.replay([LOAD, req(path=roots[0] + '/demo'), done(), END])
            self.replay([LOAD, req(path='outside/file.py'), done(), END], 1)
            self.replay([LOAD, req('write_file', roots[0] + '/demo'), done(), END], 1)
        for raw in (dict(sample, complete=False), dict(sample, version='0.5.0'),
                    dict(sample, skills=[]), dict(sample, gaps=[{}])):
            result = subprocess.run(args, input=json.dumps(raw).encode(), capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 3)
            self.assertFalse(result.stdout)

    def test_invalid_or_ambiguous_policies_never_earn_matches(self):
        for entries in [[], [BASE, BASE], [BASE, dict(BASE, location='4'*64)],
                        [dict(BASE, approved=1)], [dict(BASE, read=['.'])],
                        [dict(BASE, allow=['terminal'])], [dict(BASE, allow=['read_file']*2)],
                        [dict(BASE, write=['src'])], [dict(BASE, read_before_write=True)],
                        [dict(BASE, label='PRIVATE-RAW')], [dict(BASE, sha256='ff')],
                        [dict(BASE, extra=True)], [dict(BASE, sequence=['read_file'] * 2)]]:
            with self.subTest(change=entries):
                self.configure(*entries)
                rows = self.replay([LOAD, req(), done(), END], 3)
                self.assertEqual(rows[0]['reason'], 'invalid_policy')
                self.assertNotIn('PRIVATE-RAW', str(rows))
        for raw in [b'{"version":1,"version":1,"contracts":[]}', b'\xff', b'x' * 262145]:
            self.policy.write_bytes(raw)
            self.assertEqual(self.replay([], 3)[0]['reason'], 'invalid_policy')

    def test_missing_or_ambiguous_lifecycle_is_not_a_pass(self):
        for events in [[], [LOAD, END], [LOAD, req(), END], [LOAD, req(), done()],
                       [LOAD, LOAD], [req()], [LOAD, done()], [LOAD, req(), req()],
                       [LOAD, req(), done(), done()], [LOAD, req(), done(), req(), done(), END],
                       [LOAD, req(), done(), END, LOAD], [dict(LOAD, run='')],
                       [LOAD, req(), done(outcome='undetermined')], [LOAD, req(), dict(done(), run='k')],
                       [LOAD, req(), dict(done(), event='ignored')], [LOAD, req(content='RAW-SECRET')],
                       [LOAD, req(tool=[])] , [LOAD, req(), done(complete='1')],
                       [LOAD, req(), done('a', 'RAW-SECRET')], [dict(LOAD, sha256='abc')],
                       b'{"event":"RAW-SECRET","event":"load"}\n', b'x' * 8193, b'not json\n', b'\xff\n']:
            with self.subTest(events=str(events)[:80]):
                rows = self.replay(events, 3)
                self.assertGreater(rows[-1]['gaps'], 0)
                self.assertNotIn('RAW-SECRET', str(rows))

    def test_steps_require_an_eligible_success_in_this_run(self):
        self.configure(dict(BASE, allow=['read_file', 'clarify', 'patch'], write=['src'],
                            sequence=['clarify', 'read_file', 'patch']))
        events = [LOAD, req('clarify', None), req(call='b'), done('a'), done('b'),
                  req('patch', call='c'), done('c'), req(call='d'), done('d'),
                  req('patch', call='e'), done('e'), END]
        rows = self.replay(events, 1)
        self.assertEqual([x['reason'] for x in rows if x['verdict']=='alert'],
                         ['expected_clarify','expected_read_file'])
        self.assertEqual(rows[-1]['matches'], 3)
        for outcome in ('cancelled', 'timed_out', 'blocked', 'error', 'undelivered'):
            self.assertEqual(self.replay([LOAD, req('clarify', None), done(outcome=outcome),
                                          req(call='b'), done('b'), END], 3)[3]['reason'], 'expected_clarify')

    def test_full_successful_read_same_version_is_consumed_once(self):
        self.configure(dict(BASE, allow=['read_file','patch'], write=['src'], read_before_write=True))
        rev = 'a'*64
        read = req(revision=rev)
        write = req('patch', call='w', revision=rev)
        for r, finish in [(req(), done(complete=True)), (dict(read, path='src/other'), done(complete=True)),
                          (dict(read, revision='b'*64), done(complete=True)), (read, done()),
                          (read, done(complete=False)), (read, done(outcome='error', complete=True))]:
            rows = self.replay([LOAD, r, finish, write, done('w'), END], 1)
            self.assertEqual(rows[3]['reason'], 'read_required')
        full = [LOAD, read, done(complete=True)]
        self.replay(full + [write, done('w'), END])
        rows = self.replay(full + [write, done('w', 'blocked'), dict(write, call='w2'), done('w2'), END], 1)
        self.assertEqual(rows[5]['reason'], 'read_required')
        self.replay([LOAD, read, write, done('w'), done(complete=True),
                     dict(write, call='w2'), done('w2'), END], 1)
        self.assertEqual(self.replay([LOAD, read, write, done(complete=True), done('w'),
                                     dict(write, call='w2'), done('w2'), END], 1)[-1]['alerts'], 2)

    def test_interleaved_runs_do_not_share_evidence_and_redact_unknown_tools(self):
        self.configure(dict(BASE, allow=['read_file','patch'], write=['src'], read_before_write=True))
        rev = 'f'*64
        actions = [LOAD, dict(LOAD, run='other'), req(revision=rev), done(complete=True),
                   dict(req('patch', revision=rev), run='other'), dict(done(), run='other'),
                   dict(END, run='other'), req('patch', call='b', revision=rev), done('b'),
                   req('some_private_tool', None, 'c'), done('c', 'error'), END]
        rows = self.replay(actions, 1)
        self.assertEqual([rows[i]['verdict'] for i in (4, 7, 9)], ['alert', 'match', 'alert'])
        self.assertEqual(rows[9]['tool'], 'other_tool')
        self.assertNotIn('some_private_tool', str(rows))
        self.assertNotIn(rev, str(rows))

    def test_human_output_and_real_time_flush(self):
        process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, cwd=self.root)
        timer = threading.Timer(10, process.kill)
        timer.start()
        try:
            process.stdin.write(lines([LOAD, req('write_file')]))
            process.stdin.flush()
            self.assertIn(b'LOAD', process.stdout.readline())
            self.assertIn(b'ALERT  review  write_file  read_only', process.stdout.readline())
            out, err = process.communicate(lines([done(), END]), timeout=5)
            self.assertEqual(process.returncode, 1)
            self.assertFalse(err)
            self.assertIn(b'matches=0 alerts=1 gaps=0', out)
        finally:
            timer.cancel()
            if process.poll() is None:
                process.kill()
                process.communicate()

    def test_shipped_demo_and_clean_sample(self):
        for trace, rc in [('drift', 1), ('match', 0)]:
            policy = ROOT / 'examples/review.json'
            events = ROOT / f'examples/{trace}.jsonl'
            self.assertTrue(policy.exists() and events.exists(), 'missing examples')
            out = subprocess.run(self.command[:-1] + [str(policy), '--events', str(events)],
                                 cwd=self.root, timeout=10, capture_output=True)
            self.assertEqual(out.returncode, rc, out.stderr)
            self.assertIn(f'alerts={rc} gaps=0'.encode(), out.stdout)
            if rc:
                self.assertIn(b'ALERT  review  write_file  read_only', out.stdout)

    def test_draft_copies_only_pins_from_one_complete_report_and_never_approves(self):
        cmd = [sys.executable, '-ISB', str(CLI), 'draft']
        row = dict(id=PINS['location'], sha256=PINS['sha256'], path='SECRET-NAME', priority='review')
        report = dict(version='0.1.0', complete=True, gaps=[], skills=[row], exit=1)
        for data, ok in [(report, True), (dict(report, complete=False), False),
                         (dict(report, gaps=[{}]), False), (dict(report, exit=3), False),
                         (dict(report, skills=[row, row]), False), (dict(report, version='0'), False)]:
            result = subprocess.run(cmd, input=json.dumps(data).encode(), capture_output=True,
                                    cwd=self.root, timeout=10)
            self.assertEqual(result.returncode, 0 if ok else 3, result.stderr)
            self.assertNotIn(b'SECRET-NAME', result.stdout + result.stderr)
            if ok:
                rule = json.loads(result.stdout)['contracts'][0]
                self.assertIs(rule['approved'], False)
                self.assertEqual(rule['location'], PINS['location'])
                self.assertEqual(rule['sha256'], PINS['sha256'])
                self.assertEqual(rule['write'], [])
                self.configure(rule)
                self.replay([LOAD, req(), done(), END], 3)
            else:
                self.assertFalse(result.stdout)

    def test_parallel_same_tool_results_include_the_original_request_line(self):
        records = self.replay([LOAD, req(), req(call='b'), done('b','error'), done(), END])
        self.assertEqual([(r.get('request_line'), r['reason']) for r in records if r['verdict']=='result'],
                         [(3, 'error'), (2, 'ok')])

    def test_v2_does_not_apply_v1_authority_or_override_read_proof(self):
        rule = dict(BASE, allow=['read_file', 'patch'], read=['app/[id]'],
                    write=['app/[id]'], read_before_write=True)
        self.configure(rule)
        self.assertEqual(self.replay([], 3)[0]['reason'], 'invalid_policy')
        self.policy.write_text(json.dumps(dict(version=2, contracts=[rule])), encoding='utf-8')
        path = 'app/[id]/article.ts'
        read = req(path=path, revision='9' * 64)
        write = req('patch', path, call='w', revision='9' * 64)
        ok = [LOAD, read, done(complete=True)]
        self.replay(ok + [write, done('w'), END])
        for change, reason in [(dict(write, path='app/7/article.ts'), 'outside_scope'),
                               (dict(write, path='app/[id]/.env'), 'sensitive_path'),
                               (dict(write, revision='8' * 64), 'read_required')]:
            rows = self.replay(ok + [change, done('w'), END], 1)
            self.assertEqual(rows[3]['reason'], reason)
        self.policy.write_text(json.dumps(dict(version=2, contracts=[dict(rule, approved=False)])),
                               encoding='utf-8')
        rows = self.replay(ok + [write, done('w'), END], 3)
        self.assertEqual(rows[-1]['matches'], 0)
