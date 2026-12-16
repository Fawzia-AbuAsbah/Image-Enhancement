# Formal experimental protocol for document enhancement and restoration

## Status, scope, and evidence

Prepared on 2026-12-16 for DocuRestore, at integration commit
`13aac8854a4e884b393285d818f75555774a8a1f`. This is a proposed development-only
protocol for Formal Experiments 1–3, pending human approval. No formal experiment,
new restoration, quality evaluation, degradation regeneration, or pipeline
selection was performed in this preparation phase. Experiment 2 is existing
historical evidence; proposed Experiment 1 and 3 configurations are not results.

The instructor's original **Robust Image Enhancement and Restoration System**
semester brief, An-Najah National University, Computer Engineering, is now
available at `C:\UniversityProjects\Semester_Project_DIP.pdf`. Both pages were
rendered with Windows.Data.Pdf and read in full, including the rubric and
individual practical-defense requirements. Brief SHA-256:
`f90f6cbadd133ae9826918fe27a3f23561f3a801913027dd37ae44cf5c9f3fa9`.
This revision supersedes the earlier missing-brief limitation. Page/section
references below refer to that original document; requirement IDs are local
traceability labels, not instructor numbering or awarded marks.

## Instructor requirement-to-evidence traceability

Status vocabulary: **Completed** means the stated implementation or structural
deliverable has existing evidence; **Preliminary** means synthetic/representative
evidence, insufficient to claim the planned formal study; **Historical formal**
means retained CE2 measurements awaiting the specified current verification;
**Pending** means no completed evidence is claimed. A completed component does
not imply the entire academic requirement or project is complete. Earlier audit
and test results are attributed to their recorded phase, not rerun in this revision.

| ID / brief location | Instructor requirement | Evidence and status | Remaining work / acceptance evidence |
|---|---|---|---|
| R01 — p1 header; §1 | At most two students; practical domain; classical processing without pretrained enhancement models | **Completed domain/implementation:** scanned documents; classical registry in `app_services/pipeline.py` and NumPy/OpenCV modules. Fawzia's documentation and Balsam's CE2 evidence identify student work | Confirm final two-person roster and individual ownership in the joint submission; demonstrate improved behavior and limitations rather than assert universal improvement |
| R02 — p1 §2 bullet 1 | At least 30 distinct source images; reserve 10 for final testing | **Completed organization, metadata evidence:** frozen `dataset/metadata.csv` has 30 distinct document IDs, 20 development and 10 testing; `dataset/README.md` documents allocation. Revision audit read metadata only | Preserve fixed split; no held-out image-content verification/evaluation in Phase 5A or 5B; final testing is R13 |
| R03 — p1 §2 bullet 1 | Include real degraded examples and controlled Gaussian, salt-and-pepper, uneven illumination and blur | **Completed development preparation:** four unpaired real development images, 16 clean references, `degradation.py`, `generate_degradations.py`, 240 indexed variants; prior Phase 5A hash/decode audit below | Keep all presets/seeds/source links; blur is prepared but outside these three formal matrices, not missing from the corpus. Low contrast is additional required Exp1 input |
| R04 — p1 §2 bullet 2 | Histograms, intensity ranges, neighborhoods, 4-/8-adjacency on representative examples | **Completed implementation; Preliminary demonstrations:** `src/image_analysis.py`, `outputs/fawzia/analysis/`, `docs/fawzia_documentation.md`; Phase 4 browser evidence in `outputs/ui_integration_review/verification.md` | Include identified representative figures/manual explanations in the final report/defense; no requirement to analyze every experimental output visually |
| R05 — p1 §2 bullet 3 | Gamma, contrast stretch, histogram equalization, spatial filtering | **Completed implementations:** `src/intensity.py`, `src/histogram.py`, `spatial_filters.py`; documented regression baseline. **Preliminary** intensity results and **Historical formal** CE2 spatial results | Apply the fixed Exp1 matrix and report negative cases; retain CE2 after verification |
| R06 — p1 §2 bullet 4 | NumPy histogram equalization from scratch; compare with OpenCV | **Completed implementation; Preliminary numerical verification:** `src/histogram.py`; `outputs/fawzia/histogram/comparison_summary.csv` records equality on five synthetic inputs | Preserve these comparisons; add explicitly scoped development validation when authorized. OpenCV is a numerical reference, not an extra restoration family |
| R07 — p1 §2 bullet 4 | One spatial convolution filter from scratch with explicit boundaries; compare with OpenCV | **Completed implementation; Preliminary/reference checks:** `convolve2d_from_scratch` and `mean_filter_from_scratch` in `spatial_filters.py`; reflect101/replicate/zero handling; `tests/test_spatial_filters.py`; `outputs/spatial_filter_review/mean_comparison.csv` and `float_convolution.csv` | Explain kernel flipping, boundaries, signed float response and uint8 rounding; retain recorded numerical differences rather than assume bit equality. A new scratch family is not required in the nine-candidate formal spatial matrix |
| R08 — p1 §2 bullet 5 | FFT-based low/high-pass; centered spectra; cutoff and ringing explanation; no manual DFT required | **Completed implementations and diagnostics; Preliminary observations:** `src/frequency_filters.py`, `app_services/frequency.py`, frequency integration documentation, `outputs/fawzia/frequency/` spectra/ringing examples | Formal Exp3 cutoff comparisons and selected spectral/artifact evidence pending. High-pass remains diagnostic, never scored as a restored document |
| R09 — p1 §2 bullet 6 | Working interface or CLI accepts unseen images, exposes parameters, saves intermediate/final outputs | **Completed implementation and recorded Phase 4 workflows:** seven-page Streamlit interface; pipeline stages; uploaded synthetic-image runs and downloaded ZIP/intermediate checks in `outputs/ui_integration_review/verification.md` | Preserve representative input/stage/final exports in submission; the individual unseen-image practical demonstration remains R18. Formal runners are separate pending orchestration |
| R10 — p1 §3 experiment 1 | Intensity/equalization under low contrast and uneven illumination; explain worsening | **Preliminary:** `outputs/fawzia/experiments/experiment_1/`; **Pending formal:** fixed 768-record Exp1 below | Run all 16 references, both degradations, three severities, seven configurations; report paired gains and objectively selected failures |
| R11 — p1 §3 experiment 2 | Mean/median/Gaussian, multiple kernels, at least two noise types; noise removal versus edges | **Historical formal:** CE2's 960 records, 4,320 timing samples, 26 derived tables and findings in `outputs/experiment_2/`; kernels 3/5/7, Gaussian and impulse noise | Read-only checker/replay verification, explicit quality provenance, joint report interpretation. Keep original timing/environment separate |
| R12 — p1 §3 experiment 3 | Spatial/frequency smoothing; vary cutoff; artifacts, detail loss, processing time | **Preliminary:** synthetic Exp3 CSVs/figures; **Pending formal:** 1,536-record matrix below | Preserve 864 spatial and 576 frequency cases, three relative cutoffs, all baselines; matched fresh timing and ringing/detail analysis |
| R13 — p1 §3 experiments 4–5 | At least three processing orders; choose/freeze pipeline on development, then held-out PSNR/SSIM where paired, runtime/failures; visual criteria for unpaired images | **Pending**, deliberately outside Phase 5A/5B scope. Existing configurable pipeline and qualitative rubric are infrastructure, not completed experiment evidence | Separately authorize processing-order study and pipeline freeze, then final held-out evaluation. Never use held-out images for pilot/tuning; never invent full-reference scores for real unpaired images |
| R14 — p2 §4 bullet 1 | Dataset or source links/provenance, clean/degraded pairs, fixed split, degradation-generation script | **Completed preparation:** frozen metadata/provenance, source links, development pairs and generator; prior audit below | Carry source credit/rights and reference associations into final reproducibility package; no new licensing claim or held-out content inspection in this revision |
| R15 — p2 §4 bullet 2 | Complete Python source/dependencies/runnable pipeline; intermediate outputs for representative cases | **Completed implementation:** source, pinned requirements, pipeline/UI and existing representative artifacts; **Pending** formal representative archive | Retain all numerical rows/configuration metadata, but only the representative images/intermediates specified below. The brief does not require every full-resolution restoration or FFT array to be retained |
| R16 — p2 §4 bullet 3 | Technical report of 6–10 pages: histograms, spectra, parameter tables, comparisons, before/after and failures | **Preliminary** student documentation and **Historical formal** CE2 findings; **Pending** joint final report | Produce a 6–10-page report with requirement-linked figures/tables, all five experiments and limitations. This longer protocol is planning documentation, not that final report |
| R17 — p2 §4 bullet 4 | Experiment log, Git history, individual contribution statement | **Available/Preliminary:** `docs/fawzia_experiment_log.csv`, student documentation, CE2 manifests and existing Git history | Preserve full execution logs and per-student contribution statements for the integrated submission; this phase performs no Git history changes |
| R18 — p2 §6 | Each student processes an unseen image, predicts/changes kernel, gamma or cutoff, explains result; possible manual neighborhood/histogram trace | **Pending individual assessment:** implementation and teaching notes support preparation; automated tests/UI runs do not satisfy a student's defense | Each student independently demonstrates prediction, execution, explanation and requested manual trace; visual attractiveness alone is insufficient |
| R19 — p2 §6 | Disclose AI assistance; students reproduce, explain and modify submitted work independently; deadline announced by instructor | **Preliminary disclosure:** Fawzia documentation includes AI assistance. **Pending** final joint disclosure/responsibility and defense | Cover all AI-assisted integration, audit and experimental work in final disclosure; verify student understanding. No submission deadline is stated in the brief, so obtain its separate announcement |

