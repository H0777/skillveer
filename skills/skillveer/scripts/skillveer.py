"""SkillVeer. Compare normalized tool requests with owner-supplied agreements."""
import argparse
from hashlib import sha256
import json
import re
import sys
import unicodedata
from contextlib import nullcontext

READ = {'read_file', 'search_files'}
WRITE = {'write_file', 'patch'}
TOOLS = READ | WRITE | {'clarify', 'list_skills', 'describe_tool', 'todo_list'}
DISPLAY = TOOLS | {'terminal', 'execute_code', 'browser', 'network', 'delegate'}


def path_ok(value):
    """Portable project-relative names, not a filesystem or symlink check."""
    if not isinstance(value, str) or not 0 < len(value) <= 1024:
        return False
    if not value.isprintable() or unicodedata.normalize('NFC', value) != value:
        return False
    for part in value.split('/'):
        if not part or part.endswith('.') or part != part.strip() or len(part) > 255:
            return False
        if any(c in part for c in '\\:*?"<>|[]{}$`'):
            return False
        if re.fullmatch(r'(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])',
                        part.partition('.')[0].rstrip().upper()):
            return False
    return True


def inside(path, roots):
    return path_ok(path) and any(path == r or path.startswith(r + '/') for r in roots)


def require(condition):
    if not condition:
        raise ValueError('invalid input')


def unique_fields(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def decode(data):
    obj = json.loads(data.decode('utf-8'), object_pairs_hook=unique_fields)
    require(type(obj) is dict)
    return obj


def digest(value):
    return isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value) is not None


def strings(values, limit):
    require(isinstance(values, list) and len(values) <= limit)
    require(all(isinstance(v, str) for v in values) and len(values) == len(set(values)))
    return set(values)


def contracts(policy):
    require(set(policy) == {'version', 'contracts'})
    require(type(policy['version']) is int and policy['version'] == 1)
    entries = policy['contracts']
    require(isinstance(entries, list) and 1 <= len(entries) <= 128)
    rules, labels = {}, set()
    for rule in entries:
        require(isinstance(rule, dict) and set(rule) == {
            'label', 'approved', 'location', 'sha256', 'allow', 'read', 'write',
            'read_before_write', 'sequence'})
        label = rule['label']
        require(isinstance(label, str) and re.fullmatch('[a-z][a-z0-9-]{0,30}', label))
        require(digest(rule['location']) and digest(rule['sha256']))
        require(rule['location'] not in rules and label not in labels)
        require(type(rule['approved']) is bool and type(rule['read_before_write']) is bool)
        allowed = strings(rule['allow'], len(TOOLS))
        require(allowed and allowed <= TOOLS)
        reads, writes = strings(rule['read'], 16), strings(rule['write'], 16)
        require(all(map(path_ok, reads | writes)))
        require(bool(allowed & READ) == bool(reads) and bool(allowed & WRITE) == bool(writes))
        order = rule['sequence']
        require(strings(order, 8) <= allowed and len(order) != 1)
        if rule['read_before_write']:
            require('read_file' in allowed and writes and all(inside(w, reads) for w in writes))
            if 'read_file' in order:
                require(not WRITE.intersection(order[:order.index('read_file')]))
        labels.add(label)
        rules[rule['location']] = rule
    return rules


def token(value):
    return isinstance(value, str) and re.fullmatch('[A-Za-z0-9_.:-]{1,80}', value)


def validate(row):
    kind = row.get('event')
    require(token(row.get('run')))
    base = {'event', 'run'}
    if kind == 'end':
        require(set(row) == base)
    elif kind == 'load':
        require(set(row) == base | {'location', 'sha256'})
        require(digest(row['location']) and digest(row['sha256']))
    elif kind == 'request':
        require(token(row.get('tool')) and token(row.get('call')))
        require(set(row) <= base | {'tool', 'call', 'path', 'revision'})
        if 'path' in row:
            require(isinstance(row['path'], str) and row['tool'] in READ | WRITE)
        if 'revision' in row:
            require(digest(row['revision']) and row['tool'] in WRITE | {'read_file'})
    elif kind == 'result':
        require(set(row) <= base | {'call', 'outcome', 'complete'} and token(row.get('call')))
        require(row.get('outcome') in ('ok', 'blocked', 'cancelled', 'error', 'timed_out', 'undelivered'))
        require('complete' not in row or type(row['complete']) is bool)
    else:
        raise ValueError('unsupported event')


