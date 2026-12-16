"""Paired practical-tolerance decisions, never statistical equivalence or freeze."""
import math
import statistics as st
from itertools import combinations
from experiments.formal.numerics import QUALITY,delta,number
from experiments.analyze_formal_experiment_1 import summarize
from .design import CONFIGS,ORDERS,CELLS,MARGINS

def cell(r): return (r['noise_type'],r['intensity_type'],r['severity'])
def finite(x): return x is not None and math.isfinite(number(x))
def ge(x,bound): return x>=bound-1e-12

def proper(order): return sorted({order[:i]+order[i+1:] for i in range(3)})

def decision(rows,documents):
    """Candidate for later human review only; missing/nonfinite gates block it."""
    expected={(d,c,k) for d in documents for c in CELLS for k in ('baseline',)+CONFIGS}
    indexed={(r['source_image_id'],cell(r),r['config_id']):r for r in rows}
    if len(indexed)!=len(rows) or set(indexed)!=expected or any(r.get('case_status')!='success' for r in rows):
        return dict(status='blocked',reason='Incomplete/duplicate/failed paired matrix',candidate=None)
    if any(not finite(r[k]) for r in rows for k in ('ssim','edge_f1_t0')):
        return dict(status='blocked',reason='Finite paired SSIM/exact F1 required throughout',candidate=None)
    if any(not finite(r['psnr_db']) for r in rows):
        return dict(status='blocked',reason='Nonfinite PSNR gate requires approved amendment',
            perfect_psnr_cases=sum(number(r['psnr_db'])==math.inf for r in rows),candidate=None)
    def mean(config,metric,c=None):
        per_doc=[st.fmean(number(indexed[d,x,config][metric]) for x in (CELLS if c is None else [c])) for d in documents]
        return st.fmean(per_doc)
    def latency(config):
        values=[st.median(indexed[d,c,config]['runtime_median_ms'] for c in CELLS) for d in documents]
        return st.median(values)
    def harms(a,b,bounds):
        return all(ge(mean(a,m,c)-mean(b,m,c),v) for c in CELLS for m,v in bounds.items())
    bounds={'ssim':MARGINS['cell_ssim'],'edge_f1_t0':MARGINS['cell_edge'],'psnr_db':MARGINS['cell_psnr']}
    records=[]
    for k in CONFIGS:
        eligible=ge(mean(k,'ssim')-mean('baseline','ssim'),MARGINS['min_gain']) and harms(k,'baseline',bounds)
        justified=k not in ORDERS or all(ge(mean(k,'ssim')-mean(a,'ssim'),MARGINS['min_gain']) and harms(k,a,bounds) for a in proper(k))
        records.append(dict(config_id=k,stages=len(k),eligible=eligible,added_stage_justified=justified,
            ssim=mean(k,'ssim'),psnr_db=mean(k,'psnr_db'),edge_f1_t0=mean(k,'edge_f1_t0'),latency_ms=latency(k),
            reason='eligible' if eligible else 'Baseline quality/harm margin failed'))
    def key(r): return (-r['ssim'],-r['psnr_db'],-r['edge_f1_t0'],r['latency_ms'],r['config_id'])
    qualified=sorted([r for r in records if r['eligible'] and r['added_stage_justified']],key=key)
    if not qualified:
        return dict(status='no_improvement',candidate='baseline',reason='No justified eligible processed configuration',assessments=records)
    best=qualified[0]; simpler=[]
    simple_bounds={'ssim':-MARGINS['simple_ssim'],'psnr_db':-MARGINS['simple_psnr'],'edge_f1_t0':-MARGINS['simple_edge']}
    for r in qualified:
        if r['stages']>=best['stages']: continue
        if all(ge(mean(r['config_id'],m)-mean(best['config_id'],m),v) for m,v in simple_bounds.items()) and harms(r['config_id'],best['config_id'],simple_bounds):
            simpler.append(r)
    chosen=min(simpler,key=lambda r:(r['stages'],)+key(r)) if simpler else best
    return dict(status='human_review_required',candidate=chosen['config_id'],highest_ssim_candidate=best['config_id'],
        ranked=[r['config_id'] for r in qualified],assessments=records,
        interpretation='Practical engineering tolerances; not statistical equivalence. No automatic freeze.')

def paired_tables(rows):
    """Raw matching pairs plus equal-document summaries; all metrics retained."""
    by_input={}
    for r in rows: by_input.setdefault(r['input_variant_id'],{})[r['config_id']]=r
    output=[]
    for vid,configs in sorted(by_input.items()):
        requested=set(combinations(ORDERS,2))
        requested.update((k,'baseline') for k in CONFIGS)
        requested.update((k,a) for k in ORDERS for a in proper(k))
        for a,b in sorted(requested):
            if a not in configs or b not in configs: continue
            x,y=configs[a],configs[b]
            changes={m:delta(x[m],y[m]) for m in QUALITY}
            output.append(dict(input_variant_id=vid,source_image_id=x['source_image_id'],degradation_type=x['degradation_type'],
                noise_type=x['noise_type'],intensity_type=x['intensity_type'],severity=x['severity'],config_id=a+'-vs-'+b,
                left_config=a,right_config=b,**changes,**{'delta_'+m:v for m,v in changes.items()},
                runtime_median_ms=delta(x.get('runtime_median_ms'),y.get('runtime_median_ms'))))
    return output

def tables(rows):
    result={}
    for prefix,data in [('',rows),('without_001_',[r for r in rows if r['source_image_id']!='dev_clean_001'])]:
        result[prefix+'configuration_summary']=summarize(data,['degradation_type','severity','config_id'])
        result[prefix+'pooled_summary']=summarize(data,['config_id'])
        result[prefix+'document_summary']=summarize(data,['source_image_id','config_id'])
        for name,keys in [('noise_summary',['noise_type','config_id']),('intensity_summary',['intensity_type','config_id']),
                          ('profile_summary',['severity','config_id'])]:
            result[prefix+name]=summarize(data,keys)
        from experiments.analyze_formal_experiment_3 import rankings
        result[prefix+'rankings']=rankings(data)+rankings(data,pooled=True)
        result[prefix+'overall_rankings']=rankings([dict(r,degradation_type='all',severity='all') for r in data])
        result[prefix+'paired_differences']=paired_tables(data)
        result[prefix+'paired_summary']=summarize(result[prefix+'paired_differences'],['degradation_type','severity','config_id'])
    return result

def review_decision(rows,visual_review=None):
    from experiments.formal.design import SOURCES
    primary=decision(rows,SOURCES)
    secondary=decision([r for r in rows if r['source_image_id']!='dev_clean_001'],SOURCES[1:])
    veto=primary.get('candidate')!=secondary.get('candidate')
    return dict(primary=primary,without_001=secondary,sensitivity_changed=veto,
        automatic_freeze=False,human_approval_required=True,
        visual_review=visual_review or 'pending',
        freeze_blocked=veto or visual_review!='no_erased_legible_characters',
        interpretation='Development evidence only; no held-out data, adaptive oracle or frozen pipeline.')
