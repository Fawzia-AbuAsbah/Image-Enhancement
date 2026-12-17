"""Saved-evidence Experiment 5 analysis. No source images, filters, scores or timers."""
import argparse
from collections import defaultdict
from datetime import datetime
import math
from pathlib import Path
import statistics as st

from experiments.formal.inputs import ROOT,HeldoutGuard,file_hash,read_csv
from experiments.formal.checkpoint import atomic_json,read_json,write_csv
from experiments.formal.numerics import QUALITY

RUN=ROOT/'outputs/formal_experiments/experiment_5/full/phase8c_exp5'
DEV=ROOT/'outputs/formal_experiments/experiment_4/full/phase5f_exp4'
OUT=ROOT/'outputs/formal_experiments/experiment_5_analysis/phase8d_exp5'


def number(value):
    return None if value is None or value=='' else float(value)


def quantile(values,p):
    if not values:return None
    values=sorted(values);position=(len(values)-1)*p;i=int(position)
    return values[i]+(values[min(i+1,len(values)-1)]-values[i])*(position-i)


def describe(values):
    values=[number(v) for v in values]
    if any(v is not None and math.isnan(v) for v in values):raise ValueError('NaN evidence cannot be summarized')
    finite=[v for v in values if v is not None and math.isfinite(v)]
    return dict(mean=st.fmean(finite) if finite else None,median=st.median(finite) if finite else None,
        sd=st.pstdev(finite) if finite else None,min=min(finite) if finite else None,max=max(finite) if finite else None,
        q1=quantile(finite,.25),q3=quantile(finite,.75),finite=len(finite),missing=values.count(None),
        positive_infinite=sum(v==math.inf for v in values),negative_infinite=sum(v==-math.inf for v in values))


def load_rows(path):
    rows=read_csv(path)
    for r in rows:
        for m in QUALITY:
            for key in (m,'delta_'+m):r[key]=number(r.get(key))
        for key in ('runtime_median_ms','runtime_mean_ms','runtime_min_ms','runtime_max_ms','runtime_std_ms'):
            r[key]=number(r.get(key))
    return rows


def assert_analysis_provenance(current,original):
    # A later documentation/analysis commit is not a new numerical execution.
    # Every recorded numerical/code/metadata/environment field still must match.
    if {k:v for k,v in current.items() if k!='repository_head'}!={k:v for k,v in original.items() if k!='repository_head'}:
        raise ValueError('Historical numerical provenance changed')


