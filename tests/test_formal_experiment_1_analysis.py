"""Pure synthetic-table analysis tests. No experiment or dataset image reads."""
from copy import deepcopy
import math
import pytest

from experiments import analyze_formal_experiment_1 as a

def row(doc,config='gamma_0.8',ssim=.5,psnr=20.,severity='mild',**extra):
    r=dict(source_image_id=doc,config_id=config,case_id=f'{doc}_{config}_{severity}',
        degradation_type='low_contrast',severity=severity,record_type='restoration',
        mse=100.,psnr_db=psnr,ssim=ssim,edge_f1_t0=.5,edge_f1_t1=.95,
        tolerance_gap=.45,runtime_median_ms=10.,runtime_mean_ms=10.,runtime_min_ms=9.,runtime_max_ms=11.,runtime_std_ms=1.)
    r.update({'delta_'+m:0. for m in a.METRICS}); r.update(delta_ssim=ssim-.4,delta_psnr_db=psnr-21)
    r.update(extra); return r

def test_document_weighting_prevents_pseudoreplication():
    data=[row('A',ssim=.9),row('A',ssim=.9,severity='severe'),row('A',ssim=.9,severity='moderate'),row('B',ssim=.3)]
    before=deepcopy(data); summary=a.summarize(data,['config_id'])[0]
    assert summary['ssim_mean']==pytest.approx(.6)
    assert summary['ssim_sd']==pytest.approx(.3)
    assert summary['documents']==2 and summary['records']==4 and data==before

def test_population_sd_median_range_and_iqr():
    d=a.describe([1,2,3,4])
    assert d['mean']==d['median']==2.5
    assert d['sd']==pytest.approx(math.sqrt(1.25))
    assert (d['min'],d['max'],d['q1'],d['q3'],d['iqr'])==(1,4,1.75,3.25,1.5)

def test_infinity_and_missing_are_not_zero():
    d=a.describe([None,math.inf,'-inf',2.])
    assert d['valid']==1 and d['missing']==1
    assert d['positive_infinite']==d['negative_infinite']==1 and d['mean']==2
    assert a.difference('inf','inf') is None
    assert a.difference('inf',1)==math.inf and a.difference(1,'inf')==-math.inf
    with pytest.raises(ValueError,match='NaN'): a.describe([math.nan])

def test_baseline_deltas_stay_missing():
    r=row('A',config='baseline',record_type='baseline')
    r.update({'delta_'+m:None for m in a.METRICS})
    s=a.summarize([r],['config_id'])[0]
    assert s['delta_ssim_mean'] is None and s['delta_ssim_case_missing']==1
    assert s['delta_ssim_improved_cases']==s['delta_ssim_worsened_cases']==0

def test_gain_directions_and_epsilon():
    data=[row('A',delta_mse=-1.,delta_ssim=.01),row('B',delta_mse=1.,delta_ssim=-.01),row('C',delta_mse=1e-13,delta_ssim=0.)]
    s=a.summarize(data,['config_id'])[0]
    for m in ('delta_mse','delta_ssim'):
        assert s[m+'_improved_cases']==s[m+'_worsened_cases']==s[m+'_unchanged_cases']==1

def test_runtime_hierarchy_preserves_all_five_sample_statistics():
    data=[row('A',runtime_median_ms=1.),row('A',severity='moderate',runtime_median_ms=3.),row('A',severity='severe',runtime_median_ms=100.),row('B',runtime_median_ms=9.)]
    s=a.summarize(data,['config_id'])[0]
    assert s['runtime_median_ms_median']==6.
    assert s['runtime_median_ms_mean']==6.

def test_rankings_shared_finite_cohort_and_determinism():
    data=[row('A','gamma_0.5',.9,math.inf),row('B','gamma_0.5',.8,25.),
          row('A','gamma_0.8',.7,30.),row('B','gamma_0.8',.6,20.)]
    ranks=a.rankings(data)
    assert ranks==a.rankings(list(reversed(data)))
    psnr=[r for r in ranks if r['objective']=='psnr_db']
    assert all(r['documents']==1 and r['excluded_documents']==['A'] for r in psnr)
    assert next(r for r in psnr if r['rank']==1)['config_id']=='gamma_0.5'
    ssim=[r for r in ranks if r['objective']=='ssim']
    assert all(r['documents']==2 for r in ssim)

def test_no_rank_when_common_cohort_is_empty():
    ranks=a.rankings([row('A','gamma_0.5',psnr=math.inf),row('A','gamma_0.8',psnr=30)])
    assert all(r['rank'] is None for r in ranks if r['objective']=='psnr_db')

def test_success_failure_ties_and_missing_categories():
    data=[row('A',ssim=.8),row('B',ssim=.2)]
    result=a.objective_cases(data)
    best=next(r for r in result if r['degradation_type']=='low_contrast' and r['reason']=='success_largest_ssim_gain')
    worst=next(r for r in result if r['degradation_type']=='low_contrast' and r['reason']=='failure_smallest_ssim_gain')
    assert best['source_image_id']=='A' and worst['source_image_id']=='B'
    assert all(r.get('status')=='no eligible paired finite case' for r in result if r['degradation_type']=='uneven_illumination')
    assert result==a.objective_cases(list(reversed(data)))

def test_sensitivity_keeps_primary_population():
    data=[row('dev_clean_001',ssim=.1),row('dev_clean_002',ssim=.9)]
    tables=a.analysis_tables(data)
    assert tables['configuration_summary'][0]['documents']==2
    assert tables['without_001_configuration_summary'][0]['documents']==1
    assert len(data)==2

def test_csv_comparison_checks_values_and_order():
    expected=[{'case_id':'a','x':None,'psnr':'inf','nested':{'x':1}}, {'case_id':'b','x':2}]
    actual=[{'case_id':'a','x':'','psnr':'inf','nested':'{"x":1}'},{'case_id':'b','x':'2'}]
    a.compare_csv(actual,expected)
    with pytest.raises(ValueError,match='content/order'): a.compare_csv(list(reversed(actual)),expected)

def test_import_and_verify_only_never_restore(monkeypatch):
    from experiments.formal import numerics
    monkeypatch.setattr(a,'verify_run',lambda path:([row('A')],[],{'records':768,'runtime_samples':3360,'representatives':54}))
    monkeypatch.setattr(a,'analysis_tables',lambda rows:pytest.fail('verify-only analyzed'))
    monkeypatch.setattr(numerics,'measure',lambda *a,**kw:pytest.fail('restoration executed'))
    a.main(['--verify-only'])
