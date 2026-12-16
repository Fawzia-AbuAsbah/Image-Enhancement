# Reproducible formal experiment infrastructure

## Scope and repository baseline

Phase 5B.1 implements formal Experiments 1/3 infrastructure and executes only
the isolated approved development pilot. The initial branch was `integration`,
HEAD `64b17c2988f0a29f658a3ba081edf9766e900324`, with a clean working tree.
`git show --stat HEAD` confirms the approved Phase 5A protocol was manually
committed. No Git staging, commit, branch change or remote operation was performed.

The two-page instructor brief at `C:\UniversityProjects\Semester_Project_DIP.pdf`
was read during protocol finalization; its unchanged SHA-256 was confirmed as
`f90f6cbadd133ae9826918fe27a3f23561f3a801913027dd37ae44cf5c9f3fa9`.
The approved [protocol](formal_experimental_protocol.md), development setup,
image/evaluation contracts and integrated backend documentation govern this work.

No complete formal Exp1/Exp3 or complete CE2 rerun, processing-order study,
final pipeline selection or held-out evaluation was authorized or executed.
Pilot quality values are engineering observations, excluded from formal tables.

## Input integrity and historical spatial evidence

The guarded initial verification checked all 20 development sources and all 240
variants against recorded PNG byte hashes, native shapes/dtype, names, source
associations, degradation parameters and seeds. No mismatch or replacement
occurred. Metadata digests remain:

```text
dataset/metadata.csv
1de7da5ea17e4db930e34fb8e1fa50ca636c7c49c3514a9bae24f39064bf682e
outputs/degradations/degradation_metadata.csv
bfdbe7b5274c4bcb2c9a26b8e53403da47885bedb035ad97a730385e936bf712
```

The existing supported command was inspected before execution:

```powershell
.\.venv\Scripts\python.exe -m experiments.analyze_experiment_2 --check --replay
```

It was invoked under the ignored audit wrapper for the initial check and under
the new `verify-ce2` entry point to capture a portable verification receipt.
Both passed: **96 baselines + 864 restorations = 960 records, 4,320 historical
timing samples, 26 derived tables**. The representative restores were 002 /
Gaussian mild / mean 3, 008 / impulse moderate / median 5, and 012 / Gaussian
severe / Gaussian 7, each with its baseline. Output pixel hashes reproduced
exactly; numerical checks passed the existing absolute tolerance of 1e-12.
The checker does not report a maximum floating-point difference, so passing
does not claim bit-identical scores. No numerical discrepancy outside its
criteria was reported. The complete 864-restoration experiment was not rerun.

Evidence is in `outputs/formal_experiments/experiment_2_verification/phase5b1/`:
`verification.log` and `verification.json` contain the supported command,
counts, historical file hashes, unchanged metric/algorithm source hashes,
original environment and guard report. The source-hash receipt fields were
attached after the passing check, confirming those files had remained unchanged.
Before/after preservation checks cover the original historical artifacts.

CE2 records Python 3.13.14, eight logical CPUs and eight OpenCV threads. Fresh
execution uses Python 3.12.10, a different CPU (12 logical CPUs), OpenCV 5.1.0
and one OpenCV thread. Historical timing stays in `outputs/experiment_2/`.
Full Exp3 requires a current passing verification receipt; it inherits matching
baseline/spatial quality with original case/environment provenance, re-times all
spatial candidates alongside frequency candidates, and checks every shared
output pixel hash. Any mismatch stops reuse without rewriting CE2. Fresh timing
is never mixed with historical timing or presented as a historical measurement.

## Implementation and exact scientific inventories

All new production infrastructure is under `experiments/formal/`; the preliminary
`experiments/experiment_1.py` and `experiment_3.py` are unchanged.