def verify_recovered_evidence(run):
    from experiments.recover_experiment_5 import inventory
    from experiments.formal.design import fingerprint
    from experiments.heldout5.access import provenance
    from experiments.heldout5.runner import EvaluationStore
    from experiments.heldout5.verify import csv_rows,projection
    from experiments.heldout5.design import cases,inputs,source_rows
    state=read_json(run/'run_manifest.json');recovery=state['recovery'];folder=run/'recovery'
    receipt=read_json(folder/'integrity_receipt.json');old=read_json(folder/'original_run_manifest.json')
    if state['status']!='complete' or file_hash(folder/'integrity_receipt.json')!=recovery['receipt_sha256']:
        raise ValueError('Recovery publication/receipt mismatch')
    if file_hash(folder/'original_run_manifest.json')!=recovery['original_manifest_sha256'] or receipt['original_manifest_sha256']!=recovery['original_manifest_sha256']:
        raise ValueError('Failed-manifest snapshot mismatch')
    expected=dict(old,status='complete',recovery=recovery,recovery_resolutions=receipt['verification']['resolutions'])
    if state!=expected or state['failures']!=old['failures']:raise ValueError('Historical failures/manifest fields changed')
    if receipt['verification']['unresolved_failures']!=0 or receipt['method']!='metadata_only_recovery_not_ordinary_verification':
        raise ValueError('Unresolved or wrong-method recovery receipt')
    if file_hash(folder/'preservation_inventory.json')!=receipt['preservation_inventory_sha256']:
        raise ValueError('Recovery preservation inventory changed')
    if inventory(run)!=read_json(folder/'preservation_inventory.json'):raise ValueError('Original run evidence changed')
    if fingerprint(old['identity'])!=old['identity_hash'] or receipt['original_execution_identity_sha256']!=old['identity_hash']:
        raise ValueError('Original execution identity mismatch')
    current=provenance();assert_analysis_provenance(current,old['identity']['provenance'])
    planned=cases(inputs(source_rows()),source_rows());expected_cases={c.case_id:c for c in planned}
    if old['identity']['plan']!=[c.record() for c in planned]:raise ValueError('Historical plan changed')
    store=EvaluationStore(run,old['identity'],planned);payloads={}
    for target in (run/'checkpoints').glob('*.json'):
        bundle=read_json(target);p=bundle['payload'];cid=p['row']['case_id']
        if cid in payloads or cid not in expected_cases or bundle['sha256']!=fingerprint(p) or p['identity_hash']!=old['identity_hash']:
            raise ValueError('Checkpoint checksum/identity mismatch')
        if target.name!=store.filename(cid):raise ValueError('Checkpoint filename mismatch')
        store.validate(p,expected_cases[cid]);payloads[cid]=p
    if set(payloads)!=set(expected_cases):raise ValueError('Incomplete checkpoint set')
    ordered=[payloads[c.case_id] for c in planned];samples=[s for p in ordered for s in p['samples']]
    if csv_rows(run/'raw_results.csv')!=projection([{k:v for k,v in p['row'].items() if k!='case'} for p in ordered]) or csv_rows(run/'runtime_samples.csv')!=projection(samples):
        raise ValueError('Numerical/timing CSV differs from verified checkpoints')
    return dict(verification=receipt['verification'],execution_head=old['identity']['provenance']['repository_head'],
                analysis_head=current['repository_head'],method='sealed metadata-recovery receipt plus unchanged evidence hashes and checkpoint/CSV reconciliation',
                native_pixel_checks='Recorded recovery pixel checks remain applicable because encoded artifact bytes are unchanged')


def paired_cases(rows):
    indexed=defaultdict(dict)
    for r in rows:
        key=r['input_variant_id']
        if r['config_id'] in indexed[key]:raise ValueError('Duplicate numerical record')
        indexed[key][r['config_id']]=r
    pairs=[]
    for key,configs in sorted(indexed.items()):
        if set(configs)!={'baseline','MG'}:raise ValueError('Missing matching baseline/MG record')
        b,r=configs['baseline'],configs['MG']
        for field in ('source_image_id','degradation_type','severity','stratum','reference_status'):
            if b[field]!=r[field]:raise ValueError('Mismatched paired case identity')
        if r['stratum']=='real':
            if any(r[m] is not None or b[m] is not None for m in QUALITY):raise ValueError('Unpaired reference metrics forbidden')
            continue
        pair={k:r[k] for k in ('case_id','input_variant_id','source_image_id','degradation_type','severity','stratum')}
        pair.update(document_id=r.get('document_id',''),noise_type=r.get('noise_type',''),intensity_type=r.get('intensity_type',''))
        for m in QUALITY:
            pair['baseline_'+m]=b[m];pair['restored_'+m]=r[m];pair['delta_'+m]=r['delta_'+m]
            pair['change_'+m]=r['change_'+m]
        pair['same_pixels_as_input']=r['output_pixel_sha256']==b['output_pixel_sha256']
        pairs.append(pair)
    return pairs