The entire p2 §5 rubric is accounted for below. These are instructor weights,
**not self-awarded scores**; no readiness statement implies a grade.

| Assessment criterion | Marks / 100 | Traceability and remaining evidence |
|---|---:|---|
| Dataset and degradation design | 10 | R02/R03/R14; preserve development integrity and final split |
| Intensity and histogram processing | 15 | R04/R05/R06/R10; formal Exp1 and interpretation pending |
| Spatial filtering and from-scratch implementation | 20 | R05/R07/R11; retain scratch verification and verified CE2 |
| Frequency-domain processing | 15 | R08/R12; formal Exp3 and spectral/artifact discussion pending |
| Controlled evaluation and interpretation | 15 | R10–R13/R16; complete remaining experiments in separately authorized phases |
| Reproducibility and working pipeline | 5 | R09/R14/R15/R17; formal manifests and representative exports pending |
| Individual practical defense | 20 | R18/R19; each student's live assessment pending |
| Total | 100 | Full project completion cannot yet be claimed |

The supplied project design is stricter than the brief in its fixed 16-document
matrix, three severity levels, five runtime repetitions and additional canonical
metrics. Nothing in the brief permits silently reducing those approved design
commitments. Preserve **768 / 960 historical / 1,536 records** for Exp1/Exp2/Exp3,
all parameter choices and metric defaults. Changing coverage, metrics or one
warmup plus five timed repetitions requires explicit human approval; lower disk
retention and a small separate pilot do not reduce the formal matrices.

The supplied current baseline reports Python 3.12.10, successful dependency
imports and pip check, 931 safe tests passing with two held-out tests deselected
in 78.39 s, and a successful application launch. Those completed phases were
not repeated. The initial Phase 5A audit independently confirmed Python 3.12.10 and installed
versions NumPy 2.5.5, opencv-python 5.1.0.95, scikit-image 0.26.0, SciPy 1.18.1,
pandas 3.1.2, and Streamlit 1.68.0.

Materials reviewed include the canonical algorithms/evaluator, preliminary
`experiments/experiment_1.py` and `experiment_3.py`, frozen CE2 configuration,
runner and analysis/replay code, generator and metadata, historical CSVs and
manifests, history/pipeline adapters, development and integration documentation,
and the existing qualitative assessment rubric. Preliminary CSVs are
`outputs/fawzia/experiments/experiment_{1,3}/all_results.csv`; they describe
synthetic samples and do not constitute the proposed formal experiments.

## Development integrity and held-out isolation

Both complete metadata files match their required SHA-256 values:

| File | Observed SHA-256 |
|---|---|
| `dataset/metadata.csv` | `1de7da5ea17e4db930e34fb8e1fa50ca636c7c49c3514a9bae24f39064bf682e` |
| `outputs/degradations/degradation_metadata.csv` | `bfdbe7b5274c4bcb2c9a26b8e53403da47885bedb035ad97a730385e936bf712` |

All **20 development source PNGs** and **240 generated development PNGs** passed
their recorded byte hashes, PNG signature, native dimensions, two-dimensional
grayscale layout, and uint8 checks. Source and variant filename inventories
match the metadata, with no missing or extra PNGs in those development trees.
All variant IDs, document/source associations, source hashes, paths, dimensions,
degradation parameters, severity values, and stochastic seeds match
`generate_degradations.case()` and the frozen presets. Every required input is
present. No mismatch was found; no image or metadata was replaced.

| Source ID suffix (`dev_clean_`) | Width × height | Source ID suffix (`dev_clean_`) | Width × height |
|---|---|---|---|
| 001 | 2032 × 3000 | 009 | 2550 × 3300 |
| 002 | 2551 × 3295 | 010 | 2550 × 3300 |
| 003 | 2551 × 3295 | 011 | 2550 × 3300 |
| 004 | 1282 × 1972 | 012 | 2550 × 3300 |
| 005 | 2550 × 3300 | 013 | 1891 × 3214 |
| 006 | 1776 × 2752 | 014 | 1171 × 1739 |
| 007 | 2550 × 3300 | 015 | 2550 × 3300 |
| 008 | 2400 × 3150 | 016 | 1708 × 2995 |

The four unpaired `dev_real_001`–`004` sources are respectively 1786 × 2387,
1500 × 2287, 507 × 858, and 1159 × 1536, also grayscale uint8. All clean source
document IDs are distinct. Their total pixel count is 110,017,249; the largest
individual clean page contains 8,415,000 pixels.

| Frozen degradation | Mild | Moderate | Severe | Variants |
|---|---|---|---|---:|
| Low contrast | factor .75 | factor .50 | factor .25 | 48 |
| Uneven illumination | strength .20 | strength .40 | strength .60 | 48 |
| Gaussian noise | mean 0, sigma 5 | mean 0, sigma 15 | mean 0, sigma 30 | 48 |
| Salt and pepper | amount .01 | amount .05 | amount .10 | 48 |
| Gaussian blur | kernel 7, sigma .8 | kernel 11, sigma 1.5 | kernel 19, sigma 3 | 48 |

Illumination direction is horizontal; low contrast is centered at 128; salt
ratio is .5. Blur variants are verified inventory, unused in these three designs.
There are 16 × 5 × 3 = 240 variants. The 96 stochastic variants record master
seed **42** and the expected effective seed: the first 64 bits of SHA-256 of
UTF-8 `42:{source_image_id}:{degradation_type}`, interpreted big-endian. Severity
shares the source/method seed. The 144 deterministic variants correctly have
blank seed fields. Their blank fields do not indicate missing randomness.
Correlated severity variants are repeated observations, not independent pages.

The ignored runner installs a Python audit hook before data imports. It rejects
all `open` events under `dataset/testing/`, filters metadata to development
before selecting image paths, rejects redirected development paths, and decodes
only already-verified development PNG bytes in memory with OpenCV. Preservation
hashing excludes held-out paths **before reading bytes**. No native path-based
image reader was called. The verification audit records **20 unique development
source paths, 240 unique variant paths, and zero held-out access attempts**.
No held-out image was read, hashed, decoded, displayed, processed, or evaluated.
Metadata may contain held-out rows; their image contents remain excluded.

Local evidence: `.pytest_cache/phase5a_verify.py`, `phase5a_baseline.json`,
`phase5a_verification.json`, and `phase5a_preservation.json` in the same ignored
directory. The verification JSON retains every source's recorded hash and
dimensions, inventory counts, environment, and audited image paths. This is
hash/decode verification against the approved frozen generation specification,
not an independent regeneration of degradation pixels or a reassessment of
source provenance/licensing.

## Experimental units and controlled comparisons

