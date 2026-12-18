"""Phase 9: synthetic Studio fixtures and saved evidence only; no held-out readers."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from app_services import experiments as e, frozen_pipeline as fp, image_io
from ui import components, experiment_dashboard as dashboard, workspaces


def studio(monkeypatch):
    pixels=image_io.frozen(np.arange(31*43,dtype=np.uint8).reshape(31,43))
    doc=image_io.Document('synthetic.png','L','Synthetic development-only fixture',pixels)
    monkeypatch.setattr(workspaces,'source',lambda _: (doc,doc))
    def page():
        from ui.components import init
        from ui.workspaces import studio
        init(); studio()
    return AppTest.from_function(page,default_timeout=30).run(),pixels


def press(at,label):
    next(x for x in at.button if x.label==label).click().run()
    assert not at.exception


def test_frozen_mode_exact_intermediates_reference_and_downloads(monkeypatch):
    at,pixels=studio(monkeypatch)
    assert at.selectbox(key='w_pipeline_mode').value=='Exploratory pipeline'
    at.selectbox(key='w_pipeline_mode').set_value('Frozen Final Pipeline').run()
    assert not at.exception and not at.number_input
    assert not any(x.key=='w_method1' for x in at.selectbox)
    assert not any(x.label=='Add stage' for x in at.button)
    press(at,'Run pipeline')
    result=at.session_state['studio_run'][1]
    expected=fp.run_frozen(pixels)
    assert [(s.method,s.params()) for s in result.stages]==[
        ('median',{'kernel_size':3}),('gamma',{'gamma':.5})]
    assert np.array_equal(result.images[0],expected.images[0])
    assert np.array_equal(result.final,expected.final)
    assert any('Median 3×3 intermediate' in x.value for x in at.markdown)
    assert any('Final MG' in x.value for x in at.markdown)
    assert any('confirmed clean reference' in x.value for x in at.info)
    at.checkbox(key='w_known').check().run()
    press(at,'Run pipeline')
    assert at.session_state['studio_run'][2]['final']['reference_status']=='available'
    press(at,'Prepare downloads')
    files=at.session_state['exports'][1]
    config=json.loads(files['pipeline_config.json'])
    assert config['source']['configuration_sha256']==fp.CONFIG_SHA256
    assert len([k for k in files if k.startswith('intermediate/')])==2
    at.selectbox(key='w_pipeline_mode').set_value('Exploratory pipeline').run()
    assert not at.exception and 'studio_run' not in at.session_state and 'exports' not in at.session_state
    assert at.selectbox(key='w_method1')


def test_frozen_integrity_failure_disables_execution(monkeypatch):
    at,_=studio(monkeypatch)
    def fail(): raise fp.FrozenPipelineError('synthetic integrity mismatch')
    monkeypatch.setattr(workspaces,'frozen_stages',fail)
    at.selectbox(key='w_pipeline_mode').set_value('Frozen Final Pipeline').run()
    assert not at.exception and at.error
    assert next(b for b in at.button if b.label=='Run pipeline').disabled


@pytest.mark.parametrize('study,name,count',[
    ('exp4','pooled_summary',12),('exp4','eligibility_candidates',11),
    ('exp4','without_001_pooled_summary',12),('exp5','stratum_quality',15),
    ('exp5','clean_controls',8),('exp5','runtime_summary',51),
])
def test_saved_final_evidence(study,name,count):
    frame=e.load_table(study,name)
    if name=='runtime_summary':
        assert frame.loc[frame.scope=='workload','samples'].item()==970
    else:
        assert len(frame)==count
    assert e.load_image(study,e.STUDIES[study].figures[0]+'.png').startswith(b'\x89PNG')


def test_recovery_scope_and_counts():
    receipt=e.recovery()
    assert receipt['historical_failures']==2 and receipt['remaining_unresolved_failures']==0
    assert receipt['verified_counts']==dict(checkpoints=388,attempt_files=194,artifact_entries=305,
                                          representative_cases=61,native_stage_images=122)
    assert 'no fresh source' in receipt['scope']


def test_recovery_tampering_rejected(tmp_path,monkeypatch):
    original=e.ROOT
    for relative in ('outputs/'+e.EXP5_RUN+'/run_manifest.json',
                     'outputs/'+e.EXP5_RUN+'/recovery/integrity_receipt.json',
                     'outputs/'+e.STUDIES['exp5'].folder+'/analysis_manifest.json'):
        dest=tmp_path/relative; dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes((original/relative).read_bytes())
    monkeypatch.setattr(e,'ROOT',tmp_path)
    assert e.recovery()['remaining_unresolved_failures']==0
    path=tmp_path/'outputs'/e.EXP5_RUN/'recovery/integrity_receipt.json'
    path.write_bytes(path.read_bytes()+b' ')
    with pytest.raises(ValueError,match='checksum'): e.recovery()


def dashboard_app():
    def page():
        from ui.experiment_dashboard import dashboard
        dashboard()
    return AppTest.from_function(page,default_timeout=30).run()


@pytest.mark.parametrize('study',['exp4','exp5'])
def test_final_dashboard_no_processing_and_missing_local(monkeypatch,study):
    import degradation
    import evaluation
    from app_services import pipeline
    def forbidden(*args,**kwargs): pytest.fail('Dashboard ran processing')
    monkeypatch.setattr(pipeline,'run',forbidden)
    monkeypatch.setattr(fp,'run_frozen',forbidden)
    monkeypatch.setattr(evaluation,'evaluate_image',forbidden)
    monkeypatch.setattr(evaluation,'measure_runtime',forbidden)
    monkeypatch.setattr(degradation,'apply_gaussian_blur',forbidden)
    dashboard.table.clear(); dashboard.image.clear()
    at=dashboard_app()
    at.selectbox(key='formal_study').set_value(study).run()
    assert not at.exception and not any('unavailable' in x.value for x in at.warning)
    assert at.metric[0].value==f'{e.STUDIES[study].records:,}'
    if study=='exp5':
        assert any('No full-reference' in x.value for x in at.info)
        assert any('−∞' in x.value for x in at.warning)
        assert any('Two historical failures' in x.value for x in at.caption)
        at.selectbox(key='exp5_real_figure').set_value('visual_V61').run()
        assert not at.exception
    original=e.load_table
    def missing(which,name):
        if which==study: raise FileNotFoundError('missing synthetic artifact')
        return original(which,name)
    monkeypatch.setattr(e,'load_table',missing); dashboard.table.clear()
    at.run()
    assert not at.exception and at.warning
    at.selectbox(key='formal_study').set_value('exp2').run()
    assert not at.exception


@pytest.mark.parametrize('study',['exp4','exp5'])
def test_final_artifact_confinement(study):
    with pytest.raises(ValueError): e.load_table(study,'../../dataset/testing/input')
    with pytest.raises(ValueError): e.load_image(study,'../../input.png')
