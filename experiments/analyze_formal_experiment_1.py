"""Verify and analyze saved formal Exp1 data. Never executes a restoration/timer.

Run: python -m experiments.analyze_formal_experiment_1 --output <new analysis directory>
Raw inputs and historical artifacts are immutable. Only the new output is written.
"""
import argparse
from collections import defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics as st

from experiments.formal.design import canonical, fingerprint, load_config, plan
from experiments.formal.inputs import ROOT, Catalog, HeldoutGuard, file_hash, read_csv
from experiments.formal.checkpoint import Store, read_json, atomic_json, write_csv

RUN = ROOT/'outputs/formal_experiments/experiment_1/phase5b2_exp1'
OUT = ROOT/'outputs/formal_experiments/experiment_1_analysis/phase5b2_exp1'
METRICS = ('mse','psnr_db','ssim','edge_f1_t0','edge_f1_t1')
TIMING = ('runtime_median_ms','runtime_mean_ms','runtime_min_ms','runtime_max_ms','runtime_std_ms')
MEASURES = METRICS+tuple('delta_'+m for m in METRICS)+TIMING+('tolerance_gap',)
EPS = 1e-12
LABELS = {'baseline':'Unprocessed','gamma_0.5':'Gamma 0.5','gamma_0.8':'Gamma 0.8',
          'gamma_1':'Gamma 1.0','gamma_1.5':'Gamma 1.5','gamma_2':'Gamma 2.0',
          'contrast_stretching':'Stretch','histogram_equalization':'NumPy equalize'}
ORDER = tuple(LABELS)

def check(condition,message):
    if not condition: raise ValueError(message)

def numeric(value):
    return float(value) if value in ('inf','-inf') else value

def difference(a,b):
    a,b=numeric(a),numeric(b)
    return None if a is None or b is None or (a==b and math.isinf(a)) else a-b

def groups(rows,keys):
    result=defaultdict(list)
    for r in rows: result[tuple(r[k] for k in keys)].append(r)
    return result

def percentile(values,p):
    values=sorted(values)
    if not values: return None
    i=(len(values)-1)*p; lo=int(i); hi=min(lo+1,len(values)-1)
    return values[lo]+(values[hi]-values[lo])*(i-lo)

def describe(values):
    values=[numeric(v) for v in values]
    check(not any(isinstance(v,float) and math.isnan(v) for v in values),'NaN is not a metric')
    finite=[v for v in values if v is not None and math.isfinite(v)]
    result=dict(valid=len(finite),missing=sum(v is None for v in values),
                positive_infinite=sum(v==math.inf for v in values),negative_infinite=sum(v==-math.inf for v in values))
    for name,fn in [('mean',st.fmean),('median',st.median),('sd',st.pstdev),('min',min),('max',max)]:
        result[name]=fn(finite) if finite else None
    result['q1']=percentile(finite,.25); result['q3']=percentile(finite,.75)
    result['iqr']=result['q3']-result['q1'] if finite else None
    result['mad']=st.median(abs(v-result['median']) for v in finite) if finite else None
    return result

def summarize(rows,keys):
    """Collapse repeats within document first; each source has equal weight."""
    result=[]
    for labels,cell in sorted(groups(rows,keys).items()):
        docs=groups(cell,['source_image_id'])
        line=dict(zip(keys,labels),records=len(cell),documents=len(docs))
        for metric in MEASURES:
            per_doc=[]; coverage=[]
            for observations in docs.values():
                values=[numeric(r.get(metric)) for r in observations]
                finite=[v for v in values if v is not None and math.isfinite(v)]
                coverage.append(len(finite))
                if finite: per_doc.append((st.median if metric.startswith('runtime_') else st.fmean)(finite))
            line.update({metric+'_'+k:v for k,v in describe(per_doc).items()})
            raw=describe([r.get(metric) for r in cell])
            for k in ('missing','positive_infinite','negative_infinite'): line[metric+'_case_'+k]=raw[k]
            line[metric+'_min_finite_cases_per_doc']=min(coverage)
            line[metric+'_max_finite_cases_per_doc']=max(coverage)
            if metric.startswith('delta_'):
                finite=[numeric(r[metric]) for r in cell if r.get(metric) is not None and math.isfinite(numeric(r[metric]))]
                gains=[-v if metric=='delta_mse' else v for v in finite]
                line[metric+'_improved_cases']=sum(v>EPS for v in gains)
                line[metric+'_worsened_cases']=sum(v<-EPS for v in gains)
                line[metric+'_unchanged_cases']=sum(abs(v)<=EPS for v in gains)
        result.append(line)
    return result

