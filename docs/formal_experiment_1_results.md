# Formal Experiment 1: intensity restoration of degraded documents

## Execution and verification

The user completed the approved formal experiment in local PowerShell, on
`integration` at `e832393a35c5f3a212c2e14c91415feae7044d64`. This phase verified
and analyzed its saved measurements; **no restoration or benchmark was rerun**.
Raw results are immutable in
`outputs/formal_experiments/experiment_1/phase5b2_exp1/`. Derived results are
separate in `outputs/formal_experiments/experiment_1_analysis/phase5b2_exp1/`
(hereafter “analysis directory”).

| Integrity item | Verified result |
|---|---|
| Completion/lock/failures | Complete; no writer lock; no recorded failures |
| Planned unique records | 768: 96 degraded baselines and 672 restorations |
| Timing | 3,360 original samples; 4,032 successful-design calls including warmups |
| Source/input provenance | All 16 clean source and 96 selected variant byte hashes, native dimensions and uint8 dtype match |
| Checkpoints and CSVs | All checksums, planned IDs, row values/order and five-sample timing statistics match |
| Configuration/code | Frozen configuration, full plan, manifests and original numerical/source hashes match current committed implementation |
| Representatives | All 54 saved restoration PNGs match encoded-file hashes and committed output pixel hashes; all 57 artifact files verify |
| Identity control | All 96 gamma-1 outputs equal their degraded inputs by pixel hash |
| Held-out isolation | Recorded run/segment/resource guards and new analysis guard have zero denied access attempts; no testing image contents opened |

`integrity_verification.json` retains all raw file hashes, counts, configuration
fingerprint and run audit. The independent initial verification also checked
paired deltas and PSNR/MSE consistency before analysis. Hashes of **all 1,762
pre-existing inventoried files**, including the user-completed raw run, were
captured before this phase for the final preservation audit. Held-out image
paths were excluded before content hashing.

Recorded execution began `2026-12-16T12:25:33.915470+00:00` and its segment ended
`2026-12-16T15:45:25.139934+00:00`. The resource summary reports **11,991.72 s**
(199.86 min) wall time; the final numerical progress of 11,957.71 s preceded
the 33.29 s export phase and final overhead. The user explicitly reported laptop
sleep and automatic continuation after waking. These durations are **not
uninterrupted active computation or CPU time**.

## Objective, controls and aggregation

Compare five gamma mappings (.5, .8, 1, 1.5, 2), min–max contrast stretching,
and NumPy CDF-min histogram equalization under low contrast and uneven
illumination. Each of 16 development references provides both degradations at
mild/moderate/severe levels: 96 inputs × (one baseline + seven configurations)
= 768 records. The entire approved matrix is retained. OpenCV equalization
is a numerical reference only; it is not an eighth restoration family.

Native-resolution aligned grayscale uint8 pairs use the existing canonical
MSE, PSNR, uniform-window 7×7 SSIM, Sobel threshold 50 exact Edge F1, and
one-pixel-tolerant Edge F1. Metric definitions, filter mathematics, parameter
grids and one-warmup/five-repetition timing were not changed. MSE improves
downwards; PSNR, SSIM and F1 upwards. Stored gains are output minus matched
degraded baseline, so negative MSE gain is improvement. Baselines are untimed.

The independent unit is the source document, **n=16**. Within a severity/config
cell there is one observation per source. For pooled results, first average the
three severities within each source, then weight those 16 source means equally.
The tables retain means, medians, population SD, range, quartiles, finite/missing/
infinite counts and per-document values. Gain counts below count paired **cases**
(48 per degradation/configuration), not 48 independent documents. No significance
claim or bootstrap analysis was added.

Nonfinite handling remains explicit: positive/negative infinity are preserved in
raw observations; descriptive arithmetic is finite-only with exclusion counts;
missing scores are not zero. Ranking comparisons use the same complete finite
document cohort across all candidates for each objective, reporting exclusions.
There were no infinite PSNR values in this run. Undefined baseline deltas are
retained as missing. No perfect-score cap or fabricated reference score is used.

## Reduced-contrast restoration

The table shows equal-document means pooled over the three severities.
PSNR is a mean of per-image dB values, not PSNR recomputed from pooled MSE.

