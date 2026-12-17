# Controlled Experiment 5 — held-out evaluation protocol (Phase 8A)

Prepared 2026-12-17. **Proposed protocol for human approval; no held-out content
access, generation, restoration or experiment execution is authorized here.**
The runner is not implemented by this phase. The frozen pipeline is fixed;
evaluation outcomes cannot authorize tuning, candidate reselection or parameter
changes, including after an interruption or visually disappointing result.

## Preflight and frozen identity

Initial working tree is clean on `integration`, HEAD
`7160432ed80b0b4276f139e40d4e6fc59a32b9f6`, equal to local
`origin/integration`, with zero ahead/behind. No fetch was performed; remote
publication is as reported by the user and the local tracking reference.

Freeze: [`configs/final_pipeline_v1.json`](../configs/final_pipeline_v1.json),
version `1.0.0`, ID `docurestore.fixed.MG.v1`, status `frozen`.
SHA-256: `80749f0500e1ede84708968ea6b5490f57c8a29ad735e87b7b6c1d675c17cc45`.
The configuration, checksum sidecar, canonical serialization, nine implementation
hashes, registry identities/boundaries, Python 3.12.10, NumPy 2.5.5,
opencv-python 5.1.0.95 and Pillow 13.0.0 must pass the existing freeze validator.
Phase 8A configuration/stage validation passed, including all nine recorded
implementation hashes and enforced versions, without invoking `run_frozen` or
a stage callable. The checksum sidecar and canonical configuration bytes match.
No freeze field is changed to authorize testing.

MG is **Median 3×3 with replicate boundaries → Gamma 0.5**, retaining existing
uint8 quantization and the image contract: nonempty native 2D uint8 grayscale,
unchanged dimensions and input, no resizing or automatic normalization. Existing
production bounds are 10,000,000 pixels and 16,384 pixels per side. Metadata-only
size checks do not certify actual decoded contents; verify them only in the
later authorized run. Any incompatibility blocks completion, not permission to
resize, omit a source, change the contract or unfreeze parameters.

The [human freeze decision](final_pipeline_selection.md) accepted severe
Gaussian/low-contrast fading, Median fine-stroke/illustration loss, residual
illumination, degradation-specific advantages of alternatives, and no universal
readability guarantee. Experiment 5 measures that fixed compromise on new
documents; it does not reopen Experiment 4 selection.

## Instructor requirement traceability

The entire two-page `C:\UniversityProjects\Semester_Project_DIP.pdf` was
reviewed, including deliverables, rubric and individual defense requirements.
Brief SHA-256: `f90f6cbadd133ae9826918fe27a3f23561f3a801913027dd37ae44cf5c9f3fa9`.

| Brief location | Required evidence from this study |
|---|---|
| p1 §2: reserve 10 sources for final testing; include real and controlled degradations | All eight clean and two unpaired real held-out documents; fixed metadata split; no development/test pooling |
| p1 §3(4–5): development justification followed by frozen-pipeline held-out evaluation | Existing Experiment 4/Phase 7 selection provenance; baseline versus frozen MG only; no new candidate selection |
| p1 §3(5): PSNR/SSIM where references exist; runtime and visual failures | Paired canonical quality tables, matched algorithm timings, predetermined successful/worst-case visuals and honest negative findings |
| p1 §3(5): unpaired real images use documented visual criteria | Both real sources assessed without invented full-reference scores |
| p2 §4: provenance, pairs, fixed split and generator; complete source/dependencies | Execution/generation identities, preset/seed/code hashes, later verified source/generated hashes, checkpoints and reproducible analysis |
| p2 §4: intermediate outputs for representative cases; 6–10 page report with comparisons/failures | Bounded input/Median/Gamma archive, native crops and rubric; essential figures for the subsequent final report, not every full-resolution restoration |
| p2 §§4–6: log, Git/contributions, AI disclosure and individual defense | Later append-only execution log and contribution/disclosure records; no Git operations here; each student's practical defense remains separate |

This protocol supplies Experiment 5's contribution, not a claim that all course
deliverables or individual defenses are complete. Earlier experiments supply
the histogram, scratch-filter and frequency/spectrum evidence; MG requires no
new frequency stage or spectrum experiment. The fixed levels, extra metrics and
five timing repetitions are project commitments, not new instructor quotations.

## Source inventory and exact evaluation matrix

