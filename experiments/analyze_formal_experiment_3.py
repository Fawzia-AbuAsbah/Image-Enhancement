"""Read-only verification and derived analysis of saved formal Exp3 results.

Never calls a restoration or timer. Reuses pure Exp1 aggregation utilities.
"""
import argparse
import json
import math
from pathlib import Path
import statistics as st

from experiments.analyze_formal_experiment_1 import (
    METRICS,TIMING,check,numeric,difference,groups,describe,summarize,rankings as exp1_rankings,compare_csv,timing_analysis as exp1_timing_analysis)
from experiments.formal.inputs import ROOT,Catalog,HeldoutGuard,read_csv,file_hash
from experiments.formal.design import load_config,plan,fingerprint
from experiments.formal.checkpoint import Store,read_json,atomic_json,write_csv

RUN=ROOT/'outputs/formal_experiments/experiment_3/phase5d_exp3'
OUT=ROOT/'outputs/formal_experiments/experiment_3_analysis/phase5d_exp3'
RECEIPT=ROOT/'outputs/formal_experiments/experiment_2_verification/phase5b1/verification.json'
METHODS=('mean','median','gaussian','ideal_lowpass','gaussian_lowpass')
ORDER=('baseline',)+tuple(f'{m}_{k}' for m in METHODS[:3] for k in (3,5,7))+tuple(f'{m}_{c}' for m in METHODS[3:] for c in (40,80,160))
LABELS={'baseline':'Unprocessed',**{f'{m}_{k}':f'{m.title()} k{k}' for m in METHODS[:3] for k in (3,5,7)},
        **{f'{m}_{c}':f'{"Ideal" if m=="ideal_lowpass" else "Gaussian"} LP c{c}' for m in METHODS[3:] for c in (40,80,160)}}

def timing_analysis(rows,samples,run):
    runtime,flags,gaps,phases=exp1_timing_analysis(rows,samples,run)
    phases['user_report']='No sleep/interruption report supplied for this Exp3 run.'
    phases['attribution']='Timing variation and observer gaps are retained without inferring a cause.'
    phases['screened_long_metric_phases']=[]
    phases['quality_phase_by_origin']={}
    # Copying verified inherited scores is not a metric computation. Compare
    # phase rates only within the corresponding quality-origin cohort.
    for (origin,),cell in groups(rows,['quality_origin']).items():
        rates=[r['quality_seconds']/(r['width']*r['height']) for r in cell]
        median=st.median(rates)
        phases['quality_phase_by_origin'][origin]=dict(records=len(cell),seconds=sum(r['quality_seconds'] for r in cell),
            interpretation='Canonical metric computation' if origin=='new' else 'Copy verified historical scores, not metric recomputation')
        if median>0:
            phases['screened_long_metric_phases'] += [dict(case_id=r['case_id'],quality_origin=origin,
                seconds=r['quality_seconds'],normalized_rate_over_cohort_median=rate/median,
                rule='>10x within quality-origin seconds/pixel median; screening only') for r,rate in zip(cell,rates) if rate>10*median]
    return runtime,flags,gaps,phases

def inherited_check(row,case,entry,historical_environment_id,current_environment_id):
    check(row['timing_environment_id']==current_environment_id,'Timing environment mismatch')
    if entry is not None:
        check(row['quality_origin']=='historical' and row['reused_from_case']==entry['historical_case_id'],'Historical quality provenance mismatch')
        check(row['quality_environment_id']==historical_environment_id,'Historical environment mismatch')
        check(row['output_pixel_sha256']==entry['pixel_hash'],'Historical output hash mismatch')
        check(row['source_sha256']==entry['source_sha256'] and row['input_sha256']==entry['input_sha256'],'Historical input mismatch')
        check(all(numeric(row[k])==v for k,v in entry['scores'].items()),'Inherited quality differs from CE2')
        check(not any('runtime' in k for k in entry['scores']),'Historical timing must not be inherited')
    else:
        check(case.c is not None and row['quality_origin']=='new' and row['reused_from_case'] is None,'Frequency quality is not new')
        check(row['quality_environment_id']==current_environment_id,'New quality environment mismatch')
    check(row['timing_origin']==('not_applicable' if case.method=='baseline' else 'new'),'Timing origin mismatch')

