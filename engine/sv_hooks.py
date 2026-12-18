"""Translate sanitized observations, not raw hook payloads. No host access."""
from hashlib import sha256
import re
import unicodedata

_FAILURES = ('error', 'blocked', 'cancelled', 'timed_out', 'undelivered')
_ROUTE = re.compile(r'(?:\[(?:\.\.\.)?\w[\w-]*\]|\[\[\.\.\.\w[\w-]*\]\])(?:\.[\w-]+)*')
_HOSTS = {
    'claude': ('PreToolUse', {'PostToolUse': ('ok',), 'PostToolUseFailure': _FAILURES},
               {'Read': 'read_file', 'Write': 'write_file', 'Edit': 'patch'}),
    'gemini': ('BeforeTool', {'AfterTool': ('ok',) + _FAILURES},
               {'read_file': 'read_file', 'write_file': 'write_file', 'replace': 'patch'}),
}


def _require(condition):
    if not condition:
        raise ValueError('invalid hook observation')


def _token(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,80}', value)


def _check_path(path):
    # Accept portable v2 syntax; only the monitor decides policy version and scope.
    _require(isinstance(path, str) and 0 < len(path) <= 1024 and not path.startswith('~'))
    _require(path.isprintable() and unicodedata.normalize('NFC', path) == path)
    for part in path.split('/'):
        _require(0 < len(part) <= 255 and part == part.strip() and not part.endswith('.'))
        if _ROUTE.fullmatch(part):
            continue
        _require(not any(c in part for c in '\\:*?"<>|[]{}$`'))
        _require(not re.fullmatch(r'(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])',
                                  part.partition('.')[0].rstrip().upper()))


class Translator:
    """Use one instance per stream, before the monitor's normal validation."""

    def __init__(self, host):
        _require(isinstance(host, str) and host in _HOSTS)
        self.before, self.after, self.tools = _HOSTS[host]
        self.pending = {}
        self.seen = set()

    def _claim(self, run, call=None):
        key = (run, call)
        _require(key not in self.seen and len(self.seen) < 65536)
        self.seen.add(key)

    def __call__(self, record):
        _require(type(record) is dict and _token(record.get('run')))
        run, event = record['run'], record.get('event')
        if event == 'load':
            _require(record.keys() == {'event', 'run', 'location', 'sha256'})
            for field in ('location', 'sha256'):
                value = record[field]
                _require(isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value))
            _require(len(self.pending) < 128)
            self._claim(run)
            self.pending[run] = {}
            return record
        _require(run in self.pending)
        if event == 'end':
            _require(record.keys() == {'event', 'run'})
            del self.pending[run]
            return record

        call, hook = record.get('call'), record.get('hook')
        _require(_token(call) and type(hook) is dict)
        _require(hook.keys() == {'hook_event_name', 'tool_name', 'tool_input'})
        phase, name, args = hook['hook_event_name'], hook['tool_name'], hook['tool_input']
        _require(_token(name) and type(args) is dict)
        tool = self.tools.get(name)
        if tool is None:
            _require(not args)
        else:
            _require(args.keys() == {'file_path'})
            _check_path(args['file_path'])

        # Pair on the original name (even for unsupported tools). Keep no raw paths.
        fingerprint = sha256((name + '\0' + args.get('file_path', '')).encode('utf-8')).digest()
        pending = self.pending[run]
        if phase == self.before:
            _require(record.keys() == {'run', 'call', 'hook'})
            _require(len(pending) < 128)
            self._claim(run, call)
            pending[call] = fingerprint
            request = dict(event='request', run=run, call=call, tool=tool or 'other_tool')
            if tool is not None:
                request['path'] = args['file_path']
            return request
        _require(record.keys() == {'run', 'call', 'hook', 'outcome'})
        _require(isinstance(phase, str) and record['outcome'] in self.after.get(phase, ()))
        _require(pending.get(call) == fingerprint)
        del pending[call]
        return dict(event='result', run=run, call=call, outcome=record['outcome'])