Metadata only: `dataset/metadata.csv` identifies eight distinct clean documents
`test_clean_001` through `test_clean_008`, and two unpaired real documents
`test_real_001` and `test_real_002`. Their canonical paths are respectively
`dataset/testing/clean/ID.png` and `dataset/testing/real_degraded/ID.png`.
No image bytes, thumbnails, new image hashes or contents are read in Phase 8A.
Stored metadata is planning evidence; actual byte/pixel identity remains unverified.

Each input has exactly two records: untreated baseline B and frozen MG.

| Stratum | Input matrix | Inputs | Paired records | Unpaired records | MG timing samples | Warmup + measured sequence calls |
|---|---|---:|---:|---:|---:|---:|
| A: singles | 8 sources × 5 methods × 3 levels | 120 | 240 | 0 | 600 | 720 |
| B: mixed | 8 sources × 8 joint profiles | 64 | 128 | 0 | 320 | 384 |
| C: clean controls | All 8 clean sources unchanged | 8 | 16 | 0 | 40 | 48 |
| D: real degraded | Both unpaired documents unchanged | 2 | 0 | 4 | 10 | 12 |
| **Total** | **194 distinct input cases** | **194** | **384** | **4** | **970** | **1,164** |

Thus retain **388 evaluation records**, including 194 B and 194 MG records.
There are **192 paired inputs**, 194 warmups, 970 measured repetitions and
**2,328 primitive benchmark stage invocations**. B is not benchmarked as a
restoration algorithm: its runtime is unavailable/not applicable, not a claimed
zero-speed comparator. Repeated calls are timing observations, not extra quality
records or independent documents. Preparation/export calls are separate counts.

### A. Exact single-degradation presets

Reuse `degradation.METHODS/PRESETS` unchanged; transform the clean reference once.

| Method | Mild | Moderate | Severe | Additional fixed behavior |
|---|---|---|---|---|
| Gaussian noise | sigma=5 | sigma=15 | sigma=30 | mean=0; existing local seeded generator |
| Salt-and-pepper | amount=.01 | amount=.05 | amount=.10 | salt_ratio=.5; existing permutation/count rounding |
| Low contrast | factor=.75 | factor=.50 | factor=.25 | Existing affine map centered on 128 |
| Uneven illumination | strength=.20 | strength=.40 | strength=.60 | direction=horizontal |
| Gaussian blur | kernel=7, sigma=.8 | kernel=11, sigma=1.5 | kernel=19, sigma=3.0 | Existing float64 Gaussian with REFLECT_101 boundary and uint8 conversion |

Existing clipping, ties-to-even rounding and quantization are retained. Do not
substitute external implementations or scale parameters with source resolution.
Blur is an intentional stress test, not an assertion that MG is a deblurrer.

### B. Exact Experiment 4 mixed profiles

Generate intensity **first**, quantize using the existing function, then apply
noise. Reuse the matching already generated single-intensity parent from A;
record and verify its identity instead of changing the frozen dataset/index.

| Noise | Intensity | Joint level | Noise parameters | Intensity parameters |
|---|---|---|---|---|
| Gaussian | Low contrast | Moderate | mean=0, sigma=15 | factor=.50 |
| Gaussian | Low contrast | Severe | mean=0, sigma=30 | factor=.25 |
| Gaussian | Uneven illumination | Moderate | mean=0, sigma=15 | strength=.40, horizontal |
| Gaussian | Uneven illumination | Severe | mean=0, sigma=30 | strength=.60, horizontal |
| Salt-and-pepper | Low contrast | Moderate | amount=.05, salt_ratio=.5 | factor=.50 |
| Salt-and-pepper | Low contrast | Severe | amount=.10, salt_ratio=.5 | factor=.25 |
| Salt-and-pepper | Uneven illumination | Moderate | amount=.05, salt_ratio=.5 | strength=.40, horizontal |
| Salt-and-pepper | Uneven illumination | Severe | amount=.10, salt_ratio=.5 | strength=.60, horizontal |

These are eight jointly matched profiles, not independently crossed severity
levels. There are no mild mixed cases, noise-first cases or blur mixtures.
Use master seed **42** and the existing
`generate_degradations.effective_seed(source_id, noise_method)`:
first 64 bits of SHA-256 of UTF-8 `42:{source_id}:{noise_method}`, big-endian.
Use actual held-out IDs, with no manual seed search. The same source/noise seed
is shared across severity and intensity parents, exactly as in Experiment 4;
this creates correlated realizations, not independent noise replicates.
Nonstochastic degradations have no effective random seed.