def validate_cutoff(case,row):
    if case.c is None:
        check(row['c'] is None and row['resolved_cutoff'] is None,'Spatial case has a frequency cutoff')
        return
    check(case.method in ('ideal_lowpass','gaussian_lowpass') and case.c in (40,80,160),'Unapproved frequency candidate')
    expected=(case.c/700)*min(case.height,case.width)
    check(case.resolved_cutoff==expected and row['c']==case.c and row['resolved_cutoff']==expected,'Cutoff scaling/record mismatch')
    check(case.parameters=={'cutoff':expected,'filter_type':case.method} and row['cutoff_units']=='FFT-bin distance','FFT cutoff parameters/units mismatch')

def verify_run(run=RUN,receipt=RECEIPT,root=ROOT):
    """Validate saved evidence only; never enter Store or run metrics/filters."""
    import cv2
    import numpy as np
    from experiments.formal.history import load_quality
    from experiments.formal.runner import code_hashes
    from experiments.formal.numerics import pixels
    from experiments.formal.exports import select
    run=Path(run).resolve(); receipt=Path(receipt).resolve()
    check(run.is_relative_to(root/'outputs/formal_experiments/experiment_3'),'Not a formal Exp3 run')
    m=read_json(run/'run_manifest.json'); identity=m['identity']
    check(m['status']=='complete' and not m['failures'] and not (run/'writer.lock').exists(),'Run incomplete, failed or locked')
    cfg=load_config(root/'experiments/formal/configs/exp3.json'); catalog=Catalog(root); cases=plan(cfg,catalog,'full')
    history,historical=load_quality(receipt,root)
    check(identity['mode']=='full' and identity['configs']==[cfg],'Frozen configuration mismatch')
    check(identity['plan']==[c.record() for c in cases] and identity['input_manifest']==catalog.manifest(cases),'Plan/input manifest mismatch')
    check(fingerprint(identity)==m['identity_hash'] and identity['code_sha256']==code_hashes(root),'Configuration/code identity mismatch')
    check(identity['historical_verification_sha256']==file_hash(receipt),'Historical receipt identity mismatch')
    for path,key in [('configurations.json','configs'),('plan.json','plan'),('input_manifest.json','input_manifest'),('environment.json','environment')]:
        check(read_json(run/path)==identity[key],path+' mismatch')
    env_id=fingerprint(identity['environment']); old_env=fingerprint(historical['historical_environment'])
    store=Store(run,identity,cases,resume=True); bundles={}
    for path in (run/'checkpoints').glob('*.json'):
        bundle=read_json(path); q=bundle['payload']; cid=q['row']['case_id']
        check(cid not in bundles and fingerprint(q)==bundle['sha256'] and q['identity_hash']==m['identity_hash'],'Corrupt/duplicate checkpoint: '+path.name)
        check(cid in store.cases and path.name==store.filename(cid),'Unexpected checkpoint: '+path.name)
        store.validate(q,store.cases[cid]); bundles[cid]=q
    check(set(bundles)==set(store.cases) and len(bundles)==1536,'Checkpoint inventory mismatch')
    ordered=[bundles[c.case_id] for c in cases]; raw=[q['row'] for q in ordered]; samples=[s for q in ordered for s in q['samples']]
    check(len(samples)==7200,'Timing sample count mismatch')
    compare_csv(read_csv(run/'raw_results.csv'),raw); compare_csv(read_csv(run/'runtime_samples.csv'),samples)
    refs=set(); variants=set(); baselines={}; inherited=0; new=0
    for c,r in zip(cases,raw):
        v=catalog.variants[c.variant_id]
        check(r['split']=='development' and r['case_status']=='success','Invalid split/status')
        check(all(r[a]==v[b] for a,b in [('source_path','source_path'),('source_sha256','source_sha256'),('input_path','output_path'),('input_sha256','output_sha256'),('degradation_parameters','parameters'),('master_seed','master_seed'),('effective_seed','effective_seed'),('document_id','document_id')]),'Input provenance mismatch')
        if c.source_id not in refs:
            image=catalog.load(c,reference=True); del image; refs.add(c.source_id)
        if c.variant_id not in variants:
            image=catalog.load(c); check(c.method=='baseline' and pixels(image)==r['output_pixel_sha256'],'Baseline pixel hash mismatch')
            del image; variants.add(c.variant_id); baselines[c.variant_id]=r
        entry=history.get((c.variant_id,c.config_id))
        check((entry is not None)==(c.c is None),'Historical reuse coverage mismatch')
        inherited_check(r,c,entry,old_env,env_id); validate_cutoff(c,r)
        inherited+=entry is not None; new+=entry is None
        check(all(s['environment_id']==env_id and s['measurement_origin']=='new' for s in bundles[c.case_id]['samples']),'Nonfresh timing sample')
        if c.method!='baseline':
            for metric in METRICS:
                check(difference(r[metric],baselines[c.variant_id][metric])==numeric(r['delta_'+metric]),'Paired delta mismatch')
        expected=10*math.log10(65025/r['mse']) if r['mse'] else math.inf
        check(math.isclose(expected,numeric(r['psnr_db']),abs_tol=1e-12,rel_tol=0),'PSNR/MSE inconsistency')
    check(inherited==960 and new==576,'Quality-origin count mismatch')
    check(sum(c.method=='baseline' for c in cases)==96 and sum(c.method in METHODS[:3] for c in cases)==864,'Spatial/baseline count mismatch')
    selected=select(raw,'full'); selection=read_csv(run/'visual_selection.csv')
    check({r['case_id']:json.loads(r['reasons']) for r in selection}==selected,'Representative selection mismatch')
    artifacts=read_csv(run/'artifact_manifest.csv'); native=[]
    for a in artifacts:
        p=run/a['path']; check(p.resolve().is_relative_to(run) and file_hash(p)==a['byte_sha256'],'Artifact hash mismatch: '+a['path'])
        if a['role']=='native_restoration':
            image=cv2.imdecode(np.frombuffer(p.read_bytes(),np.uint8),-1)
            check(pixels(image)==a['output_pixel_sha256']==bundles[a['case_id']]['row']['output_pixel_sha256'],'Representative pixel mismatch')
            native.append(a['case_id']); del image
    check(len(native)==len(set(native)) and set(native)==set(selected),'Representative coverage mismatch')
    resource=read_json(run/'resource_summary.json'); export=read_json(run/'export_summary.json')
    check(m['completed_records']==1536 and m['timing_samples']==7200,'Completion manifest count mismatch')
    check(resource['successful_design_algorithm_calls']==sum(s['algorithm_calls'] for s in m['segments'])==8640,'Benchmark call mismatch')
    check(export['selected_outputs']==export['replay_algorithm_calls']==len(native) and export['pixel_reproduction']=='passed','Export summary mismatch')
    check(not m['guard']['denied_attempts'] and not resource['guard']['denied_attempts'] and all(not s['guard']['denied_attempts'] for s in m['segments']),'Held-out access attempt recorded')
    memory_files=sorted(run.glob('memory_samples_segment_*.json'))
    check(len(memory_files)==len(m['segments']),'Missing resource trace')
    for p in memory_files:
        memory=read_json(p); check(bool(memory) and all(s['peak_working_set_bytes']>0 for s in memory),'Invalid memory trace')
    report=dict(status='passed',records=1536,baselines=96,spatial=864,frequency=576,runtime_samples=7200,benchmark_calls=8640,
        inherited_quality_records=inherited,new_frequency_quality_records=new,sources_verified=len(refs),variants_verified=len(variants),
        representative_restorations=len(native),artifact_files=len(artifacts),configuration_fingerprint=fingerprint(cfg),
        current_code_identity='matched',historical_receipt_sha256=file_hash(receipt),recorded_guard=m['guard'],
        resource={k:v for k,v in resource.items() if k!='guard'},export=export,
        raw_file_hashes={p.relative_to(run).as_posix():file_hash(p) for p in sorted(run.rglob('*')) if p.is_file()})
    rows=[]
    for r in raw:
        row=r.copy()
        for key in METRICS+tuple('delta_'+k for k in METRICS): row[key]=numeric(row[key])
        row['tolerance_gap']=difference(row['edge_f1_t1'],row['edge_f1_t0'])
        row['domain']='baseline' if row['record_type']=='baseline' else 'frequency' if row['c'] is not None else 'spatial'
        rows.append(row)
    return rows,samples,report

