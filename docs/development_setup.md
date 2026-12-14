# DocuRestore development setup

Use PowerShell from `C:\UniversityProjects\Image-Enhancement`. Keep the held-out
`dataset/testing/` images closed until a separately authorized final evaluation.
Do not use the unrestricted test commands in historical documentation during
development: two dataset tests read held-out image contents.

## Environment

Python **3.12.10** is the verified integration environment. The existing `.venv`
reports that version and `pip check` reports no broken requirements. Phase 2
verified every installed pin in the unified `requirements.txt`, including
Streamlit 1.68.0 and tifffile 2026.12.12. Other Python versions and a fresh
installation were not verified in Phase 2B. Historical student documentation
describes earlier environments and is retained unchanged.

Fresh environment instructions below were **not executed during Phase 2B**.
Use an installed Python 3.12.10 executable and confirm its exact version before
creating the environment. Skip creation and installation when using the
already verified `.venv`; do not replace it unnecessarily.

```powershell
# Fresh setup only; replace the example executable path.
& 'C:\Path\To\Python312\python.exe' --version
& 'C:\Path\To\Python312\python.exe' -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Activation is optional when using the explicit interpreter. No execution-policy
change is required for the commands below. These checks were executed:

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
```

The sandbox could not start the Windows Store Python launcher; the same `.venv`
worked with approved execution outside the sandbox. No packages were changed.

## Development degradation generation

The original command documented by the project is:

```powershell
.\.venv\Scripts\python.exe generate_degradations.py
```

It selects only canonical `development/clean/dev_clean_NNN.png` records, verifies
source hashes, and generates independent variants directly from each clean
source. It also rewrites `outputs/degradations/degradation_metadata.csv`.
Consequently, Phase 2B executed the unchanged command entry point through
`runpy` against copied scripts, metadata, and the 16 approved clean development
PNGs in a temporary workspace. It did **not** run generation against the tracked
index in place. Use the guarded recovery procedure below to reproduce that
preservation behavior.

The source IDs equal the 16 sources in `experiments/experiment_2_config.json`.
That experiment uses only two noise families; the generator's full design uses
five methods and three severities, yielding **16 × 5 × 3 = 240 PNGs**. The
historical index independently records the same complete Cartesian product.

| Method | Mild | Moderate | Severe |
| --- | --- | --- | --- |
| Gaussian noise, mean 0 | sigma 5 | sigma 15 | sigma 30 |
| Salt and pepper, salt ratio 0.5 | amount 0.01 | amount 0.05 | amount 0.10 |
| Horizontal uneven illumination | strength 0.2 | strength 0.4 | strength 0.6 |
| Gaussian blur | kernel 7, sigma 0.8 | kernel 11, sigma 1.5 | kernel 19, sigma 3.0 |
| Low contrast | factor 0.75 | factor 0.50 | factor 0.25 |

The master seed is 42. Each stochastic source/method seed is the unsigned
big-endian integer from the first eight SHA-256 bytes of the UTF-8 string
`42:<source_image_id>:<degradation_type>`. Severity is excluded, so severity
levels share the same underlying draw/permutation. Each call uses a local
NumPy `default_rng`; deterministic methods have blank seed fields. Float
responses are clipped and rounded with NumPy `rint` to grayscale `uint8`.
PNG encoding uses OpenCV compression level 2.

```text
outputs/degradations/
  degradation_metadata.csv                 # tracked historical index: preserve
  development/                            # ignored generated full-size PNGs
    <method>/
      <mild|moderate|severe>/
        dev_clean_NNN__<method>__<severity>.png
```

The three Studio demo inputs are
`development/salt_and_pepper/moderate/dev_clean_002__salt_and_pepper__moderate.png`,
the equivalent file for `008`, and the equivalent file for `012`, beneath
`outputs/degradations/`. The ignore rule keeps reproducible full-resolution
images out of Git; the compact index, implementation, and historical review
evidence remain tracked. Do not change `.gitignore` to add these PNGs.

## Guarded recovery and regression procedure