Use all 16 clean development references, native dimensions and orientation,
with their precomputed aligned variants. Do not resize, crop, denoise, align,
or normalize input data before scoring. Each method receives identical input
bytes for a given source/degradation/severity. Evaluate each single operation
independently; these are not multistage pipeline trials. Retain a degraded
baseline for every input. Clean identity is a validation condition, not another
restoration family or an extra planned evaluation record.

The source document is the paired experimental unit (**n = 16**). There is one
frozen realization per source/noise/severity, so conclusions concern this
development sample, not the distribution over random seeds or all documents.
Do not interpret 96 variants, 864 outputs, or five timing repetitions as that
many independent documents. Preserve `dev_clean_001` in the primary analysis;
repeat summaries without this conditional manuscript reference as a prespecified
15-document sensitivity analysis, consistent with CE2. Do not remove difficult
pages after inspecting outcomes.

## Intensity enhancement experiment

Scientific question: how do global intensity mappings recover contrast and
preserve text structure under reduced contrast and spatially varying illumination?
Global stretching may reverse approximately affine contrast loss; one global
mapping need not correct a spatial illumination field. Equalization can improve
contrast while amplifying background texture. These are hypotheses to test.

Inputs are 16 references × 2 degradation families × 3 severity levels = **96
baselines**. Apply the following seven configurations to each input:

| Operation | Parameters | Interpretation |
|---|---|---|
| Gamma correction | gamma .5, .8, 1.0, 1.5, 2.0 | Five configurations; implemented as `255*(I/255)**gamma`, rounded/clipped to uint8; values below one brighten |
| Contrast stretching | Per-image observed min/max to 0/255 | One configuration; constant image is preserved |
| NumPy histogram equalization | 256 bins, CDF-min mapping, existing rounding/constant-image behavior | One configuration from `src/histogram.py` |

Thus 96 × 7 = **672 processed cases**, and 96 + 672 = **768 records**.
Gamma 1.0 is a prespecified identity control: output pixels/hash and all quality
metrics must equal the associated degraded baseline; gain must be zero when
defined. It remains in the design even if redundant scientifically. Time its
actual implementation, without substituting a copy shortcut.

Use `cv2.equalizeHist` only as a numerical verification reference for the NumPy
implementation. Record exact equality, maximum/mean absolute pixel difference,
different-pixel count, hashes, library versions, and explicit pass/fail. Small
rounding differences must be reported and investigated, never silently corrected.
This is a separately identified verification artifact, outside restoration counts
and timing comparisons; do not add an eighth family or extra canonical metric
records. Its execution scope must be recorded in the future manifest.

Use the shared metrics/timing/aggregation below. Plot per-document paired gains,
severity curves by degradation, gamma response curves, and page/crop comparisons
with histograms under common axes. Investigate clipping, washed-out backgrounds,
loss of faint marks, over-darkening, and local shading that persists despite
better global contrast. Show each control and baseline alongside candidates;
a best-ranked method may still be worse than no processing.

## Historical spatial-filter experiment

The existing CE2 configuration uses the same 16 references, Gaussian and
salt-and-pepper noise, and three severities. Nine candidates are mean, median,
and Gaussian filters at kernel sizes 3, 5, 7. Gaussian sigma is explicitly zero
(OpenCV automatic weights). Mean and Gaussian borders are REFLECT_101; median
uses REPLICATE. These are existing distinct border behaviors, not a newly imposed
common border.

Read-only inventory and provenance checks confirmed **96 baselines, 864
restorations, 960 total records, 4,320 timing samples**, five samples for each
restoration ID, 16 documents, and **26 derived CSV tables**. Raw source/input
hashes, paths, document IDs, noise families, and severities match the verified
development index. The run manifest says complete, non-smoke, no errors, and
5,184 filter calls. The normalized-LF configuration SHA-256 is
`af2463163e7e25869628832fd3abb6b371f49c436a57105b5cfc3e259940a63c`,
matching the recorded frozen configuration.

The historical manifest records 4,957.1196 s elapsed (82.62 min); its timed filter
samples sum to 505.5425 s. These are historical measurements, not Phase 5A
execution measurements. Its environment records Python **3.13.14**, eight logical
CPUs and eight OpenCV threads. Today's audit records Python **3.12.10**, 12 logical
CPUs and 12 OpenCV threads, with matching reported NumPy/OpenCV/scikit-image
versions. Do not claim that these are the same timing environment.

Later verification should first protect historical outputs with read-only access
and before/after hashes, install the same held-out access guard, then run the
existing analysis checker. **Inspected commands, NOT executed in Phase 5A:**

```powershell
.\.venv\Scripts\python.exe -m experiments.analyze_experiment_2 --check
.\.venv\Scripts\python.exe -m experiments.analyze_experiment_2 --check --replay
```

`--check` validates the frozen manifest/design, raw schema/order, numerical
fields, baseline/input integrity, timing summaries, paired deltas, all 26
recomputed tables, and existing figure consistency without replacing them.
`--replay` additionally restores three deterministic development cases covering
002/008/012, three methods, three kernels/severities, and both noise families;
checks output pixel hashes, and independently recalculates canonical metrics
and both edge tolerances within the script's epsilon. It does not rerun all
864 restorations. Do not run the analyzer without `--check`: its default writes
tables/figures. Do not use `--review` against the full repository; that option
expects an isolated three-source review package. Do not run the CE2 runner.

Numerical table/replay verification was deliberately not repeated here; this
phase established inventory/provenance and prepared the verification plan.
Keep historical findings in the report with their actual environment, scope,
metric disagreements, and 16/15-document sensitivity results. Their existing
SSIM/PSNR/F1 rankings do not establish a universally superior filter or final
pipeline. Cite `outputs/experiment_2/experiment_findings.md` and its raw data.

## Spatial and frequency smoothing experiment

Scientific question: under matched inputs, what trade-offs do local nonlinear
and linear smoothing and global frequency attenuation make among noise removal,
stroke preservation, ringing, and cost? Gaussian-noise SSIM improvements may
coexist with PSNR losses; impulse removal may favor local median filtering.
These remain hypotheses for the new comparison, not predetermined conclusions.

Use the same **96 Gaussian/salt-and-pepper baselines** as CE2. Mean, median,
Gaussian spatial × kernels 3/5/7 gives **864 spatial cases**. Ideal low-pass and
Gaussian low-pass × three cutoff settings gives **576 frequency cases**.
Total: **96 + 864 + 576 = 1,536 records**, with 15 restorations per input.
No high-pass method is a restoration candidate. Do not compute restored-document
PSNR, SSIM, or Edge F1 on signed high-pass responses or display-normalized images.

### Resolution-aware cutoff recommendation

Retain the requested fixed relative-cutoff grid; its future execution remains
subject to the execution authorization described below:

```text
c in {40, 80, 160}
rho = c / 700
D0 = rho * min(H, W)                 # float; do not round to integer
rho = {0.057142857..., 0.114285714..., 0.228571429...}
```

Resolve D0 once per native page shape and pass the resulting positive float to
the unchanged `src.frequency_filters.frequency_filter`. Record both c/rho and
resolved D0. The preliminary synthetic generator specifies height 900, width
700, so this rule exactly recovers its old 40/80/160 bin cutoffs on that sample.
For 002, D0 is approximately 145.771429/291.542857/583.085714; for 008 it is
137.142857/274.285714/548.571429. Across this clean dataset the first cutoff
ranges from 66.914286 to 145.771429. Values printed here are explanatory;
execution must retain the full calculated precision, not these rounded values.

The implementation measures Euclidean distance from centered DC in integer
FFT bins: `sqrt((row-H//2)**2 + (column-W//2)**2)`. Ideal low-pass retains
`D <= D0`; Gaussian low-pass multiplies by `exp(-D**2/(2*D0**2))`. Gaussian D0
is its radial sigma parameter, not a hard cutoff, and gain at D0 is exp(-.5).
Equal D0 does not imply equal bandwidth, noise attenuation, or matched spatial
kernel support. Do not describe this comparison as equal-strength filtering.

