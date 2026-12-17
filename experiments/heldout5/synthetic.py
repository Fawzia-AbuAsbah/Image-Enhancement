"""Bounded disposable fixtures: no actual held-out source is ever opened."""
from pathlib import Path
import csv
import shutil

from experiments.formal.design import fingerprint
from experiments.formal.checkpoint import read_json
from experiments.formal.inputs import file_hash
from generate_degradations import encode
from .design import ROOT,CLEAN,REAL,CONFIRM,inputs
from .access import provenance,validate_authorization,ScopedGuard
from .inputs import persist,Catalog,safe


def fixture(root):
    import numpy as np
    root=safe(root)
    if root.is_relative_to(ROOT) and not root.is_relative_to(ROOT/'.pytest_cache'):
        raise PermissionError('Synthetic fixture must be isolated from actual datasets/results')
    if root.exists():raise ValueError('Fixture path must be new')
    rows=[]
    for i,sid in enumerate(CLEAN+REAL):
        kind='clean' if sid in CLEAN else 'real_degraded';relative=f'testing/{kind}/{sid}.png'
        image=np.random.default_rng(420+i).integers(20,230,(31,37),dtype=np.uint8)
        image[5:25:4,3:30]=0
        target=root/'dataset'/relative;persist(target,encode(image))
        rows.append(dict(image_id=sid,document_id='synthetic-'+sid,image_type=kind,split='testing',
                         file_path=relative,width=37,height=31,sha256=file_hash(target)))
    with (root/'dataset/metadata.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    return root


def synthetic_catalog(root,subset=True,installed=False):
    root=Path(root).absolute();output=root/'outputs/formal_experiments/experiment_5/full/synthetic'
    auth=dict(schema_version=1,status='APPROVED',human_approval=True,approved_by='SYNTHETIC TEST ONLY',
        confirmation=CONFIRM,scope='Experiment 5 frozen MG only; no tuning',run_path=str(output),
        provenance_sha256=fingerprint(provenance(root)),allowed_sources=[
            'dataset/'+r['file_path'] for r in provenance(root)['source_rows'].values()])
    allowed=validate_authorization(auth,output,root);guard=ScopedGuard(root,allowed)
    if installed:guard.install()
    catalog=Catalog(root,output,auth,guard)
    if subset:
        catalog.specs=tuple(s for s in catalog.specs if
            (s.source_id=='test_clean_001' and ((s.stratum=='single' and s.degradation=='low_contrast' and s.severity=='moderate')
             or (s.stratum=='mixed' and s.degradation=='gaussian_noise+low_contrast' and s.severity=='moderate') or s.stratum=='clean'))
            or (s.source_id=='test_real_001' and s.stratum=='real'))
    return catalog


def smoke(path):
    import time,cv2
    from .runner import execute
    from .verify import verify
    path=safe(path)
    if path.exists():raise ValueError('Smoke output must be new; preserve previous smoke evidence')
    start=time.perf_counter();cv2.setNumThreads(1)
    root=fixture(path);catalog=synthetic_catalog(root,installed=True)
    catalog.prepare()
    paused=execute(catalog,mode='synthetic',stop_after=3)
    if paused['status']!='paused':raise AssertionError('Smoke did not pause')
    catalog.prepare(resume=True)
    execute(catalog,mode='synthetic',resume=True)
    receipt=verify(catalog,'synthetic')
    resources=read_json(catalog.output/'resource_summary.json')
    result=dict(synthetic_only=True,actual_heldout_access=False,seconds=time.perf_counter()-start,
        inventory=receipt,resource_summary=resources,output=str(catalog.output),
        execution='paused after 3 records, regenerated verification and resumed; all four strata exercised')
    from experiments.formal.checkpoint import atomic_json
    atomic_json(path/'smoke_receipt.json',result)
    return result
