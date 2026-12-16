# Controlled Experiment 4 — processing order

**Proposed design, awaiting approval.** Prepared on 2026-12-16 against clean
`integration` at `903796f`. No Experiment 4 implementation, generation, benchmark,
restoration, pipeline selection or freeze is authorized by this document.

## Question, requirements and prior evidence

Does processing order improve restoration of mixed noise/intensity defects,
and does a three-operation pipeline justify its extra operations over simpler
controls? The instructor brief, p1 §3 experiment 4, requires at least three
orders and development-based justification; p2 §4 requires representative
intermediates. Experiment 5 uses held-out images only after a separately approved
pipeline freeze. Both PDF pages, including the rubric and defense requirements,
were reviewed. Brief SHA-256:
`f90f6cbadd133ae9826918fe27a3f23561f3a801913027dd37ae44cf5c9f3fa9`.

This extends [the formal protocol](formal_experimental_protocol.md), preserving
native resolution, the development split, canonical metrics, paired document
weighting, and one warmup/five measurements. Its earlier pending-status text is
historical: Experiments 1–3 now have committed formal evidence.

| Candidate | Actual evidence supporting inclusion | Limitation / alternative assessment |
|---|---|---|
| **M: median 3×3**, unchanged replicate boundary | Exp2/3: salt-and-pepper pooled SSIM .98142, PSNR 29.1886 dB; leads all five quality objectives at every severity. Fresh Exp3 median latency 4.045 ms | Not the Gaussian-noise SSIM leader at moderate/severe levels. Spatial Gaussian 5/7 is a credible alternative for Gaussian noise, but replacing M would be a separate algorithm comparison, not an order effect |
| **G: gamma .5**, unchanged uint8 mapping | Exp1: uneven-illumination pooled SSIM .96970, PSNR 18.595 dB; SSIM leader at moderate/severe shading | Exact F1 falls from .98728 baseline to .96416 pooled. Gamma .8 is more consistent (SSIM improves 46/48 versus 35/48 for .5), and leads mild shading. We therefore use moderate/severe profiles, retain .5 as a hypothesis, and do not claim it universally best |
| **S: min–max contrast stretch**, no parameters | Exp1 low-contrast pooled SSIM .99706, PSNR 54.613 dB | Almost reverses the affine synthetic generator; does not remove a spatial shading field. Noise extrema can pin its range; natural narrow-range reference 001 can be harmed |

See [Exp1 results](formal_experiment_1_results.md),
[CE2 findings](../outputs/experiment_2/experiment_findings.md), and
[Exp3 results](formal_experiment_3_results.md). These support candidates, not
their performance on mixed defects. Exp3 severe-Gaussian SSIM favored Gaussian
LP c80 (.81959 versus spatial Gaussian 7 .80752), but frequency latency was
about 1.4–1.5 seconds and edge/PSNR advantages were not universal. It is not
included just to repeat Exp3. Equalization's documented shading failures and
larger median kernels' text loss give weaker grounds for this compact study.
No alternative parameter family is added by default. If gamma .8 or a Gaussian
denoiser is preferred, approve a revised fixed design **before** mixed results
are viewed; never substitute it after observing an inconvenient result.

## Three orders and necessary controls

Every primary order contains exactly the same M, G and S once, at the identical
parameters above. Arrows mean execution from left to right.

| ID | Order | Question / hypothesis, not a predicted winner |
|---|---|---|
| P1 | M → G → S | Denoise before brightening; stretch the resulting intensity range |
| P2 | M → S → G | Denoise, restore range, then brighten; contrasts directly with P1's enhancement order |
| P3 | S → M → G | Stretch the noisy input first; tests whether noise-pinned extrema make early stretching less useful |

**Avoid redundant permutations:** for the odd-window median with replicated
boundaries, applying a fixed monotone point mapping before or after selecting
the median is mathematically equivalent. The implemented rounded gamma mapping
is nondecreasing, so M→G and G→M should have identical pixels. M→G→S and
G→M→S therefore do not make a meaningful order pair. Stretching estimates its
min/max from its current input, so changing its position relative to median can
matter. P1–P3 represent the three permutation classes after this commutation;
they may still coincide on individual inputs, especially when stretch is an
identity. Record equal-output hash groups and zero differences honestly, rather
than manufacture three distinct effects. Later implementation tests should
verify the commutation expectation on synthetic fixtures, outside formal rows.

For **every input**, evaluate baseline B (unprocessed), three single-operation
controls M/G/S, and five two-operation controls MG/MS/SM/GS/SG. The omitted GM
duplicates MG mathematically. These five pairs cover **every stage deletion**
from P1–P3; singles and baseline show whether enhancement/denoising is unnecessary.
Controls are not additional members of the three-order-only comparison.
Stretch parameters are always computed by the unchanged function from the
current stage input; forcing shared precomputed extrema would change the method.
Preserve each stage's existing clipping, rounding and uint8 validation.