| Configuration | MSE | PSNR, dB | SSIM | Exact F1 | Tolerant F1 |
|---|---:|---:|---:|---:|---:|
| Degraded baseline | 4270.19 | 13.432 | .90070 | .94434 | .99325 |
| Gamma .5 | 2133.76 | 15.834 | .89573 | .90588 | .98750 |
| Gamma .8 | 3139.27 | 14.764 | .90636 | .93704 | .99207 |
| Gamma 1 | 4270.19 | 13.432 | .90070 | .94434 | .99325 |
| Gamma 1.5 | 7823.18 | 10.501 | .86041 | .95015 | .99449 |
| Gamma 2 | 11938.37 | 8.446 | .79576 | .94197 | .99360 |
| Contrast stretching | **14.95** | **54.613** | **.99706** | **.99004** | **.99814** |
| NumPy equalization | 1868.17 | 17.234 | .88537 | .79727 | .91865 |

Stretching has the highest mean SSIM, PSNR and exact F1 at every severity.
Its per-severity results are:

| Level | Baseline SSIM | Stretch SSIM mean ± population SD | Stretch SSIM median | Baseline PSNR | Stretch PSNR |
|---|---:|---:|---:|---:|---:|
| Mild | .97820 | .99750 ± .00836 | .999997 | 18.554 | 58.149 |
| Moderate | .91924 | .99727 ± .00892 | .999946 | 12.651 | 53.443 |
| Severe | .80465 | .99642 ± .01209 | .999943 | 9.091 | 52.246 |

Stretching improves PSNR in **48/48** cases and SSIM in **47/48**. The exception
is manuscript 001, mild: SSIM falls .01656 to .96524 despite increased PSNR
(25.923 dB). This reference does not contain either black-zero or white-255
pixels; forcing its narrower natural range to 0–255 is not an exact inverse
of its original tones. Its pooled source means remain in the primary analysis.

The controlled degradation is approximately affine around 128. Min–max expansion
can almost undo it on pages that originally span the full range, leaving
rounding/quantization error. This explains a strong result on this generator,
not a claim about arbitrary real low-contrast acquisition. Mild tolerant F1
instead favors gamma 1.5 (.99924 versus stretching .99829), although gamma 1.5
substantially worsens mean PSNR and SSIM. A near-perfect tolerant edge score
does not imply fidelity or readability.

Equalization has mixed contrast results: SSIM improves in 26/48 and worsens in
22/48; PSNR improves in 33/48 and worsens in 15/48. Severe-input mean SSIM gains
.09053, but the pooled exact F1 is only .79727 and source-to-source variation
is large (pooled source SSIM SD .13563). Gamma .8 improves all 48 PSNR values
but only 29 SSIM values; gamma .5 improves 45 PSNR values but 19 SSIM values.
Gamma 2 worsens both scores in all 48 cases.

## Uneven-illumination restoration

| Configuration | MSE | PSNR, dB | SSIM | Exact F1 | Tolerant F1 |
|---|---:|---:|---:|---:|---:|
| Degraded baseline | 3629.59 | 14.074 | .94654 | .98728 | .99870 |
| Gamma .5 | **1216.66** | **18.595** | **.96970** | .96416 | .99522 |
| Gamma .8 | 2516.76 | 15.838 | .96245 | .98262 | .99811 |
| Gamma 1 | 3629.59 | 14.074 | .94654 | .98728 | .99870 |
| Gamma 1.5 | 6752.72 | 11.040 | .88883 | .97187 | .99726 |
| Gamma 2 | 9943.00 | 9.150 | .82682 | .95037 | .99334 |
| Contrast stretching | 3710.93 | 13.969 | .94409 | **.98875** | **.99901** |
| NumPy equalization | 17097.58 | 5.955 | .69396 | .87813 | .97388 |

The primary SSIM leader depends on severity:

| Level | Baseline SSIM | SSIM leader | Leader SSIM mean ± SD | Leader SSIM median | PSNR leader / mean dB |
|---|---:|---|---:|---:|---|
| Mild | .99036 | Gamma .8 | .99189 ± .00178 | .99195 | Gamma .5 / 22.972 |
| Moderate | .95697 | Gamma .5 | .97314 ± .01242 | .97680 | Gamma .5 / 18.248 |
| Severe | .89229 | Gamma .5 | .95420 ± .01211 | .95563 | Gamma .5 / 14.567 |

