"""Keep the two static landing pages aligned with the shipped examples."""
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qs, urljoin, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'docs'
BASE = 'https://h0777.github.io/skillveer/'
REPO = 'https://github.com/H0777/skillveer/'
PAGES = {'en': BASE, 'ar': BASE + 'ar/'}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.source = path.read_text(encoding='utf-8')
        self.feed(self.source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class Site(unittest.TestCase):
    def test_published_paths_and_language_links(self):
        sitemap = ElementTree.parse(SITE / 'sitemap.xml')
        self.assertEqual({loc.text for loc in sitemap.findall('.//{*}loc')},
                         set(PAGES.values()) | {url + 'passport/' for url in PAGES.values()})
        for lang, url in PAGES.items():
            with self.subTest(lang=lang):
                page = Page(SITE / url[len(BASE):] / 'index.html')
                self.assertIn(('html', {'lang': lang, 'dir': 'rtl' if lang == 'ar' else 'ltr'}), page.tags)
                links = [a for tag, a in page.tags if tag == 'link']
                self.assertIn({'rel': 'canonical', 'href': url}, links)
                self.assertEqual({a['hreflang']: a['href'] for a in links if a['rel'] == 'alternate'},
                                 {**PAGES, 'x-default': BASE})
                meta = {a.get('property', a.get('name')): a.get('content')
                        for tag, a in page.tags if tag == 'meta'}
                self.assertEqual(meta['og:url'], url)
                self.assertEqual(meta['og:image'], BASE + 'assets/social.png')
                self.assertEqual(meta['twitter:image'], meta['og:image'])
                data = json.loads(page.source.split('<script type="application/ld+json">')[1].split('</script>')[0])
                self.assertEqual((data['url'], data['inLanguage']), (url, lang))
                version = data['version']
                kit = f'releases/download/v{version}/SkillVeer-{version}-kit.zip'
                anchors = [a.get('href') for tag, a in page.tags if tag == 'a']
                self.assertIn(REPO + kit, anchors)
                self.assertIn(REPO + 'discussions/2', anchors)
                shares = {'https://x.com/intent/tweet', 'https://www.linkedin.com/sharing/share-offsite/'}
                for endpoint in shares:
                    share, = [link for link in anchors if link.startswith(endpoint + '?')]
                    params = parse_qs(urlsplit(share).query)
                    self.assertEqual(params['url'], [url + '#demo'])
                    if endpoint.startswith('https://x.com/'):
                        self.assertTrue(params.get('text'))
                ids = [a['id'] for tag, a in page.tags if 'id' in a]
                self.assertEqual(len(ids), len(set(ids)))
                for tag, attrs in page.tags:
                    ref = attrs.get('href') or attrs.get('src')
                    if not ref:
                        continue
                    if ref.startswith('#'):
                        self.assertIn(ref[1:], ids)
                        continue
                    full = urljoin(url, ref)
                    if tag == 'a' and full.partition('?')[0] in shares:
                        self.assertIn('noreferrer', attrs['rel'].split())
                    elif full.startswith(REPO + 'blob/main/'):
                        self.assertTrue((ROOT / full.split('/blob/main/')[1]).is_file(), full)
                    elif tag != 'a' or (full != REPO.rstrip('/') and not full.startswith(REPO)):
                        self.assertTrue(full.startswith(BASE), full)
                        local = SITE / full[len(BASE):]
                        self.assertTrue((local / 'index.html' if local.is_dir() else local).is_file(), full)

    def test_install_and_live_guides_are_published_together(self):
        script = (SITE / 'assets/site.js').read_text(encoding='utf-8')
        wheel = re.search(r'https://github.com/H0777/skillveer/releases/download/v0\.4\.0/'
                          r'skillveer-0\.4\.0-py3-none-any\.whl#sha256=[0-9a-f]{64}', script)
        self.assertIsNotNone(wheel)
        for url in PAGES.values():
            page = Page(SITE / url[len(BASE):] / 'index.html')
            tasks = [a['data-task'] for tag, a in page.tags if tag == 'button' and 'data-task' in a]
            self.assertCountEqual(tasks, ['install', 'demo', 'passport', 'replay', 'scan', 'claude', 'gemini', 'codex'])
            self.assertIn(wheel.group(), page.source)
            self.assertIn(REPO + 'blob/main/docs/live.md', page.source)
        for file in ('README.md', 'README.ar.md', 'docs/install.md'):
            self.assertIn(wheel.group(), (ROOT / file).read_text(encoding='utf8'))

    def test_harness_options_link_to_evidence_in_both_languages(self):
        targets = ('Claude Code', 'Cursor', 'Gemini CLI', 'GitHub Copilot',
                   'Codex', 'OpenCode', 'Cline', 'Grok')
        for lang, url in PAGES.items():
            with self.subTest(lang=lang):
                page = Page(SITE / url[len(BASE):] / 'index.html')
                self.assertIn('href="#harnesses"', page.source)
                section = page.source.split('<section id="harnesses"', 1)[1].split('</section>', 1)[0]
                self.assertCountEqual(re.findall(r'<li>(.*?)</li>', section), targets)
                for guide in ('docs/install.md', 'docs/compatibility.md', 'examples/host.py'):
                    self.assertIn(REPO + 'blob/main/' + guide, section)
                for command in ('scan', 'watch', 'adapt'):
                    self.assertIn('<code>' + command + '</code>', section)

    def test_browser_examples_match_engine(self):
        script = (SITE / 'assets/site.js').read_text(encoding='utf-8')
        trace = (ROOT / 'examples/match.jsonl').read_text(encoding='utf-8')
        drift = (ROOT / 'examples/drift.jsonl').read_text(encoding='utf-8')
        for key, tool, path, verdict in [('read', 'read_file', 'src/main.py', 'match'),
                                         ('write', 'write_file', 'src/main.py', 'alert'),
                                         ('env', 'read_file', '.env', 'alert')]:
            with self.subTest(case=key):
                sample = drift if key == 'write' else trace.replace('src/main.py', path)
                run = subprocess.run([sys.executable, '-ISB', 'engine/skillveer.py', 'watch',
                                      '--policy', 'examples/review.json', '--json'],
                                     cwd=ROOT, input=sample, text=True, capture_output=True, timeout=15)
                self.assertEqual(run.returncode, int(verdict == 'alert'), run.stderr)
                events = [json.loads(line) for line in run.stdout.splitlines()]
                self.assertEqual(events[-1]['gaps'], 0)
                result, = [e for e in events if e['verdict'] == verdict and e['tool'] == tool]
                self.assertIn(f"{key}: ['{tool} {path}', '{result['reason']}'", script)
                for url in PAGES.values():
                    page = Page(SITE / url[len(BASE):] / 'index.html')
                    self.assertIn(key, [a.get('data-case') for tag, a in page.tags if tag == 'button'])

    def test_passport_pages_match_the_distributed_demo(self):
        raw = subprocess.check_output([sys.executable, '-ISB', 'engine/skillveer.py', 'demo', '--json'],
                                      cwd=ROOT, timeout=15)
        result = json.loads(raw)
        # The page reproduces a Windows run. Actual file modes depend on the OS and umask.
        fixture = b'Only review source files.'

        def fingerprint(mode):
            package = b'SKILL.md\0' + str(mode).encode('ascii') + b'\0' + sha256(fixture).digest()
            return sha256(package).hexdigest()

        with TemporaryDirectory() as scratch:
            marker = Path(scratch) / 'SKILL.md'
            marker.write_bytes(fixture)
            self.assertEqual(result['identity']['package_sha256'], fingerprint(marker.stat().st_mode & 0o777))
        self.assertEqual(result['violations'], {'read_only': 1})
        self.assertEqual(result['violation_outcomes'], {'ok': 1})
        self.assertEqual(result['observations'], {'alerts': 1, 'matches': 1, 'gaps': 0})
        for lang, home in PAGES.items():
            url = home + 'passport/'
            with self.subTest(lang=lang):
                page = Page(SITE / url[len(BASE):] / 'index.html')
                self.assertIn('href="passport/"', Page(SITE / home[len(BASE):] / 'index.html').source)
                self.assertIn('Windows · ' + fingerprint(0o666)[:12], page.source)
                for token in (result['risk'], result['version'], 'read_only', 'write_file', 'src/sample.py'):
                    self.assertIn(token, page.source)
                links = [a for tag, a in page.tags if tag == 'link']
                self.assertIn({'rel': 'canonical', 'href': url}, links)
                self.assertEqual({a['hreflang']: a['href'] for a in links if a['rel'] == 'alternate'},
                                 {k: v + 'passport/' for k, v in PAGES.items()})
                metadata = {a.get('property'): a.get('content') for tag, a in page.tags if tag == 'meta'}
                self.assertEqual(metadata['og:url'], url)
                image = metadata['og:image']
                self.assertTrue(image.startswith(BASE + 'assets/'))
                self.assertEqual(struct.unpack('>II', (SITE / image[len(BASE):]).read_bytes()[16:24]),
                                 (1280, 640))
                for tag, attrs in page.tags:
                    if tag in ('img', 'script') or attrs.get('rel') == 'stylesheet':
                        local = urljoin(url, attrs.get('src') or attrs['href'])
                        self.assertTrue(local.startswith(BASE) and (SITE / local[len(BASE):]).is_file())
                    if tag == 'a' and 'noreferrer' in attrs.get('rel', ''):
                        self.assertEqual(parse_qs(urlsplit(attrs['href']).query)['url'], [url])

    def test_media_and_local_fonts(self):
        assets = SITE / 'assets'
        png = (assets / 'social.png').read_bytes()
        self.assertTrue(png.startswith(b'\x89PNG\r\n\x1a\n'))
        self.assertEqual(struct.unpack('>II', png[16:24]), (1280, 640))
        self.assertLess(len(png), 1_000_000)
        self.assertTrue((assets / 'codex.gif').read_bytes().startswith(b'GIF89a'))
        for doc in ('README.md', 'README.ar.md'):
            text = (ROOT / doc).read_text(encoding='utf-8')
            for image in ('banner.png', 'codex.gif'):
                self.assertTrue((assets / image).is_file())
                self.assertIn('docs/assets/' + image, text)
        css = (assets / 'site.css').read_text(encoding='utf-8')
        for name in re.findall(r'url\(([^)]+\.woff2)\)', css):
            self.assertTrue((assets / name).is_file(), name)