| Module | Responsibility |
|---|---|
| `design.py`, `configs/exp1.json`, `configs/exp3.json` | Frozen validated machine-readable grids, canonical fingerprints, deterministic plans and native-resolution cutoff resolution |
| `inputs.py` | Frozen metadata and association checks, explicit development allowlists, byte hashes, in-memory PNG decoding and held-out guard |
| `numerics.py` | Dispatch to existing production algorithms, canonical metrics and `measure_runtime`; no duplicated filter/metric mathematics |
| `checkpoint.py` | Checksummed atomic case bundles, exclusive lock, semantic validation, immutable completed runs and repeatable CSV projection |
| `runner.py` | Sequential bounded-memory execution, input/environment/code manifests, progress, failure/segment records, resume and conditional quality reuse |
| `history.py` | Supported read-only CE2 checking/replay and stale-receipt rejection |
| `exports.py` | Deterministic representative/success/failure selection, hash-checked replay, native PNGs and selected intermediate evidence |
| `runtime.py` | Process-local numerical settings and external Windows process-memory sampler |
| `estimate.py`, `__main__.py` | Engineering cost extrapolation and explicit plan/pilot/full/verify/estimate/recover commands |

| Design | Baselines | Intensity | Spatial | Frequency | Records | Timed samples | Successful design calls including warmups |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full Exp1 plan | 96 | 672 | 0 | 0 | **768** | 3,360 | 4,032 |
| Historical CE2 | 96 | 0 | 864 | 0 | **960** | 4,320 | 5,184 historical |
| Full Exp3 plan | 96 | 0 | 864 | 576 | **1,536** | 7,200 | 8,640 |
| New full Exp1 + Exp3 design | 192 | 672 | 864 | 576 | **2,304** | 10,560 | 12,672 |
| Isolated pilot | 12 | 42 | 54 | 36 | **144** | 660 | 792 |

All 16 clean references and all three severities remain in each full plan.
Gamma is .5/.8/1/1.5/2, plus stretching and NumPy equalization. Spatial methods
are mean/median/Gaussian at 3/5/7, sigma 0 for Gaussian. Frequency candidates
are ideal/Gaussian low-pass with c 40/80/160. Every frequency case records
`D0=(c/700)*min(H,W)` at full precision, c, native shape, resolved parameters
and FFT-bin units. No high-pass restoration candidate exists. The policy's
aspect-ratio, resolution and text-scale limitations remain in the protocol;
filter mathematics and border behavior were not changed.

The pilot uses 002/008/014, with low contrast/moderate and uneven illumination/
severe for all seven intensity configurations; Gaussian/moderate and impulse/
severe for all 15 spatial/frequency configurations. Its plan was validated and
reported before execution. Separate pilot/full prefixes prevent case-key
collisions, and the pilot never substitutes for formal evaluation/timing.

The planner shuffles source IDs, input pairs, and candidates using a local
`random.Random(42)` while keeping each baseline first. The plan and immutable
identity retain the complete order. Metadata-only planning created
`outputs/formal_experiments/planning/phase5b1_full.json` and
`phase5b1_pilot.json`; planning invokes no restoration or metric calculation.

## Benchmark and metric boundaries

MSE/PSNR/SSIM use canonical `evaluation.evaluate_image`; Sobel edges use threshold
50 and canonical exact/tolerant matching at radii 0/1. Original shapes, uint8
data and reference associations are preserved. Positive-infinite PSNR is saved
as `inf`, undefined fields as null/empty with edge status, and NaN is rejected.
Stored gains are processed minus baseline, with equal infinities undefined.
Gradient correlation is not substituted for Edge F1. Baselines have null timing.

Each restoration calls canonical `measure_runtime` with one warmup and five
measurements. Frequency timing includes the complete FFT, mask, inverse and
uint8 conversion, with no cached transform or mask. I/O, metric calculation,
hashing, OpenCV equalization validation, checkpoint writes, replay, plotting and
exports are outside algorithm timing. Histogram correctness checks compare with
OpenCV separately and do not create another candidate or timing sample.

The benchmark CLI sets OMP/OPENBLAS/MKL/NUMEXPR/VECLIB/BLIS thread environment
variables to 1 before numerical imports, then calls `cv2.setNumThreads(1)` only
inside its own process. Production UI code/settings are unchanged. Effective
OpenCV threads=1 is recorded. Optional `threadpoolctl` is absent, so actual
native BLAS pool sizes are explicitly unqueried; environment requests are not
claimed as independent proof of every library's internal thread count. NumPy
FFT receives no parallel-worker request. NumPy's optional PyYAML suggestion does
not prevent its build/configuration record, and no package was installed.

Images are processed sequentially with one clean/reference-edge/input/output
working set; prior outputs are released outside timing. A separate lightweight
Windows process samples parent working set, process-lifetime peak and available
physical memory every .25 s. It runs no experiment work or numerical filtering.
Peak values include imports, scoring and exports, not just filter buffers.