Gamma .5 has the highest pooled SSIM and PSNR, but improves SSIM in only
35/48 cases (5/16 mild, 14/16 moderate, 16/16 severe). Gamma .8 improves SSIM
in 46/48 and PSNR in all 48; it has a smaller pooled SSIM gain but more consistent
per-case improvement and less reduction in exact F1 than gamma .5. No method
dominates every objective. The original baseline/gamma-1 control has the highest
mean exact and tolerant F1 at mild severity; stretching leads those edge
rankings at moderate/severe severity while its mean PSNR and SSIM are slightly
worse than the baseline.

Equalization worsens **both PSNR and SSIM in all 48 cases**, as do gamma 1.5
and gamma 2. Global equalization spreads the illumination-dependent background
tones as well as the text. The saved examples show strong banding/darkening;
global stretching does not cancel the spatial illumination field. Brightening
with gamma below one reduces shading but does not make paper uniformly white.

## Document sensitivity and objective visual evidence

The prespecified secondary analysis omits only conditional reference 001 and
repeats the same summaries/rankings with n=15. It preserves every primary
SSIM leader by degradation/severity, including stretching for all low-contrast
levels and gamma .8/.5/.5 for uneven illumination. It does not replace the
16-document primary result. Full per-document values, source variation and
ranking changes for other objectives remain in the `without_001_*` tables.

Eight unique visual cases cover the prespecified success/failure/disagreement/
tolerance criteria, after duplicate reasons are combined. Native saved outputs
are reused, never regenerated. Page figures use display-only reduction;
detail panels use fixed 256×256 native-coordinate crops chosen from input/
reference geometry, identical across panels. The fourth panel is absolute
output/reference error with gray scale fixed at 0–255. Histogram/CDF vectors,
coordinates and case/reason provenance accompany every visual case.

| Visual ID | Objective case | Measured evidence and inspected appearance |
|---|---|---|
| case_07 | 014, severe low contrast, stretch; largest SSIM gain | SSIM .999948, gain +.332316; PSNR 53.200 dB, gain +44.180 dB. Saved crop closely recovers fine ornament and letter tones; residual panel is almost black |
| case_01 | 001, mild low contrast, equalization; worst SSIM/PSNR/exact-F1 gain | SSIM .39670 (−.58510), PSNR 11.252 dB (−12.003), exact F1 .17208. Background paper texture/speckles become heavily exaggerated and compete with strokes |
| case_06 | 011, severe uneven illumination, gamma .5; largest SSIM gain | SSIM .95819 (+.07214), PSNR 14.415 dB (+4.767); exact F1 still falls .01118. Text/background brighten, but the left-to-right paper gradient remains visible |
| case_03 | 001, mild uneven illumination, equalization; worst SSIM/exact-F1 gain | SSIM .63285 (−.35672), exact F1 .33079. Natural paper texture is amplified rather than restored to the reference |
| case_05 | 009, mild uneven illumination, equalization; worst PSNR gain | PSNR 5.234 dB (−13.771), SSIM .67817; tolerant F1 remains .99948 despite visibly dark, banded paper. This directly demonstrates the limits of tolerant edge agreement |
| case_04 | 004, mild uneven illumination, equalization; tolerance warning | Exact F1 .71404 versus tolerant .92286. Crop shows gray-level banding and heavier-looking stroke contours; high tolerant agreement does not certify character fidelity |
| case_02 | 001, moderate low contrast, gamma .5; tolerance warning | Exact F1 .69414 versus tolerant .91308; SSIM falls .04889. Crop shows pale strokes and reduced local contrast |
| case_08 | 016, mild low contrast, gamma 1.5; PSNR loss with SSIM gain | SSIM gains .00365 while PSNR loses 2.855 dB and exact F1 falls .01554. Background darkens; a slightly better SSIM does not establish a better restoration |

Endpoint diagnostics are limited to the **54 stored representatives**, not
fabricated for the unsaved outputs. On manuscript 001 mild low-contrast
equalization, the output introduces .105% zero pixels and .498% white pixels
where neither endpoint existed in the reference/input. This documents endpoint
saturation/range expansion but does not alone prove loss of readable content.
On successful stretch case 014, black/white fractions return to their clean
reference values (11.495% / 72.960%); the same endpoint mass can be legitimate
paper/ink restoration. Visual judgments are qualitative observations from the
listed cases, not OCR measurements or independent human rater scores.

