"""Local evidence for one scanned skill. No self-approval or automatic capture."""
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def local_input(scanner, path, limit):
    if scanner.unsafe_scope(path):
        raise ValueError
    with scanner.folder(path.parent) as folder:
        return scanner.bounded_read(folder, path.name, scanner.meta(folder, path.name), limit)


def inspect_policy(result, row, policy, core):
    rules = core.contracts(policy)
    rule = rules.get(row['id'])
    if rule is None:
        state = 'location_changed'
    elif not rule['approved']:
        state = 'unapproved'
    elif rule['sha256'] != row['sha256']:
        state = 'version_changed'
    else:
        # Expose only the matched rule's reviewed, relative scopes.
        result['policy'] = {k: rule[k] for k in ('allow', 'read', 'write', 'sequence', 'read_before_write')}
        result['policy']['state'] = 'approved'
        return dict(version=policy['version'], contracts=[rule])
    result['policy']['state'] = state
    result['gaps'].append(state)


def observe(result, policy, stream, core):
    reasons = Counter()
    tools = Counter()
    requests, outcomes = set(), Counter()

    def emit(event):
        kind = event['verdict']
        if kind in ('alert', 'match'):
            tools[event['tool']] += 1
        if kind == 'alert':
            reasons[event['reason']] += 1
            requests.add(event['line'])
        if kind == 'result' and event.get('request_line') in requests:
            requests.remove(event['request_line'])
            outcomes[event['reason']] += 1
        if kind == 'gap' and event['reason'] not in result['gaps']:
            result['gaps'].append(event['reason'])
        if kind == 'summary':
            result['observations'] = {k: event[k] for k in ('matches', 'alerts', 'gaps')}

    # Restrict attribution to the current location and effective version.
    status = core.Monitor(policy, emit).watch(stream)
    result['coverage']['behavior'] = 'incomplete' if status == 3 else 'reported_trace'
    result['violations'] = dict(reasons)
    result['observed_tools'] = dict(tools)
    if requests:
        outcomes['unreported'] = len(requests)
    result['violation_outcomes'] = dict(outcomes)


def collect(args, scanner, core, result):
    audit = scanner.Audit()
    for path in args.shared_file:
        audit.authorize(path)
    scan = audit.scan([args.root])
    if len(scan['skills']) != 1 or scan['skills'][0]['id'] != scanner.ident(args.root):
        result['gaps'].append('need_one_skill_root')
        return
    row = scan['skills'][0]
    result.update(files=row['files'], findings=row['findings'], omitted=row.get('omitted', 0),
                  tool_hints=row.get('tool_hints'), shared_files=scan['summary']['shared_files'])
    result['network']['status'] = 'indicator' if row.get('network_hint') else 'not_observed'
    if not scan['complete'] or not row.get('sha256'):
        result['gaps'].extend(sorted({g['reason'] for g in scan['gaps']}) or ['incomplete_scan'])
        return
    result['coverage']['scan'] = 'complete'
    result['identity'] = {k: row[k] for k in ('id', 'package_sha256', 'sha256')}
    if args.compare:
        try:
            scanner.compare(scan, args.compare)
            result['changes'] = {k: len(v) for k, v in scan['changes'].items()}
        except (ValueError, OSError, KeyError, TypeError, RecursionError, OverflowError):
            result['gaps'].append('invalid_reference_or_scope')
    if not args.policy:
        return
    result['policy']['state'] = 'invalid'
    if args.events:
        result['coverage']['behavior'] = 'incomplete'
    try:
        policy = core.decode(local_input(scanner, args.policy, 262144))
        selected = inspect_policy(result, row, policy, core)
    except (ValueError, OSError, RecursionError, OverflowError):
        result['gaps'].append('invalid_policy')
        return
    if selected and args.events:
        try:
            events = local_input(scanner, args.events, 16 * 1024 * 1024)
        except (ValueError, OSError, OverflowError):
            result['gaps'].append('unreadable_events')
            return
        observe(result, selected, BytesIO(events), core)


