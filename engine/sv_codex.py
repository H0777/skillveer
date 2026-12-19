"""Project-local Codex, Claude Code and Gemini CLI advisory hooks. No daemon, transcript access or permission decisions."""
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
TARGETS = {'codex': ('.codex', 'hooks.json', EVENTS),
           'claude': ('.claude', 'settings.local.json', EVENTS + ('PostToolUseFailure',)),
           'gemini': ('.gemini', 'settings.json', ('SessionStart', 'BeforeTool', 'AfterTool'))}
NATIVE = {
    'claude': {'Read': 'read', 'Write': 'write', 'Edit': 'patch', 'MultiEdit': 'patch',
               'NotebookEdit': 'patch', 'Bash': 'terminal', 'PowerShell': 'terminal',
               'WebFetch': 'network', 'WebSearch': 'network', 'Agent': 'delegate'},
    'gemini': {'read_file': 'read', 'write_file': 'write', 'replace': 'patch',
               'run_shell_command': 'terminal', 'web_fetch': 'network', 'google_web_search': 'network'},
}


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


def native_advisory(host, row, version, sensitive):
    phase = field(row, 'hook_event_name')
    session = field(row, 'session_id')
    if phase not in TARGETS[host][2]:
        raise ValueError
    if phase == 'SessionStart':
        return f'SkillVeer {version} SessionStart | {host} project alerts only'
    name = field(row, 'tool_name')
    args = row.get('tool_input')
    if not isinstance(args, dict):
        raise ValueError
    # Gemini does not guarantee a tool-use ID. Never manufacture a correlation.
    tag = ''
    if host == 'claude':
        identity = [session, field(row, 'tool_use_id'), name]
        tag = ' #' + sha256(json.dumps(identity).encode('ascii')).hexdigest()[:16]
    tool = NATIVE[host].get(name, 'other_tool')
    if phase == 'PostToolUseFailure':
        if 'error' not in row:
            raise ValueError
        return f'SkillVeer FAILURE {tool} host_reported' + tag
    if phase in ('PostToolUse', 'AfterTool'):
        if 'tool_response' not in row:
            raise ValueError
        return f'SkillVeer RESPONSE {tool} outcome_unverified' + tag
    if tool == 'read':
        path = args.get('file_path', args.get('path'))
        if not isinstance(path, str) or not path.strip():
            raise ValueError
        if not sensitive(path.replace('\\\\', '/')):
            return 'SkillVeer READ file scope_unverified' + tag
        reason = 'sensitive_path'
    elif tool in ('write', 'patch'):
        reason = 'read_only'
    else:
        reason = 'tool_not_allowed'
    return f'SkillVeer ALERT {tool} {reason}' + tag


def hook(args, version, decode, run_type, sensitive):
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        if len(raw) > LIMIT or args.release != version:
            raise ValueError
        row = decode(raw)
        message = (advisory(row, version, run_type) if args.command == 'codex'
                   else native_advisory(args.command, row, version, sensitive))
    except (ValueError, RecursionError, OSError):
        message = 'SkillVeer GAP unsupported event, oversized input or release mismatch'
    # Even on malformed input, the hook returns only a user-visible warning.
    routine = message.startswith(('SkillVeer READ ', 'SkillVeer MATCH ', 'SkillVeer RESPONSE '))
    print(json.dumps({} if args.alerts_only and routine else {'systemMessage': message}))
    return 0


def command(version, project, host, entry, quiet):
    if getattr(sys, 'frozen', False):
        raise ValueError
    paths = [Path(sys.executable).resolve(strict=True), entry.resolve(strict=True)]
    for path in paths:
        if host != 'codex' and any(symbol in str(path) for symbol in ('$', '`', '%')):
            raise ValueError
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
    suffix = ' --alerts-only' if quiet else ''
    return f'{interpreter} -ISB {engine} {host} hook --release {version}' + suffix


def configuration(version, args, entry, project=None):
    host = args.command
    cmd = command(version, project, host, entry, args.alerts_only)
    handler = dict(type='command', command=cmd, timeout=10)
    if host == 'gemini':
        handler.update(name='skillveer', timeout=10000)
    else:
        handler['statusMessage'] = 'SkillVeer project review'
        if host == 'claude' and os.name == 'nt':
            handler['shell'] = 'powershell'
    return dict(hooks={event: [dict(hooks=[handler])] for event in TARGETS[host][2]})


def manage(args, version, doctor, entry):
    raw, action = args.project, args.action
    dirname, filename, _ = TARGETS[args.command]
    if not Path(raw).is_absolute():
        raise ValueError
    project = doctor.local_path(raw)
    parent = project / dirname
    target = parent / filename
    content = (json.dumps(configuration(version, args, entry, project), indent=2) + '\n').encode('ascii')
    with doctor.directory(project) as root:
        if action == 'install':
            try:
                if doctor.POSIX:
                    os.mkdir(dirname, mode=0o700, dir_fd=root)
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


def main(args, version, decode, run_type, doctor, sensitive, entry):
    if args.action == 'hook':
        return hook(args, version, decode, run_type, sensitive)
    try:
        if args.action == 'config':
            print(json.dumps(configuration(version, args, entry), indent=2))
            return 0
        state = manage(args, version, doctor, entry)
    except (ValueError, OSError, RuntimeError):
        state = 'unavailable'
    print(json.dumps(dict(state=state, trust='unverified')))
    return 3 if state in ('conflict', 'unavailable') else 0