![Mean PSNR and SSIM by severity](../outputs/formal_experiments/experiment_1_analysis/phase5b2_exp1/figures/psnr_ssim_comparison.png)

Figure 1. Equal-document severity/configuration means, n=16. The gain figure
adds ± one population SD across documents; those bars are not confidence intervals.
Exact/tolerant edge comparisons and per-source gain curves are separate figures.

![Objective low-contrast failure crop](../outputs/formal_experiments/experiment_1_analysis/phase5b2_exp1/figures/case_01_detail.png)

Figure 2. Fixed native-pixel manuscript crop: reference, input, saved equalized
output and absolute error. These figures show amplification of existing texture,
not evidence that new Gaussian acquisition noise was introduced.

## Algorithm timing, sleep interruption and resource limits

All 3,360 samples are preserved. `runtime_screening_flags.csv` uses an explicit
screening rule (sample >10× its own five-sample median), **not an exclusion rule**.
It flags one sample: document 002, severe uneven illumination, gamma 2,
repetition 2 = **556,151.3217 ms**. That case's five-sample median is only
**283.8159 ms**. Its metric phase separately took **8,418.33 s**. The external
sampler records gaps of **555.84 s and 8,414.28 s**. These observations are
consistent with interrupted execution, and sleep is user-reported, but there
are no event-aligned OS records proving which particular gap/sample corresponds
to a specific sleep event. No replacement measurement or timing-only repeat was
made.

| Recorded component | Seconds | Interpretation |
|---|---:|---|
| Five measured algorithm samples, summed | 1342.951 | Contains the long sample; a subset of the next row |
| Complete filtering phase | 1512.004 | Warmups + measurements + timing dispatch; excludes scoring/I/O/export |
| Canonical quality evaluation | 10382.959 | Includes the long metric phase; not algorithm latency |
| Input load/reference-edge preparation | 9.464 | Combined phase, not disk-only I/O |
| Output pixel hashing | 12.042 | Outside numerical benchmark |
| Atomic checkpoint commits | 9.967 | Outside numerical benchmark |
| Representative replay/encoding/figures/export | 33.290 | 54 replay calls, separate from the 4,032 benchmark calls |
| Other recorded-segment overhead | 31.545 | Residual loop/manifest/projection/validation work, not separately isolated |
| Complete resource-summary wall time | 11991.721 | About 3 h 19 min 52 s; includes interruption, not active CPU time |

The robust protocol latency is each case's five-sample median, then median
within source across repeated inputs, then median across sources. Below, the
raw sample mean/SD and robust source median are **different descriptive
estimators using all original measurements**, not corrected replacements.

| Configuration | Robust source median, ms | Raw 480-sample mean, ms | Raw sample SD, ms |
|---|---:|---:|---:|
| Gamma .5 | 199.254 | 202.135 | 78.267 |
| Gamma .8 | 387.892 | 373.931 | 138.103 |
| Gamma 1 | 198.904 | 198.606 | 73.054 |
| Gamma 1.5 | 393.186 | 380.659 | 144.762 |
| Gamma 2 | 213.609 | 1361.131 | 25349.128 |
| Stretch | 203.905 | 188.758 | 68.712 |
| Equalization | 90.829 | 92.594 | 37.634 |

IQR, MAD, min/max, sample flags, and all raw timings remain available. The plot
of all samples includes the outlier on a log axis beside the plot of all case
medians. No samples were silently dropped, and the complete five-repetition
sets remain intact. The sleep interruption limits interpretation of means and
total throughput, especially gamma 2, without invalidating the checked output
pixels and quality records. Any clean timing repeat needs separate human approval;
none is necessary to retain and analyze the current scientific quality evidence.

Peak working set was **1,287,118,848 bytes (~1.20 GiB)**. The raw run's recorded
storage snapshot was 51,213,004 bytes (~48.84 MiB); its 57 representative
artifacts totaled 43,589,820 bytes (~41.57 MiB). Values are observations of this
run, not universal resource bounds. Environment: Python 3.12.10, OpenCV 5.1.0,
12 logical CPUs, effective OpenCV threads=1; requested numerical-library thread
variables=1, with native BLAS pools not independently queried. Historical CE2
timings are not combined with these measurements.

## Reproducible artifacts, tests and preservation

