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
SCRIPTS = ROOT / 'engine'
PY = [sys.executable, '-ISB']


class Release(unittest.TestCase):
    def test_shared_review_contract_is_documented_at_each_entrypoint(self):
        for guide in [ROOT / 'README.md', ROOT / 'README.ar.md', SKILL / 'SKILL.md',
                      SKILL / 'references/review.md']:
            body = guide.read_text(encoding='utf-8')
            for token in ('--shared-file', 'quoted_warning', 'package_sha256', 'sha256'):
                self.assertIn(token, body, guide.name + ': ' + token)
        for guide in ('README.md', 'README.ar.md', 'docs/build.md'):
            self.assertIn('examples/shared_review.py', (ROOT / guide).read_text(encoding='utf-8'))
        smoke = (ROOT / 'tools/smoke.py').read_text(encoding='utf-8')
        for token in ('--shared-file', 'dependency_not_authorized', 'quoted_warning', '--compare'):
            self.assertIn(token, smoke, token)

    def test_shared_review_demo_uses_disposable_data(self):
        script = ROOT / 'examples/shared_review.py'
        self.assertTrue(script.is_file(), 'missing shared review demo')
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run(PY + [str(script)], capture_output=True, cwd=tmp, timeout=30)
            self.assertEqual((p.returncode, p.stderr, list(Path(tmp).iterdir())), (0, b'', []))
            self.assertEqual(p.stdout.decode('ascii').splitlines(), [
                'No grant: incomplete, 0 shared files inspected',
                'Quoted warning: review',
                'Direct instruction: urgent',
                'Package unchanged, 1 dependency change, new version required',
            ])

    def test_review_of_the_distribution_keeps_its_detector_literal_visible(self):
        # Also stage a synthetic combined bundle: detector strings must never be exempted.
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            combined = Path(tmp).resolve() / 'distribution'
            shutil.copytree(SKILL, combined)
            (combined / 'scripts').mkdir()
            shutil.copyfile(SCRIPTS / 'bundle.py', combined / 'scripts/bundle.py')
            run = subprocess.run(PY + [str(SCRIPTS / 'bundle.py'), '--root', str(combined), '--json'],
                                 timeout=25, capture_output=True)
        report = json.loads(run.stdout)
        self.assertEqual((run.returncode, report['complete'], report['gaps']), (1, True, []))
        row, = report['skills']
        self.assertTrue(row['dependencies'])
        self.assertTrue(all(item['state'] == 'local' for item in row['dependencies']))
        self.assertEqual([(f['context'], f['level']) for f in row['findings']
                          if f['file'] == 'scripts/bundle.py' and f['rule'] == 'prompt_override'],
                         [('pattern_literal', 'review')])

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
        for ref in ('skillveer.pyz', 'engine/skillveer.py', 'references/events.md', 'references/review.md'):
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

    def test_release_metadata_and_examples_track_policy_compatibility(self):
        self.assertIn('version: "0.4.0"', (SKILL / 'SKILL.md').read_text(encoding='utf-8'))
        self.assertEqual(json.loads((ROOT / 'examples/review.json').read_bytes())['version'], 1)
        sample = ROOT / 'examples/web-v2.json'
        self.assertTrue(sample.is_file())
        self.assertEqual(json.loads(sample.read_bytes())['version'], 2)
        output = subprocess.run(PY + [str(SCRIPTS / 'skillveer.py'), 'watch', '--json',
                                '--policy', str(sample), '--events', str(ROOT / 'examples/web-v2.jsonl')],
                                timeout=15, capture_output=True)
        self.assertEqual(output.returncode, 1, output.stderr)
        events = [json.loads(line) for line in output.stdout.splitlines()]
        self.assertEqual([events[i]['reason'] for i in (1, 3)], ['within_agreement', 'sensitive_path'])
        self.assertEqual(events[-1], dict(verdict='summary', matches=1, alerts=1, gaps=0))
        for doc in ('README.md', 'README.ar.md'):
            text = (ROOT / doc).read_text(encoding='utf-8')
            for token in ('/releases/tag/v0.4.0)', 'SkillVeer-0.4.0-kit.zip', 'doctor', 'web-v2.jsonl', 'sensitive_path', '--profile flutter'):
                self.assertIn(token, text)

    def test_container_creates_traversable_directories_before_copy(self):
        # Numeric file modes must not create non-searchable destination directories.
        recipe = (ROOT / 'Dockerfile').read_text(encoding='utf-8').splitlines()
        directories = set()
        current = None
        for line in recipe:
            if line.startswith('WORKDIR '):
                current = line.split()[1]
                directories.add(current)
            elif line.startswith('COPY '):
                self.assertEqual(current, '/opt/skillveer')
                if line.endswith(' ./examples/'):
                    self.assertIn('/opt/skillveer/examples', directories)
        self.assertEqual(current, '/opt/skillveer')

    def test_container_inputs_are_readable_even_from_a_private_checkout(self):
        # A local build can inherit mode 0600. Root owns the copies, not the CLI user.
        recipe = (ROOT / 'Dockerfile').read_text(encoding='utf-8').splitlines()
        self.assertEqual([s for s in recipe if s.startswith('USER ')], ['USER 65532:65532'])
        copies = [line.split() for line in recipe if line.startswith('COPY ')]
        self.assertTrue(copies)
        sources = []
        for row in copies:
            self.assertEqual(row[1], '--chmod=0644', 'do not inherit private source modes')
            for name in row[2:-1]:
                self.assertTrue((ROOT / name).is_file())
                self.assertEqual(row[-1], './examples/' if name.startswith('examples/') else './')
                sources.append(name)
        self.assertCountEqual(sources, [
            'LICENSE', 'engine/skillveer.py', 'engine/bundle.py', 'engine/sv_doctor.py',
            'engine/sv_hooks.py', 'engine/sv_codex.py', 'engine/sv_passport.py', 'examples/review.json', 'examples/match.jsonl',
            'examples/web-v2.json', 'examples/web-v2.jsonl',
        ])

    def test_ci_matrix_and_container_limit_their_inputs(self):
        workflow = (ROOT / '.github/workflows/verify.yml').read_text(encoding='utf-8')
        for item in ('ubuntu-24.04-arm', 'ubuntu-24.04', 'macos-latest', 'windows-latest',
                     '3.9', '3.13', '3.14', 'tools/smoke.py', 'tools/build.py', 'docker run',
                     '--read-only', '--network=none', 'persist-credentials: false'):
            self.assertIn(item, workflow)
        self.assertNotIn('pull_request_target', workflow)
        self.assertNotIn('secrets.', workflow)
        actions = re.findall(r'uses: (\S+)', workflow)
        self.assertTrue(actions)
        self.assertTrue(all(re.fullmatch(r'actions/[a-z-]+@[0-9a-f]{40}', a) for a in actions))
        recipe = (ROOT / 'Dockerfile').read_text(encoding='utf-8')
        self.assertRegex(recipe, r'^FROM python:3\.14-slim@sha256:[0-9a-f]{64}\n')
        self.assertIn('USER 65532:65532', recipe)
        self.assertNotIn('COPY . ', recipe)
        self.assertTrue((ROOT / '.dockerignore').read_text(encoding='utf-8').startswith('**\n'))