Keep all **184 generated input PNGs** (120 single, 64 mixed) once in a separate
Experiment 5 directory. Clean controls and real inputs reference their original
immutable sources. Record source/parent byte hashes, generated byte/pixel hashes,
presets, stage order, seeds, shape/dtype and code/library identity after explicit
access approval. Deterministic preparation replay must verify generated pixels;
replay counts/time are preparation overhead, not quality/timing evidence. Reuse
existing mathematical functions, not the development-only generator CLI, whose
source allowlist must remain unchanged.

## Quality analysis, nonfinite values and pairing

For A/B/C compare each B and MG with its genuinely aligned clean source, at
native resolution. Reuse canonical `evaluation` functions and the established
formal scoring adapter: MSE; PSNR range 255; uniform 7×7 SSIM with K1=.01,
K2=.03, sample covariance and no channel axis; Sobel 3×3, threshold ≥50,
REFLECT_101 exact F1 and one-pixel-tolerant F1. Preserve precision, recall,
counts and edge statuses. Do not redefine metrics or score preview images.

Use MG minus B deltas; negative MSE and positive finite PSNR/SSIM/F1 changes
help. Calculate quality once for each evaluation record, never each repetition.
Reuse immutable clean reference-edge caches only; do not reuse development
quality records or treat repeated timing output as independent quality samples.

Handle extended values explicitly:

- For clean B=reference, canonical MSE=0, PSNR=+infinity and SSIM=1. Edge F1 is
  1 only when the nonempty map matches; both-empty remains undefined by the
  canonical convention. Clean controls test damage, not improvement potential.
- Finite MG PSNR minus infinite B is −infinity and counts as deterioration.
  If both are +infinity, the arithmetic delta is undefined, not zero: retain
  null delta/status and separately report identical/perfect-output equality.
- Retain canonical ±infinity/null values and coverage/status columns; JSON uses
  the existing explicit string representation for infinities rather than invalid
  nonstandard numeric literals. Do not coerce unavailable values to zero.
- Summaries give finite means/dispersion plus finite/missing/infinite counts;
  extended-valued PSNR cases are reported separately, not silently removed or
  pooled with clean controls. Mean PSNR in dB is not PSNR of mean MSE.
- Give improved/tied/worsened/unavailable counts for every metric. Use the
  existing 1e−12 comparison epsilon for finite ties; distinguish perfect-to-
  perfect identity from undefined infinity subtraction. Both-empty edges have
  unavailable overlap, not perfect preservation.

Within A, report each of 15 method/level cells, per-source results, five family
and three severity summaries. Within B, report eight cells, noise/intensity/
joint-severity summaries and per-source results. Average cells within each
document before equal-document pooling, **n=8**, retaining paired coverage and
document-level deltas/dispersion/ranges and win/tie/loss counts. The clean control
summary also has n=8, separately. No single grand quality score across A/B/C/D;
in particular the two real documents never enter paired averages. Do not count
184 variants or 970 timing samples as independent source documents.

For D, full-reference MSE/PSNR/SSIM and edge-preservation F1 are **unavailable:
no aligned reference**, in all four records. Do not use another document, an
estimated reference, input-versus-output similarity or an OCR-derived proxy as
a clean reference. Report source-specific runtime and visual assessment only.

Report all negative cases and metric disagreements. Tables may display the
previously approved Experiment 4 engineering margins descriptively, clearly
identified as development margins; they are not held-out reselection gates or
new statistical-equivalence tests. Do not drop failures to preserve a conclusion.
No significance or universal generalization claim is supported by n=8 and one
correlated seeded realization per condition.

## Matched runtime and execution scope

Sequential images; OpenCV threads=1; one untimed warmup and five measured
`perf_counter_ns` calls per MG input, always from the same untreated array.
Use the last measured final output for scoring. Time the complete M→G numerical
sequence, including native algorithm validation/quantization, with no cached
Median prefix and no summed separately timed stages. Preserve all five samples
and mean/population SD/min/max/median; retain case, document and stratum latency
summaries separately from a descriptive full-workload total.

Before timing, strictly validate the frozen configuration, all enforced
dependencies, source/registry identities and ordered bound stage parameters.
The timed callable must dispatch those exact canonical functions, as the
Experiment 4 numerical sequence did. Source-file/config hash checks, decoding,
generation, metrics, export, logging and checkpoint writes stay **outside** its
timing interval. Timing the whole `run_frozen` wrapper would include freeze
validation overhead and must not be mislabeled algorithm-only runtime. Require
synthetic tests proving the validated benchmark dispatcher is pixel-identical
to `run_frozen`; this is dispatch reuse, not a duplicate algorithm or an altered
frozen pipeline. No alternative candidate is benchmarked for selection.