def parameter_effects(rows):
    """Paired endpoint comparisons within source/input/family; no new filtering."""
    result=[]
    for labels,cell in sorted(groups([r for r in rows if r['record_type']=='restoration'],['input_variant_id','processing_method']).items()):
        method=labels[1]; by_config={r['config_id']:r for r in cell}
        low,high=(40,160) if method.endswith('lowpass') else (3,7)
        a,b=by_config[f'{method}_{low}'],by_config[f'{method}_{high}']
        r=dict(input_variant_id=labels[0],processing_method=method,degradation_type=a['degradation_type'],
            severity=a['severity'],source_image_id=a['source_image_id'],from_config=a['config_id'],to_config=b['config_id'],
            comparison='larger parameter minus smaller parameter')
        for metric in METRICS+('runtime_median_ms',): r['change_'+metric]=difference(b[metric],a[metric])
        result.append(r)
    return result

def rankings(rows,pooled=False):
    result=exp1_rankings(rows,pooled)
    data=[dict(r,severity='all') if pooled else r for r in rows if r['record_type']=='restoration']
    for labels,cell in sorted(groups(data,['degradation_type','severity']).items()):
        configurations=groups(cell,['config_id']); docs={r['source_image_id'] for r in cell}
        common=sorted(d for d in docs if all(
            any(r['source_image_id']==d for r in observations) and
            all(r['mse'] is not None and math.isfinite(r['mse']) for r in observations if r['source_image_id']==d)
            for observations in configurations.values()))
        table=summarize([r for r in cell if r['source_image_id'] in common],['config_id'])
        def key(r):
            secondary=[r[k] for k in ('ssim_mean','psnr_db_mean','edge_f1_t0_mean')]
            return (r['mse_mean'],)+tuple(-v if v is not None else math.inf for v in secondary)+(r['runtime_median_ms_median'] if r['runtime_median_ms_median'] is not None else math.inf,r['config_id'])
        for rank,r in enumerate(sorted(table,key=key),1):
            result.append(dict(degradation_type=labels[0],severity=labels[1],objective='mse',config_id=r['config_id'],
                rank=rank,documents=len(common),excluded_documents=sorted(docs-set(common)),objective_value=r['mse_mean'],
                psnr_tiebreak_documents=len(common),note='Lower MSE; shared finite complete-document cohort'))
    return result