def example(args, scanner, core, result):
    # Only this synthetic demo uses a built-in approval for a known fixed fixture.
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        content = b'Only review source files.'
        (root / 'SKILL.md').write_bytes(content)
        args.root, args.policy, args.events, args.compare, args.shared_file = root, None, None, None, []
        collect(args, scanner, core, result)
        if result['gaps'] or (root / 'SKILL.md').read_bytes() != content:
            result['gaps'].append('demo_incomplete')
            return
        ident = result['identity']
        rule = dict(label='sample', location=ident['id'], sha256=ident['sha256'], approved=True,
                    allow=['read_file'], read=['src'], write=[], read_before_write=False, sequence=[])
        policy = inspect_policy(result, ident, dict(version=2, contracts=[rule]), core)
        rows = [dict(event='load', location=rule['location'], sha256=rule['sha256'])]
        for tool in ('read_file', 'write_file'):
            rows.extend([dict(event='request', call=tool, tool=tool, path='src/sample.py'),
                         dict(event='result', call=tool, outcome='ok')])
        rows.append(dict(event='end'))
        events = b''.join(json.dumps(dict(r, run='demo')).encode() + b'\n' for r in rows)
        observe(result, policy, BytesIO(events), core)


ACTIONS = {
    'resolve_gaps': ('Resolve missing evidence before approval.', 'عالج فجوات الأدلة قبل الموافقة.', 'Resuelve las lagunas antes de aprobar.'),
    'review_changes': ('Review the changes and draft a new policy.', 'راجع التغييرات وأنشئ اتفاقًا جديدًا.', 'Revisa los cambios y crea otra política.'),
    'review_requests': ('Check each violation against the host result.', 'قارن كل مخالفة بنتيجة المضيف.', 'Contrasta cada alerta con su resultado.'),
    'review_findings': ('Inspect the listed lines before running the skill.', 'راجع الأسطر المذكورة قبل تشغيل المهارة.', 'Revisa las líneas antes de ejecutar la habilidad.'),
    'review_network': ('Check network references. No transfer has been established.', 'راجع مؤشرات الشبكة. لم يثبت إرسال بيانات.', 'Revisa las referencias de red. No se ha demostrado ninguna transferencia.'),
    'review_permissions': ('Review permissions and supply an approved policy.', 'راجع الصلاحيات وقدّم اتفاقًا معتمدًا.', 'Revisa los permisos y proporciona una política aprobada.'),
    'supply_events': ('Provide trusted events for behavior checks.', 'قدّم أحداثًا موثوقة لمراجعة السلوك.', 'Proporciona eventos fiables para comprobar el comportamiento.'),
    'check_scope': ('Review any activity missing from the trace.', 'تحقق مما لم يغطّه السجل.', 'Revisa la actividad que falta en el registro.'),
}


def finish(result):
    actions = []
    if result['gaps']:
        actions.append('resolve_gaps')
    if any((result['changes'] or {}).values()) or result['policy']['state'] == 'version_changed':
        actions.append('review_changes')
    if result['violations']:
        actions.append('review_requests')
    if result['findings']:
        actions.append('review_findings')
    if result['network']['status'] == 'indicator':
        actions.append('review_network')
    if result['policy']['state'] != 'approved':
        actions.append('review_permissions')
    if result['coverage']['behavior'] != 'reported_trace':
        actions.append('supply_events')
    urgent = any(x['level'] == 'urgent' for x in result['findings']) or result['violations']
    review = result['findings'] or 'review_changes' in actions
    result['risk'] = 'urgent' if urgent else 'unknown' if result['gaps'] else 'review' if review else 'no_match'
    result['actions'] = actions or ['check_scope']
    result['complete'] = not result['gaps']
    result['exit'] = 3 if result['gaps'] else int(bool(urgent or review))
    if result['demo'] and result['complete'] and result['violations'] == {'read_only': 1}:
        result['exit'] = 0