def summarize(pairs,keys):
    groups=defaultdict(list);output=[]
    for r in pairs:groups[tuple(r[k] for k in keys)].append(r)
    for key,group in sorted(groups.items()):
        docs=sorted({r['source_image_id'] for r in group})
        for metric in QUALITY:
            row=dict(zip(keys,key));row.update(metric=metric,cases=len(group),documents=len(docs))
            document_deltas=[];extended_deltas=[]
            for role in ('baseline','restored','delta'):
                field=role+'_'+metric;document_values=[]
                for doc in docs:
                    values=[r[field] for r in group if r['source_image_id']==doc]
                    document_values.append(describe(values)['mean'])
                row.update({role+'_'+k:v for k,v in describe(document_values).items()})
                row.update({role+'_cases_'+k:describe([r[field] for r in group])[k]
                            for k in ('finite','missing','positive_infinite','negative_infinite')})
                if role=='delta':
                    document_deltas=document_values
                    for doc in docs:
                        values=[r[field] for r in group if r['source_image_id']==doc and r[field] is not None]
                        positive=any(v==math.inf for v in values);negative=any(v==-math.inf for v in values)
                        extended_deltas.append(None if (positive and negative) or not values else math.inf if positive else -math.inf if negative else st.fmean(values))
            counts={s:sum(r['change_'+metric]==s for r in group) for s in
                    ('improved','worsened','tied','perfect_to_perfect','unavailable')}
            available=len(group)-counts['unavailable']
            row.update(counts);row['available_comparisons']=available
            for s in counts:row[s+'_pct_available']=100*counts[s]/available if available and s!='unavailable' else None
            sign=-1 if metric=='mse' else 1
            row['documents_improved']=sum(v is not None and sign*v>1e-12 for v in extended_deltas)
            row['documents_worsened']=sum(v is not None and sign*v< -1e-12 for v in extended_deltas)
            row['documents_finite_delta']=sum(v is not None for v in document_deltas)
            row['documents_direction_available']=sum(v is not None for v in extended_deltas)
            output.append(row)
    return output


def comparison(dev_pairs,test_pairs):
    def matrix(data):return {(r['degradation_type'],r['severity']) for r in data}
    if matrix(dev_pairs)!=matrix(test_pairs) or len(matrix(test_pairs))!=8:raise ValueError('Development/held-out cells do not match')
    output=[]
    for name,keys in [('cells',['degradation_type','severity']),('pooled',[])]:
        development=summarize(dev_pairs,keys);held=summarize(test_pairs,keys)
        lookup={tuple(r[k] for k in keys)+(r['metric'],):r for r in development}
        for r in held:
            d=lookup[tuple(r[k] for k in keys)+(r['metric'],)]
            row={k:r[k] for k in keys};row.update(scope=name,metric=r['metric'],development_documents=d['documents'],heldout_documents=r['documents'])
            for role in ('baseline','restored','delta'):
                row['development_'+role]=d[role+'_mean'];row['heldout_'+role]=r[role+'_mean']
                row['heldout_minus_development_'+role]=r[role+'_mean']-d[role+'_mean'] if r[role+'_mean'] is not None and d[role+'_mean'] is not None else None
            output.append(row)
    return output


