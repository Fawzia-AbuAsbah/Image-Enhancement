"""Supported read-only CE2 verification; inherited quality never inherits timing."""
import contextlib
import io
from pathlib import Path
import runpy
import sys
import time

from .checkpoint import atomic_json, read_json
from .inputs import ROOT, file_hash, read_csv
from .design import DATA_HASH, VARIANT_HASH

def inventory(root=ROOT):
    return {p.relative_to(root).as_posix():file_hash(p) for p in sorted((root/'outputs/experiment_2').rglob('*')) if p.is_file()}

def contract_hashes(root=ROOT):
    return {p:file_hash(root/p) for p in ['evaluation.py','spatial_filters.py','src/validation.py',
        'experiments/experiment_2.py','experiments/experiment_2_config.json','experiments/analyze_experiment_2.py']}

def verify(destination,guard,root=ROOT):
    root=Path(root).resolve()
    destination=Path(destination).resolve()
    allowed=root/'outputs/formal_experiments/experiment_2_verification'
    if not destination.is_relative_to(allowed) or destination==allowed: raise ValueError('Use a new CE2 verification run directory')
    destination.mkdir(parents=True,exist_ok=False)
    before=inventory(root); start=time.perf_counter(); buffer=io.StringIO()
    old=sys.argv
    try:
        sys.argv=['experiments.analyze_experiment_2','--check','--replay']
        with contextlib.redirect_stdout(buffer): runpy.run_module('experiments.analyze_experiment_2',run_name='__main__')
    finally:
        sys.argv=old
        (destination/'verification.log').write_text(buffer.getvalue(),encoding='utf-8')
        if before!=inventory(root): raise ValueError('Historical artifacts changed')
    raw=read_csv(root/'outputs/experiment_2/raw_results.csv'); samples=read_csv(root/'outputs/experiment_2/runtime_samples.csv')
    report=dict(status='passed',command='python -m experiments.analyze_experiment_2 --check --replay',
                seconds=time.perf_counter()-start,records=len(raw),baselines=sum(r['record_type']=='baseline' for r in raw),
                restorations=sum(r['record_type']=='restoration' for r in raw),timing_samples=len(samples),derived_tables=26,
                historical_files=before,contract_hashes=contract_hashes(root),dataset_metadata_sha256=DATA_HASH,variant_metadata_sha256=VARIANT_HASH,
                guard=guard.report(),historical_environment=read_json(root/'outputs/experiment_2/environment.json'))
    atomic_json(destination/'verification.json',report)
    print(buffer.getvalue(),end='')
    return report

def load_quality(receipt,root=ROOT):
    receipt=Path(receipt)
    report=read_json(receipt)
    if report['status']!='passed' or report['historical_files']!=inventory(root):
        raise ValueError('Missing, failed or stale CE2 verification receipt')
    if report['contract_hashes']!=contract_hashes(root) or report['guard']['denied_attempts']:
        raise ValueError('CE2 metric/algorithm contract changed or guard audit failed')
    if (report['dataset_metadata_sha256'],report['variant_metadata_sha256'])!=(DATA_HASH,VARIANT_HASH):
        raise ValueError('CE2 input provenance changed')
    rows=read_csv(root/'outputs/experiment_2/raw_results.csv')
    result={}
    for r in rows:
        score={'reference_status':r['reference_status']}
        for k in ('mse','psnr_db','ssim'): score[k]=float(r[k]) if r[k] else None
        for t in (0,1):
            for k in ('edge_f1','edge_precision','edge_recall'):
                v=r[f'{k}_t{t}']; score[f'{k}_t{t}']=float(v) if v else None
            for k in ('reference_edge_count','processed_edge_count'): score[f'{k}_t{t}']=int(r[k])
            score[f'edge_status_t{t}']=r['edge_status']
        config='baseline' if r['processing_method']=='baseline' else r['processing_method']+'_'+r['kernel_size']
        result[(r['input_variant_id'],config)]={'scores':score,'pixel_hash':r['output_pixel_sha256'],
            'historical_case_id':r['case_id'],'source_sha256':r['source_sha256'],'input_sha256':r['input_sha256']}
    if len(result)!=960: raise ValueError('CE2 quality inventory mismatch')
    return result,report
