"""Saved-evidence dashboard contracts; no experiment execution or dataset reads."""
import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app_services import experiments as e
from ui import experiment_dashboard as ui


@pytest.mark.parametrize('study,count',[('exp1',48),('exp2',54),('exp3',96)])
def test_committed_tables_and_figures(study,count):
    frame=e.load_table(study,'configuration_summary')
    assert len(frame)==count and frame.documents.eq(16).all()
    assert set(e.METRICS.values())<=set(frame)
    assert e.load_image(study,e.STUDIES[study].figures[0]+'.png').startswith(b'\x89PNG')
    assert e.filtered(frame,frame.degradation_type.iloc[0],'mild').severity.eq('mild').all()


def test_provenance_is_explicit():
    assert [s.records for s in e.STUDIES.values()]==[768,960,1536,1536,388]
    assert 'Historical' in e.STUDIES['exp2'].timing
    assert 'Fresh matched' in e.STUDIES['exp3'].timing
    assert '960 inherited' in e.STUDIES['exp3'].quality
    assert '576 frequency' in e.STUDIES['exp3'].quality


def fixture(tmp_path,monkeypatch):
    monkeypatch.setattr(e,'ROOT',tmp_path)
    root=e.folder('exp1'); root.mkdir(parents=True)
    raw=b'config_id,ssim_mean\nx,0.5\n'
    (root/'rankings.csv').write_bytes(raw)
    (root/'analysis_manifest.json').write_text(json.dumps({'status':'complete','derived_files':{'rankings.csv':hashlib.sha256(raw).hexdigest()}}))
    return root


def test_missing_corrupt_and_incomplete_artifacts(tmp_path,monkeypatch):
    root=fixture(tmp_path,monkeypatch)
    assert len(e.load_table('exp1','rankings'))==1
    (root/'rankings.csv').write_text('tampered')
    with pytest.raises(ValueError,match='differs'): e.load_table('exp1','rankings')
    (root/'analysis_manifest.json').write_text('{"status":"running"}')
    with pytest.raises(ValueError,match='not marked complete'): e.load_table('exp1','rankings')
    (root/'analysis_manifest.json').unlink()
    with pytest.raises(FileNotFoundError): e.load_table('exp1','rankings')


def test_artifact_confinement(tmp_path,monkeypatch):
    fixture(tmp_path,monkeypatch)
    with pytest.raises(ValueError): e.artifact('exp1','../../../../dataset/testing/image.png')
    with pytest.raises(ValueError): e.load_image('exp1','../input.png')
    with pytest.raises(ValueError): e.load_table('exp1','raw_results')


def test_cache_token_changes_on_replacement_and_missing(tmp_path,monkeypatch):
    root=fixture(tmp_path,monkeypatch)
    original=e.version('exp1','rankings.csv')
    (root/'rankings.csv').write_text('replacement of different size')
    assert e.version('exp1','rankings.csv')!=original
    (root/'rankings.csv').unlink()
    assert e.version('exp1','rankings.csv') is None


def launch():
    def app():
        from ui.experiment_dashboard import dashboard
        dashboard()
    return AppTest.from_function(app,default_timeout=30).run()


def test_study_switch_filters_and_saved_only(monkeypatch):
    from src import frequency_filters
    from app_services import pipeline
    import evaluation
    def forbidden(*args,**kwargs): pytest.fail('Dashboard executed image processing')
    monkeypatch.setattr(frequency_filters,'forward_fft',forbidden)
    monkeypatch.setattr(evaluation,'calculate_mse',forbidden)
    monkeypatch.setattr(evaluation,'evaluate_image',forbidden)
    monkeypatch.setattr(evaluation,'measure_runtime',forbidden)
    monkeypatch.setattr(pipeline,'run',forbidden)
    ui.table.clear(); ui.image.clear()
    at=launch()
    assert not at.exception and not at.warning
    for study in ('exp1','exp2','exp3'):
        at.selectbox(key='formal_study').set_value(study).run()
        assert not at.exception and not at.warning
        assert at.metric[0].value==f'{e.STUDIES[study].records:,}'
        at.selectbox(key=study+'_severity').set_value('severe').run()
        at.selectbox(key=study+'_metric').set_value('MSE').run()
        at.selectbox(key=study+'_figure').set_value(e.STUDIES[study].figures[-1]).run()
        assert not at.exception and not at.warning
        assert any('Preliminary synthetic' in x.value for x in at.caption)


def test_missing_study_does_not_break_other_studies(monkeypatch):
    original=e.load_table
    def missing(study,name):
        if study=='exp1': raise FileNotFoundError('missing fixture')
        return original(study,name)
    monkeypatch.setattr(e,'load_table',missing); ui.table.clear()
    at=launch(); assert not at.exception and at.warning
    at.selectbox(key='formal_study').set_value('exp2').run()
    assert not at.exception and not at.warning


def test_missing_figure_is_local(monkeypatch):
    def missing(*args): raise FileNotFoundError('missing figure')
    monkeypatch.setattr(e,'load_image',missing); ui.image.clear()
    at=launch()
    assert not at.exception and any('Saved figure unavailable' in x.value for x in at.info)


def test_cached_reads_do_not_repeat(monkeypatch):
    calls=[]; original=e.load_table
    def spy(study,name): calls.append((study,name)); return original(study,name)
    monkeypatch.setattr(e,'load_table',spy); ui.table.clear()
    stamp=ui.tokens('exp1','configuration_summary.csv')
    a=ui.table('exp1','configuration_summary',stamp)
    a.iloc[0,0]='local edit'
    b=ui.table('exp1','configuration_summary',stamp)
    assert calls==[('exp1','configuration_summary')] and b.iloc[0,0]!='local edit'