Record complete elapsed time, preparation/replay, benchmark, metric, hashing,
checkpoint/I/O, representative export and unisolated overhead separately.
Record thread environment, CPU/OS/packages and interruption/power notes. Keep
interrupted/failed attempt samples in audit history; authoritative successful
counts remain 970 samples/1,164 calls. Do not discard slow samples, shorten
repetitions, substitute historical timings or claim an unsupported delay cause.

## Predetermined representative selection and visual rubric

Select only after complete numerical aggregation, using stable case IDs to
break ties and deduplicating case IDs. No choice depends on visual attractiveness.
Retain:

1. All eight clean controls and both real-degraded documents: **10 cases**.
2. In each of 15 single cells and eight mixed cells, two cases: best success
   and worst SSIM change (**≤46 cases**). A success requires positive SSIM
   gain (>1e−12) and no worsened available MSE, PSNR or either F1; choose highest
   SSIM gain among successes. If none qualifies, select highest SSIM gain but
   label it **relative best; no joint-metric success**, even when all lose.
   Worst is lowest SSIM change; retain it even when all improve. Coverage/
   metric-unavailable cases are flagged and never called joint-metric successes.
3. Within each of A and B, lowest exact-F1 delta and lowest PSNR delta:
   **≤4 additional cases**. List every other numerical loss/disagreement in
   tables even when its native output is not retained.
4. Two fixed anchors: `test_clean_001` severe Gaussian+low-contrast and
   `test_clean_008` severe salt-and-pepper+illumination: **≤2 additional cases**.

Maximum **62 unique representative inputs**; no silent expansion or replacement
of unfavorable cases. Save native Median and Gamma PNGs, **≤124 stage images**,
with stage/final byte and canonical pixel hashes. Input and reference panels
point to preserved generated/original files rather than duplicating them.
If replay is required, at most 62 extra MG sequences/124 primitive calls are
logged as export-only overhead, with exact final hashes checked against the
quality run and identical stage definitions; they add no quality/timing rows.
Actual selected count may be smaller through deduplication. Visual export
failure remains an unresolved completion issue.

For every selected input, show clean reference where genuine, untreated input,
Median intermediate and final Gamma, using common 0–255 display limits. Provide
full-page previews and matched native 256×256 interior crops at
`x=floor(W/3), y=floor(H/3)` plus a top-left crop. Clamp only if needed for a
smaller source; never resize pixels for scoring or independently normalize
panel contrast. Native PNGs permit closer examination. Keep all-case numerical
tables; retaining all full-resolution restorations is unnecessary.

Apply the same structured rubric to each input→Median→Gamma comparison:

| Dimension | Required observation |
|---|---|
| Readability | Can previously legible words/characters still be read? Identify region/line; do not infer OCR accuracy |
| Characters/punctuation | Dots, commas, periods, diacritics and character separation; cite a crop before claiming newly erased content |
| Arabic dots/fine strokes | Assess when actually present; otherwise not applicable, not a pass; separate semantic certainty from ambiguous marks |
| Noise | Residual Gaussian grain/impulses, suppression benefit, texture amplification |
| Background | Residual/introduced illumination variation and stains; distinguish existing field from processing changes |
| Text contrast | Ink fading, darkening, background lifting, merging or lost local separation |
| Detail/artifacts | Thin lines, serifs, illustration hatching, broken/merged strokes, clipping and any actually observed artifacts |

Record improved/unchanged/worsened/uncertain/not-applicable per dimension,
reviewer/date, case/stage, coordinates and concrete supporting observation.
These are descriptive judgments, not a new numerical quality score. Distinguish
reference→input pre-existing damage from input→Median smoothing and
Median→Gamma fading. For unpaired sources the original is the only available
observational baseline: do not claim recovery of unknown original characters.
Human inspection should resolve uncertain marks when possible, retaining
uncertainty when not. Report newly lost previously legible marks prominently;
do not hide them behind average improvement. PSNR/SSIM and tolerant edges do
not certify legibility or semantic preservation. No new OCR algorithm is planned.

## Access authorization, directories and recoverability

**No general removal or disabling of existing held-out guards is permitted.**
Protocol approval, implementation approval and authorization to read the exact
ten held-out sources are separate decisions. Current development/UI/test
processes retain their existing guard unchanged; never set its `active=False`
to start evaluation and never relax the development generator's allowlist.