## Checkpoints, interruption recovery and duplicate prevention

Each run directory has one exclusive `writer.lock`. Identity covers exact
configuration, mode, full ordered plan, frozen input metadata, numerical/source
code hashes, dependencies, executable/CPU/build/thread settings, and any CE2
verification receipt. Volatile timestamps and memory observations are outside
the identity hash. Changed configuration, input, environment, source or plan
prevents resume.

A completed case is a single checksummed JSON transaction containing its row,
all five timing samples when applicable, identity and attempt ID. The writer
flushes/fsyncs a temporary file and atomically replaces it. Checkpoint filenames
are hashes of case IDs to avoid long Windows paths. Resume checks checksums,
expected keys, semantic shape/parameter/metric/sample integrity and timing
statistics; it rejects duplicate, incompatible or corrupt checkpoints. Orphan
temporary bundles are quarantined with evidence. CSVs are projections of committed
bundles, regenerated in plan order rather than appended again on resume.

Controlled exceptions record case/attempt/error information and preserve committed
transactions. An interrupted in-flight timing sequence is never partially reused;
the case restarts with a fresh attempt and all six calls. Unknown partial call
counts are labeled unknown, not included in successful-design totals. Abrupt
termination may leave a stale lock; `recover-lock` requires proof that the local
owner process is absent, refuses live/remote/unknown owners, and retains a recovery
record. Completed run directories are immutable; use a new run ID for new work.

Recovery commands, shown for an authorized interrupted run:

```powershell
.\.venv\Scripts\python.exe -m experiments.formal pilot --output outputs/formal_experiments/pilot/phase5b1 --resume
# Only after a dead-owner error and verification; not needed for the controlled pause:
.\.venv\Scripts\python.exe -m experiments.formal recover-lock --output outputs/formal_experiments/pilot/<run_id>
```

Both controlled mid-case exception recovery on tiny synthetic fixtures and a
real pilot pause after five committed cases are tested. The latter retains
before/after checkpoint hashes in the ignored audit evidence. Each segment
keeps its own guard and memory observations. Progress reports completed/expected
records, case ID, elapsed time and an explicitly estimated remaining time.

## Representative storage and replay

All numerical rows, timing samples, case bundles, input/config/code/environment
manifests, failure/segment logs and output pixel hashes are retained. Source
PNG byte hashes and CE2-compatible shape/dtype-prefixed pixel hashes have distinct
roles. Pilot/full/historical directories are separate.

The pilot retains exactly 22 native PNG restorations for storage calibration:
all seven intensity configurations on 002 low-contrast moderate and all 15
spatial/frequency configurations on 002 Gaussian moderate. Outputs are replayed
after numerical completion; their pixel hashes and decoded PNG pixel hashes
must match the committed result. The 22 replay calls are export overhead,
separate from the 792 benchmark design calls. One extra forward FFT supplies
the representative spectrum and is separately reported as diagnostic work.

Selected page/crop comparisons, histogram/CDF/mapping JSON, centered log-spectrum
and mask previews are exported with roles, byte hashes, shapes, display scaling
and coordinates in `artifact_manifest.csv`. Native baseline/reference images
are linked by path/hash instead of copied repeatedly. No full complex FFT arrays
or every-restoration archive is created.

Full-run selection implements the protocol's context best/worst anchors,
method coverage, objective SSIM/PSNR/exact-edge failures, metric disagreement,
tolerance warnings, paired k3/k7 losses and cutoff extremes with deterministic
case-ID ties. The combined upper bound remains 152 selected IDs before
deduplication. All scientific records survive even when their image is not
retained. Human visual ratings and full-reference scores for unpaired images
are not invented. Formal summary/report interpretation remains a later step.

## Pilot measurements and resource estimates

The isolated completed run is `outputs/formal_experiments/pilot/phase5b1/`.
`pilot_report.json`, `run_manifest.json`, the two resource/memory segment records,
raw CSVs, checkpoints and export/artifact manifests retain the actual evidence.