## Balanced mixed inputs and exact counts

Use all `dev_clean_001`–`dev_clean_016`, one aligned native grayscale uint8
reference per document; no held-out or unpaired real images. Full cross-product:

| Factor | Fixed levels |
|---|---|
| Noise family | Gaussian; salt-and-pepper |
| Intensity family | Low contrast; horizontal uneven illumination |
| Joint profile | Moderate; severe |
| Moderate component parameters | Gaussian mean 0 / sigma 15 **or** impulse amount .05 / salt ratio .5; contrast factor .50 **or** shading strength .40 |
| Severe component parameters | Gaussian mean 0 / sigma 30 **or** impulse amount .10 / salt ratio .5; contrast factor .25 **or** shading strength .60 |

Thus each source contributes eight mixed inputs, and each of the eight cells
contains all 16 documents. Moderate/moderate and severe/severe are joint profiles,
not a full independent noise-severity × intensity-severity factorial. This
bounded choice excludes mild and mismatched severity combinations; conclusions
must not claim robustness across all acquisition conditions. No blur or triple
defect is included, and no parameter search is performed.

| Evaluation group | Per input | Total over 128 inputs |
|---|---:|---:|
| Unprocessed baseline | 1 | 128 |
| Single-operation controls | 3 | 384 |
| Two-operation ablations | 5 | 640 |
| Primary three-operation orders | 3 | 384 |
| **All final-output evaluation records** | **12** | **1,536** |
| Timed nonbaseline cases | 11 | 1,408 |
| Five measured complete-sequence samples | 55 | 7,040 |
| Warmups | 11 | 1,408 |
| Successful-design complete-sequence calls | 66 | 8,448 |

Each input's configurations contain 22 primitive stages in total: seven M,
seven G and eight S. Across warmups and measurements this is **16,896 primitive
stage invocations** (5,376 M, 5,376 G, 6,144 S). These are not extra evaluation
records. All 1,536 quality records are newly evaluated: historical single-defect
scores are not valid for these new mixed pixels. Representative replays are
separate overhead. Do not change counts, candidates or repetitions without approval.

## Generation and reproducibility

Fix the acquisition model to **clean → intensity defect → noise**, with the
unchanged `degradation.py` functions and `PRESETS` values above. This models
noise applied after an exposure/contrast defect, preserves impulse extrema,
and prevents uncontrolled variation of degradation order from confounding
restoration order. Noise-first generation would attenuate impulses/noise under
the later intensity map and answers another question; it is not pooled here.

Reuse the existing frozen intensity variant for that source/family/profile as
the first-stage pixels, after its hash is checked, then invoke the existing
Gaussian/impulse implementation. Retain intermediate quantization exactly.
Master seed is **42**. Use the existing effective-seed formula:
first 64 bits of SHA-256 of UTF-8 `42:{source_image_id}:{noise_method}`, big-endian,
where noise method is `gaussian_noise` or `salt_and_pepper`. Reinitialize that
local generator for each combined input; share its realization across intensity
families and profiles as in the earlier correlated-severity design. Do not
consume an evolving global RNG or use Python's randomized hash. Correlation
improves pairing but supplies no independent seed replication.

Proposed new roots, **not created here**:
`outputs/formal_experiments/experiment_4/<run_id>/combined_inputs/`, with an
experiment-local `combined_manifest.csv`; analysis is a separate sibling
`outputs/formal_experiments/experiment_4_analysis/<run_id>/`. Do not call the
original generator's writing main, merge into its index, or modify `dataset/`,
historical variants or prior results. Store the 128 new input PNGs once.

Freeze exact source IDs, source/parent byte hashes, new input byte/pixel hashes,
dimensions/dtype, generation order/parameters/seeds, ordered stage definitions,
code/dependency/metric fingerprints, environment and approval record. Verify
the existing metadata hashes specified in the formal protocol. Install the
development-only guard before image reads; reject redirected paths and decode
verified bytes in memory. No held-out image-content reads, hashing or previews.
Use a local `random.Random(42)` to shuffle sorted source IDs, eight sorted cells
per source and the eleven sorted nonbaseline configs per cell; baseline first.
Persist the entire schedule, not just its seed.

Reuse the established sequential, exclusive-lock and atomic result-plus-five-
samples checkpoint design. Resume only identical inputs, configuration, code
and stable environment; reject duplicate successful keys. An interrupted case
restarts its complete warmup/five-sample sequence under a new attempt ID while
retaining aborted-attempt logs. Export failures must not erase numerical rows.