Proposed implementation: a dedicated evaluation worker process, launched only
with explicit human authorization recorded in a scoped run authorization file
and an explicit execution opt-in. Install a deny-by-default worker guard before
image access, allowing read-only access only to the ten canonical metadata-
listed source paths, and confined run-generated artifacts with expected case
IDs. Reject other held-out paths, traversal, symlinks/junction redirects and
unexpected files; no recursive image discovery. Keep the parent's existing
held-out guard active. This is a narrow new authorized process boundary, not a
global bypass. Implementation review must verify the worker's guard and its
authorization lifetime with synthetic temporary directories before real access.
Authorization is not inferred from a freeze flag, elapsed time or protocol text.

Proposed separate paths (new run IDs; no overwrite):

- `outputs/formal_experiments/experiment_5/inputs/<input_id>/`: 184 generated
  input PNGs, generation identity, parent/source associations and hash inventory.
- `outputs/formal_experiments/experiment_5/full/<run_id>/`: immutable plan,
  authorization/configuration snapshots, environment/implementation identities,
  per-case transactions, samples, mutable checkpoint state and representatives.
- `outputs/formal_experiments/experiment_5_analysis/<analysis_id>/`: derived
  tables, scientific figures, visual annotations and analysis manifest.

Expected evidence: `configuration.json`, `plan.json`, `authorization.json`,
`environment.json`, `input_manifest.json`, `run_manifest.json`,
`raw_results.csv`, `runtime_samples.csv`, `stage_hash_inventory.csv`,
`artifact_manifest.csv`, checkpoint transactions, resource/phase summaries,
visual selection/assessment tables and a final integrity receipt. Names are
proposed outputs, not an existing CLI promise. No executable command is issued
until a runner has been implemented and independently verified.

Use immutable hashed execution identity/configuration manifests; keep changing
status/progress in separate atomic checkpoints and append-only events. Freeze
source IDs, source metadata index hash, pipeline checksum, presets/seeds,
generation order, case keys, metrics, repetitions, thread settings, code and
dependency identity before the first content read. After authorization, hash
original bytes and compare stored metadata, verify native dimensions/dtype,
associate generated parent/output hashes and complete preparation verification.
Never rewrite source files, frozen dataset metadata or prior experiments.

Use exclusive writer locks and case keys `(stratum, source, condition, level,
configuration)`; resume only an exact identity match. Transactionally commit
one successful case record with its five timing samples and output hash;
build CSVs from validated transactions, not append-on-resume guesses. Do not
commit partial timing sets as completed cases. Retain failed attempts/events
without duplicate authoritative rows. After interruption, verify committed
checksums/keys and skip valid completed work; recompute only uncommitted/failed
cases after resolving their recorded cause without parameter changes.

Allow per-input failure diagnostics, but pause on source/hash/contract drift,
configuration/environment mismatch or guard violations. No silent source
substitution, dropped rows or imputation. `paused` means safely stopped with
recoverable checkpoint; `failed` means unresolved error; `complete` requires
full inventory, successful authoritative transactions, all required exports and
independent verification. Lock presence alone is not completion or proof of a
live writer; inspect PID/host/session before documented stale-lock recovery.

## Resources and conditional estimates

Use recorded Experiment 4 timing/resource evidence, not a held-out pilot. Let
P be the sum of the eight clean source pixel counts and R the two real counts
from metadata; metadata estimates must later be checked against decoded shape.
Prepared generated pixels total **23P**; all input workload pixels total
**24P+R**. There are 384 paired metric evaluations (48P pixel workload), and
six MG calls per each of 194 input cases. No new benchmark is run in Phase 8A.

Development evidence: MG raw measured mean 127.893 ms over the development
page-size mixture; Experiment 4 metrics took 2,569.158836 s for 1,536 records;
peak working set ~1.202 GiB. Those are observations, not held-out predictions.
Pixel-linear algorithm extrapolation is
`6*(24P+R)*(.127893/(110017249/16))` seconds;
metric extrapolation is `48P*(2569.158836/(96*110017249))` seconds.
This approximation ignores content effects, cold caches, production copies,
system scheduling and interruptions; it cannot guarantee a deadline.

Process one source/input at a time, cache only the current reference/edges and
needed intensity parents, release unrelated arrays, and export representatives
sequentially. Reserve ≥4 GiB available RAM and ≥2 GiB process headroom as a
conditional preflight gate, with no claim that historical peak is a hard bound.
Use no unbounded array/output caches, parallel image processing or concurrent UI.
Bound disk by the 184 prepared native inputs plus ≤124 native stage exports,
numerical/checkpoint/figure overhead and temporary-file headroom; use a
metadata-based worst-case estimate and stop before generation if insufficient.
Exact size/timing estimates and preservation verification are recorded below.