The rule keeps the same relative short-side bin radius under isotropic image
scaling. It does **not** establish common physical frequency, font size, DPI,
or universal text-scale invariance. A vertical bin represents 1/H cycles per
pixel, a horizontal bin 1/W; a circular bin-space mask is not a circle in
cycles-per-pixel coordinates for a non-square page. Aspect ratio, margins,
scanner resolution and character size can therefore change its practical
meaning. The preliminary page is one synthetic example, not a cutoff optimum.
Holding 40/80/160 absolute bins across all native resolutions would introduce
an additional resolution confound. A true normalized-frequency ellipse or
stroke-scale-adaptive filter would change the operation/protocol and requires
a separate proposal; do not implement it here. Likewise, fixed 3/5/7 spatial
kernels are not physically scale invariant. Keep these limitations explicit.

Use the frozen relative grid as a transparent comparison anchored to the
preliminary experiment, without tuning per page, noise severity, or observed
score. Any additional grid/sensitivity analysis must be approved and reported
separately with revised counts; it must not replace inconvenient primary cases.

### Exact reuse and fair timing

The nine spatial parameter configurations match CE2 exactly. Phase 3F documents
pixel-exact equivalence of the historical Exp3 adapters and canonical spatial
operations on the tested fixtures/development subset. This supports reuse of
CE2 quality records **conditional on** the planned checker/replay passing and
matching input hashes, methods, sigma, borders, quantization, metric definitions
and output hashes. Subset compatibility is not proof of all-page equivalence.
Record inherited experiment/case IDs and original environment in every reused
row. Do not relabel historical observations as newly measured or independent.

Preserve and reuse verified CE2 quality data with explicit provenance, but remeasure **all
spatial and frequency timing** together in the current frozen environment.
Their differing recorded Python/CPU/thread environments make direct historical
latency rankings unfair. While re-timing, compare resulting spatial output pixel
hashes against CE2 on all shared cases. If any differ, retain both observations,
stop the affected reuse, investigate, and request a documented amendment; never
overwrite CE2. Historical quality values and timing samples remain immutable.
Store fresh timings in a separate current-environment artifact keyed to the
shared case IDs, with `measurement_origin=new` and its own environment ID;
retain historical timings as `measurement_origin=historical`. Do not substitute
fresh timings into CE2 CSVs, merge both into one latency distribution, or reuse
historical latencies in new spatial/frequency rankings. The Exp3 comparison view
joins verified inherited quality to newly measured timing without claiming a new
quality evaluation. Fresh rescoring, if required by a mismatch, needs an approved
amendment and a separate destination; it is not an automatic replacement policy.

### Noise, edges, ringing, and detail

Use full-reference MSE, SSIM and both F1 tolerances with paired gains. Inspect
clean/input/output pages and fixed identical crops containing faint strokes,
punctuation, dense text and page boundaries. Residual maps must share scales;
histograms and optional spectra need labeled axes and scaling. Ideal truncation
can introduce halos/oscillation; Gaussian attenuation can blur strokes. FFT
filtering uses the existing unpadded transform and periodic continuation, so
boundary discontinuities and wrap-around artifacts require explicit inspection.
Keep padding/resizing unchanged rather than improving one family ad hoc.

Optional follow-up diagnostics may inspect the unrounded low-pass response,
profiles across prespecified edges, and under/overshoot before clipping; keep
these separate from the scored uint8 restoration and outside filter timing.
Do not claim absence of ringing from a clipped preview. No diagnostic computation
or extra evaluation was performed here. Background-noise SD is not a primary
metric: the preliminary fixed bottom-right ROI is not guaranteed blank on real
pages. Any supplemental ROI statistic needs a clean-reference-defined blank
region, frozen coordinates and an explicit validity flag before examining
candidate results. Otherwise omit it; do not mistake erased text for noise removal.

## Canonical evaluation and timing

Use `evaluation.py` directly; preserve its input validation, definitions and
defaults. Require unchanged-shape nonempty 2D uint8 arrays and genuine aligned
references. Shape equality alone does not prove reference validity.

| Measure | Definition/policy | Direction and caveat |
|---|---|---|
| MSE | Float64 mean squared pixel error | Lower; sensitive to gray-level differences and large regions |
| PSNR | `10*log10(255**2/MSE)`; +infinity at MSE zero | Higher; never cap or insert epsilon |
| SSIM | Uniform 7×7 window, data_range 255, channel_axis None, sample covariance, Gaussian weights false, K1 .01, K2 .03 | Higher; negative values remain valid; no automatic smaller window |
| Exact Edge F1 | Sobel 3×3, float64 magnitude, REFLECT_101, threshold >=50, tolerance 0 | Higher; depends on threshold and pixel alignment |
| Tolerant Edge F1 | Same edges, tolerance 1 using 3×3 dilation with zero outside | Higher; many-to-many neighborhood matching can conceal displacement/detail loss |
| Runtime | `measure_runtime`: one warmup, five timed complete filter calls, perf_counter_ns converted to ms | Lower; report samples, median, mean, min, max, population SD |

Keep precision, recall, edge counts and status for both tolerances. If both edge
maps are empty, F1/precision/recall are undefined (`None`, status `both_empty`),
not perfect scores; one empty map gives zero agreement. Do not silently convert
undefined metrics to zero. Execution errors are failures, not metric values.

Gradient Magnitude Correlation (`edge_correlation` in preliminary Exp3) is Pearson
correlation between flattened Sobel magnitudes, not Edge F1. Keep it separately
labeled as optional historical/secondary information; it must not replace or
merge with either F1 column. Its existing near-zero-denominator convention
returns 1 for allclose gradients and 0 otherwise, and must be disclosed if used.
No new correlation runs are needed for the primary protocol.

Time the numerical operation through output quantization/validation that is
part of its function; exclude disk reads, decoding, parameter resolution,
metrics, hashing, plotting, export, and UI overhead. Frequency calls must each
include input conversion, FFT, mask construction, multiplication, inverse FFT,
and uint8 conversion. No reuse of FFTs, masks or earlier outputs in one family's
timed calls. Use the corresponding canonical spatial function without UI copy
overhead. Baselines have null filter timings and no timing samples, not zero-time
restorations. Validation-only OpenCV histogram checks are separately labeled.

Freeze Python/packages, CPU identity, OpenCV thread count and thread-related
environment variables before timing; record effective values. A practical default
is the current environment's 12 OpenCV threads, pending approval. Use identical
settings for both families; no background UI, parallel cases, or concurrent
diagnostics. Keep power/thermal conditions stable and record interruptions.
Use a local `random.Random(42)` order: shuffle source IDs, shuffle the six inputs
within a source, and shuffle candidates per input; baseline first. Preserve the
CE2-style ordering for Exp1 and extend to 15 candidates for Exp3; record the full
case order because changed candidate counts change RNG consumption. Five timing
repetitions characterize latency variability, not uncertainty in scientific n.

## Aggregation, uncertainty, and selection of evidence

Retain numerical observations at source/degradation/severity/configuration level.
Within a fixed degradation/severity/configuration cell, summarize one value per
document. When pooling severity or degradation families, first average the
balanced repeated observations within each document, then give each document
equal weight. Never pool all pixels or treat variant rows as independent units.
Report per-document values, mean, median, population SD and range, sample counts,
missing/infinite counts, and paired differences. For latency, retain each case's
five samples, use its median, then median within document and median across
documents, matching historical CE2 summaries. Label means of PSNR in dB; they
are not PSNR calculated from pooled MSE.

For every available metric define stored delta as **processed minus that input's
degraded baseline**. Negative delta MSE is improvement; positive delta PSNR,
SSIM or F1 is improvement. Also report improvement/worsening/unchanged counts
using epsilon 1e-12, with each count's unit explicit (case or document). Timing
has no meaningful gain against an unprocessed baseline. Identity gamma gains
are zero when defined. If both PSNR values are infinite, delta is undefined;
finite-to-infinite or infinite-to-finite yields the corresponding signed infinity.

Serialize JSON nonfinite PSNR as explicit `"inf"`/`"-inf"` strings and missing
values as null; CSV uses `inf`/`-inf`, empty missing fields plus status columns.
Reject NaN rather than emitting invalid JSON or treating it as a valid score.
Use finite-only descriptive summaries with explicit excluded infinity/missing
counts, matching CE2's summary policy. Report perfect matches separately so a
finite-only mean never hides them. Delta summaries likewise declare finite,
infinite and missing counts. Compare configurations on the same paired valid
document subset; report coverage and do not rank incomplete methods as if they
had all 16 pages. Do not manufacture an ordering when coverage differs.