`experiments/analyze_formal_experiment_1.py` implements read-only verification,
paired document-weighted statistics, finite-cohort rankings, prespecified
failure selection and timing analysis. `experiments/formal_exp1_figures.py`
renders saved-image comparisons. Both are outside `experiments/formal/`, keeping
the original experiment code identity unchanged. No restoration callable is
invoked; histogram/CDF and residual calculations describe already saved pixels.

The analysis directory contains **86 derived files**: configuration, pooled,
overall and document summaries; primary and 15-document sensitivity rankings;
objective cases; raw-runtime descriptive summaries and flags; observer gaps and
phase totals; selected-pixel diagnostics; visual case index; captions; integrity
and analysis manifests; **29 figures in both PNG/PDF** plus eight histogram/CDF
CSV vector files. Source/derived hashes are in the manifests. PDFs can contain
creation timestamps; reproducibility concerns identical numerical content and
figure methodology, not a promise of byte-identical PDF metadata.

No joint log previously existed. `docs/joint_experiment_log.csv` now records
the verified historical CE2 and pilot states and the user-completed formal Exp1
with sleep/timing limitations. The historical individual Fawzia log is unchanged.
The user executed the experiment; Codex assisted verification, analysis, tests,
figures and this documentation. Students remain responsible for independent
review, explanation and the final joint report/AI-assistance disclosure.

Executed commands from the repository root:

```powershell
git status --short
git branch --show-current
git log -1 --format='%H %s'
.\.venv\Scripts\python.exe -B .pytest_cache/phase5b2_audit.py baseline
.\.venv\Scripts\python.exe -B .pytest_cache/phase5b2_audit.py verify
.\.venv\Scripts\python.exe -B .pytest_cache/phase5b2_explore.py
.\.venv\Scripts\python.exe -B .pytest_cache/phase5b2_audit.py focused
.\.venv\Scripts\python.exe -B -m experiments.analyze_formal_experiment_1 --output outputs/formal_experiments/experiment_1_analysis/phase5b2_exp1
.\.venv\Scripts\python.exe -B .pytest_cache/phase5b2_audit.py suite
.\.venv\Scripts\python.exe -B .pytest_cache/phase5b2_final.py
.\.venv\Scripts\python.exe -B .pytest_cache/phase5b2_audit.py preserve
git diff --check
git status --short
```

For independent **read-only verification**, run:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.analyze_formal_experiment_1 --verify-only
```

To reproduce derived analysis, supply a **new** analysis directory, such as
`--output outputs/formal_experiments/experiment_1_analysis/independent_review`.
The script refuses an existing destination, verifies the raw run first and
checks its hashes again after generation. No experiment rerun is involved.

Focused tests: **12 passed in 1.83 s**. Safe regression: **988 passed, zero
failures, two held-out dataset-reader tests deselected, in 55.02 s**. Tests cover
document weighting, population variability, missing/infinite values, gain
direction, timing hierarchy, shared finite ranking cohorts, failure selection,
CSV values/order and analysis-only execution. Guard/JUnit records are local
ignored `.pytest_cache/phase5b2_*` audit artifacts. No existing test was weakened.

New files are the two analysis modules, `tests/test_formal_experiment_1_analysis.py`,
this document, `docs/joint_experiment_log.csv`, and the separate derived output
tree. No pre-existing project/data/raw/historical/pilot file was modified.
Initial and final branch/HEAD remain `integration` / `e832393`. The raw formal
run was already untracked before this phase; its files must not be mistaken
for regenerated outputs from this analysis. No Git write operation was performed.

Suggested manual commit groups: the user-executed raw Exp1 run with its original
manifests/checkpoints/artifacts; analysis modules and tests; then derived tables/
figures, this results document and the joint log. Review all groups manually;
do not commit ignored local audit helpers.

## Supported conclusions and remaining work

Stretching is strongly supported for this controlled low-contrast model, with
a documented manuscript exception. Gamma below one is useful for uneven
illumination, but severity, gray-level fidelity, edge criteria and consistency
favor different settings. Equalization can amplify existing texture and produce
severe background banding even where tolerant edge agreement stays high.
No single method is universally best, and no final pipeline is selected.

These findings concern 16 development documents and their fixed synthetic
degradations, not independent noise realizations or held-out/general deployment
performance. Real unpaired documents have not been assigned fabricated scores.
Experiments 3–5, processing-order comparisons and pipeline freeze remain for
separately authorized phases. Stop after this verification/analysis record.