Metadata-only quantities verified in this phase: P=41,905,942 pixels,
R=3,462,966 pixels; largest source=9,118,560 pixels, longest side=3,768.
Every metadata-listed size fits the frozen bounds, subject to later byte/decode
verification. Generated inputs total 963,836,666 uncompressed pixel bytes
(~.898 GiB). At the largest metadata-listed dimensions, 124 stage exports total
at most 1,130,701,440 uncompressed pixel bytes (~1.053 GiB). Together they are
~1.951 GiB before PNG/container overhead; this is not a prediction of PNG
compression. Budget **6 GiB free disk** for inputs, stages, manifests, checkpoint
transactions, derived figures and temporary headroom, rechecking before export.
The current filesystem reported 437,180,600,320 free bytes (~407 GiB); availability
must be checked again at execution. Original sources are not charged as new copies.

Pixel-scaled estimates are **112.63 seconds for all warmup/measured MG calls**
and **489.30 seconds for paired metrics**, about **10.03 minutes combined**.
Generation/deterministic replay, loading, freeze validation, checkpoints, plots
and representative replay/export are additional and not measured here. A
**15–30 minute uninterrupted planning allowance** for the full workflow is
proposed, not a measured held-out runtime, confidence interval or completion
guarantee. Slower storage/system load or pauses may exceed it. Memory availability
is an execution-time gate, not certified by this metadata audit. No smaller
matrix, reduced repetitions or new pilot is implied by these estimates.

## Completion criteria, limitations and implementation plan

Successful evaluation means complete, verified evidence—not a favorable quality
result. Require all 194 input keys, 388 unique records, correct 384 paired/4
unpaired status, 970 authoritative samples, 1,164 successful benchmark sequences,
source/generated/configuration identities, required visual evidence and no
unresolved execution/export/guard failures. Preserve intentional infinities and
undefined edge statuses with explicit coverage; investigate unexpected missing
finite scores rather than suppressing them. Publish all intended cases and
failures if completion is blocked. A quality regression is a reported scientific
finding, not permission to exclude a case or change MG.

Held-out data are a one-way final evaluation boundary. Do not use partial
results, clean controls, real images or visual failures to tune MG, select a new
candidate, search seeds, change presets/metrics/repetitions or define a favorable
post-hoc subset. Any later remedial research is a separate study and cannot
restore the already-used documents to an untouched holdout. Continue reporting
the frozen pipeline's original test results honestly.

After protocol approval: (1) implement metadata-only planning and scoped worker
authorization; (2) add synthetic tests for all matrix/count/nonfinite/pairing/
timing/retention/checkpoint/guard/freeze checks; (3) run focused and safe tests
with both existing held-out reader tests still deselected; (4) review exact
prepare/full/resume/integrity commands and resource preflight; (5) obtain explicit
held-out access/execution authorization; (6) run once, then independently verify
and analyze. Append actual outcomes to the joint log only in that later phase.
Do not implement a runner or claim evaluation readiness from this planning doc.

Decisions requiring human approval before implementation/execution: this full
194-input matrix and unchanged timing counts; proposed ≤62-case/≤124-stage-image
selection policy and qualitative rubric; separate analytical strata/nonfinite
handling; resource budget; scoped worker authorization design; and, separately,
permission for the first actual held-out source read and later evaluation run.

Phase 8A changes only this document and ignored audit artifacts. It performs no
restoration, degradation generation, image metric computation, runner execution,
held-out content access, freeze modification, historical-result update or Git
write operation. No regression suite is rerun for a documentation-only task
that explicitly prohibits restoration. Existing Phase 7 test results remain
historical evidence, not new test results.

Final phase verification passed: the metadata-only baseline inventory of
**5,773 pre-existing non-held-out files** remains byte-identical, including
the frozen configuration, earlier documentation, dataset metadata, development
images and historical experiment outputs/manifests. The inventory prunes
`dataset/testing/` before hashing; it does not freshly verify any held-out image.
The guard remained installed throughout the audit, with zero held-out access
attempts. Receipts are ignored under `.pytest_cache/phase8a_*`. Whitespace checks
passed; status shows only this new protocol, and HEAD/local tracking equality
remains unchanged. No joint-log row is appended for an experiment that has not run.
