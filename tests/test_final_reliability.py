"""Phase 10A navigation and display-only evidence presentation contracts."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app_services import experiments as evidence, image_io
from ui import components, pages, evidence_tables


def press(at,label):
    next(b for b in at.button if b.label==label).click().run()
    assert not at.exception


@pytest.mark.parametrize('study',list(evidence.STUDIES))
def test_study_persists_across_page_unmount(monkeypatch,study):
    pixels=image_io.frozen(np.arange(31*43,dtype=np.uint8).reshape(31,43))
    doc=image_io.Document('synthetic.png','L','Phase 10A synthetic fixture',pixels)
    monkeypatch.setattr(components,'demo',lambda *_:doc)
    monkeypatch.setattr(pages,'demo',lambda *_:doc)
    at=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=30).run()
    press(at,'Experiment Dashboard')
    at.selectbox(key='formal_study').set_value(study).run()
    assert not at.exception
    assert at.session_state['prefs']['formal_study']==study
    for page in ('Overview','Methodology'):
        press(at,page)
        assert not any(s.key=='formal_study' for s in at.selectbox)
        press(at,'Experiment Dashboard')
        assert at.selectbox(key='formal_study').value==study
        assert at.metric[0].value==f'{evidence.STUDIES[study].records:,}'
    # Labels are rendering metadata: the actual DataFrame retains canonical keys.
    assert at.dataframe
    config=json.loads(at.dataframe[0].proto.columns)
    if 'config_id' in at.dataframe[0].value.columns:
        assert config['config_id']['label']=='Configuration'
        assert 'config_id' in at.dataframe[0].value


def test_table_labels_do_not_mutate_schema_values_or_export(monkeypatch):
    frame=pd.DataFrame({'config_id':['baseline','MG'],'psnr_db_mean':[float('inf'),14.836],
                        'edge_f1_t0_mean':[1.,.7739],'runtime_median_ms_median':[None,135.2744],
                        'baseline_positive_infinite':[1,0],'custom_statistic':['x','y']})
    before=frame.copy(deep=True); csv=frame.to_csv(index=False)
    seen=[]
    monkeypatch.setattr(evidence_tables.st,'dataframe',lambda data,**kw:seen.append((data,kw)))
    evidence_tables.display_table(frame,hide_index=True)
    assert seen[0][0] is frame
    labels=seen[0][1]['column_config']
    assert labels['edge_f1_t0_mean']=='Exact Edge F1 (document mean)'
    assert labels['runtime_median_ms_median']=='Algorithm latency (ms; protocol)'
    assert labels['custom_statistic']=='custom_statistic'
    assert labels['baseline_positive_infinite']=='Input +infinity count'
    pd.testing.assert_frame_equal(frame,before)
    assert frame.to_csv(index=False)==csv


def test_edge_and_psnr_labels_distinguish_mean_and_change():
    names=['psnr_db_mean','delta_psnr_db_mean','edge_f1_t0_mean','edge_f1_t1_mean',
           'baseline_mean','restored_mean','delta_mean']
    labels=evidence_tables.column_labels(names)
    assert len(set(labels.values()))==len(names)
    assert labels['edge_f1_t1_mean']=='Tolerant Edge F1 (document mean)'
    assert labels['delta_psnr_db_mean']=='Change in PSNR (dB) (mean)'
