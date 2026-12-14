# Intensity and histogram pipeline integration — Phase 3D

## Scope and implementations

Three production backend entries now reuse Fawzia's original functions directly:

| Registry identifier | Original public function | Parameters |
| --- | --- | --- |
| `gamma` | `src.intensity.gamma_correction(image, gamma=1.0)` | `gamma`: finite real, strictly positive, default 1.0; no arbitrary upper bound |
| `contrast_stretching` | `src.intensity.contrast_stretching(image)` | None |
| `histogram_equalization` | `src.histogram.histogram_equalization(image)` | None |

The registry's `apply` references are those actual functions; no duplicated
mathematics or replacement algorithm was introduced. Their source files,
validation utilities, parameter-model implementation, and public signatures
are unchanged.

Gamma retains `round(255 * (image / 255)**gamma)` with existing clipping and
uint8 conversion: below 1 brightens, 1 is identity, above 1 darkens. Contrast
stretching retains float64 min/max stretching and returns a copy unchanged
when the input is constant. Gamma transforms constant intensities according
to its existing power law; contrast stretching and histogram equalization
preserve constant intensity values.

Production histogram equalization remains **from scratch using NumPy**:
256-bin histogram, normalized PDF, cumulative distribution, existing
CDF-min-adjusted rounded/clipped uint8 intensity mapping, and indexed mapping
of the input. Constant-image mapping remains identity. It does not call
`cv2.equalizeHist`. OpenCV is used only for verification/comparison: existing
rounding differences of at most one gray level are allowed in that comparison.
Pipeline versus original NumPy output is required to match exactly.

## Parameter model and verified backend use

The Phase 3C `Algorithm` and `Stage` APIs are unchanged. Gamma declares:

```python
ParameterSpec("gamma", float, default=1.0, minimum=0, exclusive_minimum=True)
```

Contrast stretching and histogram equalization declare empty specification
tuples, so their bound kwargs are genuinely `{}`. No kernel or sigma is sent
to them. Shared scalar policies reject booleans, strings, complex values,
arrays (including 0D), NaN/infinities, nonpositive gamma, and unknown keys.
Appropriate NumPy scalars remain accepted and normalized by the existing
parameter model. No image processing is used to tune these constraints.

Verified construction uses the explicit mapping API for new methods:

```python
from app_services.pipeline import Stage, run

Stage("a", "gamma", parameters={"gamma": 0.5})
Stage("b", "contrast_stretching", parameters={})
Stage("c", "histogram_equalization", parameters={})
Stage("d", "gamma", parameters={})  # gamma defaults to 1.0
```

Use `parameters={}` for default gamma, rather than the old spatial-field-only
adapter (`Stage("a", "gamma")`). That legacy adapter was not generalized in
this phase. Parameterless mapping stages need no supplied dummy spatial values;
the legacy compatibility fields still exist on the Stage object but are not
dispatched or serialized as algorithm parameters.

The following four-stage composition was verified for dispatch/intermediate
correctness, **not selected as an optimal restoration pipeline**:

```python
stages = [
    Stage("a", "gamma", parameters={"gamma": 0.5}),
    Stage("b", "mean"),
    Stage("c", "contrast_stretching", parameters={}),
    Stage("d", "histogram_equalization", parameters={}),
]
result = run(image, stages)
```

Source preservation, immutable intermediates, original dimensions, nonempty
2D uint8 outputs, one filter timing per stage, ordering, repeated stages, and
the existing maximum of four stages remain enforced by the original executor.
No clipping/casting/resizing was added to conceal incompatible stage outputs.

## Backend availability and minimum UI protection

The production registry now has seven entries in order:
`median`, `mean`, `gaussian`, `numpy_mean`, `gamma`, `contrast_stretching`,
`histogram_equalization`. Existing spatial metadata, parameters, functions,
defaults, ordering, and behavior are preserved. No frequency methods were
registered, including high-pass visualizations.

Inspection found that `ui.workspaces.editor` automatically listed every
registry method while always rendering kernel controls and constructing the
legacy four-positional-field Stage. New methods would therefore be exposed
without the required gamma/mapping interaction. The minimum protection is an
explicit `STUDIO_METHODS` tuple containing the original four spatial IDs; only
the editor's option source changed. No layout or control was redesigned.

All three new methods are **backend-callable and exportable**, but **not
selectable in the existing Studio UI**. Existing spatial UI behavior remains
available. Synthetic AppTest verification checked the exact four visible
options and successful execution. Existing application tests also passed in
the unchanged safe regression run. Current overview/methodology copy continues
to describe the spatial UI and pending user-facing integration; it was not
rewritten to advertise unavailable controls.

