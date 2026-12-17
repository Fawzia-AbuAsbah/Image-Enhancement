"""Read-only independent inventory verification; no restoration calls."""
import csv
from pathlib import Path
from experiments.formal.checkpoint import read_json, json_safe
from experiments.formal.design import fingerprint
from experiments.formal.inputs import file_hash
from .runner import EvaluationStore,identity
from .design import cases,counts
from .inputs import check_tree
from .exports import selection


def csv_rows(path):
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))


def projection(rows):
    from experiments.formal.design import canonical
    fields=list(dict.fromkeys(k for r in rows for k in r))
    rows=[{k:r.get(k) for k in fields} for r in rows]
    return [{k:canonical(v) if isinstance(v,(list,dict)) else '' if v is None else str(v)
             for k,v in json_safe(r).items()} for r in rows]


def verify(catalog,mode='full'):
    catalog.reopen();check_tree(catalog.output)
    path=catalog.output
    if (path/'writer.lock').exists():raise ValueError('Cannot verify a locked run')
    state=read_json(path/'run_manifest.json');planned=cases(catalog.specs,catalog.sources,mode)
    expected_identity=json_safe(identity(catalog,planned,mode))
    if state['identity']!=expected_identity or state['identity_hash']!=fingerprint(expected_identity):
        raise ValueError('Run identity/provenance mismatch')
    if state['status']!='complete' or any('resolved_by_attempt' not in f for f in state['failures']):
        raise ValueError('Run incomplete or unresolved failures')
    guards=[catalog.guard.report()]+[s.get('guard',{}) for s in state['segments']]
    generation=read_json(catalog.path/'generation_manifest.json')
    guards += [s.get('guard',{}) for s in generation.get('preparation_segments',[])]
    if any(g.get('denied_attempts') for g in guards):raise ValueError('Guard violation requires human review')
    expected={c.case_id:c for c in planned};store=EvaluationStore(path,expected_identity,planned)
    payloads={}
    for target in (path/'checkpoints').glob('*.json'):
        bundle=read_json(target);p=bundle['payload'];cid=p['row']['case_id']
        if (cid not in expected or cid in payloads or bundle['sha256']!=fingerprint(p)
            or p['identity_hash']!=state['identity_hash'] or target.name!=store.filename(cid)):
            raise ValueError('Checkpoint corruption/duplication')
        store.validate(p,expected[cid]);payloads[cid]=p
    if set(payloads)!=set(expected):raise ValueError('Missing checkpoints')
    ordered=[payloads[c.case_id] for c in planned]
    rows=[p['row'] for p in ordered];samples=[s for p in ordered for s in p['samples']]
    counts_expected=counts(catalog.specs)
    if (state.get('completed_records')!=counts_expected['records']
        or state.get('timing_samples')!=counts_expected['timing_samples'] or state.get('expected')!=counts_expected):
        raise ValueError('Completion manifest count mismatch')
    if len(samples)!=counts_expected['timing_samples']:raise ValueError('Timing count mismatch')
    raw=[{k:v for k,v in p['row'].items() if k!='case'} for p in ordered]
    if csv_rows(path/'raw_results.csv')!=projection(raw) or csv_rows(path/'runtime_samples.csv')!=projection(samples):
        raise ValueError('CSV/checkpoint projection mismatch')
    selected=selection(rows);artifacts=csv_rows(path/'artifact_manifest.csv');native=[a for a in artifacts if a['role']=='native_stage']
    if len(native)!=2*len(selected) or len(selected)>62 or len(artifacts)!=5*len(selected):
        raise ValueError('Representative inventory mismatch')
    actual_keys={(a['case_id'],a['role'],a.get('stage','')) for a in artifacts}
    required={(cid,role,str(stage) if role=='native_stage' else '') for cid in selected
              for role,stage in [('native_stage',1),('native_stage',2),('page',0),('detail',0),('boundary',0)]}
    if actual_keys!=required or len(actual_keys)!=len(artifacts):raise ValueError('Missing/duplicate artifact keys')
    visual=csv_rows(path/'visual_selection.csv')
    if len(visual)!=len(selected) or {r['case_id'] for r in visual}!=set(selected):
        raise ValueError('Visual selection mismatch')
    exported=read_json(path/'export_summary.json')
    if any(exported.get(k)!=v for k,v in dict(representative_cases=len(selected),native_images=2*len(selected),
        replay_sequence_calls=len(selected),replay_primitive_calls=2*len(selected),quality_records_added=0,timing_samples_added=0).items()):
        raise ValueError('Export count mismatch')
    for a in artifacts:
        target=path/a['path']
        if not target.is_relative_to(path/'representatives') or '..' in Path(a['path']).parts:
            raise ValueError('Unsafe artifact path')
        if file_hash(target)!=a['byte_sha256']:raise ValueError('Artifact byte hash mismatch')
        if a['role']=='native_stage':
            from .inputs import decode
            c=expected[a['case_id']];decode(target,a['byte_sha256'],(c.height,c.width),a['pixel_sha256'])
            if a['stage']=='2' and a['pixel_sha256']!=payloads[a['case_id']]['row']['output_pixel_sha256']:
                raise ValueError('Export/quality output mismatch')
    for filename,value in [('configuration.json',expected_identity['configuration']),('plan.json',expected_identity['plan']),
                           ('authorization.json',catalog.authorization),('input_manifest.json',catalog.variants),
                           ('environment.json',expected_identity['environment'])]:
        if read_json(path/filename)!=value:raise ValueError('Immutable manifest mismatch')
    return dict(status='verified_complete',**counts_expected,representative_cases=len(selected),native_images=len(native),
                frozen_sha256=expected_identity['configuration']['frozen_sha256'],guard=catalog.guard.report(),restoration_calls=0)