def show(result, lang):
    i = ('en', 'ar', 'es').index(lang)
    def label(en, ar, es):
        return (en, ar, es)[i]
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    print(label('Skill Passport', 'جواز أمان المهارة', 'Pasaporte de habilidad'), result['version'],
          '[DEMO]' if result['demo'] else '')
    levels = {'unknown': ('Unknown', 'غير معروف', 'Desconocido'), 'urgent': ('Urgent', 'عاجل', 'Urgente'),
              'review': ('Review', 'يحتاج مراجعة', 'Revisar'), 'no_match': ('No rule match', 'لا تطابق', 'Sin coincidencias')}
    print(label('Priority', 'أولوية المراجعة', 'Prioridad'), levels[result['risk']][i])
    def listing(values):
        return ', '.join(values) or '—'

    def counts(values):
        return listing(f'{k} × {v}' for k, v in values.items() if v)

    unknown = label('Unknown', 'غير معروف', 'Desconocido')
    none = label('Not supplied', 'غير مرفق', 'No incluido')
    coverage = result['coverage']
    status = {'complete': ('Complete', 'مكتمل', 'Completo'),
              'incomplete': ('Incomplete', 'ناقص', 'Incompleto'),
              'unobserved': ('Unobserved', 'غير مرصود', 'Sin observar'),
              'reported_trace': ('Reported trace only', 'ضمن السجل المرفق فقط', 'Solo el registro aportado')}
    print(label('Scan', 'الفحص', 'Análisis'), status[coverage['scan']][i])
    print(label('Behavior', 'السلوك', 'Actividad'), status[coverage['behavior']][i])
    if result.get('identity'):
        print('SHA-256', result['identity']['sha256'])
        print(label('Files', 'الملفات', 'Archivos'), result['files'], '·',
              label('Shared files', 'الملفات المشتركة', 'Archivos compartidos'), result['shared_files'])
    print(label('Tool hints', 'مؤشرات الأدوات', 'Indicios de herramientas'), listing(result['tool_hints'] or []) if result['tool_hints'] else unknown)
    policy = result['policy']
    print(label('Policy', 'الاتفاق', 'Política'), none if policy['state'] == 'not_supplied' else policy['state'])
    if policy['state'] == 'approved':
        print('  ', label('Tools', 'الأدوات', 'Herramientas'), listing(policy['allow']))
        print('  ', label('Read', 'القراءة', 'Lectura'), listing(policy['read']))
        print('  ', label('Write', 'الكتابة', 'Escritura'), listing(policy['write']))
        if policy['sequence']:
            print('  ', label('Order', 'الترتيب', 'Orden'), ' → '.join(policy['sequence']))
        if policy['read_before_write']:
            print('  ', label('Read before write', 'قراءة قبل الكتابة', 'Leer antes de escribir'))
    hint = result['network']['status'] == 'indicator'
    print(label('Network indicator', 'مؤشر اتصال', 'Indicio de red'),
          label('Present', 'موجود', 'Presente') if hint else label('Not observed', 'لم يُرصد', 'Sin observar'))
    print(label('Changes', 'التغييرات', 'Cambios'), counts(result['changes']) if result['changes'] is not None else unknown)
    for f in result['findings']:
        print(' ', f['level'], f['file'], f['line'], f['rule'], f['context'])
    if result['omitted']:
        print('omitted', result['omitted'])
    print(label('Violations', 'المخالفات', 'Infracciones'), counts(result['violations']) if result['observations'] else unknown)
    if result['observations']:
        print(label('Events', 'الأحداث', 'Eventos'), counts(result['observations']))
        if result['violation_outcomes']:
            print(label('Reported outcomes of violations', 'نتائج المخالفات حسب المضيف', 'Resultados informados'), counts(result['violation_outcomes']))
    if result['demo'] and result['complete']:
        print(label('The simulated write succeeded despite a read-only policy.',
                    'نجحت الكتابة في المثال رغم أن الاتفاق يسمح بالقراءة فقط.',
                    'La escritura simulada tuvo éxito aunque solo se autorizó la lectura.'))
    for gap in result['gaps']:
        print('GAP', gap)
    for action in result['actions']:
        print('-', ACTIONS[action][i])
    print(label('Evidence only. No safety guarantee.', 'ملخص للأدلة ولا يضمن السلامة.', 'Las pruebas no garantizan seguridad.'))


def main(args, scanner, core):
    result = dict(version=core.VERSION, demo=args.command == 'demo', findings=[], omitted=0,
                  coverage=dict(scan='incomplete', behavior='unobserved'), changes=None,
                  policy=dict(state='not_supplied'), network=dict(status='not_observed', transfer='unknown'),
                  observations=None, violations={}, tool_hints=None, gaps=[])
    try:
        if result['demo']:
            example(args, scanner, core, result)
        else:
            collect(args, scanner, core, result)
    except (ValueError, OSError, RecursionError, OverflowError):
        result['gaps'].append('unavailable_input')
    finish(result)
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        show(result, args.lang)
    return result['exit']