Primary descriptive ranking: mean document SSIM, then PSNR, exact F1, and current
matched-environment median latency; final deterministic tie by method/config ID.
Also publish separate PSNR, exact F1, tolerant F1 and latency rankings, preserve
baselines, and display all paired gains. This mirrors CE2 priorities while
retaining its tolerant-edge primary measurement and exact-edge sensitivity.
No weighted composite or final pipeline is selected. MSE/PSNR, SSIM, and F1
measure different properties: smoother blank regions can improve SSIM while
lost text worsens PSNR/exact F1. Tolerant F1 can mask localization errors.

If confidence intervals are desired later, prespecify paired bootstrap resampling
of the **16 documents**, keeping all variants/configurations of a sampled document
together (e.g. 10,000 draws, local seed 42, percentile 95% interval on paired
mean differences). Treat this as descriptive development uncertainty, not proof
of generalization; no pixel/variant/timing-repeat bootstrap. Do not add post hoc
significance claims or optimize settings on these intervals.

Select evidence reproducibly after complete results: per degradation choose the
largest SSIM gain as a success, smallest SSIM gain, smallest PSNR gain and smallest
exact-F1 gain as failures, largest PSNR loss with positive SSIM gain as a metric
disagreement, and largest tolerant-minus-exact F1 gap among tolerant F1 >=.90 as
a tolerance warning. Add the largest exact-F1 loss from spatial k3 to k7 with
PSNR gain, and frequency cases at the smallest/largest relative cutoffs to inspect
ringing/detail loss. Eligible cases require valid paired scores; ties use stable
case ID, missing categories are reported explicitly, and duplicate selected cases
may share a figure while retaining all selection reasons. Never delete negative
results or retune after selection. Include fixed reference pages 002/008/012 and
all severity levels for context; they are presentation anchors, not selection data.

For visual assessment use fixed vmin=0/vmax=255, matched page scaling, identical
native-pixel crops, and labeled clean/input/output/residual panels. Freeze crop
coordinates on reference/input before inspecting candidates, record display zoom,
and avoid per-panel contrast normalization. Record reviewer, source, case IDs,
criteria and observations for noise, background uniformity, faint/thin strokes,
punctuation, edge continuity, readability, halos and boundary artifacts. Human
ratings are not measured results until actually assigned. OCR accuracy is not
inferred from appearance or these image metrics.

The four real-degraded development pages can support a separately approved
qualitative extension using [the existing rubric](../outputs/evaluation_review/visual_assessment_rubric.md).
They have **no aligned clean reference**. Record source/input/output, parameters,
reviewer, zoom, crop coordinates, residual noise, character preservation,
readability and artifacts, including uncertainty. Full-reference MSE/PSNR/SSIM
and reference Edge F1 are unavailable, not calculated against the degraded input
as a fabricated target. These optional cases are outside the fixed counts and
costs below and require an explicit method/case plan before execution.

## Execution cost and resource planning

Counts below are exact design arithmetic; costs are estimates unless explicitly
identified as historical measurements. Each restoration has one warmup plus five
timed calls; score only the retained final output once, not every timing sample.

| Experiment | Baseline records | Processed records | Total records | Timed samples | Warmups | Total filter calls |
|---|---:|---:|---:|---:|---:|---:|
| Intensity (proposed Exp1) | 96 | 672 | 768 | 3,360 | 672 | 4,032 |
| Spatial (historical Exp2) | 96 | 864 | 960 | 4,320 | 864 | 5,184 |
| Spatial + frequency (proposed Exp3) | 96 | 1,440 | 1,536 | 7,200 | 1,440 | 8,640 |
| New Exp1 + full Exp3 design | 192 | 2,112 | 2,304 | 10,560 | 2,112 | 12,672 |
| All three study tables, counting shared rows in both studies | 288 | 2,976 | 3,264 | 14,880 | 2,976 | 17,856 |

The last line is **not** work authorized here or a recommendation to rerun CE2.
Exp3 frequency alone requires 576 scores, 2,880 timed samples and 3,456 calls.
Exp3's 960 baseline/spatial quality records overlap CE2 exactly in design.
With validated quality reuse, Exp1 plus new Exp3 frequency requires **1,344 new
quality records** (768 + 576), while matched current timing still requires all
12,672 new filter calls. Across the three reported study tables there are 2,304
unique input/configuration evaluations, not 3,264 independent observations.
Timing reuse would reduce calls further but is not recommended given the
environment discrepancy. OpenCV histogram validation and optional visuals/ROI
diagnostics are additional separately counted overhead, outside this table.

Historical full-resolution frequency integration observations on 002/008 were
roughly 1.49–4.30 s per low-pass call, with substantial page-size/FFT-factorization
effects; see [frequency integration evidence](frequency_pipeline_integration.md).
Multiplying that range by 3,456 frequency calls gives approximately **1.4–4.2 h
of filter time alone**. This is a coarse extrapolation from two pages at older
fixed cutoffs, not a benchmark of the proposed grid. Historical CE2 spent
82.62 min overall versus 8.43 min in its 4,320 timed calls, demonstrating that
metrics, warmups, hashing and I/O can dominate spatial filtering. Do not multiply
only filter medians to promise an end-to-end completion time.

Allow provisionally **1–2.5 h for Exp1**, **3.5–7 h for freshly scored Exp3**,
and **4.5–9.5 h combined**, with extra time for visual generation/replay and
interruptions. Verified CE2 quality reuse should reduce metric work, but still
budget an extended several-hour sequential session. These are planning ranges,
not measured runtimes or guaranteed bounds; current CPU/thread differences,
power settings and full-resolution SSIM can change them materially. A later
approved pilot may refine estimates without changing the frozen candidate grid.

One largest grayscale page occupies about 8.0 MiB. A float64 array occupies
about 64.2 MiB and a complex128 array about 128.4 MiB at that size. FFTs, masks,
temporary arrays and SSIM require multiple such buffers. Prior development
checks observed approximately 1.08 GiB process peak in frequency verification;
that is an observation on tested workloads, not a bound for formal processing.
Plan at least **2 GiB free process working headroom**, preferably **4 GiB
available system memory**, and check actual availability before work. Stream
one clean/input pair and one output at a time, release earlier timed outputs
outside timing, and avoid retaining spectrum/diagnostic/figure arrays during
metrics. Do not parallelize pages or cache all full-resolution references.
On memory failure checkpoint and stop; do not silently downsample or skip a case.

Nominal uncompressed processed-image payloads, excluding duplicated baselines:

| Proposed saved outputs | Arithmetic | Raw grayscale payload |
|---|---|---:|
| All Exp1 outputs | 110,017,249 pixels × 42 outputs/page | 4,620,724,458 B ≈ 4.30 GiB |
| All Exp3 outputs | 110,017,249 pixels × 90 outputs/page | 9,901,552,410 B ≈ 9.22 GiB |
| Combined | 132 outputs/page | ≈ 13.53 GiB |

Actual PNG sizes depend on content/compression and include encoding overhead;
these raw payload calculations illustrate the avoided all-output archive, not
the intended retention or measured PNG sizes. The instructor requires
representative intermediate outputs (p2 §4), not every restoration. The default
is the selective archive below; retaining every restoration would require a
separate justified amendment, not an assumption that the brief demands it.

Reserve provisionally **25 MiB for numerical/configuration/audit data** and
**0.5–2 GiB for selected lossless outputs, intermediates, crops and figures**
across the new formal studies, plus **0.5 GiB checkpoint/staging headroom**.
These are monitored planning allowances, not measurements or fixed limits that
permit dropping required numerical/selected evidence. Refine them with the
approved pilot. The initial audit measured 432,925,757,440 free bytes (~403 GiB);
that observation is neither a new measurement in this revision nor reserved space.

### Numerical completeness and selective visual retention

Preserve every planned baseline/restoration row, every timed sample, output pixel
hash, effective configuration, dependency/code/data hashes, environment record,
execution/attempt log, source association, checkpoint history and analysis table.
Do not discard bad outcomes or undefined/error statuses to save storage. Keep
historical CE2 artifacts in place and inherit verified records by reference.
Numerical completeness and benchmark repetitions are independent of PNG retention.

