"""Exercise both user entry points and the documented integration path."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/skillveer'
SCRIPTS = SKILL / 'scripts'
PY = [sys.executable, '-ISB']


class Release(unittest.TestCase):
    def test_host_receives_alert_then_performs_a_real_temporary_write(self):
        example = ROOT / 'examples/host.py'
        self.assertTrue(example.is_file(), 'missing host demonstration')
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(PY + [str(example)], cwd=tmp, timeout=25, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(list(Path(tmp).iterdir()), [])
            out = result.stdout.decode('ascii')
            self.assertLess(out.index('ALERT  review  write_file  read_only'), out.index('Write verified'))
            self.assertIn('matches=1 alerts=1 gaps=0', out)

    def test_skill_includes_standalone_instructions_and_notice(self):
        marker = SKILL / 'SKILL.md'
        self.assertTrue(marker.is_file(), 'missing skill metadata')
        meta, body = marker.read_text(encoding='utf-8')[4:].split('\n---\n', 1)
        self.assertIn('name: ' + SKILL.name, meta)
        self.assertIn('license: MIT', meta)
        label = re.search(r'^description: (.+)$', meta, re.M).group(1)
        self.assertTrue(len(label) <= 60 and label.endswith('.'))
        self.assertEqual((ROOT / 'LICENSE').read_bytes(), (SKILL / 'LICENSE').read_bytes())
        for ref in ('scripts/bundle.py', 'scripts/skillveer.py', 'references/events.md', 'references/review.md'):
            self.assertIn(ref, body)
        self.assertTrue((SKILL / 'references/events.md').is_file())

    def test_demo_output_in_both_readmes_is_current(self):
        example = ROOT / 'examples/host.py'
        output = subprocess.check_output(PY + [str(example)], timeout=25, text=True, encoding='ascii')
        for doc in ('README.md', 'README.ar.md'):
            intro = (ROOT / doc).read_text(encoding='utf-8')
            self.assertIn('```text\n' + output + '```', intro)

    def test_policy_in_reference_is_a_draft(self):
        ref = (SKILL / 'references/events.md').read_text(encoding='utf-8')
        agreement = ref.split('```json\n')[1].split('```')[0]
        contract = json.loads(agreement)['contracts'][0]
        self.assertIs(contract['approved'], False)
        self.assertEqual(ref.split('```jsonl\n')[1].split('```')[0],
                         (ROOT / 'examples/drift.jsonl').read_text(encoding='utf-8'))
    def test_scan_to_policy_is_local_and_version_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            package = root / 'review-sample'
            package.mkdir()
            (package / 'SKILL.md').write_bytes(b'Only read files in src.\n')

            def scan():
                return subprocess.check_output(PY + [str(SCRIPTS / 'bundle.py'), '--root',
                                               str(package), '--json'], cwd=root, timeout=15)

            def check(expected):
                current = json.loads(scan())['skills'][0]
                events = (ROOT / 'examples/match.jsonl').read_bytes().splitlines()
                load = dict(json.loads(events[0]), location=current['id'], sha256=current['sha256'])
                events[0] = json.dumps(load).encode('ascii')
                observed = subprocess.run(PY + [str(SCRIPTS / 'skillveer.py'), 'watch',
                                          '--policy', str(policy), '--json'], cwd=root,
                                          input=b'\n'.join(events), capture_output=True, timeout=15)
                self.assertEqual(observed.returncode, expected, observed.stderr)
                return json.loads(observed.stdout.splitlines()[0])['reason']

            raw = subprocess.check_output(PY + [str(SCRIPTS / 'skillveer.py'), 'draft'],
                                          input=scan(), cwd=root, timeout=15)
            policy = root / 'owner.json'
            policy.write_bytes(raw)
            self.assertEqual(check(3), 'not_approved')
            # Test owner approves the immutable, locally created fixture only.
            agreement = json.loads(raw)
            agreement['contracts'][0]['approved'] = True
            policy.write_bytes(json.dumps(agreement).encode('ascii'))
            self.assertEqual(check(0), 'observed')
            (package / 'notes.md').write_bytes(b'An updated reference.\n')
            self.assertEqual(check(3), 'version_changed')
