"""Explicit, project-local Codex hooks. No daemon, transcript access or permission decisions."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shlex
import sys

EVENTS = ('SessionStart', 'PreToolUse', 'PostToolUse')
TOOLS = {'apply_patch': 'patch', 'Bash': 'terminal', 'update_plan': 'todo_list',
         'request_user_input': 'clarify', 'spawn_agent': 'delegate'}
LIMIT = 1024 * 1024


def field(row, name):
    value = row.get(name)
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise ValueError
    return value


def advisory(row, version, run_type):
    """Evaluate single requests. Codex supplies no skill snapshot or verified read path."""
    phase = field(row, 'hook_event_name')
    session = field(row, 'session_id')
    if phase == 'SessionStart':
        return 'SkillVeer ' + version + ' SessionStart | project alerts only, no blocking'
    if phase not in EVENTS[1:] or 'tool_input' not in row:
        raise ValueError
    name = field(row, 'tool_name')
    if name in TOOLS and not isinstance(row['tool_input'], dict):
        raise ValueError
    if name in ('Bash', 'apply_patch'):
        args = row['tool_input']
        if not isinstance(args.get('command'), str):
            raise ValueError
    identity = [session, field(row, 'turn_id'), field(row, 'tool_use_id'), name]
    tag = sha256(json.dumps(identity).encode('ascii')).hexdigest()[:16]
    tool = TOOLS.get(name, 'other_tool')
    if phase == 'PostToolUse':
        if 'tool_response' not in row:
            raise ValueError
        # A callback is possible even for a failed command. No inferred result.
        verdict, reason = 'response', 'outcome_unverified'
    else:
        # A fixed, stateless request profile. Never synthesize a skill load or owner approval.
        rule = dict(allow=['todo_list', 'clarify'], read=[], write=[],
                    sequence=[], read_before_write=False)
        verdict, reason, _, _ = run_type(rule, 2).request(dict(tool=tool, call=tag), 1)
    return f'SkillVeer {verdict.upper()} {tool} {reason} #{tag}'


def hook(release, version, decode, run_type):
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        if len(raw) > LIMIT or release != version:
            raise ValueError
        message = advisory(decode(raw), version, run_type)
    except (ValueError, RecursionError, OSError):
        message = 'SkillVeer GAP unsupported event, oversized input or release mismatch'
    # Even on malformed input, the hook returns only a user-visible warning.
    print(json.dumps({'systemMessage': message}))
    return 0


def command(version, project):
    if getattr(sys, 'frozen', False):
        raise ValueError
    paths = [Path(sys.executable).resolve(strict=True), Path(sys.argv[0]).resolve(strict=True)]
    for path in paths:
        if not path.is_file() or not str(path).isprintable() or project in path.parents:
            raise ValueError
    if os.name == 'nt':
        # Codex CLI uses PowerShell on the tested Windows host. A quoted
        # executable needs the call operator. Keep both paths literal.
        if any(c in str(p) for p in paths for c in '"%!^&|<>‘’‚‛“”„‟'):
            raise ValueError
        interpreter, engine = ("'" + str(path).replace("'", "''") + "'" for path in paths)
        interpreter = '& ' + interpreter
    else:
        interpreter, engine = (shlex.quote(str(path)) for path in paths)
    return f'{interpreter} -ISB {engine} codex hook --release {version}'


def configuration(version, project=None):
    cmd = command(version, project)
    handler = dict(type='command', command=cmd, timeout=10, statusMessage='SkillVeer project review')
    return dict(hooks={event: [dict(hooks=[handler])] for event in EVENTS})


def manage(action, raw, version, doctor):
    if not Path(raw).is_absolute():
        raise ValueError
    project = doctor.local_path(raw)
    parent = project / '.codex'
    target = parent / 'hooks.json'
    content = (json.dumps(configuration(version, project), indent=2) + '\n').encode('ascii')
    with doctor.directory(project) as root:
        if action == 'install':
            try:
                if doctor.POSIX:
                    os.mkdir('.codex', mode=0o700, dir_fd=root)
                else:
                    parent.mkdir()
            except FileExistsError:
                pass
        try:
            with doctor.directory(parent, root) as folder:
                options = {'dir_fd': folder} if doctor.POSIX else {}
                name = target.name if doctor.POSIX else target
                if action == 'install':
                    try:
                        fd = os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY |
                                     getattr(os, 'O_BINARY', 0), 0o600, **options)
                    except FileExistsError:
                        pass
                    else:
                        with os.fdopen(fd, 'wb') as output:
                            output.write(content)
                        return 'created'
                info = os.stat(name, follow_symlinks=False, **options)
                if not doctor.regular(info) or info.st_nlink != 1 or info.st_size != len(content):
                    return 'conflict'
                flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0)
                if doctor.POSIX:
                    flags |= os.O_NOFOLLOW | os.O_NONBLOCK
                with os.fdopen(os.open(name, flags, **options), 'rb') as src:
                    if not os.path.samestat(info, os.fstat(src.fileno())) or src.read(len(content) + 1) != content:
                        return 'conflict'
                if action == 'remove':
                    if not os.path.samestat(info, os.stat(name, follow_symlinks=False, **options)):
                        return 'conflict'
                    os.unlink(name, **options)
                    return 'removed'
                return 'configured'
        except FileNotFoundError:
            if action != 'install':
                return 'absent'
            raise


def main(args, version, decode, run_type, doctor):
    if args.action == 'hook':
        return hook(args.release, version, decode, run_type)
    try:
        if args.action == 'config':
            print(json.dumps(configuration(version), indent=2))
            return 0
        state = manage(args.action, args.project, version, doctor)
    except (ValueError, OSError, RuntimeError):
        state = 'unavailable'
    print(json.dumps(dict(state=state, trust='unverified')))
    return 3 if state in ('conflict', 'unavailable') else 0
