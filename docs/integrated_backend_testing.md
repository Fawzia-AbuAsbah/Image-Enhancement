# Integrated backend verification — Phase 3G

Starting integration commit `edb37bcacb2184adb8856badc75123f82366203b`.
Balsam contributed the development dataset, degradations, spatial filters,
evaluation, Experiment 2 and application services. Fawzia contributed analysis,
intensity, histogram and frequency methods, preliminary Experiments 1 and 3
and integration through 3E. Balsam's 3F spatial adapters remain unchanged.
This Phase 3G investigation, correction and automated testing used Codex
assistance on Balsam's machine. Independent review remains pending.

## Numerical correction

Fawzia's original centered frequency convention uses FFT-bin radius D and
positive finite cutoff c. Gaussian low-pass gain is exp(-D²/(2c²)). High-pass
gain is its complement. Before this change, squaring 1e-200 rounded to zero.
The DC gain became NaN, producing a black uint8 result with no stage error
for an 8×8 input of 137 and 64 nonfinite signed diagnostic pixels. Squaring
1e200 raised OverflowError, reported as a stage failure for restoration and
propagated by diagnostics. The original six cases gave four failures and
two passes. The two ordinary controls used c=4.

Only Gaussian mask construction changed in production. For binary64 c below
sqrt(tiny), every nonzero bin has D >= 1, so its gain is smaller than half
the smallest subnormal. DC remains one. At or above sqrt(max/2), even a
squared distance of order 10^38 (beyond practical image sizes) yields an
exponent of magnitude below 10^-269. Its exponential rounds to one. These
two representable limits avoid forming unsafe ratios or squares. They are
evaluation branches and impose no user cutoff restrictions. For intermediate
values the original expression is retained, widening unsafe narrow scalars.
Positive division overflow implies a zero exponential. Only expected overflow
and underflow in that array expression are locally ignored. Invalid operations
and division by zero remain visible. High-pass uses the original subtraction,
so gains very close to unity can yield zero in the complement as before.

The independent test uses 70-digit Decimal arithmetic on integer squared
distances. Four ordinary and fourteen extreme or adjacent cutoffs exercise
nonconstant and constant inputs under strict NumPy error handling. Binary
limits must match exactly. Ordinary weights allow four binary64 epsilons
for radial rounding and exp, signed inverse FFT comparisons allow four
epsilons times the peak input. Historical comparisons use no tolerance.

The pre-edit capture includes constant, impulse, gradient, synthetic text
and unscaled dev_real_003/004. Both masks at 0.1, 0.5, 1, 2, 3, 4, 5, 10,
12, 15, 40, 80 and 160 gave 156/156 identical records. Each includes input,
mask, filtered spectrum, signed response and output hashes plus sample values,
shape and dtype. Eight invalid-call exception records also matched. The
review archive preserves both captures and separate failure and limit logs.

## Coverage matrix

The backend decodes uploads in memory, freezes grayscale snapshots, binds
immutable stages, dispatches through the production registry, then scores
aligned references and builds ZIP downloads. High-pass runs separately.

| Area | Existing coverage | Phase 3G verification |
|---|---|---|
| Input | validation, app_services, final_qa test dtype, dimensions, corrupt files, depth, limits | L PNG, RGB BMP/TIFF and transparent RGBA PNG through B, read-only strided input |
| Binding | pipeline_parameters rejects invalid numbers, unexpected keys and types | Defaults, missing cutoff, parameter snapshots, immutable mappings |
| Registry | pipeline checks membership and legacy dispatch | Independent direct functions for all nine, default gamma identity |
| Spatial | spatial_filters and spatial_filter_consolidation | mean, median, gaussian and numpy_mean in mixed runs and ZIP replay |
| Intensity | intensity_pipeline_integration | gamma and contrast_stretching, both orders on development data |
| Histogram | histogram and intensity_pipeline_integration | histogram_equalization with empty mapping in A and E |
| Frequency | frequency and frequency_pipeline_integration | ideal_lowpass and gaussian_lowpass, boundary and historical comparisons |
| Diagnostics | frequency_pipeline_integration | ideal_highpass and gaussian_highpass, signed and complex arrays, masks, logs, display, runtime and retained bytes, blocked as stages |
| Mixed pipelines | category-specific compositions | A through F, exact uint8 direct correspondence after each step |
| Order | pipeline and pipeline_parameters | impulse mean then gamma differs from reverse, repeated mean 3/7, IDs and four-stage cap |
| Intermediates | pipeline snapshots | independent hashes, exported PNG and ordered replay |
| Immutability | validation and algorithm contracts | original copies, non-aliasing outputs, readonly arrays, preserved settings |
| Evaluation | evaluation_consistency, final_qa | aligned input/final vs canonical MSE, PSNR, SSIM, both edge F1 radii, absent/mismatched/tiny references |
| Runtime | pipeline timing and evaluation tests | finite per-stage ms, sum and CSV consistency, separate wall times |
| Exports | report tests | strict JSON, reference opt-in, legacy and flexible reconstruction, pixel hashes |
| Failure | app stale-state invalidation and pipeline errors | success followed by invalid stage 2 output, preserved prefix, no final or export |
| Memory | frequency retained-byte contract | isolated Windows workers, repeated runs and weak-reference release |