def runtime(rows,samples,manifest,phases,resources):
    by_id={r['case_id']:r for r in rows};by_case=defaultdict(list)
    for s in samples:
        s['runtime_ms']=float(s['runtime_ms']);s['repetition_index']=int(s['repetition_index']);by_case[s['case_id']].append(s)
    case_rows=[];flags=[]
    for cid,values in sorted(by_case.items()):
        r=by_id[cid];values.sort(key=lambda s:s['repetition_index'])
        if len(values)!=5 or [s['repetition_index'] for s in values]!=list(range(1,6)):raise ValueError('Runtime repetitions incomplete')
        data=[s['runtime_ms'] for s in values]
        case_rows.append({**{k:r[k] for k in ('case_id','source_image_id','stratum','degradation_type','severity','width','height')},
            **describe(data),'pixels':int(r['width'])*int(r['height']),**{'sample_'+str(i):v for i,v in enumerate(data,1)}})
        for s in values:
            if s['runtime_ms']>10*st.median(data):flags.append(dict(s,ratio_to_case_median=s['runtime_ms']/st.median(data),rule='descriptive >10x own case median; retained'))
    output=[]
    for scope,keys in [('workload',[]),('stratum',['stratum']),('family',['stratum','degradation_type']),
                       ('cell',['stratum','degradation_type','severity']),('document',['stratum','source_image_id'])]:
        groups=defaultdict(list)
        for r in case_rows:groups[tuple(r[k] for k in keys)].append(r)
        for key,group in sorted(groups.items()):
            per_doc=defaultdict(list)
            for r in group:per_doc[r['source_image_id']].append(r['median'])
            raw=[s['runtime_ms'] for r in group for s in by_case[r['case_id']]]
            output.append(dict(scope=scope,**dict(zip(keys,key)),cases=len(group),samples=len(raw),documents=len(per_doc),
                protocol_latency_ms=st.median(st.median(v) for v in per_doc.values()),**describe(raw)))
    segments=manifest['segments']
    timestamp_segments=sum((datetime.fromisoformat(s['end'])-datetime.fromisoformat(s['start'])).total_seconds() for s in segments)
    span=(datetime.fromisoformat(segments[-1]['end'])-datetime.fromisoformat(segments[0]['start'])).total_seconds()
    gaps=sum((datetime.fromisoformat(b['start'])-datetime.fromisoformat(a['end'])).total_seconds() for a,b in zip(segments,segments[1:]))
    clock=dict(phases,resource_summary=resources,measured_sample_seconds=sum(s['runtime_ms'] for s in samples)/1000,
        timestamp_span_seconds=span,timestamp_active_segments_seconds=timestamp_segments,between_segment_gap_seconds=gaps,
        monotonic_segment_seconds=sum(s['seconds'] for s in segments),sample_screening_flags=len(flags),samples_discarded=0,
        recovery_duration='not measured; recovery timestamps are separate from original numerical execution',
        interpretation='Initial preparation precedes first numerical segment; resumed preparation lies within between-segment wall gap. Do not add it twice.')
    return case_rows,output,flags,clock


def visual_index(run,rows):
    index=[];artifacts=read_csv(run/'artifact_manifest.csv')
    r_by_id={r['case_id']:r for r in rows}
    for i,v in enumerate(sorted(read_csv(run/'visual_selection.csv'),key=lambda v:v['case_id']),1):
        r=r_by_id[v['case_id']]
        item={**v,'visual_id':f'V{i:02}',**{k:r[k] for k in ('stratum','source_image_id','degradation_type','severity','noise_type','intensity_type')}}
        for a in artifacts:
            if a['case_id']==r['case_id']:
                label=('median_native' if a.get('stage')=='1' else 'gamma_native') if a['role']=='native_stage' else a['role']
                item[label]=a['path']
        for m in QUALITY:item['delta_'+m]=r['delta_'+m]
        index.append(item)
    return index


def tables(rows,samples,dev_rows,manifest,phases,resources,run):
    pairs=paired_cases(rows);development=paired_cases(dev_rows)
    data={'paired_cases':pairs}
    for name,keys in [('stratum_quality',['stratum']),('cell_quality',['stratum','degradation_type','severity']),
        ('family_quality',['stratum','degradation_type']),('severity_quality',['stratum','severity']),
        ('document_quality',['stratum','source_image_id']),('document_cell_quality',['stratum','source_image_id','degradation_type','severity'])]:
        data[name]=summarize(pairs,keys)
    mixed=[r for r in pairs if r['stratum']=='mixed']
    data['noise_quality']=summarize(mixed,['noise_type']);data['intensity_quality']=summarize(mixed,['intensity_type'])
    data['development_heldout']=comparison(development,mixed)
    data['metric_disagreements']=[r for r in pairs if r['delta_ssim'] is not None and r['delta_ssim']>1e-12 and
        ((r['delta_psnr_db'] is not None and r['delta_psnr_db']< -1e-12) or
         (r['delta_edge_f1_t0'] is not None and r['delta_edge_f1_t0']< -1e-12))]
    data['clean_controls']=[r for r in pairs if r['stratum']=='clean']
    cases_,runtime_,flags,clock=runtime(rows,samples,manifest,phases,resources)
    data.update(runtime_cases=cases_,runtime_summary=runtime_,runtime_samples=samples,runtime_flags=flags,
        visual_index=visual_index(run,rows))
    return data,clock