def rankings(rows,pooled=False):
    """Rank on shared finite document cohorts; explicitly report exclusions."""
    data=[dict(r,severity='all') if pooled else r for r in rows if r['record_type']=='restoration']
    results=[]
    for labels,cell in sorted(groups(data,['degradation_type','severity']).items()):
        configs=groups(cell,['config_id'])
        document_set=set(r['source_image_id'] for r in cell)
        per_doc={}
        for metric in ('ssim','psnr_db','edge_f1_t0','edge_f1_t1','runtime_median_ms'):
            values={}
            for (cid,),observations in configs.items():
                for (doc,),repeat in groups(observations,['source_image_id']).items():
                    raw=[numeric(r.get(metric)) for r in repeat]
                    if all(v is not None and math.isfinite(v) for v in raw):
                        values[cid,doc]=(st.median if metric.startswith('runtime') else st.fmean)(raw)
            common=sorted(d for d in document_set if all((cid[0],d) in values for cid in configs))
            per_doc[metric]=(common,{cid[0]:(st.median if metric.startswith('runtime') else st.fmean)(values[cid[0],d] for d in common)
                                     if common else None for cid in configs})
        for objective in per_doc:
            priority=list(dict.fromkeys([objective,'ssim','psnr_db','edge_f1_t0','runtime_median_ms']))
            def key(cid):
                vals=[]
                for metric in priority:
                    value=per_doc[metric][1][cid]
                    vals.append(math.inf if value is None else value if metric.startswith('runtime') else -value)
                return tuple(vals)+(cid,)
            for rank,cid in enumerate(sorted((k[0] for k in configs),key=key),1):
                results.append(dict(degradation_type=labels[0],severity=labels[1],objective=objective,config_id=cid,
                    rank=rank if per_doc[objective][0] else None,documents=len(per_doc[objective][0]),
                    excluded_documents=sorted(document_set-set(per_doc[objective][0])),
                    objective_value=per_doc[objective][1][cid],
                    psnr_tiebreak_documents=len(per_doc['psnr_db'][0]),
                    note='Shared finite complete-document cohort; perfect/missing cases remain in raw and summary counts'))
    return results

def objective_cases(rows):
    """Prespecified successes/failures; no retrospective parameter tuning."""
    result=[]
    def choose(data,field,reason,largest=False):
        eligible=[r for r in data if r.get(field) is not None and math.isfinite(numeric(r[field]))]
        if eligible:
            r=sorted(eligible,key=lambda r:((-numeric(r[field]) if largest else numeric(r[field])),r['case_id']))[0]
            result.append(dict(reason=reason,degradation_type=r['degradation_type'],severity=r['severity'],
                source_image_id=r['source_image_id'],config_id=r['config_id'],case_id=r['case_id'],
                **{k:r[k] for k in METRICS+tuple('delta_'+m for m in METRICS)},tolerance_gap=r['tolerance_gap']))
        else:
            result.append(dict(reason=reason,degradation_type=noise,
                               status='no eligible paired finite case'))
    for noise in ('low_contrast','uneven_illumination'):
        data=[r for r in rows if r['degradation_type']==noise and r['record_type']=='restoration']
        choose(data,'delta_ssim','success_largest_ssim_gain',True)
        for metric in ('ssim','psnr_db','edge_f1_t0'): choose(data,'delta_'+metric,'failure_smallest_'+metric+'_gain')
        choose([r for r in data if r['delta_ssim']>0 and r['delta_psnr_db'] is not None and numeric(r['delta_psnr_db'])<0],
               'delta_psnr_db','psnr_loss_despite_ssim_gain')
        choose([r for r in data if r['edge_f1_t1'] is not None and r['edge_f1_t1']>=.9],
               'tolerance_gap','largest_tolerant_exact_gap',True)
    return result