`report.bundle` already serializes `Stage.params()` and required no edits.
Backend JSON correctly contains `{"gamma": 0.5}`, `{}`, and `{}` for the three
new methods, with boundary metadata `Not applicable`. Intermediate/final PNGs,
config/metrics JSON, processing CSV, ZIP membership, and existing spatial
export structures remain supported. No compatibility claim is made for generic
dataclass deepcopy/pickle; Phase 3C mapping-proxy limitations still apply.

## Pre-change baseline and synthetic correctness

Started from clean `integration` commit `a034662`. Before editing implementation
files, a guarded runner captured **235 cases**: 180 spatial pipeline/export
cases, 50 direct intensity/histogram cases, four invalid-stage cases, and one
spatial registry metadata record. Inputs covered black/gray/white constants,
a single pixel, ramps, edges, low contrast, darkness, seeded noise, and a
strided/read-only non-square view. Seven public signatures were captured.

All **235 cases matched exactly** after integration, including pixels,
shape/dtype, intermediates, legacy parameter serialization, export file bytes,
ZIP member contents, relevant exceptions, and unchanged spatial metadata.
Clock-driven timing records matched; ZIP container timestamps and real elapsed
times were not equivalence targets. All seven signatures remained identical.
The intentional addition of three registry keys was tested separately rather
than treating the previous full key set as unchanged.

New focused tests include **50 parameterized direct-versus-pipeline cases**
(ten synthetic fixtures × five method/parameter configurations), plus scalar
validation/defaults, constants, unknown/irrelevant keys, repeated/mixed stages,
timing records, exports, and UI compatibility. A test makes OpenCV
`equalizeHist` fail if called and spies on the original NumPy CDF helper;
production equalization still succeeds and matches the original output.

## Limited real development smoke check

This was an integration smoke check, **not a formal Experiment 1/4 run,
parameter search, quality comparison, ranking, or final pipeline selection**.
Two source IDs and existing moderate variants were explicitly selected through
the source/degradation metadata. Source/output hashes and image dimensions
were verified before processing; paths were confined to approved development
directories. No variants were generated or changed.

| Source ID | Inputs | Dimensions (width × height) | Exact checks |
| --- | --- | --- | ---: |
| `dev_clean_002` | Clean + moderate `low_contrast` | 2551 × 3295 | 14 |
| `dev_clean_008` | Clean + moderate `uneven_illumination` | 2400 × 3150 | 14 |

Exact paths read from metadata:

```text
dataset/development/clean/dev_clean_002.png
outputs/degradations/development/low_contrast/moderate/dev_clean_002__low_contrast__moderate.png
dataset/development/clean/dev_clean_008.png
outputs/degradations/development/uneven_illumination/moderate/dev_clean_008__uneven_illumination__moderate.png
```

Each of the four inputs ran all three new methods individually, then the
fixed mixed four-stage composition above: **16 pipeline runs, 28 exact image
comparisons** including mixed intermediates. All outputs matched direct
implementations exactly, retained dimensions/uint8, and were immutable;
sources were preserved. Gamma 0.5 was fixed in advance. No fidelity/quality
scores or tuning were performed. The summary was saved as
`development_smoke.json` in the temporary evidence directory, outside
historical outputs; smoke output PNGs were not written into the repository.

## Initial Phase 3D results and obsolete registry-test expectations

| Run | Passed | Failed | Skipped | pytest time | Exit code |
| --- | ---: | ---: | ---: | ---: | ---: |
| New `test_intensity_pipeline_integration.py` | 100 | 0 | 0 | 4.30 s | 0 |
| All 654 existing safe tests, unchanged | 652 | 2 | 0 | 23.22 s | 1 |

At the original Phase 3D verification, the existing suite was **not green**.
Both failures were unchanged assertions requiring exactly the old four registry
methods:

```text
tests/test_pipeline.py::test_pending
tests/test_pipeline_parameters.py::test_production_registry_and_legacy_algorithm_constructor
```

The first compares the registry set to the four spatial IDs. The second
compares its tuple and also contains a later assumption that every
non-Gaussian method has `kernel_size`. Both fail at their initial key-set
assertions after the requested production registry expansion. No algorithm
exception or pixel mismatch caused these failures. Existing assertions were
not changed, weakened, skipped, monkeypatched away, or marked xfail. Any future
revision had to explicitly distinguish the expanded registry from its spatial
subset and preserve the availability/legacy-constructor checks. The original
phase prohibited editing these tests; the follow-up below was separately
authorized. This original failure record and its results are retained.

## Authorized registry-expectation follow-up

The project owner explicitly authorized changes to only the two obsolete
registry tests and this Phase 3D document. No production code or mathematical
implementation was changed in the follow-up. Existing uncommitted Phase 3D
backend registrations, UI guard, and new integration tests were preserved.

`tests/test_pipeline.py::test_pending` now asserts the exact seven-method set
and that all seven entries are available. Its original monkeypatch disabling
Mean and the assertion that running that unavailable method raises ValueError
remain unchanged.

