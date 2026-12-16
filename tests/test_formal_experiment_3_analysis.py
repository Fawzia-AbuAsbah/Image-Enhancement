"""Synthetic-table verification; no restoration/benchmark or held-out reads."""
from copy import deepcopy
from types import SimpleNamespace
import math
import pytest

from experiments import analyze_formal_experiment_3 as a

def row(doc='A',cid='mean_3',severity='mild',quality=.8,latency=10.,**extra):
    method=cid.rsplit('_',1)[0]
    r=dict(case_id=f'{doc}_{cid}_{severity}',input_variant_id=f'{doc}_{severity}',source_image_id=doc,
        degradation_type='gaussian_noise',severity=severity,record_type='restoration',config_id=cid,
        processing_method=method,domain='frequency' if 'lowpass' in cid else 'spatial',c=40 if 'lowpass' in cid else None,
        mse=100.,psnr_db=20.,ssim=quality,edge_f1_t0=.7,edge_f1_t1=.9,tolerance_gap=.2,
        runtime_median_ms=latency,runtime_mean_ms=latency,runtime_min_ms=latency,runtime_max_ms=latency,runtime_std_ms=0.,
        width=700,height=900,quality_origin='new',quality_seconds=1.)
    r.update({'delta_'+m:0. for m in a.METRICS}); r.update(extra); return r

def test_document_weighting_and_paired_gains():
    data=[row('A',quality=.9),row('A',severity='moderate',quality=.9),row('A',severity='severe',quality=.9),row('B',quality=.3)]
    before=deepcopy(data)
    s=a.summarize(data,['config_id'])[0]
    assert s['ssim_mean']==pytest.approx(.6) and s['ssim_sd']==pytest.approx(.3)
    assert data==before and s['documents']==2
    assert a.difference(2,3)==-1 and a.difference('inf','inf') is None

def test_mse_rank_is_lower_and_distinct_from_mean_psnr():
    data=[row(cid='mean_3',mse=100,psnr_db=30),row(cid='mean_5',mse=50,psnr_db=25)]
    ranks=a.rankings(data)
    assert next(r['config_id'] for r in ranks if r['objective']=='mse' and r['rank']==1)=='mean_5'
    assert next(r['config_id'] for r in ranks if r['objective']=='psnr_db' and r['rank']==1)=='mean_3'
    assert ranks==a.rankings(list(reversed(data)))

def test_mse_rank_survives_infinite_psnr_and_undefined_edges():
    data=[row(mse=0,psnr_db=math.inf,edge_f1_t0=None,edge_f1_t1=None)]
    ranks=a.rankings(data)
    assert next(r for r in ranks if r['objective']=='mse')['rank']==1
    assert next(r for r in ranks if r['objective']=='psnr_db')['rank'] is None

def test_descriptive_pareto_and_incomplete_coverage():
    data=a.summarize([row(cid='mean_3',quality=.9,latency=5),row(cid='mean_5',quality=.8,latency=10),
        row(cid='mean_7',quality=.95,latency=50)],['degradation_type','severity','config_id'])
    front={r['config_id']:r for r in a.pareto_rows(data,'ssim')}
    assert front['mean_3']['nondominated'] and front['mean_7']['nondominated']
    assert front['mean_5']['dominated_by']==['mean_3']
    data[0]['ssim_valid']=0
    assert not a.pareto_rows(data,'ssim')[0]['eligible']

def test_parameter_changes_are_within_matching_input_and_method():
    data=[]
    for method in a.METHODS:
        for p in ((40,80,160) if method.endswith('lowpass') else (3,5,7)):
            data.append(row(cid=f'{method}_{p}',quality=p/200,psnr_db=float(p)))
    result=a.parameter_effects(data)
    assert len(result)==5
    for r in result:
        expected=120 if r['processing_method'].endswith('lowpass') else 4
        assert r['change_psnr_db']==expected
        assert r['comparison']=='larger parameter minus smaller parameter'