def compare_csv(actual,expected):
    check(len(actual)==len(expected),'CSV row count mismatch')
    for a,e in zip(actual,expected):
        normalized={k:('' if e.get(k) is None else canonical(e[k]) if isinstance(e[k],(dict,list)) else str(e[k])) for k in a}
        check(a==normalized,'CSV content/order mismatch: '+str(e.get('case_id')))

def verify_run(run=RUN,root=ROOT):
    """Read-only integrity check. No Store.__enter__, filtering, timing or scoring."""
    from experiments.formal.runner import code_hashes
    from experiments.formal.numerics import pixels
    from experiments.formal.exports import select
    import cv2
    import numpy as np
    run=Path(run).resolve()
    check(run.is_relative_to(root/'outputs/formal_experiments/experiment_1'),'Not a formal Exp1 run')
    m=read_json(run/'run_manifest.json'); identity=m['identity']
    check(m['status']=='complete' and not m['failures'] and not (run/'writer.lock').exists(),'Run incomplete/failed/locked')
    cfg=load_config(root/'experiments/formal/configs/exp1.json'); catalog=Catalog(root); cases=plan(cfg,catalog,'full')
    check(identity['mode']=='full' and identity['configs']==[cfg],'Configuration mismatch')
    check(identity['plan']==[c.record() for c in cases] and identity['input_manifest']==catalog.manifest(cases),'Plan/input manifest mismatch')
    check(fingerprint(identity)==m['identity_hash'] and identity['code_sha256']==code_hashes(root),'Code/identity mismatch')
    for filename,key in [('configurations.json','configs'),('plan.json','plan'),('environment.json','environment'),('input_manifest.json','input_manifest')]:
        check(read_json(run/filename)==identity[key],filename+' mismatch')
    store=Store(run,identity,cases,resume=True); bundles={}
    for p in (run/'checkpoints').glob('*.json'):
        b=read_json(p); payload=b['payload']; cid=payload['row']['case_id']
        check(cid not in bundles and fingerprint(payload)==b['sha256'] and payload['identity_hash']==m['identity_hash'],'Corrupt/duplicate checkpoint: '+p.name)
        check(cid in store.cases and p.name==store.filename(cid),'Unexpected checkpoint')
        store.validate(payload,store.cases[cid]); bundles[cid]=payload
    check(set(bundles)==set(store.cases) and len(bundles)==768,'Incomplete checkpoint inventory')
    ordered=[bundles[c.case_id] for c in cases]; raw=[p['row'] for p in ordered]; samples=[s for p in ordered for s in p['samples']]
    check(len(samples)==3360 and sum(r['record_type']=='baseline' for r in raw)==96,'Scientific count mismatch')
    compare_csv(read_csv(run/'raw_results.csv'),raw); compare_csv(read_csv(run/'runtime_samples.csv'),samples)
    refs=set(); inputs=set(); baseline={}
    for c,r in zip(cases,raw):
        v=catalog.variants[c.variant_id]
        check(all(r[k]==v[vk] for k,vk in [('source_sha256','source_sha256'),('input_sha256','output_sha256'),('source_path','source_path'),('input_path','output_path'),('document_id','document_id')]),'Input association mismatch')
        if c.source_id not in refs:
            image=catalog.load(c,reference=True); del image; refs.add(c.source_id)
        if c.variant_id not in inputs:
            image=catalog.load(c); check(c.method=='baseline' and pixels(image)==r['output_pixel_sha256'],'Baseline pixel mismatch')
            del image; inputs.add(c.variant_id); baseline[c.variant_id]=r
        for metric in METRICS:
            if c.method!='baseline': check(difference(r[metric],baseline[c.variant_id][metric])==numeric(r['delta_'+metric]),'Paired delta mismatch')
        if c.method=='gamma' and c.parameters['gamma']==1:
            check(r['output_pixel_sha256']==baseline[c.variant_id]['output_pixel_sha256'],'Identity control mismatch')
    selected=select(raw,'full')
    check({r['case_id']:json.loads(r['reasons']) for r in read_csv(run/'visual_selection.csv')}==selected,'Visual selection mismatch')
    native=[]; artifacts=read_csv(run/'artifact_manifest.csv')
    for a in artifacts:
        p=run/a['path']; check(p.resolve().is_relative_to(run) and file_hash(p)==a['byte_sha256'],'Artifact hash mismatch: '+a['path'])
        if a['role']=='native_restoration':
            image=cv2.imdecode(np.frombuffer(p.read_bytes(),np.uint8),-1)
            check(pixels(image)==a['output_pixel_sha256']==bundles[a['case_id']]['row']['output_pixel_sha256'],'Exported pixel mismatch')
            native.append(a['case_id']); del image
    check(set(native)==set(selected) and len(native)==len(selected),'Representative coverage mismatch')
    resource=read_json(run/'resource_summary.json'); export=read_json(run/'export_summary.json')
    check(m['completed_records']==768 and m['timing_samples']==3360 and resource['successful_design_algorithm_calls']==4032,'Completion summary mismatch')
    check(sum(s['algorithm_calls'] for s in m['segments'])==4032,'Segment call mismatch')
    check(export['selected_outputs']==export['replay_algorithm_calls']==len(native) and export['pixel_reproduction']=='passed','Export summary mismatch')
    check(not m['guard']['denied_attempts'] and not resource['guard']['denied_attempts'] and all(not s['guard']['denied_attempts'] for s in m['segments']),'Held-out attempt recorded')
    report=dict(status='passed',records=768,baselines=96,restorations=672,runtime_samples=3360,benchmark_calls=4032,
        source_hashes_verified=len(refs),variant_hashes_verified=len(inputs),representatives=len(native),
        code_identity='matched',config_fingerprint=fingerprint(cfg),recorded_run_guard=m['guard'],
        raw_file_hashes={p.relative_to(run).as_posix():file_hash(p) for p in sorted(run.rglob('*')) if p.is_file()})
    rows=[]
    for r in raw:
        row=r.copy()
        for key in METRICS+tuple('delta_'+x for x in METRICS): row[key]=numeric(row[key])
        row['tolerance_gap']=difference(row['edge_f1_t1'],row['edge_f1_t0']); rows.append(row)
    return rows,samples,report

