"""Phase 6C: read-only analysis of the completed Exp4; never restores or times."""
import argparse
import math
import statistics as st
from pathlib import Path
from itertools import combinations
from experiments.controlled4.design import CONFIGS,ORDERS,CELLS,MARGINS
from experiments.controlled4.analysis import cell,proper,ge,finite,tables,review_decision
from experiments.formal.inputs import ROOT,HeldoutGuard,file_hash,read_csv
from experiments.formal.numerics import QUALITY,number,delta
from experiments.formal.checkpoint import atomic_json,write_csv,read_json
from experiments.analyze_formal_experiment_1 import describe

RUN=ROOT/'outputs/formal_experiments/experiment_4/full/phase5f_exp4'
INPUTS=ROOT/'outputs/formal_experiments/experiment_4/inputs/phase5f_inputs'
OUT=ROOT/'outputs/formal_experiments/experiment_4_analysis/phase6c_exp4'

def mean(data,metric):
    if not data or any(not finite(r[metric]) for r in data): return None
    docs={r['source_image_id'] for r in data}
    return st.fmean(st.fmean(number(r[metric]) for r in data if r['source_image_id']==d) for d in sorted(docs))

def gate(value,bound): return None if value is None else ge(value,bound)

def comparison(rows,left,right,scope=None):
    """Equal-document means on identical source/input cells; no new scores."""
    data=[r for r in rows if scope is None or cell(r)==scope]
    a=[r for r in data if r['config_id']==left]; b=[r for r in data if r['config_id']==right]
    if {(r['source_image_id'],cell(r)) for r in a}!={(r['source_image_id'],cell(r)) for r in b}:
        raise ValueError('Unpaired comparison')
    return {m:delta(mean(a,m),mean(b,m)) for m in QUALITY}

def gate_audit(rows):
    """Expose each literal approved inequality; selection uses frozen implementation."""
    output=[]
    for config in CONFIGS:
        gain=comparison(rows,config,'baseline')
        for c in CELLS:
            change=comparison(rows,config,'baseline',c)
            checks=dict(pooled_ssim_pass=gate(gain['ssim'],MARGINS['min_gain']),
                cell_ssim_pass=gate(change['ssim'],MARGINS['cell_ssim']),
                cell_exact_pass=gate(change['edge_f1_t0'],MARGINS['cell_edge']),
                cell_psnr_pass=gate(change['psnr_db'],MARGINS['cell_psnr']))
            output.append(dict(config_id=config,noise_type=c[0],intensity_type=c[1],severity=c[2],
                pooled_ssim_gain=gain['ssim'],**{'delta_'+m:v for m,v in change.items()},**checks,
                all_cell_checks_pass=all(v for k,v in checks.items() if k!='pooled_ssim_pass')))
    return output

def ablation_audit(rows):
    output=[]
    for order in ORDERS:
        for control in proper(order):
            pooled=comparison(rows,order,control)
            for c in CELLS:
                gain=comparison(rows,order,control,c)
                checks=dict(pooled_ssim_pass=gate(pooled['ssim'],MARGINS['min_gain']),
                    cell_ssim_pass=gate(gain['ssim'],MARGINS['cell_ssim']),
                    cell_exact_pass=gate(gain['edge_f1_t0'],MARGINS['cell_edge']),
                    cell_psnr_pass=gate(gain['psnr_db'],MARGINS['cell_psnr']))
                output.append(dict(config_id=order,ablation=control,noise_type=c[0],intensity_type=c[1],severity=c[2],
                    pooled_ssim_gain=pooled['ssim'],**{'delta_'+m:v for m,v in gain.items()},**checks))
    return output

def simplicity_audit(rows,review):
    primary=review['primary']; best=primary.get('highest_ssim_candidate')
    if best is None: return []
    assessments={r['config_id']:r for r in primary['assessments']}; output=[]
    for k,r in assessments.items():
        if len(k)>=len(best): continue
        pooled=comparison(rows,k,best)
        for c in CELLS:
            gains=comparison(rows,k,best,c)
            margins={'ssim':MARGINS['simple_ssim'],'psnr_db':MARGINS['simple_psnr'],'edge_f1_t0':MARGINS['simple_edge']}
            output.append(dict(config_id=k,highest_ssim_candidate=best,noise_type=c[0],intensity_type=c[1],severity=c[2],
                eligible=r['eligible'],pooled_noninferiority=all(ge(pooled[m],-v) for m,v in margins.items()),
                cell_noninferiority=all(ge(gains[m],-v) for m,v in margins.items()),**{'delta_'+m:v for m,v in gains.items()}))
    return output