@pytest.mark.parametrize('c',[40,80,160])
def test_cutoff_records_full_precision(c):
    d0=c/700*2551
    case=SimpleNamespace(c=c,method='ideal_lowpass',height=3295,width=2551,resolved_cutoff=d0,
                         parameters={'cutoff':d0,'filter_type':'ideal_lowpass'})
    r={'c':c,'resolved_cutoff':d0,'cutoff_units':'FFT-bin distance'}
    a.validate_cutoff(case,r)
    with pytest.raises(ValueError,match='scaling'): a.validate_cutoff(case,dict(r,resolved_cutoff=round(d0)))
    with pytest.raises(ValueError,match='units'): a.validate_cutoff(case,dict(r,cutoff_units='cycles/pixel'))

def test_highpass_rejected():
    case=SimpleNamespace(c=40,method='ideal_highpass')
    with pytest.raises(ValueError,match='Unapproved'): a.validate_cutoff(case,{})

def test_inherited_quality_exact_and_fresh_timing_provenance():
    case=SimpleNamespace(method='mean',c=None)
    old={'scores':{'mse':10.,'psnr_db':20.},'historical_case_id':'CE2_x','pixel_hash':'abc',
         'source_sha256':'ref','input_sha256':'noise'}
    r=dict(quality_origin='historical',reused_from_case='CE2_x',quality_environment_id='old-env',
        timing_environment_id='new-env',timing_origin='new',output_pixel_sha256='abc',
        source_sha256='ref',input_sha256='noise',mse=10.,psnr_db=20.)
    a.inherited_check(r,case,old,'old-env','new-env')
    with pytest.raises(ValueError,match='quality differs'): a.inherited_check(dict(r,mse=11.),case,old,'old-env','new-env')
    with pytest.raises(ValueError,match='Timing environment'): a.inherited_check(dict(r,timing_environment_id='old-env'),case,old,'old-env','new-env')
    with pytest.raises(ValueError,match='must not be inherited'):
        a.inherited_check(dict(r,runtime=1),case,dict(old,scores=dict(old['scores'],runtime=1)),'old-env','new-env')

def test_frequency_quality_is_new():
    case=SimpleNamespace(method='gaussian_lowpass',c=80)
    r=dict(quality_origin='new',reused_from_case=None,quality_environment_id='new',timing_environment_id='new',timing_origin='new')
    a.inherited_check(r,case,None,'historical','new')
    with pytest.raises(ValueError,match='not new'): a.inherited_check(dict(r,quality_origin='historical'),case,None,'historical','new')

def test_metric_phase_screening_does_not_compare_copy_with_scoring(monkeypatch):
    data=[row('A',quality_origin='historical',quality_seconds=1e-6),row('B',quality_origin='historical',quality_seconds=1e-6),
          row('C',cid='ideal_lowpass_40',quality_origin='new',quality_seconds=2.)]
    monkeypatch.setattr(a,'exp1_timing_analysis',lambda *args:([],[],[],{'screened_long_metric_phases':['old artifact']}))
    _,_,_,phases=a.timing_analysis(data,[],None)
    assert phases['screened_long_metric_phases']==[]
    assert phases['quality_phase_by_origin']['historical']['records']==2
    assert 'No sleep' in phases['user_report']

def test_visual_selection_is_deterministic_and_requires_saved_outputs():
    from experiments.formal_exp3_figures import visual_selection
    r=row('dev_clean_002','mean_3')
    t={'objective_cases':[dict(case_id=r['case_id'],reasons=['failure_min_ssim_gain'])]}
    assert visual_selection([r],t,{r['case_id']:object()})=={r['case_id']:['failure_min_ssim_gain']}
    with pytest.raises(ValueError,match='lacks a saved'): visual_selection([r],t,{})

def test_verify_only_never_analyzes_or_filters(monkeypatch):
    from experiments.formal import numerics
    monkeypatch.setattr(a,'verify_run',lambda *args:([],[],{'representative_restorations':77}))
    monkeypatch.setattr(a,'analysis_tables',lambda *args:pytest.fail('Analysis ran'))
    monkeypatch.setattr(numerics,'measure',lambda *args:pytest.fail('Filter benchmark ran'))
    a.main(['--verify-only'])
def test_module_has_single_entrypoint_and_unique_definitions():
    import ast
    from pathlib import Path
    import experiments.analyze_formal_experiment_3 as module
    tree=ast.parse(Path(module.__file__).read_text(encoding='utf-8'))
    names=[node.name for node in tree.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))]
    assert len(names)==len(set(names))
    assert sum(isinstance(node,ast.If) and '__name__' in ast.unparse(node.test) for node in tree.body)==1