def timing_analysis(rows,samples,run):
    by_case=groups(samples,['case_id']); anomalies=[]
    for r in rows:
        if r['record_type']=='baseline': continue
        values=[s['runtime_ms'] for s in by_case[r['case_id'],]]
        median=st.median(values)
        for s in by_case[r['case_id'],]:
            if s['runtime_ms']>10*median:
                anomalies.append(dict(**s,case_median_ms=median,ratio_to_case_median=s['runtime_ms']/median,
                    rule='sample >10x its own five-sample median; screening only, not exclusion'))
    phases={key:sum(r[key] for r in rows) for key in ('filter_wall_seconds','quality_seconds','hash_seconds','load_seconds')}
    phases['measured_sample_seconds']=sum(s['runtime_ms'] for s in samples)/1000
    m=read_json(run/'run_manifest.json'); resource=read_json(run/'resource_summary.json'); export=read_json(run/'export_summary.json')
    phases.update(checkpoint_seconds=sum(s.get('checkpoint_seconds',0) for s in m['segments']),
        export_seconds=export['seconds'],recorded_segment_seconds=sum(s['seconds'] for s in m['segments']),
        total_wall_seconds=resource['wall_seconds'],started=m['started'],ended=m['segments'][-1]['end'],
        user_report='Laptop entered sleep and subsequently resumed processing automatically.',
        attribution='Individual anomalous samples cannot be attributed to sleep without event-aligned OS evidence.')
    quality_rates=[r['quality_seconds']/(r['width']*r['height']) for r in rows]
    median_quality_rate=st.median(quality_rates)
    phases['screened_long_metric_phases']=[dict(case_id=r['case_id'],seconds=r['quality_seconds'],
        normalized_rate_over_median=r['quality_seconds']/(r['width']*r['height'])/median_quality_rate)
        for r in rows if r['quality_seconds']/(r['width']*r['height'])>10*median_quality_rate]
    phases['other_overhead_seconds']=phases['recorded_segment_seconds']-sum(phases[k] for k in
        ('filter_wall_seconds','quality_seconds','hash_seconds','load_seconds','checkpoint_seconds','export_seconds'))
    phases['other_overhead_note']='Residual includes unisolated loop/manifest/projection/validation work; no separate disk-only time was measured.'
    gaps=[]
    for p in sorted(run.glob('memory_samples_segment_*.json')):
        observations=read_json(p)
        for a,b in zip(observations,observations[1:]):
            if b['monotonic']-a['monotonic']>5:
                gaps.append(dict(segment=p.name,start_monotonic=a['monotonic'],end_monotonic=b['monotonic'],
                    gap_seconds=b['monotonic']-a['monotonic']))
    runtime=[]
    for labels,cell in sorted(groups([r for r in rows if r['record_type']=='restoration'],['config_id']).items()):
        durations=[s['runtime_ms'] for r in cell for s in by_case[r['case_id'],]]
        row=dict(config_id=labels[0],cases=len(cell),samples=len(durations),**describe(durations))
        row['sum_measured_seconds']=sum(durations)/1000
        row['flagged_samples']=sum(a['case_id'] in {r['case_id'] for r in cell} for a in anomalies)
        row['protocol_document_median_ms']=st.median(st.median(r['runtime_median_ms'] for r in repeat)
            for repeat in groups(cell,['source_image_id']).values())
        row['mean_of_case_means_ms']=st.fmean(r['runtime_mean_ms'] for r in cell)
        row['sensitivity_note']='All five samples retained; raw mean versus robust document/case median are different estimators, not replacement measurements.'
        runtime.append(row)
    return runtime,anomalies,gaps,phases