Release non-selected restoration arrays after their numerical transaction is
committed. After the matrix is complete, derive `visual_selection.csv` from
the deterministic rules and replay only selected outputs, checking their saved
pixel hashes before export. Replay/encoding/plotting time is additional overhead,
not a new benchmark sample or another evaluation row. Reproducibility comes from
the frozen input/configuration/code plus hashes, not storing every full image.
Do not hold hundreds of candidate outputs waiting for the final ranking.

Proposed selection scope, frozen before formal execution:

- Context anchors: documents 002/008/012 × three severities × each study's two
  degradations = 18 input groups per study. Save the best and worst SSIM-gain
  restoration per group, ties by case ID: at most 36 outputs per study, 72 total.
  These labels describe rank, not a claim of actual improvement or damage.
- Method coverage: for document 002 at moderate severity, preserve all seven
  Exp1 configurations on each intensity degradation (14 outputs) and all 15 Exp3
  configurations on each noise family (30 outputs). This ensures every method,
  kernel/gamma/cutoff appears in a controlled representative comparison.
- Objective successes/failures: use the six per-degradation selection reasons
  already defined above (up to 24 cases across two studies), two Exp3 kernel-loss
  warnings (one per noise, retaining both k3 and k7 outputs: up to four IDs),
  and for each noise/low-pass family/lowest-or-highest cutoff select the smallest
  exact-F1 gain with a valid paired score (eight cases).
  These add at most 36 output IDs before deduplication; missing eligible categories
  are recorded, never replaced by hand-picked positive examples.

The union therefore contains at most **152 selected restoration IDs** before
deduplication, compared with 2,112 processed records across Exp1+Exp3. This is a
visual-retention plan only; all 2,304 design records remain represented. Selected
Exp3 spatial outputs are replayed/hashed from verified inherited cases without
altering CE2. If an objective selection later exceeds an estimated disk budget,
increase/review the budget rather than silently remove selected cases. Identical
input/output content may share a stored object, but each case retains its own
selection reasons, configuration and links.

Retain selected final outputs as native-resolution lossless uint8 PNGs. Reference
existing clean and degraded PNGs by immutable path/hash rather than duplicating
them into every panel. Save page-scale comparisons plus fixed native-pixel crops;
record any display resizing separately, never score resized previews. At the
largest clean size, 152 raw grayscale outputs are about 1.19 GiB before PNG
compression; intermediates/figures account for additional space, so the pilot
must check the proposed 0.5–2 GiB visual allowance.

For representative intensity cases retain input/output histograms, gamma or
stretch parameters and the equalization histogram/CDF/mapping vectors. For
selected frequency cases retain labeled centered log-magnitude spectra, filter
mask previews and profile/crop evidence for ringing, with cutoff/normalization
metadata; full-page complex FFT arrays are not a default artifact. If raw signed
values are needed to support an overshoot claim, save only the prespecified
native-coordinate ROI/profile arrays with units and coordinates. High-pass
examples remain separately labeled diagnostic artifacts. For a single-stage
experiment, input → configured operation → final output plus these teaching
artifacts describes the intermediate evidence. In the later processing-order
study and final pipeline demonstration, also preserve each stage's output for
the selected representative multistage cases (R09/R15); that later requirement
does not authorize executing those studies here.

### Proposed development-only pilot benchmark

**Proposal only: no pilot runner was implemented and no pilot was run.** In
Phase 5B, implement an isolated guarded pilot mode, then execute it only after
explicit authorization. Use three fixed development references selected for
cost coverage before observing scores: 014 (1171 × 1739, smallest), 008
(2400 × 3150), and 002 (2551 × 3295, different FFT shape with previously observed
higher cost). This covers low/high pixel counts and differing FFT factorizations;
it is not a representative quality sample, and misses the exact largest shape
2550 × 3300. Record that limitation rather than promise a universal time bound.

For each pilot document use exactly these existing inputs at native size:

| Pilot stratum | Frozen variant | Candidates per input | Records over three documents |
|---|---|---:|---:|
| Intensity | Low contrast, moderate | All seven Exp1 configurations | 3 × (1 baseline + 7) = 24 |
| Intensity | Uneven illumination, severe | All seven Exp1 configurations | 24 |
| Spatial/frequency | Gaussian noise, moderate | All nine spatial + all six frequency configurations | 3 × (1 + 15) = 48 |
| Spatial/frequency | Salt and pepper, severe | All nine spatial + all six frequency configurations | 48 |
| Total | 12 input variants | 132 restorations | **144 pilot records** |

Keep the exact formal metric definitions, relative cutoffs and **one warmup plus
five timed calls**. The pilot has 42 intensity, 54 spatial and 36 frequency
restorations: **660 timed samples + 132 warmups = 792 filter calls**. Its 12
baseline rows are untimed. Do not reduce repetitions to make the pilot quicker.
Pilot measurements/quality rows have distinct pilot run/case IDs, are excluded
from formal rankings, and never substitute for formal timing or count as extra
independent documents. No held-out or unpaired real images are needed. Do not
choose parameters, seeds or methods using pilot scores.

Measure separately: source/index verification, PNG read/decode, numerical filter
calls, all canonical metrics/edges, pixel hashing, checkpoint commit, selected
PNG encoding/writing, diagnostic/figure rendering and total wall time. Record
per-case and per-phase durations, current/peak process working set, available
system memory, bytes/files by artifact class, and effective CPU/thread/environment
settings. Sample process memory from an external lightweight monitor for the
whole sequential process; do not add instrumentation inside timed filter calls.
Process one pair/output at a time, with no shared-FFT timing optimization.

For storage calibration save a prespecified output from **each of the seven
intensity configurations** on 002 low-contrast moderate and **each of the 15
spatial/frequency configurations** on 002 Gaussian moderate: 22 lossless outputs
in the isolated pilot directory, plus one histogram/CDF comparison, one spectral/
mask example and matched crop/panel examples. Measure actual encoded sizes and
bytes/pixel by artifact/method, including failures to meet the proposed budget;
do not encode all 132 outputs merely to estimate storage. Pilot artifact overhead
is separate from final selected-output retention and is not historical evidence.

Estimate full cost by component, using all 16 **metadata-only shapes** and the
formal case counts. Model spatial/intensity/hash costs approximately by pixels
and method, frequency costs approximately by `H*W*log2(H*W)` and method while
retaining observed per-shape residuals, and metric/decode/export costs separately.
Report per-page extrapolations and a conservative planning range using observed
shape variation plus an explicit 25–50% scheduling reserve; three shapes cannot
establish a statistical prediction interval. State the unmeasured largest-shape
and severity/compression limitations. With inherited CE2 quality, count new
canonical scoring for Exp1 plus Exp3 frequency; still include fresh timing of
all shared spatial cases and selected-output replay. Do not charge historical
CE2 elapsed time as a new run, or infer end-to-end cost from FFT time alone.

Acceptance before full execution: all 144 pilot rows and 660 samples validate;
no duplicate completed case keys or held-out access attempts; all metric/control/
hash checks and representative exports succeed; peak memory/disk fit the revised
budget; and interruption recovery is demonstrated. Use a planned interruption
after five committed cases, verify those keys are unchanged on resume, and
require an interrupted in-flight case (if any) to restart its full timing set
under a new attempt ID, retaining aborted-attempt evidence separately. Extra
attempt calls are logged, not hidden inside the 792 successful-design calls.
Pilot overhead may make a several-tens-of-minutes session reasonable, but that
is unmeasured planning, not a promised duration. If resources fail, stop and
review the estimates/implementation; no automatic reduction in coverage,
metrics, resolution or repetition count is permitted.

## Reproducible artifacts and restart policy

Proposed new destinations (not created here):

```text
outputs/formal_experiments/experiment_1/<run_id>/
outputs/formal_experiments/experiment_2_verification/<verification_id>/
outputs/formal_experiments/experiment_3/<run_id>/
outputs/formal_experiments/pilot/<pilot_run_id>/
```

