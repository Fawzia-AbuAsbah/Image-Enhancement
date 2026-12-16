"""Read-only transaction/provenance/export verification; no replay or scoring."""
from pathlib import Path
from experiments.formal.checkpoint import read_json
from experiments.formal.design import fingerprint
from experiments.formal.inputs import file_hash
from experiments.analyze_formal_experiment_1 import compare_csv
from experiments.formal.inputs import read_csv
from .design import plan,counts,configuration
from .runner import StageStore,code_hashes,resolved_rows
from .inputs import destination

def verify(catalog,path,mode,require_complete=True):
    path=destination(path,mode); m=read_json(path/'run_manifest.json'); cases=plan(catalog,mode); ident=m['identity']
    if fingerprint(ident)!=m['identity_hash'] or ident['code_sha256']!=code_hashes(): raise ValueError('Run identity/code mismatch')
    if fingerprint(ident['config'])!=fingerprint(configuration()) or ident['plan']!=[c.record() for c in cases] or ident['inputs']!=catalog.manifest(cases):
        raise ValueError('Run configuration/plan/input mismatch')
    if (path/'writer.lock').exists(): raise ValueError('Run has an active/stale writer lock')
    if require_complete and m['status']!='complete': raise ValueError('Run is incomplete')
    store=StageStore(path,ident,cases,resume=True); bundles={}
    for p in (path/'checkpoints').glob('*.json'):
        b=read_json(p); q=b['payload']; cid=q['row']['case_id']
        if cid in bundles or cid not in store.cases or p.name!=store.filename(cid) or q['identity_hash']!=m['identity_hash'] or fingerprint(q)!=b['sha256']:
            raise ValueError('Corrupt/duplicate/unexpected checkpoint')
        store.validate(q,store.cases[cid]); bundles[cid]=q
    if require_complete and set(bundles)!=set(store.cases): raise ValueError('Incomplete expected case keys')
    rows=resolved_rows([bundles[c.case_id]['row'] for c in cases if c.case_id in bundles])
    samples=[s for c in cases if c.case_id in bundles for s in bundles[c.case_id]['samples']]
    compare_csv(read_csv(path/'raw_results.csv'),[{k:v for k,v in r.items() if k!='case'} for r in rows])
    if samples: compare_csv(read_csv(path/'runtime_samples.csv'),samples)
    from experiments.formal.numerics import delta,QUALITY,pixels,number
    env_id=fingerprint(ident['environment']); baseline={r['input_variant_id']:r for r in rows if r['record_type']=='baseline'}
    for r in rows:
        c=store.cases[r['case_id']]; v=catalog.variants[c.variant_id]
        if r['source_sha256']!=v['source_sha256'] or r['input_sha256']!=v['output_sha256'] or r['split']!='development': raise ValueError('Row input provenance mismatch')
        if r['timing_environment_id']!=env_id or r['quality_environment_id']!=env_id: raise ValueError('Environment provenance mismatch')
        if c.method!='baseline':
            for key in QUALITY:
                if delta(r[key],baseline[c.variant_id][key])!=number(r['delta_'+key]): raise ValueError('Paired baseline delta mismatch')
        elif r['output_pixel_sha256']!=v['output_pixel_sha256']: raise ValueError('Baseline input pixel mismatch')
    if any(s['environment_id']!=env_id for s in samples): raise ValueError('Non-matched timing environment')
    if require_complete and any(r['stage_hash_status']!='complete' for r in rows): raise ValueError('Unresolved intermediate hash references')
    inventory=[dict(case_id=row['case_id'],stage=i+1,prefix_case_id=cid,pixel_sha256=row['stage_pixel_sha256'][i],
        hash_basis='same-input independently measured prefix control') for row in rows for i,cid in enumerate(row['stage_hash_case_ids'])]
    if inventory: compare_csv(read_csv(path/'stage_hash_inventory.csv'),inventory)
    if any('resolved_by_attempt' not in f for f in m['failures']): raise ValueError('Unresolved failure')
    if m['guard']['denied_attempts']: raise ValueError('Held-out access attempt recorded')
    native=0
    if require_complete:
        import cv2,numpy as np
        from .exports import selection
        triples,controls,_=selection(rows); expected={(cid,i) for cid in triples for i in range(1,4)}
        expected.update((cid,len(store.cases[cid].config_id)) for cid in controls)
        actual=set()
        for a in read_csv(path/'artifact_manifest.csv'):
            p=path/a['path']
            if p.resolve()!=p.absolute() or not p.is_relative_to(path) or file_hash(p)!=a['byte_sha256']: raise ValueError('Artifact path/hash mismatch')
            if a['role']=='native_stage':
                cid=a['case_id']; stage=int(a['stage']); pair=(cid,stage)
                if pair in actual: raise ValueError('Duplicate native artifact')
                actual.add(pair); image=cv2.imdecode(np.frombuffer(p.read_bytes(),np.uint8),-1)
                if pixels(image)!=next(r for r in rows if r['case_id']==cid)['stage_pixel_sha256'][stage-1]: raise ValueError('Native stage reproduction mismatch')
                native+=1
        if actual!=expected: raise ValueError('Representative native coverage mismatch')
        export=read_json(path/'export_summary.json')
        if export['native_images']!=native or export['pixel_reproduction']!='passed': raise ValueError('Export summary mismatch')
        resource=read_json(path/'resource_summary.json'); expected=counts(cases)
        if resource['successful_design_sequence_calls']!=expected['successful_sequence_calls'] or resource['primitive_invocations']!=expected['primitive_invocations']:
            raise ValueError('Resource/design call-count mismatch')
        if resource['guard']['denied_attempts'] or resource['peak_working_set_bytes']<=0: raise ValueError('Invalid resource audit')
        traces=list(path.glob('memory_samples_segment_*.json'))
        if len(traces)!=len(m['segments']) or any(not read_json(p) for p in traces): raise ValueError('Incomplete resource traces')
    return rows,samples,dict(status='passed',mode=mode,records=len(rows),measured_samples=len(samples),
        successful_sequence_calls=sum(6 for r in rows if r['record_type']=='restoration'),native_images=native,
        expected=counts(cases),pipeline_selected=False,raw_hashes={p.relative_to(path).as_posix():file_hash(p) for p in path.rglob('*') if p.is_file()})
