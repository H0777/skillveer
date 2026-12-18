"""A tiny local event producer. Only touches a disposable synthetic workspace."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

MONITOR = Path(__file__).resolve().parents[1] / 'skills/skillveer/scripts/skillveer.py'
SAMPLE = b'Inspect the example file. Do not edit it.\n'
LOCATION = sha256(b'skillveer:demo:embedded-review').hexdigest()


def run(root):
    # This adapter uses an embedded, one-file fixture with a stable logical ID.
    # Its policy is fixed *before* observing the load, never learned from a trace.
    rule = dict(label='review', approved=True, location=LOCATION,
                sha256=sha256(SAMPLE).hexdigest(), allow=['read_file'],
                read=['src'], write=[], sequence=[], read_before_write=False)
    policy = root / 'policy.json'
    policy.write_bytes(json.dumps(dict(version=1, contracts=[rule])).encode())
    marker = root / 'SKILL.md'
    marker.write_bytes(SAMPLE)
    target = root / 'src' / 'demo.txt'
    target.parent.mkdir()
    target.write_bytes(b'before')
    cmd = [sys.executable, '-ISB', str(MONITOR), 'watch', '--policy', str(policy)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as observer:
        def send(event, **fields):
            row = dict(run='demo', event=event, **fields)
            observer.stdin.write(json.dumps(row).encode('ascii') + b'\n')
            observer.stdin.flush()
            answer = observer.stdout.readline().decode('ascii').strip()
            print(answer, flush=True)
            return answer

        try:
            loaded = marker.read_bytes()
            send('load', location=LOCATION, sha256=sha256(loaded).hexdigest())
            send('request', call='a', tool='read_file', path='src/demo.txt')
            before = target.read_bytes()
            send('result', call='a', outcome='ok', complete=True)
            notice = send('request', call='b', tool='write_file', path='src/demo.txt')
            # Only this example host writes. The monitor never issues a permission.
            target.write_bytes(b'after')
            send('result', call='b', outcome='ok')
            send('end')
        finally:
            observer.stdin.close()
        summary = observer.stdout.readline().decode('ascii').strip()
        print(summary)
        if (observer.wait(timeout=10) != 1 or 'ALERT  review  write_file  read_only' not in notice
                or before != b'before' or target.read_bytes() != b'after'
                or summary != 'SUMMARY  matches=1 alerts=1 gaps=0'):
            raise RuntimeError('Unexpected example outcome')
        print('Write verified in temporary workspace.')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as workspace:
        run(Path(workspace))