class Run:
    def __init__(self, rule):
        self.rule = rule
        self.pending = {}
        self.step = 0
        self.seen = set()
        self.reads = {}
        self.reading = {}

    def consume(self, target, revision):
        # Even a failed write request consumes proof; older reads finishing late
        # must not credit the new revision. Keep only hashes, never filenames.
        if target is None:
            self.reads.clear()
            self.reading.clear()
            return False
        for call, (path_id, _) in list(self.reading.items()):
            if path_id == target:
                del self.reading[call]
        return self.reads.pop(target, None) == revision and revision is not None

    def request(self, row, line):
        tool = row['tool']
        require(row['call'] not in self.seen and len(self.pending) < 128)
        self.seen.add(row['call'])
        revision = row.get('revision')
        path = row.get('path')
        prior = self.rule['read_before_write']
        target = sha256(path.encode('utf-8')).digest() if prior and path_ok(path) else None
        if prior and tool in WRITE:
            seen = self.consume(target, revision)
        elif prior and tool not in TOOLS:
            self.consume(None, None)
        order = self.rule['sequence']
        pos = order.index(tool) if tool in order else -1
        if tool not in self.rule['allow']:
            reason = 'read_only' if tool in WRITE and not self.rule['write'] else 'tool_not_allowed'
        elif tool in READ | WRITE and not inside(row.get('path'),
                self.rule['read' if tool in READ else 'write']):
            reason = 'outside_scope'
        elif prior and tool in WRITE and not seen:
            reason = 'read_required'
        elif pos > self.step:
            reason = 'expected_' + order[self.step]
        else:
            reason = 'within_agreement'
        verdict = 'match' if reason == 'within_agreement' else 'alert'
        if prior and tool == 'read_file' and verdict == 'match' and revision:
            self.reading[row['call']] = (target, revision)
        self.pending[row['call']] = (tool, pos if verdict == 'match' else -1, line)
        return verdict, reason, tool, None

    def result(self, row):
        require(row['call'] in self.pending)
        tool, pos, start = self.pending.pop(row['call'])
        require('complete' not in row or tool == 'read_file')
        read = self.reading.pop(row['call'], None)
        if row['outcome'] == 'ok':
            if pos == self.step:
                self.step += 1
            if read and row.get('complete') is True:
                self.reads[read[0]] = read[1]
        return 'result', row['outcome'], tool, start


class Monitor:
    def __init__(self, policy, emit):
        self.rules = contracts(policy)
        self.runs = {}
        self.seen = set()
        self.emit = emit
        self.counts = dict(matches=0, alerts=0, gaps=0)
        self.line = 0

    def report(self, verdict, reason, rule=None, tool=None, request_line=None):
        record = dict(verdict=verdict, line=self.line, reason=reason)
        if request_line is not None:
            record['request_line'] = request_line
        if rule:
            record['skill'] = rule['label']
        if tool:
            record['tool'] = tool if tool in DISPLAY else 'other_tool'
        key = {'match': 'matches', 'gap': 'gaps', 'alert': 'alerts'}.get(verdict)
        if key:
            self.counts[key] += 1
        self.emit(record)

    def feed(self, row):
        validate(row)
        kind, key = row['event'], row['run']
        if kind == 'load':
            require(key not in self.seen and len(self.runs) < 128)
            self.seen.add(key)
            rule = self.rules.get(row['location'])
            if rule is None or rule['approved'] is not True or rule['sha256'] != row['sha256']:
                reason = 'no_agreement' if rule is None else (
                    'not_approved' if rule['approved'] is not True else 'version_changed')
                self.runs[key] = None
                self.report('gap', reason, rule)
                return
            self.runs[key] = Run(rule)
            self.report('load', 'observed', rule)
            return
        require(key in self.runs)
        run = self.runs[key]
        if run is None:
            if kind == 'end':
                del self.runs[key]
            self.report('gap', 'unbound_run')
            return
        if kind == 'end':
            del self.runs[key]
            if run.pending:
                self.report('gap', 'missing_result', run.rule)
            if run.step < len(run.rule['sequence']):
                self.report('gap', 'incomplete_sequence', run.rule)
            if not run.seen:
                self.report('gap', 'no_requests', run.rule)
            self.report('end', 'closed', run.rule)
            return
        result = run.request(row, self.line) if kind == 'request' else run.result(row)
        verdict, reason, tool, start = result
        self.report(verdict, reason, run.rule, tool, start)

    def watch(self, stream):
        size = 0
        try:
            while True:
                data = stream.readline(8193)
                if not data:
                    break
                self.line += 1
                size += len(data)
                require(len(data) <= 8192 and size <= 16 * 1024 * 1024 and self.line <= 65536)
                self.feed(decode(data))
        except (ValueError, RecursionError, OSError):
            # Do not reuse potentially stale evidence after a lost/malformed event.
            self.report('gap', 'invalid_stream')
        else:
            if not self.line:
                self.report('gap', 'empty_stream')
            if self.runs:
                self.report('gap', 'missing_end')
        self.emit(dict(verdict='summary', **self.counts))
        return 3 if self.counts['gaps'] else int(bool(self.counts['alerts']))