def pareto_rows(summary,metric):
    """Descriptive nondominance: higher quality and lower current median latency."""
    data=[r for r in summary if r['config_id']!='baseline']
    result=[]
    for r in data:
        quality=r.get(metric+'_mean'); runtime=r.get('runtime_median_ms_median')
        valid=(quality is not None and runtime is not None and math.isfinite(quality) and math.isfinite(runtime)
               and r[metric+'_valid']==r['documents'] and r['runtime_median_ms_valid']==r['documents'])
        dominators=[]
        if valid:
            for other in data:
                q=other.get(metric+'_mean'); t=other.get('runtime_median_ms_median')
                if q is None or t is None or other[metric+'_valid']!=r['documents'] or other['runtime_median_ms_valid']!=r['documents']: continue
                if q>=quality and t<=runtime and (q>quality or t<runtime): dominators.append(other['config_id'])
        result.append(dict(degradation_type=r['degradation_type'],severity=r.get('severity','all'),
            config_id=r['config_id'],objective=metric,documents=r['documents'],quality_mean=quality,
            runtime_document_median_ms=runtime,eligible=valid,nondominated=valid and not dominators,
            dominated_by=sorted(dominators),interpretation='Descriptive grid means/medians only; no significance or universal dominance claim'))
    return result

def objective_cases(rows):
    from experiments.formal.exports import select
    by_id={r['case_id']:r for r in rows}
    selected=select(rows,'full'); result=[]
    for cid,reasons in sorted(selected.items()):
        objective=[s for s in reasons if not s.startswith(('anchor_','method_coverage'))]
        if not objective: continue
        r=by_id[cid]
        result.append(dict(case_id=cid,source_image_id=r['source_image_id'],degradation_type=r['degradation_type'],
            severity=r['severity'],config_id=r['config_id'],domain=r['domain'],reasons=objective,
            **{k:r[k] for k in METRICS+tuple('delta_'+m for m in METRICS)},tolerance_gap=r['tolerance_gap']))
    return result