Keep `outputs/fawzia/`, `outputs/experiment_2/`, and
`outputs/degradations/` unchanged. Future writers must refuse a completed run
directory; changed parameters/environment create a new run ID, not replacement
files. Existing preliminary runner mains target their historical directories and
synthetic inputs: **do not use them as formal runners**. No formal development-wide
Exp1/Exp3 orchestration/config files were added in this documentation-only phase.
A later authorized phase must implement reviewed orchestration before execution.

Proposed machine-readable configuration, to be implemented later, not an existing
configuration file:

```json
{
  "schema_version": 1,
  "experiment_id": "formal_exp3",
  "split": "development",
  "source_ids": ["dev_clean_001", "...explicitly enumerate through dev_clean_016"],
  "metadata_sha256": {"dataset": "frozen digest above", "degradations": "frozen digest above"},
  "degradations": ["gaussian_noise", "salt_and_pepper"],
  "severity": ["mild", "moderate", "severe"],
  "spatial": {"methods": ["mean", "median", "gaussian"], "kernels": [3, 5, 7], "gaussian_sigma": 0.0},
  "frequency": {"methods": ["ideal_lowpass", "gaussian_lowpass"], "c": [40, 80, 160], "reference_extent": 700, "policy": "c/700*min(H,W)"},
  "evaluation_contract": "canonical evaluation.py; defaults frozen as documented",
  "timing": {"warmup": 1, "repetitions": 5, "opencv_threads": 12},
  "order_seed": 42,
  "reuse_quality_from": "CE2 only after documented verification",
  "save_images": "frozen representative selection; all numerical rows and pixel hashes",
  "approval": {"status": "pending", "approved_by": null, "approved_at": null}
}
```

The illustrative placeholders/ellipsis must be replaced with exact values before
validation; this is not a runnable configuration. Require enumerated source IDs,
known methods, numeric parameter types (reject bool), no unknown fields, unique
config IDs, positive finite D0/gamma, kernels from 3/5/7, and exact expected counts.
Exp1 substitutes the two intensity degradations and its seven configurations;
CE2 retains its own existing immutable schema. Store metric defaults as explicit
structured fields, not just the descriptive string above, and hash the canonical
serialized configuration plus approval record before a future run.

Proposed numerical and provenance schemas:

| Artifact | Required fields/policy |
|---|---|
| `raw_results.csv` | schema/experiment/run/case/config IDs; record_type; source_image_id/document_id/split; source/input paths and byte SHA-256; variant ID, degradation type/severity/parameters/seeds; H/W/dtype; operation/domain, canonical parameters JSON, kernel/sigma/border or c/rho/resolved_D0/cutoff_units; execution order; case/reference/metric statuses; MSE, psnr_db, SSIM; precision/recall/F1/counts at t0/t1; processed-minus-baseline deltas; five current runtime statistics where measured; output pixel hash; quality_origin/quality_environment_id/reused_from experiment/case; timing_origin/timing_environment_id; error category/message |
| `runtime_samples.csv` | run_id, case_id, attempt_id, environment_id, measurement_origin=new, repetition_index 1–5, runtime_ms; no baseline/warmup rows; aborted attempts stored separately. CE2 timing stays in its original file with historical provenance |
| `summaries/*.csv` | grouping keys, document/case counts, valid/missing/infinite counts, per-document aggregate statistics, gain counts with unit, sensitivity population, objective/rank; paired differences retained |
| `visual_selection.csv` / `visual_assessment.csv` | deterministic selection reason/rank, case IDs, crop coordinates, display scales, reviewer, criterion, rating/comment and unavailable reason; no invented ratings |
| `numerical_verification.csv` | input/case IDs and hashes, implementation pair, equality/difference statistics, scope, versions, pass/fail and investigation notes |
| `run_manifest.json` | config/source-code/requirements/metadata hashes; complete planned case order; immutable run ID; approval reference; start/end timestamps with timezone; environment ID; expected/completed/failed/reused counts; timed-call/warmup counts; checkpoint and segment history; output hashes; guard audit; status pending/running/interrupted/complete/failed |
| `environment.json` | exact executable/Python/package versions, OS/CPU, logical CPUs, OpenCV version/build/thread count, NumPy/FFT build information, BLAS/OpenMP settings, available memory/disk, timer, power/thermal/background-load notes, commit and dirty state |
| `integrity_audit.json` | allowed source paths, verified byte hashes/shapes/dtypes, excluded held-out root, denied-attempt log, guard implementation/version; no held-out byte or pixel hashes |
| `checkpoints/<case_key>.json` / `attempts.jsonl` | Atomic committed case bundle containing result/status, all five samples when timed, input/config/code/metric fingerprints, output pixel hash and attempt ID; separate append-only failed/aborted attempt history |
| `artifact_manifest.csv` / `pilot_costs.csv` | Selected case/artifact role, path, encoded hash, bytes, dimensions/crop/scaling and selection reason; pilot phase durations, memory peaks, bytes/files and extrapolation assumptions |

Distinguish byte hashes from pixel hashes: SHA-256 of encoded source/input PNG
bytes validates the file; SHA-256 of canonical C-contiguous uint8 output bytes
validates the restoration independent of PNG compression. Preserve shape/dtype
alongside pixel hashes. Inherited rows keep their original case/environment IDs;
new timing records may link them to the current run without rewriting history.

For future execution, install the guard before loading images; verify both
metadata hashes, all selected source/input associations and run configuration;
freeze the schedule and environment. Use explicit development allowlists and
read verified bytes before in-memory decoding, so native image readers cannot
bypass the guard. Process sequentially with one clean/input/output working set;
any later bounded concurrency requires a measured memory budget and a separate
timing-comparability decision. No automatic downsampling or candidate skipping.

Acquire one exclusive writer lock per run directory. Build a deterministic case
key from run/study ID, source/input hashes, canonical operation/parameter values
and metric-contract fingerprint. Reject a second successful transaction for the
same key; a later attempt links to the existing case rather than appending a
duplicate row. Record the complete expected key set/order before processing.

Commit each completed case as **one atomic bundle** containing its numerical
row, all five timing samples if applicable, hashes, provenance and attempt ID:
write a temporary file, flush/sync, validate, then replace within the new run
directory. Separate CSV appends do not provide an atomic result-plus-samples
transaction. Treat committed bundles as the authoritative state and generate
CSV projections from them, avoiding duplicate headers/rows after a restart.
Optional selected-image export has a separate manifest transaction and can be
replayed; failure to export an image must not delete its numerical record.

Report completed/expected cases, inherited versus newly scored rows, successful
versus attempted timing calls, current source/configuration, elapsed time and
explicitly estimated remaining time after each case or at most every 60 seconds.

Resume only a matching config, data hashes, code, and stable environment
fingerprint (Python/packages/CPU/thread settings); available memory/disk and
timestamps are changing observations, not fields in that identity hash. Recover
a stale writer lock only after verifying the prior process is absent and logging
the recovery. Validate checkpoint key uniqueness, complete expected coverage,
sample counts and output hashes; quarantine uncommitted temporary bundles with
an audit record, and rerun an interrupted case as a
whole (one warmup plus five fresh samples). Do not mix partial timing sequences
or count failed attempts as completed evaluations. Preserve prior interruption
records. Changed environments require a new timing segment/run with explicit
comparability limits; preferably restart the matched timing study. An incomplete
matrix remains incomplete; do not hide failures in successful means. Mark complete
only after count/schema/hash validation, full expected coverage, and the agreed
analysis/replay checks pass. Never scan or hash held-out contents to build a manifest.

## Protocol readiness and recommended Phase 5B implementation

**The brief has been fully reviewed and the protocol is ready for implementation
review.** No required development input is known missing or inconsistent. This
revision does not claim completion of the academic project: formal Exp1/Exp3,
the processing-order experiment, final pipeline freeze/held-out evaluation, joint
6–10-page report/contribution disclosure and individual defenses remain pending.
Historical timing differences require fresh matched timing; they do not justify
discarding verified historical CE2 quality evidence. All scientific coverage,
metric definitions, the relative-cutoff policy and benchmark repetitions are
preserved. No pilot, numerical replay, formal execution or runner implementation
occurred during this revision.

Recommended Phase 5B implementation order, after authorization:

