# Phase 5E — formal experimental results in Streamlit

Starting state: `integration`, HEAD `a3165f7`, clean working tree. Experiments
1–3 were already completed, verified, analyzed and committed by the user.
Phase 5E changes presentation only; it creates no experimental evidence.

## Dashboard behavior

Open **Experiment Dashboard**, then choose a study:

| Study | Records | Quality provenance | Runtime provenance |
|---|---:|---|---|
| Experiment 1: Intensity Enhancement | 768 | 96 baselines, 672 newly evaluated restorations | 3,360 fresh samples; reported sleep affects wall-clock interpretation |
| Experiment 2: Spatial Filtering | 960 | Historical formal baseline/spatial quality, verified by the approved CE2 receipt | 4,320 historical samples; comparisons with later runs require matched timing |
| Experiment 3: Spatial versus Frequency Filtering | 1,536 | 960 inherited CE2 baseline/spatial quality records; 576 newly calculated frequency quality records | 7,200 fresh matched spatial/frequency samples; no historical timings mixed in |

A single study section renders at a time to avoid loading figures for hidden
studies. The existing seven navigation pages, visual identity, shared heading,
teal comparison color, Studio and other processing workflows remain intact.
Only the dashboard body is replaced. An obsolete Methodology status caption
is corrected to say Experiments 1–3 are complete; its layout is unchanged.

The selected study offers degradation and severity filters, PSNR, SSIM, MSE,
exact/tolerant Edge F1 and algorithm latency comparisons, saved baseline deltas,
configuration tables and CSV download. Configuration labels expose gamma,
kernel or cutoff choices. Existing scientific figures cover all conditions,
parameter effects, runtime, and quality/runtime tradeoffs where available.
No new summary, ranking, metric, parameter recommendation or figure is generated.

Expandable saved tables retain coverage, finite/missing/infinite counts and
variability, rankings and the prespecified 15-document sensitivity excluding
`dev_clean_001`. Infinite values are omitted only from the bar chart, with an
explicit caption; the tables and download retain them. Undefined values stay
missing. Historical Experiment 2 gains/coverage keep their original schema.

Representative selectors use the existing failure/visual indexes, show their
selection reasons and display existing comparison figures. Experiments 1 and
3 provide saved page comparisons plus matched native detail crops; Experiment
2 uses its existing success/failure figures. The default first example may
be a failure: no favorable-case sorting or new image selection is introduced.
Only generated scientific PNGs are opened, never source images or full-size
native restoration files. Experiment 3 also exposes its saved centered spectra
and masks.

Provenance text separates preliminary synthetic evidence from formal shared
development results, historical CE2 quality from new frequency quality, and
historical timings from fresh matched timings. Algorithm-only latency is
explicitly separate from wall time, scoring, export and I/O. The approved
cutoff policy `D0=(c/700)*min(H,W)` and one-warmup/five-measurement convention
are explanatory text, not executable dashboard processing.

Limitations cover the 16 independent development sources, fixed grids/noise
realizations, conditional reference, metric disagreement, tolerant-edge
limitations, fine-text loss and observed ideal-filter ringing/halos. Periodic
FFT artifacts, OCR accuracy, statistical significance and held-out performance
are not asserted. No final pipeline is selected; Experiments 4–5 remain pending.

## Read-only loading and artifact failures

`app_services/experiments.py` whitelists the three evidence roots and small
dashboard table names. Formal table/figure bytes must match the existing
analysis-manifest inventory; historical bytes must match the existing approved
CE2 verification receipt. The original manifest must indicate completion.
Configuration summary checks include expected row counts, unique cells,
required metrics and 16-document coverage. Historical configurations receive
display labels in memory only.

`ui/experiment_dashboard.py` caches tables (32 entries) and generated PNG bytes
(8 entries), with artifact/manifest modification time and size as cache tokens;
the historical receipt token is included for Experiment 2. Missing files are
not cached as successful reads, so restoring an artifact permits recovery on
rerun. Cache returns are isolated copies. No raw-result CSVs, checkpoints,
dataset images, PDFs, or full restoration arrays are loaded by the dashboard.
Inventory checks are local consistency checks against previously verified
evidence, not a new full experimental integrity/replay audit.

Missing, malformed, incomplete or hash-inconsistent tables produce a local
warning. A missing primary table stops only that study's content, leaving the
study selector available. Missing figures produce an informational placeholder
while numerical comparisons remain usable. No fallback fabricates evidence
or runs a filter, metric, FFT or experiment. Artifact paths cannot escape the
selected evidence directory. Existing raw, historical and analysis files are
never written.

## Verification

Focused tests in `tests/test_formal_dashboard.py` cover real committed summary
and figure loading for all three studies, expected matrix/provenance labels,
schema/hash/completion errors, missing artifacts, path confinement, cache
invalidation/copy isolation, interactive study/severity/metric/figure changes,
and recovery to another study. FFT, pipeline, evaluation and timing entrypoints
are patched to fail during the interactive dashboard test, confirming that
saved-result browsing does not process images.

Actual verification results on 2026-12-16:

- Focused dashboard tests: **11 passed in 14.99 seconds**, without warnings.
- Complete safe regression suite: **1,014 passed, 2 deselected in 112.64 seconds**.
- Held-out access audit: **zero denied attempts** in focused and safe-suite runs.
- Preservation snapshot: **3,629 pre-existing files unchanged**; only the
  authorized `ui/pages.py` differs among the original 3,630 inventoried files.
  This includes preservation of all original experimental evidence.
- `git diff --check`: passed. HEAD remains `a3165f7` on `integration`.

Tests continue to exclude exactly:

- `tests/test_dataset.py::test_images_and_duplicates`
- `tests/test_dataset.py::test_manifest`

The test harness installs the existing held-out access guard before pytest.
No existing tests or assertions are weakened. Automated Streamlit AppTest
checks exercise the UI; a browser screenshot or manual visual review is not
claimed.

Reproduce locally from the repository root:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/test_formal_dashboard.py -q
.\.venv\Scripts\python.exe -B -m pytest tests -q --deselect=tests/test_dataset.py::test_images_and_duplicates --deselect=tests/test_dataset.py::test_manifest
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Ignored `.pytest_cache/phase5e_*` scripts, preservation snapshot, JUnit reports
and guard receipts document this session's actual checks.

## Files and manual commit groups

1. Dashboard implementation: new `app_services/experiments.py`, new
   `ui/experiment_dashboard.py`, and the dashboard delegate/status correction
   in `ui/pages.py`.
2. Tests and documentation: new `tests/test_formal_dashboard.py` and this
   `docs/formal_dashboard.md` report. These may be combined with group 1 if
   keeping the UI and its verification in one commit is preferred.

Do not include regenerated evidence: none was needed or created. Raw results,
datasets, algorithms, metrics, historical evidence, requirements and existing
tests remain unchanged. No staging, commit, push, merge or branch change is
performed by this phase. Stop after Phase 5E for human review.