def analysis_tables(rows):
    output={}
    for prefix,data in [('',rows),('without_001_', [r for r in rows if r['source_image_id']!='dev_clean_001'])]:
        for name,keys in [('configuration_summary',['degradation_type','severity','config_id']),
                          ('degradation_config_summary',['degradation_type','config_id']),
                          ('overall_config_summary',['config_id']),
                          ('document_summary',['source_image_id','degradation_type','config_id'])]:
            output[prefix+name]=summarize(data,keys)
        output[prefix+'rankings']=rankings(data)+rankings(data,pooled=True)
    output['objective_cases']=objective_cases(rows)
    return output

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,default=RUN)
    parser.add_argument('--output',type=Path,default=OUT)
    parser.add_argument('--verify-only',action='store_true')
    args=parser.parse_args(argv)
    guard=HeldoutGuard().install()
    rows,samples,report=verify_run(args.run)
    print('Integrity passed:',report['records'],'records,',report['runtime_samples'],'samples;',report['representatives'],'representatives',flush=True)
    if args.verify_only: return
    destination=args.output.absolute()
    allowed=ROOT/'outputs/formal_experiments/experiment_1_analysis'
    check(destination.resolve()==destination and destination.is_relative_to(allowed) and destination!=allowed,'Use a separate analysis run directory')
    check(not destination.exists(),'Refuse to overwrite an existing analysis directory')
    destination.mkdir(parents=True)
    atomic_json(destination/'integrity_verification.json',report)
    tables=analysis_tables(rows)
    for name,data in tables.items(): write_csv(destination/(name+'.csv'),data)
    runtime,anomalies,gaps,phases=timing_analysis(rows,samples,args.run)
    write_csv(destination/'runtime_sample_summary.csv',runtime)
    if anomalies: write_csv(destination/'runtime_screening_flags.csv',anomalies)
    if gaps: write_csv(destination/'observer_gaps.csv',gaps)
    atomic_json(destination/'timing_phases.json',phases)
    from experiments.formal_exp1_figures import render
    render(rows,tables,args.run,destination)
    check(report['raw_file_hashes']=={p.relative_to(args.run).as_posix():file_hash(p) for p in sorted(args.run.rglob('*')) if p.is_file()},'Raw results changed during analysis')
    atomic_json(destination/'analysis_manifest.json',dict(status='complete',source_run=str(args.run),
        script_sha256=file_hash(Path(__file__)),figures_script_sha256=file_hash(Path(__file__).with_name('formal_exp1_figures.py')),
        methodology='Equal source-document weighting; finite-only summaries with explicit missing/infinite counts; paired deltas; population SD.',
        input_hashes=report['raw_file_hashes'],guard=guard.report(),
        derived_files={p.relative_to(destination).as_posix():file_hash(p) for p in sorted(destination.rglob('*')) if p.is_file()}))
    print('Analysis complete:',destination,flush=True)

if __name__=='__main__': main()