def disagreements(rows):
    result=[]
    for r in rows:
        if r['record_type']=='baseline': continue
        reasons=[]
        if finite(r['delta_ssim']) and finite(r['delta_psnr_db']) and number(r['delta_ssim'])>1e-12 and number(r['delta_psnr_db']) < -1e-12: reasons.append('SSIM gain with PSNR loss')
        if finite(r['delta_ssim']) and number(r['delta_ssim'])>1e-12 and finite(r['delta_edge_f1_t0']) and number(r['delta_edge_f1_t0']) < -1e-12: reasons.append('SSIM gain with exact-edge loss')
        if finite(r['tolerance_gap']) and number(r['edge_f1_t1'])>=.9 and number(r['tolerance_gap'])>1e-12: reasons.append('Tolerant >=0.90 with lower exact F1; descriptive, not a gate')
        if reasons:
            result.append(dict(case_id=r['case_id'],source_image_id=r['source_image_id'],config_id=r['config_id'],
                noise_type=r['noise_type'],intensity_type=r['intensity_type'],severity=r['severity'],reasons=reasons,
                **{m:r[m] for m in QUALITY},**{'delta_'+m:r['delta_'+m] for m in QUALITY},tolerance_gap=r['tolerance_gap']))
    return result

def equal_outputs(rows):
    by_input={}
    for r in rows: by_input.setdefault(r['input_variant_id'],{})[r['config_id']]=r
    return [dict(input_variant_id=vid,left_config=a,right_config=b,equal=group[a]['output_pixel_sha256']==group[b]['output_pixel_sha256'])
        for vid,group in sorted(by_input.items()) for a,b in combinations(ORDERS,2)]

def timing(rows,samples,run):
    by_case={r['case_id']:r for r in rows}; results=[]; flags=[]
    for config in CONFIGS:
        data=[s for s in samples if by_case[s['case_id']]['config_id']==config]
        cell=[r for r in rows if r['config_id']==config]
        doc_medians=[st.median(r['runtime_median_ms'] for r in cell if r['source_image_id']==doc) for doc in sorted({r['source_image_id'] for r in cell})]
        results.append(dict(config_id=config,cases=len(cell),samples=len(data),protocol_latency_ms=st.median(doc_medians),
            **describe([s['runtime_ms'] for s in data])))
        for s in data:
            med=by_case[s['case_id']]['runtime_median_ms']
            if s['runtime_ms']>10*med: flags.append(dict(s,ratio=s['runtime_ms']/med,rule='>10x own case median; retained'))
    m=read_json(run/'run_manifest.json'); resource=read_json(run/'resource_summary.json')
    from datetime import datetime
    wall=(datetime.fromisoformat(m['segments'][-1]['end'])-datetime.fromisoformat(m['started'])).total_seconds()
    phases=dict(manifest_elapsed_wall_seconds=wall,recorded_segment_seconds=resource['recorded_segment_seconds'],
        measured_sample_seconds=sum(s['runtime_ms'] for s in samples)/1000,
        **{k:sum(r[k] for r in rows) for k in ['filter_wall_seconds','quality_seconds','hash_seconds','load_seconds']},
        checkpoint_seconds=sum(s.get('checkpoint_seconds',0) for s in m['segments']),
        export_seconds=sum(s.get('export_seconds',0) for s in m['segments']),resource=resource,
        timing_origin='All samples newly measured complete sequences, one warmup and five samples; no historical timing.',
        scope='Manifest wall includes export after last numerical checkpoint; input-generation and CLI preflight are separate.',
        anomaly_attribution='No event-aligned cause inferred; all samples retained.')
    phases['unisolated_segment_overhead_seconds']=phases['recorded_segment_seconds']-sum(phases[k] for k in
        ['filter_wall_seconds','quality_seconds','hash_seconds','load_seconds','checkpoint_seconds','export_seconds'])
    return results,flags,phases