Save the Python code in the appendix as `.pytest_cache/phase2b_recover.py` after
creating `.pytest_cache` if needed. Creating that directory manually in a fresh
checkout is an instruction, not a Phase 2B verification step. The script and
its state are local ignored scratch files, not project implementation files.
Run the following from the project root; these commands were executed in
Phase 2B:

```powershell
.\.venv\Scripts\python.exe .pytest_cache/phase2b_recover.py recover
.\.venv\Scripts\python.exe .pytest_cache/phase2b_recover.py six
.\.venv\Scripts\python.exe .pytest_cache/phase2b_recover.py suite
.\.venv\Scripts\python.exe .pytest_cache/phase2b_recover.py check
```

`recover` is for a checkout whose ignored development output directory is
absent. It stops rather than replacing an existing directory. It generates
into a system temporary directory, compares all metadata fields and historical
output hashes, validates shapes/dtypes/filenames, replays all 240 variants,
then copies only the validated PNG tree back. Mismatches stop installation;
never update the historical index to conceal them. Temporary source copies
contain only approved clean development images. Metadata may describe all
splits; held-out image bytes are excluded from copying and hashing.

`six` selects the six previously failing final-QA cases by exact node ID.
`suite` requires a successful `six` result and selects the same 351 safe cases
as Phase 2, using explicit files and dataset test IDs. Existing tests are not
modified. Test-generated files use pytest temporary fixtures or memory, and
JUnit results plus per-test details are retained in the temporary evidence
directory printed by the runner. The Python file-open guard rejects held-out
paths. This is an additional safeguard alongside the source audit; native
library I/O is not universally intercepted by Python audit hooks.

Continue deferring these two tests because they read held-out image contents:

```text
tests/test_dataset.py::test_images_and_duplicates
tests/test_dataset.py::test_manifest
```

Inventory tests may inspect path existence and metadata, without reading image
contents. Do not run `pytest tests/`, the full dataset test file, experiment
entry points, or review/regeneration commands as substitutes for the explicit
safe selection. Complete pipeline selection and separately authorize held-out
evaluation before those two tests are considered again.

## Existing Streamlit application

