"""Saved-score Phase 6C audit tests; no restoration, timing, or dataset reads."""
from copy import deepcopy
import json
import math
import pytest
from experiments import analyze_experiment_4 as a
from experiments.controlled4.design import CONFIGS,ORDERS,CELLS
from experiments.controlled4.analysis import decision,review_decision
from experiments.formal.design import SOURCES


def fixture_rows():
    result=[]
    for doc in SOURCES:
        for noise,intensity,severity in CELLS:
            for k in ('baseline',)+CONFIGS:
                values=dict(mse=100.,psnr_db=20.,ssim=.5 if k=='baseline' else .6,edge_f1_t0=.8,edge_f1_t1=.95)
                result.append(dict(source_image_id=doc,noise_type=noise,intensity_type=intensity,severity=severity,
                    degradation_type=noise+'+'+intensity,config_id=k,case_id=doc+'__'+noise+'__'+intensity+'__'+severity+'__'+k,
                    input_variant_id=doc+'__'+noise+'__'+intensity+'__'+severity,case_status='success',
                    record_type='baseline' if k=='baseline' else 'restoration',runtime_median_ms=None if k=='baseline' else 10.,
                    output_pixel_sha256=k,filter_wall_seconds=.006,quality_seconds=.002,hash_seconds=.001,load_seconds=.001,
                    tolerance_gap=.15,**values,**{'delta_'+m:0. for m in a.QUALITY}))
    return result


def test_equal_document_weighting_and_pair_alignment():
    data=[{'source_image_id':'A','ssim':.8},{'source_image_id':'A','ssim':.8},{'source_image_id':'B','ssim':.2}]
    assert a.mean(data,'ssim')==pytest.approx(.5)
    rows=fixture_rows(); before=deepcopy(rows)
    assert a.comparison(rows,'G','baseline')['ssim']==pytest.approx(.1)
    assert rows==before
    with pytest.raises(ValueError,match='Unpaired'): a.comparison(rows[1:],'G','baseline')


@pytest.mark.parametrize('n',[16,15])
def test_audit_gates_exactly_match_frozen_eligibility(n):
    rows=[r for r in fixture_rows() if n==16 or r['source_image_id']!='dev_clean_001']
    for r in rows:
        if r['config_id']=='G' and a.cell(r)==CELLS[0]: r['psnr_db']=19.4
        if r['config_id']=='MGS': r['ssim']=.7
    documents=SOURCES if n==16 else SOURCES[1:]
    original=decision(rows,documents); audit=a.gate_audit(rows); ablations=a.ablation_audit(rows)
    for r in original['assessments']:
        gates=[x for x in audit if x['config_id']==r['config_id']]
        assert r['eligible']==all(x['all_cell_checks_pass'] and x['pooled_ssim_pass'] for x in gates)
        if r['config_id'] in ORDERS:
            checks=[x for x in ablations if x['config_id']==r['config_id']]
            assert r['added_stage_justified']==all(x[k] for x in checks for k in ['pooled_ssim_pass','cell_ssim_pass','cell_exact_pass','cell_psnr_pass'])


def test_nonfinite_gate_is_indeterminate_not_zero_or_pass():
    rows=fixture_rows(); rows[1]['psnr_db']='inf'
    audit=a.gate_audit(rows)
    assert any(r['cell_psnr_pass'] is None for r in audit)
    assert decision(rows,SOURCES)['status']=='blocked'


def test_complete_simplicity_audit_and_no_threshold_adjustment():
    rows=fixture_rows()
    for r in rows:
        if r['config_id']=='MG': r['ssim']=.604
    review=review_decision(rows); audit=a.simplicity_audit(rows,review)
    assert review['primary']['highest_ssim_candidate']=='MG' and review['primary']['candidate']=='G'
    assert len(audit)==3*8
    assert all(r['pooled_noninferiority'] and r['cell_noninferiority'] for r in audit)
    assert review['automatic_freeze'] is False


def test_metric_disagreements_preserve_missing_deltas():
    rows=fixture_rows()[:2]; r=rows[1]
    r.update(delta_ssim=.01,delta_psnr_db=-1.,delta_edge_f1_t0=-.02)
    notes=a.disagreements(rows)[0]['reasons']
    assert 'SSIM gain with PSNR loss' in notes and 'SSIM gain with exact-edge loss' in notes
    r['delta_psnr_db']=None
    assert 'SSIM gain with PSNR loss' not in a.disagreements(rows)[0]['reasons']


def test_equal_output_groups_do_not_manufacture_order_effects():
    rows=fixture_rows()
    for r in rows:
        if r['config_id'] in ORDERS: r['output_pixel_sha256']='same'
    grouped=a.equal_outputs(rows)
    assert len(grouped)==128*3 and all(r['equal'] for r in grouped)
    next(r for r in rows if r['config_id']=='MGS')['output_pixel_sha256']='different'
    assert sum(not r['equal'] for r in a.equal_outputs(rows))==2


def test_timing_retains_all_samples_and_separates_wall_export(tmp_path):
    rows=fixture_rows(); samples=[]
    for r in rows:
        if r['config_id']=='baseline': continue
        for rep in range(1,6):
            value=200. if not samples and rep==1 else 10.
            samples.append(dict(case_id=r['case_id'],runtime_ms=value,repetition_index=rep))
    (tmp_path/'run_manifest.json').write_text(json.dumps(dict(started='2026-12-17T10:00:00+00:00',segments=[dict(end='2026-12-17T10:01:40+00:00',export_seconds=5.,checkpoint_seconds=2.)])))
    (tmp_path/'resource_summary.json').write_text(json.dumps(dict(recorded_segment_seconds=100.)))
    runtime,flags,phases=a.timing(rows,samples,tmp_path)
    assert sum(r['samples'] for r in runtime)==7040 and len(flags)==1
    assert phases['measured_sample_seconds']==pytest.approx(sum(r['runtime_ms'] for r in samples)/1000)
    assert phases['manifest_elapsed_wall_seconds']==100 and phases['export_seconds']==5.


def test_analysis_requires_new_separate_directory_before_writes(monkeypatch,tmp_path):
    monkeypatch.setattr(a,'verify_complete',lambda *args:([],[],{}))
    with pytest.raises(ValueError,match='new Exp4 analysis'): a.main(['--output',str(tmp_path/'unrelated')])