The six functional fixtures in `tests/test_backend_roundtrip.py` are A median /
gamma / equalization, B stretch / Gaussian, C Gaussian LP / gamma, D gamma /
ideal LP / stretch, E NumPy mean / equalization / Gaussian LP, F mean / gamma /
mean / ideal LP. They total 17 stages. Each matches direct calls, and each
export replays from its own input PNG and stage configuration. Legacy spatial
export also replays. Non-spatial methods use explicit mappings. Both low-pass
methods require cutoff. Missing scores are null, infinite PSNR is the string
"inf" and processing CSV contains timing rather than scores. No diagnostic
image was scored or exported as a restoration.

## Development checks and resources

`outputs/integrated_backend/real.json` records 11 full-resolution runs with
25/25 exact direct stage matches including dimensions, parameter values and
pixel hashes (shape string then C-order bytes). Clean 002, 008, 012 and five
moderate variants cover Gaussian noise, impulse noise, uneven illumination,
low contrast and Gaussian blur. The two unpaired documents
dev_real_003 and 004 were used without scoring.
Median and gamma were checked in both orders on 008 without assuming
noncommutativity. No quality ranking or parameter selection was performed.

`outputs/integrated_backend/resources.json` records bytes and seconds for
16 sequential Windows x64 workers, two runs each. Inputs were 256², 1024²,
1159×1536 and 2400×3150 (width × height). GetProcessMemoryInfo reports
working set and process-lifetime peak, including imports and input loading.
GlobalMemoryStatusEx supplies available physical memory at sample times.
The initial sample follows input creation. The end sample includes retained
results and requested lazy views. Release follows deletion and garbage
collection. Diagnostic service time excludes lazy products. The wall clock
includes them. The second peak includes the first run. Allocation estimates
for admission are safeguards, not measured peaks or pass criteria.

| 008 first run | Initial MiB | Peak MiB | End MiB | Released MiB | Wall seconds |
|---|---:|---:|---:|---:|---:|
| Median | 74.1 | 103.3 | 88.7 | 74.3 | 0.007 |
| Median + gamma | 74.1 | 326.6 | 95.9 | 74.2 | 0.215 |
| Above + Gaussian LP | 74.1 | 730.9 | 103.7 | 74.8 | 3.568 |
| Gaussian HP with lazy views | 74.4 | 716.7 | 543.7 | 75.0 | 4.238 |

All observed array weak references cleared. The diagnostic's three core
arrays account for 241,920,000 bytes on 008. Working set includes additional
memory and allocator effects. Minimum sampled available memory was 2101 MiB.
This bounded check cannot exclude leaks in prolonged or concurrent sessions.
Phase 4 should limit concurrent FFT work, release old diagnostics, budget
temporary arrays and separately design any diagnostic downloads.

## Safety and regression record

Static inspection found no application/backend import of generate_samples.
That script writes sample images at module scope and was excluded. Importing
21 modules in a disposable copy with bytecode disabled left file hashes
unchanged. Matplotlib selects Agg at import, a process-wide side effect.
The experiment_2 module reads its configuration. No formal experiment ran.

Both frozen CSV hashes, 20 development hashes, 240 generated variants and
15 deterministic replays passed. Historical output trees 1/2/3 retained
42/45/45 tracked files. The Experiment 2 check validated 960 records, 4320
timings, 26 tables and three cases with matching baselines.

Run from the root with Python 3.12.10 and all 52 pinned dependencies:

```powershell
.\.venv-integration\Scripts\python.exe -m pytest tests/ -v --durations=20 --deselect=tests/test_dataset.py::test_images_and_duplicates --deselect=tests/test_dataset.py::test_manifest
.\.venv-integration\Scripts\python.exe -m experiments.analyze_experiment_2 --check --replay
```

| Run | Collected | Passed | Deferred | Seconds |
|---|---:|---:|---:|---:|
| Initial | 879 | 877 | 2 | 33.20 |
| Correction | 903 | 901 | 2 | 75.54 |
| Integrated | 919 | 917 | 2 | 69.15 |

All original passing IDs remained present. Zero failures or skips in these
three safe runs. The two deselections prevent held-out content access. No
threshold is inferred from wall time. Phase 4 can be considered after
independent review and approval. UI work remains outside this phase.