def verify_complete(run,inputs):
    from experiments.controlled4.inputs import MixedCatalog
    from experiments.controlled4.verify import verify
    catalog=MixedCatalog(inputs); rows,samples,report=verify(catalog,run,'full')
    if (len(rows),sum(r['record_type']=='baseline' for r in rows),len(samples))!=(1536,128,7040): raise ValueError('Unexpected complete matrix counts')
    for r in catalog.sources.values():
        if file_hash(ROOT/'dataset'/r['file_path'])!=r['sha256']: raise ValueError('Reference byte hash mismatch')
    for path,h in {(r['parent_path'],r['parent_sha256']) for r in catalog.variants.values()}:
        if file_hash(ROOT/path)!=h: raise ValueError('Intensity-parent byte hash mismatch')
    for r in rows:
        expected=math.inf if r['mse']==0 else 10*math.log10(65025/r['mse'])
        if not math.isclose(number(r['psnr_db']),expected,abs_tol=1e-12): raise ValueError('MSE/PSNR algebra inconsistency')
        for m in QUALITY+tuple('delta_'+m for m in QUALITY): r[m]=number(r[m])
    report.update(reference_byte_hashes_verified=16,parent_byte_hashes_verified=64)
    return rows,samples,report

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run',type=Path,default=RUN); p.add_argument('--inputs',type=Path,default=INPUTS)
    p.add_argument('--output',type=Path,default=OUT); args=p.parse_args(argv)
    guard=HeldoutGuard().install()
    from experiments.formal.runtime import configure_threads
    configure_threads()
    rows,samples,report=verify_complete(args.run,args.inputs)
    out=args.output.absolute(); base=ROOT/'outputs/formal_experiments/experiment_4_analysis'
    if out.resolve()!=out or not out.is_relative_to(base) or out==base or out.exists(): raise ValueError('Use a new Exp4 analysis directory')
    review=review_decision(rows); output=tables(rows)
    for prefix,data in [('',rows),('without_001_',[r for r in rows if r['source_image_id']!='dev_clean_001'])]:
        output[prefix+'eligibility_cells']=gate_audit(data); output[prefix+'ablation_cells']=ablation_audit(data)
        output[prefix+'eligibility_candidates']=review['primary' if not prefix else 'without_001'].get('assessments',[])
    output['simplicity_audit']=simplicity_audit(rows,review); output['metric_disagreements']=disagreements(rows)
    output['equal_outputs']=equal_outputs(rows)
    runtime,flags,phases=timing(rows,samples,args.run); output['runtime_summary']=runtime
    out.mkdir(parents=True)
    for name,data in output.items(): write_csv(out/(name+'.csv'),data)
    if flags: write_csv(out/'runtime_flags.csv',flags)
    atomic_json(out/'integrity_verification.json',report); atomic_json(out/'development_review.json',review)
    atomic_json(out/'timing_phases.json',phases)
    from experiments.experiment_4_figures import render
    render(rows,output,args.run,out)
    raw_now={p.relative_to(args.run).as_posix():file_hash(p) for p in args.run.rglob('*') if p.is_file()}
    if report['raw_hashes']!=raw_now: raise ValueError('Raw run changed')
    code=['experiments/analyze_experiment_4.py','experiments/experiment_4_figures.py','experiments/controlled4/analysis.py',
          'experiments/analyze_formal_experiment_1.py','experiments/analyze_formal_experiment_3.py']
    atomic_json(out/'analysis_manifest.json',dict(status='complete',raw_hashes=raw_now,
        code_hashes={p:file_hash(ROOT/p) for p in code},guard=guard.report(),
        restoration_calls=0,quality_evaluations=0,benchmark_calls=0,pipeline_frozen=False,
        derived_hashes={p.relative_to(out).as_posix():file_hash(p) for p in out.rglob('*') if p.is_file()}))
    print('Analysis complete:',out,flush=True)

if __name__=='__main__': main()
