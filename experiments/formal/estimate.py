"""Engineering extrapolation from a completed pilot, never quality-based tuning."""
from collections import defaultdict
import math
from pathlib import Path
import statistics as st

from .checkpoint import atomic_json,read_json,write_csv
from .inputs import read_csv

def estimate(pilot,full_inventory):
    pilot=Path(pilot)
    manifest=read_json(pilot/'run_manifest.json')
    if manifest['status']!='complete' or manifest['identity']['mode']!='pilot': raise ValueError('Completed isolated pilot required')
    rows=read_csv(pilot/'raw_results.csv')
    if len(rows)!=144: raise ValueError('Pilot count mismatch')
    full=read_json(full_inventory)['cases']
    if len(full)!=2304: raise ValueError('Complete Exp1/Exp3 planning inventory required')
    rates=defaultdict(list); phases=defaultdict(list)
    for r in rows:
        n=int(r['width'])*int(r['height'])
        frequency=bool(r['c'])
        work=n*math.log2(n) if frequency else n
        if r['record_type']=='restoration': rates[(r['study'],r['config_id'])].append(float(r['runtime_mean_ms'])/1000/work)
        for p in ('quality_seconds','hash_seconds','load_seconds'): phases[p].append(float(r[p])/n)
    totals=defaultdict(lambda:defaultdict(float))
    page_estimates=[]
    for c in full:
        n=c['width']*c['height']; study=c['study']; method=c['method']
        frequency=c['c'] is not None
        work=n*math.log2(n) if frequency else n
        algorithm=0
        if method!='baseline': algorithm=st.mean(rates[(study,c['config_id'])])*work*6
        # Full Exp3 reuses CE2 baseline/spatial quality, still retimes all restorations.
        new_quality=study=='exp1' or frequency
        components={'algorithm_seconds':algorithm,
            'quality_seconds':st.mean(phases['quality_seconds'])*n*new_quality,
            'hash_seconds':st.mean(phases['hash_seconds'])*n,
            'input_decode_reference_edge_seconds':st.mean(phases['load_seconds'])*n}
        for key,value in components.items(): totals[study][key]+=value
        page_estimates.append(dict(study=study,source_id=c['source_id'],config_id=c['config_id'],
            variant_id=c['variant_id'],estimated_seconds=sum(components.values()),**components))
    checkpoint=sum(s.get('checkpoint_seconds',0) for s in manifest['segments'])/144
    export=read_json(pilot/'export_summary.json')
    artifacts=read_csv(pilot/'artifact_manifest.csv')
    native=[r for r in artifacts if r['role']=='native_restoration']
    bpp=[int(r['bytes'])/(int(r['width'])*int(r['height'])) for r in native]
    for study,count,selected_bound in [('exp1',768,62),('exp3',1536,90)]:
        totals[study]['checkpoint_seconds']=checkpoint*count
        # Explicit conservative selected-output replay/export scaling, not all-output archiving.
        totals[study]['selected_replay_export_seconds']=export['seconds']/22*selected_bound
        subtotal=sum(totals[study].values())
        totals[study]['central_seconds']=subtotal
        totals[study]['planning_25pct_reserve_seconds']=subtotal*1.25
        totals[study]['planning_50pct_reserve_seconds']=subtotal*1.5
    numeric_bytes=sum(p.stat().st_size for p in pilot.rglob('*') if p.is_file() and 'representatives' not in p.parts)
    record=dict(method='Per-config pixel or Nlog2N scaling; new-quality reuse model; observed mean rates + 25–50% scheduling reserve',
        studies={k:dict(v) for k,v in totals.items()},
        combined_planning_seconds=[sum(v[f'planning_{reserve}pct_reserve_seconds'] for v in totals.values()) for reserve in (25,50)],
        pilot_numeric_bytes=numeric_bytes,pilot_visual_bytes=export['artifact_bytes'],
        numerical_extrapolation_bytes=numeric_bytes/144*2304,
        selected_native_output_bytes_range=[min(bpp)*8415000*152,max(bpp)*8415000*152],
        png_bytes_per_pixel_range=[min(bpp),max(bpp)],
        limitations=['Three shapes, one pilot severity per degradation; no statistical prediction interval.',
            'Largest native shape and several compression/text/severity patterns not benchmarked.',
            'Checkpoint identity/plan size grows in full runs; I/O extrapolation is approximate.',
            'Selected replay/export scaling assumes calibration cases approximate selected evidence; monitor actual storage.',
            'Pilot scores did not remove, retune or rank formal candidates.'])
    atomic_json(pilot/'full_cost_estimates.json',record)
    write_csv(pilot/'full_case_cost_estimates.csv',page_estimates)
    return record