1. Implement configuration/schema validation and an inspectable case-plan mode
   producing exactly 768/1,536 formal record keys without image processing.
   Freeze the unchanged metrics, cutoff policy, one warmup/five samples and data
   allowlists; implement no algorithm changes.
2. Implement guarded sequential orchestration, atomic bundles, run locks,
   duplicate checks, interruption/resume and immutable configuration/environment
   checks. Keep pilot and formal run namespaces separate; add targeted tests of
   planning counts and recovery/provenance using synthetic fixtures, with no
   held-out access or unnecessary changes to existing tests.
3. Provide the read-only CE2 verification entry point with before/after hashes;
   once separately permitted to execute it, run the documented checker/replay.
   Map verified quality rows to new comparison views while keeping historical
   and current timing records distinct. A verification failure blocks affected
   reuse and requires investigation, never rewriting historical outputs.
4. Implement the isolated three-document, 144-record pilot mode and artifact/
   cost collection. Expose the complete planned scope for review before running.
   After pilot execution is explicitly approved, validate its recovery/export
   evidence and update runtime/storage estimates from measured results.
5. Implement representative selection, hash-verified replay and visual export,
   retaining every numerical record and the declared intermediates. Review the
   finalized manifest, pilot evidence, budgets and execution commands before
   requesting separate authorization for full Exp1/Exp3 runs.

Remaining decisions are operational: authorize Phase 5B implementation scope;
approve execution of the proposed pilot/CE2 verification when ready; confirm the
fixed thread setting (proposed 12 on the audited machine), representative archive
policy and pilot-adjusted resource budget. The present user instruction fixes
`D0=(c/700)*min(H,W)`, c=40/80/160 and historical-quality preservation, so these
are not reopened as choices here. Optional ROI/correlation/bootstrap/real-image
extensions need their own scope; none may substitute for required cases. Any
change to coverage, canonical metrics or timing repetitions needs explicit human
approval. Experiments 4/5, held-out evaluation and final pipeline selection remain
outside Phase 5B unless separately authorized.

## Initial Phase 5A preparation commands and preservation record

Initial Git state: branch `integration`, HEAD
`13aac8854a4e884b393285d818f75555774a8a1f`, clean working tree. No remote operation
was performed, so current remote synchronization was not independently checked.
Final verified Git state: same branch/HEAD, with only
`?? docs/formal_experimental_protocol.md`. The final preservation audit confirmed
all **712 inventoried pre-existing files** unchanged, including ignored generated
variants, excluding held-out contents. It recorded zero blocked held-out attempts.
`git diff --check` reported no errors. The local preservation JSON retains the
actual final status and audit result.

Exact integrity/inventory/preservation commands executed from the repository root:

```powershell
git branch --show-current
git log -1 --format='%h %s'
git status --short
git check-ignore .pytest_cache/phase5a_verify.py
.\.venv\Scripts\python.exe .pytest_cache/phase5a_verify.py baseline
.\.venv\Scripts\python.exe .pytest_cache/phase5a_verify.py verify
.\.venv\Scripts\python.exe .pytest_cache/phase5a_verify.py details
.\.venv\Scripts\python.exe .pytest_cache/phase5a_verify.py preserve
git diff --no-index --check -- /dev/null docs/formal_experimental_protocol.md
git diff --check
git diff --stat
git status --short
```

The initial sandboxed `baseline` launcher attempt failed to create the Windows
Store Python process; the same explicit virtual-environment command succeeded
with approved execution outside the sandbox, as did subsequent audit modes.
Static inspection used read-only `rg`, `Get-Content`, and `Get-ChildItem` commands;
no experiment/analysis main was invoked. Some initial guessed filenames were
absent; inspection resolved the actual `run_manifest.json`, `src/intensity.py`,
`src/frequency_filters.py`, and preliminary `all_results.csv` paths without changes.

Created files: this protocol and ignored `.pytest_cache/phase5a_verify.py`,
`.pytest_cache/phase5a_baseline.json`, `.pytest_cache/phase5a_verification.json`,
`.pytest_cache/phase5a_preservation.json` (plus normal ignored import caches if
updated). No pre-existing tracked file, algorithm, UI, test, requirement, dataset,
metadata, generated variant, or historical output was intentionally modified.
No staging, commit, branch change, remote synchronization, merge, or publication
was performed. Stop after the readiness report and wait for human approval.

## Instructor-brief finalization audit

This documentation revision started on branch `integration`, HEAD
`13aac8854a4e884b393285d818f75555774a8a1f`, with the existing untracked
`docs/formal_experimental_protocol.md` as the only working-tree entry. The
brief's two pages were rendered and visually read in full. Windows' built-in
PDF support was used because the project environment has no installed PDF text
reader; no dependency was added or requirement changed. Only that fixed PDF path
was opened by the rendering script, and its two page PNGs are ignored audit
artifacts, not experimental image outputs.

The finalization baseline independently checked the **metadata-only** 30 distinct
document IDs and 20/10 split; no held-out image contents were accessed. It
inventoried 713 files including this existing protocol, with held-out paths
excluded before content hashing, and saved the prior protocol in an ignored
text backup. The end audit confirmed that only this protocol changed and that
the remaining 712 files, branch/commit and brief hash match that baseline.
The Python audit hook rejects held-out file opens. The earlier 20/240 image
hash/decode integrity findings above remain initial Phase 5A evidence; no
image decoding, metric evaluation or degradation regeneration was repeated
during this finalization. Guard/audit results are recorded in
`.pytest_cache/phase5a_finalize_preservation.json`.

Exact revision rendering/audit/check commands (no experiment/pilot commands):

```powershell
git status --short
git branch --show-current
git log -1 --format='%h %s'
& ./.pytest_cache/phase5a_read_brief.ps1
.\.venv\Scripts\python.exe .pytest_cache/phase5a_finalize_audit.py begin
.\.venv\Scripts\python.exe .pytest_cache/phase5a_finalize_audit.py end
git diff --no-index --check -- /dev/null docs/formal_experimental_protocol.md
git diff --check
git status --short
```

The PDF-reader availability check used this exact read-only command:

```powershell
.\.venv\Scripts\python.exe -c "import importlib.util; print({n: importlib.util.find_spec(n) is not None for n in ['pypdf','fitz','pypdfium2','pdfminer','PyPDF2']})"
```

Static inspection used `Get-Content`, `rg`, `Get-ChildItem` and `Get-Item` on
source/docs/metadata/historical records, and `view_image` on the two rendered
brief pages only. The PowerShell renderer and Python audits required approved
execution outside the sandbox because of local Windows runtime/launcher access.

Revision files: updated `docs/formal_experimental_protocol.md`; created ignored
`.pytest_cache/phase5a_read_brief.ps1`, `phase5a_brief_page_1.png`,
`phase5a_brief_page_2.png`, `phase5a_finalize_audit.py`,
`phase5a_finalize_baseline.json`, `phase5a_protocol_before_finalization.txt`, and
`phase5a_finalize_preservation.json` in that same cache directory. No existing
algorithm, dataset, historical result, requirement, UI or test was changed.
No pilot/formal run, runner implementation, held-out content access, Git staging,
commit, branch change or remote operation was performed. Final Git state remains
the same branch/commit with only `?? docs/formal_experimental_protocol.md`.

## Approved Phase 5B.1 implementation decisions

The subsequent Phase 5B.1 request explicitly authorized separate formal
infrastructure, historical CE2 verification and the isolated 144-record pilot.
It prefers controlled single-thread numerical benchmarking. The new benchmark
CLI therefore requests one numerical thread before imports and sets effective
OpenCV threads to **1 in its own process**, superseding the illustrative
12-thread proposal above. No production UI thread setting is changed. Native
BLAS pool sizes are not independently queried when optional `threadpoolctl` is
absent; this limitation is recorded, not hidden by installing dependencies.

All approved scientific matrices, metric defaults, one warmup/five measured
repetitions, cutoff policy, historical-quality preservation and representative
retention policy remain unchanged. Earlier no-run/no-implementation statements
describe Phase 5A preparation; implementation and actual pilot evidence belong
to [the Phase 5B.1 record](formal_experiment_infrastructure.md). Full formal
execution remains separately approval-gated.