def analyze(output=OUT,run=RUN):
    guard=HeldoutGuard(ROOT).install()
    def block_prepared(event,args):
        import os
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            p=Path(os.fsdecode(args[0])).absolute().resolve()
            if p.is_relative_to(ROOT/'outputs/formal_experiments/experiment_5/inputs') and p.suffix.lower() in ('.png','.jpg','.jpeg','.tif','.tiff','.bmp','.webp'):
                raise PermissionError('Prepared held-out image contents forbidden')
    import sys
    sys.addaudithook(block_prepared)
    from experiments.recover_experiment_5 import inventory
    output=Path(output).absolute();base=ROOT/'outputs/formal_experiments/experiment_5_analysis'
    if output.resolve()!=output or not output.is_relative_to(base) or output==base or output.exists():raise ValueError('Use a new Experiment 5 analysis directory')
    verification=verify_recovered_evidence(run)
    raw_before=inventory(run);manifest_before=file_hash(run/'run_manifest.json')
    rows=load_rows(run/'raw_results.csv');samples=read_csv(run/'runtime_samples.csv')
    dev_integrity=read_json(ROOT/'outputs/formal_experiments/experiment_4_analysis/phase6c_exp4/integrity_verification.json')
    if file_hash(DEV/'raw_results.csv')!=dev_integrity['raw_hashes']['raw_results.csv']:raise ValueError('Historical Exp4 CSV changed')
    dev=[r for r in load_rows(DEV/'raw_results.csv') if r['config_id'] in ('baseline','MG')]
    for r in dev:
        r['stratum']='mixed'
        for m in QUALITY:
            from experiments.heldout5.runner import change
            if r['config_id']=='MG':
                baseline=next(b for b in dev if b['input_variant_id']==r['input_variant_id'] and b['config_id']=='baseline')
                _,r['change_'+m]=change(r[m],baseline[m],m)
    data,clock=tables(rows,samples,dev,read_json(run/'run_manifest.json'),read_json(run/'timing_phases.json'),read_json(run/'resource_summary.json'),run)
    output.mkdir(parents=True)
    for name,items in data.items():
        if items:write_csv(output/(name+'.csv'),items)
    atomic_json(output/'integrity_verification.json',dict(method='metadata_only_recovery_receipt_reconciled',
        recovery_receipt_sha256=file_hash(run/'recovery/integrity_receipt.json'),raw_manifest_sha256=manifest_before,
        verification={k:v for k,v in verification['verification'].items() if k!='verified_artifacts'},
        execution_head=verification['execution_head'],analysis_head=verification['analysis_head'],
        native_pixel_checks=verification['native_pixel_checks'],
        source_image_reads=0,prepared_image_reads=0,restoration_calls=0,metric_evaluations=0,runtime_measurements=0))
    atomic_json(output/'timing_analysis.json',clock)
    from experiments.experiment_5_figures import render
    render(data,run,output)
    if inventory(run)!=raw_before or file_hash(run/'run_manifest.json')!=manifest_before:raise ValueError('Original evidence changed during analysis')
    source=['experiments/analyze_experiment_5.py','experiments/experiment_5_figures.py']
    atomic_json(output/'analysis_manifest.json',dict(version=1,execution_identity_sha256=read_json(run/'run_manifest.json')['identity_hash'],
        frozen_sha256=read_json(run/'configuration.json')['frozen_sha256'],code_sha256={p:file_hash(ROOT/p) for p in source},
        raw_hashes=raw_before,raw_manifest_sha256=manifest_before,development_csv_sha256=file_hash(DEV/'raw_results.csv'),
        derived_hashes={p.relative_to(output).as_posix():file_hash(p) for p in output.rglob('*') if p.is_file()},
        method='Equal-document descriptive analysis; finite means with explicit nonfinite coverage; no reselection',
        visual_review='assistant assessment pending; human approval separate',guard=guard.report()))
    return data,clock


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=OUT)
    args=parser.parse_args();result,_=analyze(args.output);print('Derived tables:',len(result),'output:',args.output)