def draft():
    """Copy one candidate identity from stdin. Never grant authority on first use."""
    try:
        data = sys.stdin.buffer.read(16 * 1024 * 1024 + 1)
        require(len(data) <= 16 * 1024 * 1024)
        report = decode(data)
        require(report.get('version') == '0.1.0' and report.get('complete') is True)
        require(report.get('gaps') == [] and type(report.get('exit')) is int and report['exit'] in (0, 1))
        skills = report.get('skills')
        require(isinstance(skills, list) and len(skills) == 1 and isinstance(skills[0], dict))
        rule = dict(label='review', approved=False, location=skills[0].get('id'),
                    sha256=skills[0].get('sha256'), allow=['read_file', 'search_files'],
                    read=['src'], write=[], sequence=[], read_before_write=False)
        policy = dict(version=1, contracts=[rule])
        contracts(policy)
    except (OSError, ValueError, RecursionError):
        print('Expected a complete, single-skill SkillVeer scan on stdin.', file=sys.stderr)
        return 3
    print(json.dumps(policy, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('draft', help='turn a single-skill JSON scan on stdin into an unapproved draft')
    watch = commands.add_parser('watch', allow_abbrev=False, help='check normalized events against a policy')
    watch.add_argument('--policy', required=True, help='owner-controlled JSON file')
    watch.add_argument('--events', default='-', help='JSON Lines input (default: stdin)')
    watch.add_argument('--json', action='store_true', help='emit one JSON object per observation')
    args = parser.parse_args()
    if args.command == 'draft':
        return draft()

    def emit(record):
        if args.json:
            line = json.dumps(record, ensure_ascii=True)
        elif record['verdict'] == 'summary':
            line = 'SUMMARY  matches={matches} alerts={alerts} gaps={gaps}'.format(**record)
        else:
            fields = [record['verdict'].upper(), record.get('skill'), record.get('tool'), record['reason']]
            line = f"{record['line']:02}  " + '  '.join(filter(None, fields))
        print(line, flush=True)

    try:
        with open(args.policy, 'rb') as source:
            data = source.read(262145)
        require(len(data) <= 262144)
        monitor = Monitor(decode(data), emit)
    except (OSError, ValueError, RecursionError):
        emit(dict(verdict='gap', line=0, reason='invalid_policy'))
        emit(dict(verdict='summary', matches=0, alerts=0, gaps=1))
        return 3
    try:
        stream = nullcontext(sys.stdin.buffer) if args.events == '-' else open(args.events, 'rb')
    except OSError:
        emit(dict(verdict='gap', line=0, reason='unreadable_events'))
        emit(dict(verdict='summary', matches=0, alerts=0, gaps=1))
        return 3
    with stream as events:
        return monitor.watch(events)


if __name__ == '__main__':
    sys.exit(main())