def analysis_tables(rows):
    output={}
    for prefix,data in [('',rows),('without_001_',[r for r in rows if r['source_image_id']!='dev_clean_001'])]:
        for name,keys in [('configuration_summary',['degradation_type','severity','config_id']),
                          ('degradation_config_summary',['degradation_type','config_id']),
                          ('method_summary',['degradation_type','severity','processing_method']),
                          ('pooled_method_summary',['degradation_type','processing_method']),
                          ('document_summary',['source_image_id','degradation_type','config_id']),
                          ('dimension_runtime_summary',['width','height','processing_method']),
                          ('overall_config_summary',['config_id'])]:
            output[prefix+name]=summarize(data,keys)
        output[prefix+'rankings']=rankings(data)+rankings(data,pooled=True)
        pareto=[]
        for keys in (['degradation_type','severity'],['degradation_type']):
            table=output[prefix+('configuration_summary' if len(keys)==2 else 'degradation_config_summary')]
            for cell in groups(table,keys).values():
                for metric in ('ssim','psnr_db','edge_f1_t0','edge_f1_t1'): pareto+=pareto_rows(cell,metric)
        output[prefix+'quality_runtime_pareto']=pareto
    output['paired_parameter_effects']=parameter_effects(rows)
    output['objective_cases']=objective_cases(rows)
    domain_ranks=[]
    for domain in ('spatial','frequency'):
        data=[r for r in rows if r['domain']==domain]
        domain_ranks += [dict(r,domain=domain) for r in rankings(data)+rankings(data,pooled=True)]
    output['domain_rankings']=domain_ranks
    return output

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,default=RUN)
    parser.add_argument('--receipt',type=Path,default=RECEIPT)
    parser.add_argument('--output',type=Path,default=OUT)
    parser.add_argument('--verify-only',action='store_true')
    args=parser.parse_args(argv); guard=HeldoutGuard().install()
    rows,samples,report=verify_run(args.run,args.receipt)
    print('Integrity passed: 1536 records, 7200 fresh samples, 960 exact inherited quality records;',report['representative_restorations'],'representatives',flush=True)
    if args.verify_only: return
    out=args.output.absolute(); allowed=ROOT/'outputs/formal_experiments/experiment_3_analysis'
    check(out.resolve()==out and out.is_relative_to(allowed) and out!=allowed,'Use a separate Exp3 analysis directory')
    check(not out.exists(),'Refuse to overwrite an existing analysis directory'); out.mkdir(parents=True)
    atomic_json(out/'integrity_verification.json',report)
    tables=analysis_tables(rows)
    for name,data in tables.items(): write_csv(out/(name+'.csv'),data)
    runtime,flags,gaps,phases=timing_analysis(rows,samples,args.run)
    write_csv(out/'runtime_sample_summary.csv',runtime)
    if flags: write_csv(out/'runtime_screening_flags.csv',flags)
    if gaps: write_csv(out/'observer_gaps.csv',gaps)
    atomic_json(out/'timing_phases.json',phases)
    write_csv(out/'cutoff_inventory.csv',[dict(case_id=r['case_id'],source_image_id=r['source_image_id'],
        input_variant_id=r['input_variant_id'],config_id=r['config_id'],height=r['height'],width=r['width'],
        c=r['c'],resolved_cutoff=r['resolved_cutoff'],units=r['cutoff_units']) for r in rows if r['c'] is not None])
    from experiments.formal_exp3_figures import render
    diagnostics=render(rows,tables,args.run,out)
    check(report['raw_file_hashes']=={p.relative_to(args.run).as_posix():file_hash(p) for p in sorted(args.run.rglob('*')) if p.is_file()},'Raw run changed')
    import platform,importlib.metadata
    atomic_json(out/'analysis_manifest.json',dict(status='complete',raw_file_hashes=report['raw_file_hashes'],
        code_hashes={p:file_hash(ROOT/p) for p in ['experiments/analyze_formal_experiment_3.py','experiments/formal_exp3_figures.py','experiments/analyze_formal_experiment_1.py']},
        environment=dict(python=platform.python_version(),packages={p:importlib.metadata.version(p) for p in ['numpy','opencv-python','matplotlib']}),
        historical_receipt_sha256=file_hash(args.receipt),diagnostic_work=diagnostics,
        methodology='Equal-document means; population SD; paired gains; case/document median fresh timings; 15-source sensitivity; descriptive Pareto fronts.',
        guard=guard.report(),derived_file_hashes={p.relative_to(out).as_posix():file_hash(p) for p in sorted(out.rglob('*')) if p.is_file()}))
    print('Analysis complete:',out,flush=True)

if __name__=='__main__': main()