## Metrics, matched timing and paired analysis

Use unchanged `evaluation.py`: float64 MSE; PSNR with range 255 and infinity
at zero MSE; uniform 7×7 SSIM (sample covariance, K1=.01, K2=.03); Sobel 3×3,
REFLECT_101, magnitude threshold ≥50 with exact and one-pixel-tolerant Edge F1.
Retain precision, recall, counts and statuses. Both-empty edge maps are
undefined, not perfect. Preserve signed infinities and nulls, finite-only
summaries with exclusion counts, and undefined both-infinite PSNR differences.
No resizing or preview-based scoring. Evaluate only the final retained output
once per case, not each repetition or representative stage.

Time a fresh complete numerical sequence from the same original mixed input
on **every** call: one warmup and five `perf_counter_ns` measurements, including
stage quantization/validation but excluding decoding, generation, metrics,
hashing, plotting, UI and export. Do not substitute summed Studio single-call
timings, cached prefixes, independently timed stages or historical timings.
Freeze parameters before timing. Record OpenCV threads=1 (matching formal
Exp1/3), packages/CPU/thread environment and power/interruption notes; process
sequentially, without a concurrent UI. Report sample mean/SD/min/max plus case
median, within-document median, then median across documents. Report full wall
time, generation/scoring/checkpoint/export phases and resource peaks separately.

The experimental unit is **document, n=16**. Within each cell compare P1–P2,
P1–P3, P2–P3, each candidate–baseline, and each triple–its three stage deletions
on the same input. Store processed-minus-baseline deltas (negative MSE helps),
all pairwise differences and equal-output groups. Average the eight cell values
within document before pooling documents equally; retain cell-specific and
noise/intensity/profile summaries, mean/median/population SD/range and win/tie/
loss counts (epsilon 1e-12, unit identified). Do not treat 128 variants or
7,040 timing samples as independent documents. Publish separate metric rankings
and descriptive quality/runtime fronts; no weighted score or significance claim.
Use the same complete finite document cohort for comparisons, disclose exclusions,
and block selection if coverage is incomplete. Repeat the planned summaries
without conditional manuscript reference 001 (n=15), retaining the primary n=16.

## Representative evidence and failure analysis

Preserve every numerical row/sample, stage/final pixel hash, complete config,
input provenance and checkpoint; release unsaved arrays. Select after complete
results, with stable case-ID ties and deduplication:

- Three fixed inputs: 002/Gaussian/low-contrast/moderate,
  008/impulse/illumination/severe, 012/impulse/low-contrast/moderate; retain all
  three primary orders (nine sequences) and all three single controls.
- In each of eight cells, largest and smallest SSIM gain among primary orders:
  at most sixteen sequences. A “best” may still be worse than baseline.
- In each noise × intensity family, worst PSNR gain, worst exact-F1 gain and
  largest tolerant-minus-exact gap with tolerant F1 ≥.90: at most twelve
  further sequences; report unavailable criteria instead of inventing examples.

At most **37 triple sequences**, with all three native intermediate/final PNGs
each; also retain the highest-SSIM proper two-stage ablation for each selected
sequence (tie by ID), and nine anchor single-control finals. This is at most
**157 native images** before hash deduplication, not every experimental output.
Replay only these selected sequences, checking every stage/final pixel hash;
at most 83 replay calls / 194 primitive invocations, logged outside benchmark
counts. Replay does not add quality records or timing samples.

Show clean/input/stage1/stage2/final and common-scale absolute residuals,
histograms/endpoints, page previews and matched 256×256 crops at fixed
`x=floor(W/3), y=floor(H/3)` plus a top-left 256×256 boundary crop. Native
coordinates/scales stay identical across orders; display-only resizing is
labeled. Inspect noise, paper shading, punctuation/thin strokes, edge continuity,
texture amplification and clipping. Record reviewer and actual observations;
do not infer OCR accuracy, hallucinated ringing or human ratings from metrics.
No frequency spectra are needed for pipelines containing no frequency stage.

## Prespecified development-only decision rule — proposed thresholds

This is a future selection procedure, **not a selected pipeline**. The numerical
margins below are proposed practical tolerances, not instructor requirements,
clinically validated thresholds or statistical equivalence claims; approve
them before execution.

1. Require complete integrity/coverage, no unresolved failures and paired finite
   SSIM/exact F1 for all 16 documents in every cell. If metric coverage prevents
   this, report the limitation and seek an amendment rather than impute values.