| Observed result | Measurement |
|---|---:|
| Evaluation records | 144: 12 baselines, 132 restorations |
| Measured samples / successful-design algorithm calls | 660 / 792 |
| Completed/checksummed case bundles | 144 unique planned IDs |
| Pre-pause checkpoints preserved byte-for-byte | 5 of 5 |
| Execution segments / numerical failures | 2 / 0 |
| Sum of recorded execution-segment wall time | 5,137.95 s = **85.63 min** |
| Start-to-end elapsed, including the controlled pause | 5,245.56 s = **87.43 min** |
| Segment invocation durations | 15.92 s and 5,122.18 s |
| Peak parent working set, both segments | 1,283,784,704 B ≈ **1.20 GiB** |
| Minimum sampled available system memory | 12,023,234,560 B ≈ 11.20 GiB |
| Native calibration restorations / all selected artifacts | 22 / 27 |
| Representative artifact bytes | 64,849,325 B ≈ **61.85 MiB** |
| Run-directory completion snapshot | 187 files, 66,508,396 B ≈ 63.43 MiB, before final analysis/report additions |
| Replayed native outputs / decoded-PNG hash agreement | 22 / all passed |
| Extra export-only numerical work | 22 restoration replays + one diagnostic forward FFT |
| NumPy/OpenCV equalization checks | Six, all exact; max/mean difference and differing-pixel count all zero |

All original measurements remain unchanged. Six gamma-1 control cases retained
their input pixels; all checkpoint metric/sample/parameter/hash checks passed.
The final read-only audit also compared the run's recorded source hashes to the
current implementation, verified all 144 bundle checksums and expected case IDs,
and confirmed no duplicates or failures. Four exported page/crop/spectrum/mask
PNGs were visually inspected for legibility and scaling. This is export QA, not
a human quality rating or a method/pipeline recommendation.

Algorithm timing summary below pools the retained samples across the pilot's
three shapes and each family's configurations. It describes engineering cost,
not a scientifically matched ranking across different parameters/resolutions.
`pilot_runtime_by_method.csv` retains full sample counts, mean and range as well.

| Method | Cases | Timed samples | Median sample, ms | Mean sample, ms |
|---|---:|---:|---:|---:|
| Gamma | 30 | 150 | 167.379 | 179.199 |
| Contrast stretching | 6 | 30 | 152.068 | 126.002 |
| NumPy equalization | 6 | 30 | 75.702 | 65.344 |
| Mean | 18 | 90 | 10.532 | 10.505 |
| Median | 18 | 90 | 16.555 | 110.794 |
| Gaussian spatial | 18 | 90 | 6.344 | 7.138 |
| Ideal low-pass | 18 | 90 | 1,611.186 | 2,023.228 |
| Gaussian low-pass | 18 | 90 | 1,694.971 | 2,066.056 |

### Observed wall-clock disruptions and estimate limits

The long total wall time is not evidence that the FFT calls normally take tens
of minutes. One quality-scoring phase, on 002 / impulse severe / Gaussian
low-pass c40, recorded **2,310.46 s**, versus **22.65 s** for that case's complete
six-call filtering phase. Its five measured filter calls were 3,788.597,
3,753.7573, 3,705.0221, 3,741.1644 and 3,883.1019 ms: median 3,753.7573 ms.
Export recorded **2,075.77 s** in total. The separate memory sampler shows gaps
of **2,307.62, 1,515.08 and 509.08 s**, consistent with interruptions outside
ordinary processing, but their cause is **unverified**. No OS suspend/scheduling
telemetry was collected. Do not assert a specific cause or relabel elapsed time
as CPU time. Export encoding, replay and plotting were measured as one combined
export phase, not independently timed subcomponents; a clean follow-up should
refine that instrumentation if separate subcomponent estimates are needed.

`full_cost_estimates.json` and `full_case_cost_estimates.csv` preserve the raw
mean-rate extrapolation, which includes those wall delays: **15.27–18.33 hours
combined** with the declared 25–50% reserve. This is a disruption-sensitive
observational model, not a credible normal-throughput promise. No record, timing
sample or repetition was removed or rewritten to improve that estimate.

`timing_anomalies_and_sensitivity.json` supplies a clearly separate planning
sensitivity: median quality-phase seconds/pixel over **all 144 observations**,
the original five-sample algorithm means, and an explicit export allowance of
the worst observed case's mean call cost plus five seconds per selected output.
The export allowance is an assumption, not a measured disruption-free export.
The model retains CE2 baseline/spatial quality reuse while re-timing every
spatial/frequency candidate. With a 25–50% reserve it gives:

