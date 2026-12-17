"""Saved-number analysis tests; no image transformations or metric evaluation."""
import math
from copy import deepcopy

import pytest

from experiments.analyze_experiment_5 import (
    QUALITY,describe,quantile,paired_cases,summarize,comparison,runtime,load_rows,RUN,assert_analysis_provenance)


def pair(doc,value=1.,stratum='single',condition='gaussian_noise',severity='moderate'):
    result=dict(source_image_id=doc,stratum=stratum,degradation_type=condition,severity=severity)
    for metric in QUALITY:
        result['baseline_'+metric]=value
        result['restored_'+metric]=value+1
        result['delta_'+metric]=1.
        result['change_'+metric]='worsened' if metric=='mse' else 'improved'
    return result


def test_nonfinite_coverage_is_not_replaced():
    d=describe([1,3,math.inf,-math.inf,None])
    assert d['mean']==2 and d['finite']==2 and d['missing']==1
    assert d['positive_infinite']==d['negative_infinite']==1
    assert describe([math.inf]*8)['mean'] is None
    assert describe([-math.inf]*8)['negative_infinite']==8


def test_nan_rejected():
    with pytest.raises(ValueError,match='NaN'):describe([math.nan])


def test_quantiles_and_document_dispersion():
    assert quantile([0,10],.25)==2.5
    assert describe([1,3])['sd']==1
    assert quantile([4],.75)==4


def test_equal_document_weighting_precedes_pooling():
    data=[pair('A',1) for _ in range(3)]+[pair('B',3)]
    r=next(r for r in summarize(data,['stratum']) if r['metric']=='ssim')
    assert r['baseline_mean']==2 and r['baseline_sd']==1
    assert r['cases']==4 and r['documents']==2 and r['improved']==4
    assert r['documents_improved']==2


def test_clean_infinities_and_deterioration_counts():
    r=pair('A',stratum='clean',condition='none',severity='none')
    r.update(baseline_psnr_db=math.inf,restored_psnr_db=10.,delta_psnr_db=-math.inf,change_psnr_db='worsened')
    out=next(x for x in summarize([r],['stratum']) if x['metric']=='psnr_db')
    assert out['baseline_mean'] is None and out['baseline_cases_positive_infinite']==1
    assert out['delta_mean'] is None and out['delta_cases_negative_infinite']==1
    assert out['worsened']==1 and out['worsened_pct_available']==100
    assert out['documents_worsened']==1 and out['documents_finite_delta']==0


def test_missing_edge_comparisons_have_explicit_denominator():
    a,b=pair('A'),pair('B');b.update(change_edge_f1_t0='unavailable',delta_edge_f1_t0=None)
    r=next(r for r in summarize([a,b],['stratum']) if r['metric']=='edge_f1_t0')
    assert r['available_comparisons']==1 and r['unavailable']==1 and r['improved_pct_available']==100


def test_strata_remain_distinct():
    rows=summarize([pair('A',stratum=s) for s in ('single','mixed','clean')],['stratum'])
    assert len(rows)==15 and {r['stratum'] for r in rows}=={'single','mixed','clean'}


def numerical_rows():
    return load_rows(RUN/'raw_results.csv')


def test_actual_saved_inventory_and_no_scoring(monkeypatch):
    import evaluation
    monkeypatch.setattr(evaluation,'evaluate_image',lambda *a,**k:pytest.fail('scoring forbidden'))
    data=paired_cases(numerical_rows())
    assert len(data)==192
    assert {s:sum(r['stratum']==s for r in data) for s in ('single','mixed','clean')}==dict(single=120,mixed=64,clean=8)
    assert all(r['documents']==8 for r in summarize(data,['stratum']))


def test_missing_baseline_and_duplicate_rejected():
    rows=numerical_rows()
    with pytest.raises(ValueError,match='Missing'):paired_cases(rows[1:])
    with pytest.raises(ValueError,match='Duplicate'):paired_cases(rows+[rows[0]])


def test_unpaired_metric_is_rejected():
    rows=deepcopy(numerical_rows());real=next(r for r in rows if r['stratum']=='real');real['mse']=1.
    with pytest.raises(ValueError,match='Unpaired'):paired_cases(rows)


def test_mismatched_pair_identity_rejected():
    rows=deepcopy(numerical_rows());rows[1]['severity']='other'
    with pytest.raises(ValueError,match='Mismatched'):paired_cases(rows)


def mixed(doc,value):
    return [pair(doc,value,'mixed',n+'+'+i,s) for n in ('gaussian_noise','salt_and_pepper')
            for i in ('low_contrast','uneven_illumination') for s in ('moderate','severe')]


def test_matched_cohorts_are_descriptive_not_paired_documents():
    result=comparison(mixed('development',1),mixed('heldout',2))
    assert len(result)==45
    assert all(r['heldout_minus_development_restored']==1 for r in result)
    with pytest.raises(ValueError,match='do not match'):comparison(mixed('D',1),mixed('H',2)[:-1])


def test_all_runtime_observations_retained_and_flagged():
    row=dict(case_id='case',source_image_id='A',stratum='single',degradation_type='noise',severity='severe',width='10',height='10')
    samples=[dict(case_id='case',repetition_index=i,runtime_ms=v) for i,v in enumerate([1,1,1,1,100],1)]
    manifest={'segments':[dict(start='2026-12-17T00:00:00+00:00',end='2026-12-17T00:00:05+00:00',seconds=5),
                          dict(start='2026-12-17T00:00:10+00:00',end='2026-12-17T00:00:15+00:00',seconds=5)]}
    cases_,summary,flags,clock=runtime([row],samples,manifest,{},{} )
    assert cases_[0]['mean']==20.8 and summary[0]['samples']==5 and len(flags)==1
    assert clock['samples_discarded']==0 and clock['measured_sample_seconds']==.104
    assert clock['timestamp_span_seconds']==15 and clock['between_segment_gap_seconds']==5
    assert clock['timestamp_active_segments_seconds']==10


def test_incomplete_runtime_repetitions_rejected():
    samples=[dict(case_id='x',runtime_ms=1,repetition_index=1)]
    with pytest.raises(ValueError,match='incomplete'):runtime([dict(case_id='x')],samples,{}, {},{})


def test_later_analysis_commit_does_not_rewrite_execution_head():
    original=dict(repository_head='execution',code_sha256={'numeric.py':'original'},environment={'numpy':'same'})
    current=dict(original,repository_head='later_analysis_commit')
    assert_analysis_provenance(current,original)
    assert original['repository_head']=='execution'


def test_later_numeric_code_or_dependency_drift_is_rejected():
    original=dict(repository_head='execution',code_sha256={'numeric.py':'original'},environment={'numpy':'same'})
    for current in (dict(original,code_sha256={'numeric.py':'changed'}),dict(original,environment={'numpy':'changed'})):
        with pytest.raises(ValueError,match='provenance'):assert_analysis_provenance(current,original)