2. A processed candidate is eligible only if pooled document-mean SSIM gain
   over baseline is ≥.005, and **every cell's** mean SSIM gain is ≥−.010,
   exact-F1 gain ≥−.020, and mean PSNR gain ≥−.5 dB. Report MSE and tolerant F1
   alongside these gates; neither replaces exact edges. Explicitly count perfect
   PSNR cases; use an agreed nonfinite-comparison amendment if a PSNR gate is
   indeterminate rather than silently ignoring it.
3. Rank eligible configurations primarily by equal-document mean SSIM, with
   PSNR, exact F1, fresh protocol latency and stable config ID as tie breakers,
   consistent with the earlier formal priorities. For added-stage justification,
   each triple must improve pooled SSIM by ≥.005 over **each** proper two-stage
   deletion, without crossing the cell harm margins against those deletions.
   Otherwise it cannot be preferred merely because it has more stages.
4. Prefer a simpler eligible control when within .005 pooled SSIM, .5 dB PSNR
   and .010 exact F1 of the highest-SSIM eligible candidate; require those same
   noninferiority margins in every cell. Choose fewest stages, then higher
   SSIM/PSNR/exact F1, lower fresh latency and stable ID. If none is eligible,
   retain baseline as the no-improvement conclusion; do not force a triple.
5. Report n=15 sensitivity and per-document failures before recommending a
   configuration. A changed selected configuration under n=15, or an inspected
   representative showing previously legible punctuation/characters erased,
   blocks automatic freeze and requires documented human review. Visual review
   can veto a numerical recommendation, not introduce untested parameters.
   Any unresolved trade-off produces “no robust global choice,” not a new
   per-cell oracle or an automatic adaptive pipeline.
6. Only after separate human approval record the final exact stage order,
   parameters, dependencies/code hashes and generation-independent application
   policy. Held-out images and Experiment 5 play no part in this decision;
   they are for subsequent evaluation after freeze, never retuning.

## Cost, storage and readiness for later implementation

These are **extrapolations, not new measurements**. Prior robust latencies were
~.004 s for M (Exp3), .199 s for G and .204 s for S (Exp1). The 5,376/5,376/6,144
stage counts give ~2,346 s (39 minutes) of numerical calls. Stage sums only
estimate cost: complete pipelines will be timed directly. Exp1's reported sleep
invalidates using its whole wall time as throughput. Exp3's 576 new quality
evaluations took 987.32 s; scaling ~1.714 s/record to 1,536 new records suggests
~2,633 s (44 minutes) for scoring. Thus a plausible base is ~83 minutes plus
generation, I/O, hashing, checkpointing, replay and figures. Budget **1.5–2.5
hours**, with interruption/load/quantization/data-dependence uncertainty, not
a guaranteed completion bound. Do not reduce repetitions or coverage to fit it.

The 16 references total 110,017,249 pixels. Eight new inputs per source give
880,137,992 raw grayscale bytes (~.820 GiB) before PNG overhead/compression.
All 1,408 final restorations alone would occupy ~9.02 GiB uncompressed;
retain only the representative archive above. Its maximum 157 images at
8,415,000 pixels is ~1.23 GiB raw. Allow ~50 MiB numerical/audit data, ~250 MiB
plots/crops, and .5 GiB staging beyond inputs/selected images; reserve **4 GiB
free storage**, measure actual PNG sizes, and stop/review if insufficient.
Keep all numerical evidence even if the image budget estimate proves low.

Sequential execution holds one reference, one mixed input and the current stage
output; benchmark calls must not retain full stage histories. Representative
exports can stream stage images. Prior scoring peaks were ~1.2 GiB, not a bound;
preflight for ≥4 GiB available RAM and ≥2 GiB process headroom. No parallel
images, downsampling, all-output cache or FFT arrays are needed. After later
implementation approval, a separately authorized small engineering calibration
may refine these estimates; no pilot is implemented or run by this proposal.

**Approval decisions:** (a) fixed M/G.5/S candidates and P1–P3, including the
five ablations; (b) 128 moderate/severe mixed inputs and 1,536 records, intensity
then noise with correlated fixed seeds; (c) SSIM priority, practical harm/
simplicity margins and visual/sensitivity veto; (d) representative policy,
one-thread matched timing and resource budget. Approval of this design is not
approval to execute: later implementation, integrity/count/recovery tests,
preflight and execution authorization remain separate steps.

Preparation validation: both brief pages and the prior protocol/results/code
were reviewed; matrix, stage/replay and storage arithmetic were checked without
processing images. The prior 1,014-test baseline is reported, not rerun for this
documentation-only change. Only this protocol and ignored brief-review audit
artifacts were written; prior results, source code, datasets and Git state were
not changed. No winning pipeline is selected or frozen.