| Proposed study | Conditional planning range |
|---|---:|
| Exp1 | 59.09–70.91 min |
| Exp3, verified CE2 quality reuse and all fresh timing | 3.70–4.44 h |
| Combined | **4.68–5.62 h** |

These are engineering sensitivities, not confidence intervals or permission to
change the design. Differences in page FFT factorization, the unmeasured largest
shape, severity-dependent compression, checkpoint-plan size and possible future
host interruptions remain limitations. **Recommend approval of an uninterrupted
repeat of the same isolated pilot before relying on end-to-end/export estimates
for a full run.** No repeat or additional experiment was performed here.

Pilot numerical data at estimation time occupied 1,675,883 B; linear full-design
extrapolation was 26,814,128 B (~25.57 MiB), suggesting a revised **32–64 MiB
numerical budget**, plus the existing 0.5 GiB checkpoint/staging headroom.
Observed native PNG density ranged .0753–.5927 B/pixel. Applying those bounds
to at most 152 largest-shape selected outputs gives approximately **92–723 MiB**
for native restorations before other figures/intermediates. Keep **0.5–2 GiB
visual headroom**, monitor actual use, and retain all required numerical/selected
evidence rather than silently dropping cases to satisfy a budget. No all-output
13.53 GiB restoration archive was created.

## Verification commands and tests

The ignored audit wrapper installs held-out protection before test/module imports.
New tests were inspected: they use synthetic arrays, temporary checkpoint/export
files, and frozen metadata only. A hypothetical held-out hook call tests rejection
without opening a real held-out path. Neither deferred dataset reader is run.

Executed commands from `C:\UniversityProjects\Image-Enhancement`:

```powershell
git status --short
git branch --show-current
git log -1 --format='%h %s'
git show --stat --oneline HEAD
.\.venv\Scripts\python.exe .pytest_cache/phase5b_audit.py baseline
.\.venv\Scripts\python.exe .pytest_cache/phase5b_audit.py preflight
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe .pytest_cache/phase5b_audit.py ce2
.\.venv\Scripts\python.exe .pytest_cache/phase5b_write_configs.py
.\.venv\Scripts\python.exe -m experiments.formal plan --study both --mode full --output outputs/formal_experiments/planning/phase5b1_full.json
.\.venv\Scripts\python.exe -m experiments.formal plan --mode pilot --output outputs/formal_experiments/planning/phase5b1_pilot.json
.\.venv\Scripts\python.exe -m experiments.formal verify-ce2 --output outputs/formal_experiments/experiment_2_verification/phase5b1
.\.venv\Scripts\python.exe .pytest_cache/phase5b_refresh_receipt.py
.\.venv\Scripts\python.exe .pytest_cache/phase5b_audit.py focused
.\.venv\Scripts\python.exe .pytest_cache/phase5b_audit.py suite
.\.venv\Scripts\python.exe -m experiments.formal pilot --output outputs/formal_experiments/pilot/phase5b1 --stop-after 5
.\.venv\Scripts\python.exe .pytest_cache/phase5b_pilot_report.py pause
.\.venv\Scripts\python.exe -m experiments.formal pilot --output outputs/formal_experiments/pilot/phase5b1 --resume
.\.venv\Scripts\python.exe .pytest_cache/phase5b_pilot_report.py report
.\.venv\Scripts\python.exe -m experiments.formal estimate --pilot outputs/formal_experiments/pilot/phase5b1 --inventory outputs/formal_experiments/planning/phase5b1_full.json
.\.venv\Scripts\python.exe .pytest_cache/phase5b_timing_analysis.py
.\.venv\Scripts\python.exe .pytest_cache/phase5b_inventory.py
.\.venv\Scripts\python.exe .pytest_cache/phase5b_final_check.py
.\.venv\Scripts\python.exe .pytest_cache/phase5b_audit.py preserve
git diff --check
git status --short
```

The new test file covers full/pilot counts, grids/cutoffs, determinism, parameter
rejection, metric dispatch, exact six-call timing, input immutability, checksums,
sample integrity, resume/duplicates/configuration mismatch, lock/completed-run
rejection, orphan quarantine, synthetic in-flight recovery, representative PNG
reproduction and explicit full-mode separation. The full safe-suite invocation
keeps these exact two deselections:

```text
tests/test_dataset.py::test_images_and_duplicates
tests/test_dataset.py::test_manifest
```