`tests/test_pipeline_parameters.py::test_production_registry_and_legacy_algorithm_constructor`
now asserts the exact seven-method tuple in registry order, then verifies
explicit schemas per method instead of assuming every non-Gaussian method
requires `kernel_size`. It checks all original spatial parameter names, integer
kernel/default/choices, Gaussian real sigma/default/nonnegative range, all
seven availability flags, gamma's required real scalar/default 1.0/strictly
positive unbounded range, finite/type rejection, and genuinely parameterless
contrast stretching/equalization. The original legacy Algorithm constructor
and empty-parameter/unavailable assertions remain unchanged. Exact registry
membership rejects missing, extra, and frequency-domain methods; it was not
replaced with a subset check. The existing spatial-only Studio test remains
unchanged and still verifies that backend availability does not expose missing
UI controls.

| Follow-up run | Passed | Failed | Skipped | pytest time | Exit code |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two corrected registry tests | 2 | 0 | 0 | 1.48 s | 0 |
| All 754 explicitly selected safe tests | 754 | 0 | 0 | 24.17 s | 0 |

The final regression is **754 passed, 0 failed, 0 skipped, 2 deferred**. No
test was deleted, skipped, marked xfail, or hidden. All unrelated test code
remained unchanged: AST comparison verified every top-level node outside the
two authorized functions and their original final compatibility statements.

Follow-up verification used the existing interpreter and retained held-out
file-open guard:

```powershell
.\.venv\Scripts\python.exe .pytest_cache/phase3d_followup.py snapshot
.\.venv\Scripts\python.exe .pytest_cache/phase3d_followup.py two
.\.venv\Scripts\python.exe .pytest_cache/phase3d_followup.py suite
.\.venv\Scripts\python.exe .pytest_cache/phase3d_followup.py verify
```

The runner/state are ignored local evidence; JUnit results are retained in its
printed temporary evidence directory. A pre-follow-up hash snapshot covered
672 existing tracked/untracked project files and historical/generated outputs,
excluding held-out image contents. Only the two authorized test files and this
document changed. All 240 generated development PNGs and pre-existing Phase 3D
implementation/integration-test changes were preserved. Guards recorded zero
held-out open attempts. No Phase 3E, production changes, dependency changes,
Git staging, commits, pushes, or branch changes were performed.

The two held-out readers remain deferred:

```text
tests/test_dataset.py::test_images_and_duplicates
tests/test_dataset.py::test_manifest
```

All new focused tests are synthetic/in-memory, including mocked development
demos for the new AppTest. Real development data was used only in the separate
smoke check and existing audited development-only paths. Explicit safe
files/nodes were selected; no unrestricted pytest run occurred. Python guards
recorded zero held-out image opens; native I/O execution paths were inspected
as well. Held-out paths were excluded before preservation hashing.

## Execution, preservation, and remaining work

Relevant exact commands, using the existing virtual environment:

```powershell
.\.venv\Scripts\python.exe .pytest_cache/phase3d_verify.py baseline
.\.venv\Scripts\python.exe .pytest_cache/phase3d_verify.py compare
.\.venv\Scripts\python.exe .pytest_cache/phase3d_verify.py focused
.\.venv\Scripts\python.exe .pytest_cache/phase3d_verify.py smoke
.\.venv\Scripts\python.exe .pytest_cache/phase3d_verify.py suite
.\.venv\Scripts\python.exe .pytest_cache/phase3d_verify.py preserve
git diff --check
git diff --stat
git status --short
```

The ignored runner/state hold the exact pytest arguments and per-test results.
The pre-edit baseline pickle, JUnit XML, and smoke summary are local temporary
evidence. Numerical comparisons were rerun after smoke/regression execution.
Before/after hashes covered **670 baseline files**; only the intended
`app_services/pipeline.py` and `ui/workspaces.py` changed. All 240 generated
development PNGs, historical outputs, dataset metadata/manifests, dependencies,
existing tests, original functions, and original documentation were preserved.

Modified: `app_services/pipeline.py` (direct registrations) and
`ui/workspaces.py` (spatial-only option guard). New:
`tests/test_intensity_pipeline_integration.py` and this document. Historical
Experiments 1–3 were not rerun or overwritten; required safe tests retain their
isolated synthetic experiment fixtures in temporary paths. No Git staging,
commits, pushes, merges, branch changes, or origin synchronization occurred.

The authorized follow-up resolved the two outdated registry expectations.
Remaining work includes full algorithm-specific UI controls and presentation, and broader formal
development evaluation under a separate phase. These checks are representative
correctness evidence and a small integration smoke sample, not a restoration
quality claim. Frequency integration, formal experiments, pipeline selection,
and held-out evaluation were not started.