This headless localhost invocation was verified through the guarded runner's
`serve` mode, which calls the same Streamlit module entry point:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.headless=true --server.address=127.0.0.1 --server.port=8517 --browser.gatherUsageStats=false
```

The exact protected command used in Phase 2B was:

```powershell
.\.venv\Scripts\python.exe .pytest_cache/phase2b_recover.py serve
```

Its health endpoint was verified with:

```powershell
(Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8517/_stcore/health').Content
```

The response was `ok`; the verification server was then stopped. Open
`http://127.0.0.1:8517` while running the server. Browser use is an instruction;
Phase 2B used server startup/health and existing Streamlit AppTest cases,
without a manual browser review. Use only development demos or approved
uploads. Do not upload held-out testing images.

## Verified Phase 2B results

Verified on `integration`, starting from clean commit `dac212f`
(`chore: unify and verify project dependencies`):

- Generated 240 development PNGs in isolation; all 240 records matched every
  historical field, including source/output hashes, parameters, and seeds.
- Verified every generated PNG's recorded hash, grayscale `uint8` shape,
  canonical path, and inventory; independently regenerated all 240 and matched
  their encoded hashes before installing only the PNG tree.
- Confirmed all three required moderate salt-and-pepper demo files exist.
- Installed PNG storage: **379,354,758 bytes**. The independently generated
  index is byte-for-byte identical to the historical index; its SHA-256 is
  `bfdbe7b5274c4bcb2c9a26b8e53403da47885bedb035ad97a730385e936bf712`.
- Six previous failures: **6 passed in 1.52 seconds**, exit code 0.
- Same safe regression selection: **351 passed in 16.15 seconds**, exit code 0;
  no failed or skipped tests, and two held-out readers deferred.
- All 421 pre-existing tracked files outside `dataset/testing/` and existing
  historical output files in the baseline retained their SHA-256 values.
  Held-out files were excluded before content hashing. Python guards recorded
  zero held-out open attempts.
- No dependency, implementation, test, historical index, dataset, original
  documentation, or experimental-result changes. This new setup guide is the
  only non-ignored repository addition. No staging, commits, pushes, branch
  changes, merges, or algorithm/application integration were performed.

Results apply to this pinned environment. Cross-platform encoder equality and
fresh installation were not tested. The temporary workspace and ignored
recovery script/state are local evidence, not required tracked project assets.

## Appendix: executable guarded recovery runner

The runner is reproduced below so a fresh checkout does not depend on ignored
scratch files from this machine. It uses the existing algorithms and tests.

```python
import collections
import hashlib
import itertools
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path.cwd().resolve()
sys.path.insert(0, str(ROOT))
STATE = ROOT / '.pytest_cache/phase2b_state.json'
attempts = []
held = os.path.normcase(str(ROOT / 'dataset/testing')) + os.sep

def guard(event, args):
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.path.normcase(os.path.abspath(os.fsdecode(args[0])))
        if path.startswith(held):
            attempts.append(path)
            raise PermissionError('Held-out access prohibited')

sys.addaudithook(guard)

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def snapshot():
    names = subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')
    paths = {ROOT / p for p in names if p and not p.lower().startswith('dataset/testing/')}
    paths.update(p for p in (ROOT / 'outputs').rglob('*') if p.is_file())
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}

def preserved(state):
    differences = [p for p, h in state['baseline'].items() if not (ROOT / p).is_file() or sha(ROOT / p) != h]
    assert not differences, differences
    print('Preserved existing files:', len(state['baseline']), 'held-out open attempts:', attempts, flush=True)

mode = sys.argv[1]
if mode == 'recover':
    import generate_degradations as batch
    import degradation as dg
    state = {'baseline': snapshot()}
    stage = Path(tempfile.mkdtemp(prefix='docurestore-phase2b-'))
    state['stage'] = str(stage)
    STATE.write_text(json.dumps(state, indent=2))
    pool = batch.sources(ROOT)
    config = json.loads((ROOT / 'experiments/experiment_2_config.json').read_text())
    historical = batch.read_rows(ROOT / batch.INDEX)
    assert set(pool) == set(config['sources'])
    expected = set(itertools.product(pool, dg.METHODS, dg.LEVELS))
    actual = {(r['source_image_id'], r['degradation_type'], r['severity']) for r in historical}
    assert len(expected) == len(historical) == len(actual) == 240 and actual == expected
    assert all(r['split'] == 'development' for r in historical)
    assert batch.digest((ROOT / 'dataset/metadata.csv').read_bytes()) == batch.FROZEN
    print('Stage:', stage, 'sources:', len(pool), 'methods:', list(dg.METHODS), 'levels:', dg.LEVELS, flush=True)
    for rel in ['generate_degradations.py', 'degradation.py', 'dataset/metadata.csv']:
        dest = stage / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dest)
    for row in pool.values():
        rel = Path('dataset') / row['file_path']
        dest = stage / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dest)
    # Execute the unchanged original command entry point, with its ROOT confined to stage.
    sys.argv = [str(stage / 'generate_degradations.py')]
    runpy.run_path(sys.argv[0], run_name='__main__')
    generated = batch.read_rows(stage / batch.INDEX)
    old = {r['variant_id']: r for r in historical}
    new = {r['variant_id']: r for r in generated}
    mismatches = {k: {f: [old[k].get(f), new[k].get(f)] for f in set(old[k]) | set(new[k]) if old[k].get(f) != new[k].get(f)} for k in old if old[k] != new.get(k)}
    (stage / 'metadata_comparison.json').write_text(json.dumps(mismatches, indent=2))
    assert old.keys() == new.keys() and not mismatches, ('Historical mismatch; nothing installed', mismatches)
    print('All 240 metadata records match every historical field, including output SHA-256.', flush=True)
    assert batch.verify(stage) == 240
    # Independently replay every variant, not only verify()'s first source.
    import numpy as np
    for sid, source in pool.items():
        clean = batch.load_png(stage / 'dataset' / source['file_path'], source['sha256'], batch.shape(source))
        for row in (r for r in generated if r['source_image_id'] == sid):
            data = batch.encode(batch.transform(clean, row))
            assert batch.digest(data) == row['output_sha256'], row['variant_id']
        print('Replayed all 15 variants:', sid, flush=True)
    preserved(state)
    target = ROOT / batch.BASE / 'development'
    assert not target.exists(), 'Unexpected existing target: inspect before replacing'
    # The historical index and review/experiment files are never copied back.
    shutil.copytree(stage / batch.BASE / 'development', target)
    assert batch.verify(ROOT) == 240
    for sid in ['dev_clean_002', 'dev_clean_008', 'dev_clean_012']:
        p = target / 'salt_and_pepper/moderate' / (sid + '__salt_and_pepper__moderate.png')
        assert p.is_file()
        print('Required demo exists:', p.name, flush=True)
    preserved(state)
    state.update(variants=240, historical_field_mismatches=0, replayed=240, held_out_open_attempts=attempts)
    STATE.write_text(json.dumps(state, indent=2))
    print('RECOVERY COMPLETE', flush=True)
elif mode in ('six', 'suite'):
    import pytest
    state = json.loads(STATE.read_text())
    stage = Path(state['stage'])
    six = ['tests/test_final_qa.py::test_real_project_pairs[Academic paper]',
           'tests/test_final_qa.py::test_real_project_pairs[Arabic document]',
           'tests/test_final_qa.py::test_real_project_pairs[Numerical table]',
           'tests/test_final_qa.py::test_invalid_demo[split]',
           'tests/test_final_qa.py::test_invalid_demo[source_sha256]',
           'tests/test_final_qa.py::test_invalid_demo[duplicate]']
    files = ['image_analysis', 'intensity', 'histogram', 'frequency', 'spatial_filters',
             'degradation', 'evaluation', 'pipeline', 'app_services', 'app', 'final_qa',
             'experiment_1', 'experiment_2', 'experiment_3']
    nodes = ['distribution', 'identity_and_provenance', 'fixed_split', 'refinement_history', 'source_dimensions', 'inventory']
    selected = six if mode == 'six' else ['tests/test_' + f + '.py' for f in files] + ['tests/test_dataset.py::test_' + n for n in nodes]
    if mode == 'suite':
        assert state.get('six', {}).get('exit_code') == 0
    rows = []
    class Collector:
        def pytest_runtest_logreport(self, report):
            if report.when == 'call' or report.failed:
                rows.append(dict(node=report.nodeid, outcome=report.outcome, seconds=report.duration))
    args = ['-q', '-p', 'no:cacheprovider', '--tb=short', '--junitxml=' + str(stage / (mode + '.xml'))] + selected
    print('Exact pytest.main arguments:', json.dumps(args), flush=True)
    start = time.perf_counter()
    code = pytest.main(args, plugins=[Collector()])
    result = dict(exit_code=int(code), wall_seconds=time.perf_counter()-start, counts=dict(collections.Counter(r['outcome'] for r in rows)), rows=rows, args=args)
    state[mode] = result
    preserved(state)
    state['held_out_open_attempts'] = attempts
    STATE.write_text(json.dumps(state, indent=2))
    print('RESULT:', json.dumps({k: v for k, v in result.items() if k not in ('rows', 'args')}), flush=True)
    sys.exit(int(code))
elif mode == 'check':
    state = json.loads(STATE.read_text())
    preserved(state)
    print(json.dumps({k: v for k, v in state.items() if k not in ('baseline', 'six', 'suite')}, indent=2))
elif mode == 'serve':
    sys.argv = ['streamlit', 'run', 'app.py', '--server.headless=true', '--server.address=127.0.0.1', '--server.port=8517', '--browser.gatherUsageStats=false']
    print('Guarded Streamlit arguments:', sys.argv, flush=True)
    runpy.run_module('streamlit', run_name='__main__')

```