Initial focused run: 40 passed in 2.30 s; expanded recovery coverage passed 42.
Final focused run: **45 passed in 4.63 s**. Final safe regression: **976 passed,
zero failures, zero skips, two deselected in 41.21 s**. The earlier safe run
passed 973 before three extra cases were added. JUnit and guard JSONs are
under `.pytest_cache/phase5b_{focused,suite}.{xml,json}`. `pip check` reported no
broken requirements. No existing assertions/tests were weakened or edited.

## Created files and preservation evidence

New implementation files: `experiments/formal/__init__.py`, `__main__.py`,
`design.py`, `inputs.py`, `checkpoint.py`, `numerics.py`, `runtime.py`,
`history.py`, `runner.py`, `exports.py`, `estimate.py`, and `configs/exp1.json`,
`configs/exp3.json` within that directory. New test:
`tests/test_formal_experiments.py`. New documentation: this file. The only
modified pre-existing tracked file is `docs/formal_experimental_protocol.md`,
with the approved single-thread implementation decision and evidence link.

New result trees are `outputs/formal_experiments/planning/`,
`experiment_2_verification/phase5b1/` and `pilot/phase5b1/`, with artifacts
described above. The complete per-file created/modified inventory, byte sizes and
SHA-256 values are in `outputs/formal_experiments/phase5b1_file_inventory.json`;
its own path is recorded with self-hash excluded. It enumerates every checkpoint,
CSV, manifest, memory trace, representative output and source/document/test file
rather than omitting generated numerical evidence from the change report.

Necessary ignored audit files use `.pytest_cache/phase5b_*`: the audit wrapper,
baseline/CE2/preservation JSONs, configuration writer, receipt source-hash helper,
focused/suite JUnit and guard records, pilot report/pause-checkpoint helper,
timing-sensitivity helper and file-inventory helper. The approved initial
integrity audit reused `phase5a_verify.py`; it did not regenerate images.

The final preservation audit compares the original 713-file baseline, excluding
held-out contents before hashing. It permits only the protocol note to differ:
**712 other pre-existing files remain unchanged**, including all development
sources/variants, historical outputs, algorithms, UI, requirements and existing
tests. Guards recorded **zero actual held-out access attempts** in input checking,
CE2 verification, pilot segments and both test runs. Native image reads are
restricted to verified development bytes decoded in memory; the only inspected
result images were the newly exported pilot artifacts.

Final branch/HEAD remain `integration` / `64b17c2`. Working-tree entries are the
protocol modification and new infrastructure, test, documentation and formal
output tree: **211 new files and one modified existing file**, including the
per-file inventory itself. Ignored audit/cache files are additional local evidence.
No Git stage/commit/push/merge/rebase/branch operation occurred.
`git diff --check` passes; the new-file whitespace check is recorded separately
by the final audit. Numerical/source identity remained unchanged throughout both
pilot segments. Performance wall-time readiness remains conditional on the
disruptions discussed above, not on changing scientific coverage or repetitions.

## Limitations and next execution

Only three development shapes/severities were piloted. They cannot establish
general restoration performance, timing prediction intervals, all-page numerical
equivalence or multi-user capacity. Native numerical-library pool counts are
partly unverified as described above. Numerical rows preserve all quality values;
none were used to remove methods or tune the formal grid. The full formal
inventories were planned, not executed. Existing algorithms, application/UI,
requirements, source data, metadata and historical outputs remain preserved.

Recommended manual commit groups after review: infrastructure/configs/tests;
approved protocol decision note and this implementation document; then planning,
CE2 verification and pilot numerical/resource/representative evidence. Review
selected binary artifacts and checkpoint/memory records as part of that evidence
group. Do not include `.pytest_cache/` audit helpers in commits. No commit is
performed by this phase.

Exact proposed **next full Exp1 command — NOT executed**, requiring human approval:

```powershell
.\.venv\Scripts\python.exe -m experiments.formal full --study exp1 --execute-full --output outputs/formal_experiments/experiment_1/phase5b2_exp1
```

There is no default execution, import-time runner or automatic promotion from
pilot to full mode. Full execution requires both the explicit `full` subcommand
and `--execute-full`. Imports/tests cannot trigger it automatically. Stop after
the isolated pilot report and await human approval before either full experiment.
