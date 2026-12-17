# Experiment 5 — final held-out results

Phase 8D, 2026-12-17, `integration` at `75db9f1`. Frozen pipeline remains
**Median 3×3 → Gamma 0.5 (MG)**, chosen and approved using development evidence
only. **MG generalizes usefully to the tested mixed-noise/intensity conditions,
but does not reliably improve isolated degradations or already clean documents.**
No source/input images were reopened, no parameters changed and no numerical
processing, scoring, generation or benchmarking was repeated during analysis.

## Evidence, recovery and methodology

Raw run: `outputs/formal_experiments/experiment_5/full/phase8c_exp5/`.
Derived analysis: `outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/`
(analysis directory below). The [approved protocol](experiment_5_protocol.md),
[freeze record](final_pipeline_selection.md) and [recovery incident](experiment_5_recovery.md)
remain unchanged.

| Verified inventory | Count |
|---|---:|
| Inputs | 194: 120 single, 64 mixed, eight clean, two unpaired real |
| Records/checkpoints | 388: 194 baseline + 194 MG |
| Paired numerical inputs/records | 192 / 384 |
| Unpaired records | Four, with unavailable full-reference metrics |
| Original measured samples / benchmark attempts | 970 / 194 |
| Original successful-design sequence / primitive calls | 1,164 / 2,328 |
| Existing representatives / native stage PNGs | 61 / 122 |
| Verified exported artifacts | 305 |
| Reconciled historical failures / unresolved failures | Two / zero |

The initial run committed 124 cases before Windows denied replacement of the
progress manifest. Resume preserved them and completed 264 more. A bookkeeping
defect skipped resolution of the already committed failure case, so the export
failure gate rejected completion despite successful exports. Approved recovery
preserved the failed manifest byte-for-byte and all original failure objects,
then appended an explicit resolution ledger. It did not recompute results.

The authority is **`recovery/integrity_receipt.json`**, method
`metadata_only_recovery_not_ordinary_verification`, not the ordinary verifier.
The analysis verifies its digest/publication link, original snapshot/identity,
unchanged preservation inventory and original failures, all checkpoint checksums
and identities, CSV values/order and frozen numerical provenance. Export byte
hashes still match the sealed recovery inventory, so its recorded native pixel
checks remain applicable. It does not claim fresh source/input pixel checks.

Later analysis/documentation commits may have a different HEAD: the new analysis
validator records that separately and still requires identical original hashed
numerical code, metadata, frozen settings and dependency provenance. It neither
rewrites the execution HEAD nor regenerates authorization or permits source reads.

The canonical stored metrics are MSE, PSNR with range 255, uniform 7×7 SSIM,
Sobel threshold-50 exact F1 and one-pixel-tolerant F1. No definitions changed.
The independent unit for paired analysis is **eight source documents**. Average
conditions within each document first, then weight documents equally. Population
SD/ranges describe document variability; no significance or equivalence claim is
made. Case-level counts use available comparisons, with unavailable/perfect cases
explicitly retained. The 192 variants and 970 repetitions are not independent
documents. There is no grand quality average across the four analytical strata.

Full baseline/restored/delta values for every metric and source/condition are in
`paired_cases.csv` and `document_cell_quality.csv`; grouped document, cell, family,
severity, noise and intensity tables retain finite/nonfinite coverage, SD,
quartiles, ranges, case counts/percentages and document-level change directions.

## Equal-document aggregate quality

Positive deltas help except MSE, where negative helps. Means below are finite
means with explicit infinity handling for clean controls; PSNR is mean dB, not
PSNR computed from pooled MSE.

| Stratum | Metric | Baseline | MG | MG − baseline | Improved / worsened inputs |
|---|---|---:|---:|---:|---|
| Singles, 120 | MSE | 1826.842 | 1205.637 | −621.206 | 59 / 61 |
| | PSNR dB | 19.6885 | 18.4641 | −1.2244 | 59 / 61 |
| | SSIM | .76337 | .87920 | +.11584 | 63 / 57 |
| | Exact F1 | .79752 | .82783 | +.03031 | 43 / 77 |
| | Tolerant F1 | .86923 | .93201 | +.06278 | 49 / 71 |
| Mixed, 64 | MSE | 5846.708 | 2139.074 | −3707.634 | 63 / 1 |
| | PSNR dB | 10.9672 | 15.3262 | +4.3590 | 63 / 1 |
| | SSIM | .27347 | .74942 | +.47594 | 64 / 0 |
| | Exact F1 | .45901 | .73084 | +.27183 | 60 / 4 |
| | Tolerant F1 | .54699 | .85411 | +.30713 | 63 / 1 |
| Clean, 8 | MSE | 0 | 589.017 | +589.017 | 0 / 8 |
| | PSNR dB | +∞ on all 8 | 21.3270 | −∞ on all 8 | 0 / 8 |
| | SSIM | 1 | .94537 | −.05463 | 0 / 8 |
| | Exact F1 | 1 | .90088 | −.09912 | 0 / 8 |
| | Tolerant F1 | 1 | .97172 | −.02828 | 0 / 8 |

For singles, improvements are 49.17% MSE/PSNR, 52.50% SSIM, 35.83% exact F1
and 40.83% tolerant F1. For mixed cases they are respectively 98.44%, 100%,
93.75% and 98.44%. No finite ties occur in these five case comparisons.
All clean controls deteriorate. Thus an improving aggregate does not imply most
individual inputs improve on every metric. Single-degradation mean MSE improves
while mean PSNR falls because averaging a nonlinear dB metric is different from
averaging squared error.

Document variability is substantial. Single-restoration document-mean SSIM is
.87920 ± .03842 (population SD), range .82979–.93112; all eight source means
improve SSIM, but only four improve PSNR and five improve exact F1. Mixed SSIM
is .74942 ± .03412, range .70501–.79514; all eight document means improve all
five metrics. Mixed source-mean SSIM gains range +.36109 to +.60774. These
eight-document results are stronger than a claim based on treating 64 variants
as 64 independent subjects, but still do not establish broad population accuracy.

## Single-degradation families and severity

| Family, 24 inputs each | PSNR B → MG (dB) | SSIM B → MG | Exact F1 B → MG | SSIM gains |
|---|---|---|---|---|
| Gaussian noise | 27.5521 → 20.5467 | .60034 → .86404 | .64485 → .85991 | 23/24 |
| Salt-and-pepper | 17.9715 → 21.0089 | .51665 → .94199 | .72768 → .89706 | 24/24 |
| Low contrast | 14.4779 → 15.5715 | .87723 → .82737 | .86459 → .75268 | 4/24 |
| Uneven illumination | 14.5853 → 18.1284 | .94118 → .92866 | .96742 → .88595 | 10/24 |
| Gaussian blur | 23.8554 → 17.0649 | .88143 → .83395 | .78308 → .74353 | 2/24 |

| Family | Joint/single level | Baseline SSIM | MG SSIM | ΔSSIM | Gains / 8 |
|---|---|---:|---:|---:|---:|
| Gaussian noise | Mild | .88212 | .93421 | +.05209 | 7 |
| | Moderate | .55974 | .88400 | +.32427 | 8 |
| | Severe | .35917 | .77391 | +.41474 | 8 |
| Salt-and-pepper | Mild | .82970 | .94501 | +.11531 | 8 |
| | Moderate | .44737 | .94286 | +.49549 | 8 |
| | Severe | .27287 | .93808 | +.66522 | 8 |
| Low contrast | Mild | .97714 | .90173 | −.07541 | 0 |
| | Moderate | .90088 | .83554 | −.06534 | 0 |
| | Severe | .75366 | .74485 | −.00881 | 4 |
| Uneven illumination | Mild | .98922 | .94193 | −.04729 | 0 |
| | Moderate | .95235 | .93212 | −.02022 | 3 |
| | Severe | .88198 | .91192 | +.02995 | 7 |
| Gaussian blur | Mild | .97412 | .91207 | −.06204 | 0 |
| | Moderate | .90829 | .85015 | −.05815 | 0 |
| | Severe | .76189 | .73963 | −.02226 | 2 |

Impulse noise is the clearest single-defect success by SSIM. Gaussian-noise SSIM
also improves strongly, but PSNR worsens in 22/24 inputs: luminance/stroke changes
can cost pixel fidelity despite smoother structure. Low contrast and illumination
have **exact and tolerant F1 deterioration in all 24 cases each**, despite mean
PSNR gains. Blur has MSE/PSNR deterioration in all 24 cases; Median plus a global
tone curve is not a deconvolution method. Blur was not part of the Experiment 4
selection matrix, and this held-out stress test exposes that limitation.

## Mixed degradations and development comparison

| Mixed profile | Level | Baseline SSIM | MG SSIM | ΔSSIM |
|---|---|---:|---:|---:|
| Gaussian + low contrast | Moderate | .36730 | .72170 | +.35440 |
| | Severe | .14464 | .43997 | +.29533 |
| Gaussian + illumination | Moderate | .43065 | .82054 | +.38988 |
| | Severe | .25232 | .60160 | +.34928 |
| Impulse + low contrast | Moderate | .30323 | .83431 | +.53108 |
| | Severe | .11529 | .74215 | +.62686 |
| Impulse + illumination | Moderate | .36729 | .92981 | +.56252 |
| | Severe | .20709 | .90526 | +.69817 |

The strongest mixed family by restored SSIM is impulse+illumination (.91754);
the weakest is Gaussian+low-contrast (.58083), especially its severe cell
(.43997). All 64 mixed SSIM values improve, but relative gain does not certify
readable text. The single mixed PSNR loss is source 007/Gaussian+contrast/moderate,
−.70106 dB despite +.31182 SSIM. Four mixed exact-edge losses remain, including
007/impulse+contrast/severe: Δexact F1 −.24766 and Δtolerant F1 −.15772 despite
ΔSSIM +.59817. All exceptions remain in `paired_cases.csv` and
`metric_disagreements.csv`; 48 paired cases have an SSIM gain with a PSNR or
exact-edge loss (overlapping categories are not double-counted in that listing).

Only the identical **eight mixed profiles** are compared with Experiment 4:
same moderate/severe presets, intensity-before-noise order, deterministic seed
derivation and canonical scoring. Distinct source cohorts have distinct fields,
content, resolutions and baseline difficulty; these are not paired documents.
Singles/blur/clean controls are not mislabeled as a matching development matrix.

| Mixed-cohort mean | Development n=16 | Held-out n=8 | Held-out − development |
|---|---:|---:|---:|
| Restored MSE | 2407.018 | 2139.074 | −267.944 |
| Restored PSNR dB | 14.8360 | 15.3262 | +.4902 |
| Restored SSIM | .77635 | .74942 | −.02694 |
| Restored exact F1 | .77391 | .73084 | −.04307 |
| Restored tolerant F1 | .85807 | .85411 | −.00396 |
| SSIM gain over own baseline | +.54286 | +.47594 | −.06692 |
| PSNR gain over own baseline | +4.5376 | +4.3590 | −.1786 |

Held-out baselines already have higher SSIM (.27347 vs .23349) and PSNR
(10.9672 vs 10.2984 dB). Higher restored PSNR therefore does not mean uniformly
better generalization; SSIM and exact edges are lower, and improvement over
baseline is smaller. The qualitative pattern—strong impulse suppression and
weaker severe Gaussian/contrast restoration—persists. No alternative pipeline
was evaluated for reselection and no inferential generalization claim is made.

## Clean controls and document effects

Each clean baseline is identical to its reference: MSE=0, SSIM=1 and PSNR=+∞.
All eight MG outputs change pixels and have finite PSNR. Their PSNR deltas are
−∞, not capped finite losses; `stratum_quality.csv` reports eight negative-infinite
case deltas/eight deteriorated documents and zero finite document PSNR deltas.
Both-infinite differences would be unavailable with a separate perfect-to-perfect
status; no such control is silently converted to zero. Edge-empty conventions
remain canonical, although these controls have nonempty reference edges.

| Clean source | MG SSIM | MG PSNR dB | MG exact F1 | Single ΔSSIM/source mean | Mixed ΔSSIM/source mean |
|---|---:|---:|---:|---:|---:|
| 001 | .92198 | 17.9705 | .91221 | +.08085 | +.39641 |
| 002 | .97292 | 24.1269 | .96836 | +.12711 | +.47270 |
| 003 | .97554 | 23.6267 | .97055 | +.13313 | +.48592 |
| 004 | .96987 | 23.8778 | .80150 | +.17120 | +.60774 |
| 005 | .93416 | 19.7506 | .95296 | +.06636 | +.36109 |
| 006 | .97723 | 23.7407 | .94443 | +.16656 | +.58003 |
| 007 | .90261 | 16.7887 | .85298 | +.09769 | +.46628 |
| 008 | .90865 | 20.7339 | .80403 | +.08379 | +.43736 |

Source 007 has the largest clean SSIM loss (−.09739), while 004 has the largest
exact-edge loss (−.19850); these are different failure definitions. Clean mean
SSIM is .94537 ± .02986, range .90261–.97723. This is direct evidence of
unnecessary processing damage, not evidence for automatically adding a classifier
or changing the fixed evaluation policy. No held-out result changes the freeze.

## Original runtime, interruption and recovery

All **970 original samples** are retained in the analysis. Whole-workload raw
mean is **115.3013 ms**, population SD **74.8240 ms**, median **86.3041 ms**,
range **7.9500–412.3100 ms**. These reflect a page-size/workload mixture, not
independent-document uncertainty. Per-case rows preserve each of five samples;
document/family/cell summaries expose heterogeneity rather than discarding it.

| Stratum | Calls measured | Protocol latency ms | Raw sample mean ms | Raw sample SD ms |
|---|---:|---:|---:|---:|
| Singles | 600 | 122.6602 | 118.0505 | 76.2780 |
| Mixed | 320 | 121.9690 | 113.1790 | 72.6468 |
| Clean | 40 | 118.4746 | 108.3883 | 67.8738 |
| Real | 10 | 34.2783 | 45.9196 | 32.4926 |

Protocol latency is the median across source medians of case five-call medians.
Real source medians are **8.3243 ms** and **60.2323 ms**; their per-case means
are 28.0919 and 63.7474 ms. The first real source has a **103.936 ms third sample**,
12.486× its case median. It is the one descriptive >10× screening flag and was
**retained**. The observations do not establish the cause of its delay.

Workload-level `protocol_latency_ms` also appears in the machine table; it gives
each of ten source IDs equal weight, unlike the 970-call workload median. Use
the separate stratum estimates above for their intended populations. Larger
native pages generally take longer in the scatter plot, but source content,
runtime scheduling and acquisition are not independently isolated causes.

| Recorded timing scope | Seconds |
|---|---:|
| Sum of 970 measured calls | 111.842290 |
| Algorithm phase, including warmups/statistical overhead | 135.324072 |
| Canonical metric phase | 585.400669 |
| Input loading | 37.520864 |
| Checkpoint writes | 3.743399 |
| Existing representative export | 93.942518 |
| Resource-recorded numerical/export segments | 885.518363 (14.759 min) |
| Monotonic execution segments | 885.128709 |
| Timestamp-active segments | 882.877475 |
| Between-segment wall gap | 211.702903 |
| First numerical segment start → last segment end | 1094.580378 (18.243 min) |
| Initial preparation / resumed preparation | 146.852734 / 45.676207 |

Measured calls are a subset of the algorithm phase, not an additive phase.
Initial preparation precedes the numerical span; resumed preparation occurs
inside its between-segment gap and must not be added twice. The clocks cover
different boundaries. Remaining setup/hash/Python/I/O overhead is not fully
isolated, and the gap is not attributed to a specific sleep or scheduling cause.
Exact command-launch-to-all-recovery-complete duration was not instrumented.
Metadata recovery is separate from all original numerical timings; its duration
was not measured as an experiment benchmark. Peak original working set was
1,383,567,360 bytes (~1.289 GiB), not analysis-memory consumption.

## Targeted visual assessment and unpaired documents

Only existing verified exports were viewed. The assessment covers **11 selected
cases / 15 saved sheets**, using common-scale input/Median/Gamma panels and clean
reference panels where genuine. Interior crop coordinates and exact raw paths
are in `visual_index.csv`; page previews are reduced displays, not scored images.
`visual_assessment.csv` records actual assistant observations and explicitly
pending human approval. It is not a blinded human rating, OCR evaluation,
exhaustive character transcription or a claim about every pixel in 61 cases.

Existing-sheet overview figures: [Arabic manuscript V60](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/figures/visual_V60.png)
and [newspaper V61](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/figures/visual_V61.png).
[The visual index](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/visual_index.csv)
links every retained page, matched detail/boundary crop and native M/G output.

| Visual ID | Existing evidence | Observation |
|---|---|---|
| V17, V23 | Source 004 severe impulse+illumination / impulse alone | Strong impulse removal. Inspected “1867” and dash remain readable; thin rules soften or segment. Brightened background does not prove spatial illumination correction. |
| V26 | Source 005 severe Gaussian+contrast | Input is already noisy/weak; Median reduces grain, but Gamma adds conspicuous fading to numbers and table rules. Clean-reference recovery remains incomplete. |
| V33 | Source 005 mild Gaussian | Digits already legible in input remain recognizable, but smoothing and brighter gray ink illustrate unnecessary processing. |
| V06 | Source 003 severe blur | “instructions”/“transcript request” text is already blurred in input; MG does not recover sharp characters and Gamma lightens it further. |
| V49 | Source 007 mild blur | Portrait detail is already softened; MG adds smoothing/fading. Page headings remain recognizable. Portrait crops cannot certify small punctuation elsewhere. |
| V46 | Source 007 clean control | Additional portrait texture/contrast loss without a degradation to remove; page headings remain recognizable. |
| V09 | Source 004 clean control | Original thin rules acquire gaps/segmentation after Median and become pale after Gamma. Digits/dash remain identifiable despite a large exact-edge loss. |
| V56 | Source 008 clean control | Inspected words and visible commas remain identifiable; stroke/paper detail is smoothed and contrast weakened. Numerical deterioration does not automatically mean complete glyph erasure. |
| V60 | Real 001 Arabic-script manuscript | Many letter forms/dots remain identifiable, but weak strokes/marks soften and fade. Background brightens; stains and unevenness remain. Arabic-dot survival is not certified exhaustively. |
| V61 | Real 002 newspaper | Large headings/advertisements remain identifiable. Right-column small type becomes blob-like after Median and further faded after Gamma: additional readability/detail damage beyond pre-existing gray background. |

Both real documents are **unpaired**. All MSE/PSNR/SSIM/edge-preservation fields
remain unavailable; there is no genuine aligned clean reference. Input-to-output
observations cannot establish recovery of unknown original content. In particular,
an improvement in background appearance is not a demonstrated improvement in
Arabic transcription or newspaper reading accuracy.

Human review is still required for Arabic dots/diacritics, newspaper fine type,
potential loss of previously legible marks, clean-rule damage and the remaining
unreviewed representatives. The newspaper crop clearly warrants close reading;
no exact inventory of newly erased whole characters/punctuation is certified.
Preserve uncertainty rather than inventing transcriptions. These findings are
final evaluation evidence, not permission to retune or reselect MG.

PSNR penalizes pixel error; SSIM summarizes local appearance/structure; edge F1
measures geometric overlap. Large background areas can improve while a small
meaningful mark fades, merges or breaks. Tolerant edges can remain high while
exact edges or readability suffer. The observed metric disagreements and clean
control losses demonstrate why numerical similarity is not a reading guarantee.

## Derived evidence, reproduction and tests

New modules: `experiments/analyze_experiment_5.py` and
`experiments/experiment_5_figures.py`. They generate 17 numerical/index tables,
before/after and severity plots, paired-change distributions, matched development/
held-out comparisons, runtime analysis and clean-control damage plots. Ten
selected existing visual sheets supply additional PNG/PDF illustrations; source
limited rasters are not presented as newly reconstructed native detail. Scientific
plots use 300 dpi PNG and vector PDF; SD bars are descriptive, not confidence
intervals. Captions and complete artifact/code/hash inventories are retained.

All **17 numerical/index CSV tables reproduced byte-for-byte** from the same
saved evidence. For a fresh numerical/figure reproduction, use a new directory:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.analyze_experiment_5 --output outputs/formal_experiments/experiment_5_analysis/phase8d_exp5_reproduction
```

Existing output directories are refused. Narrative visual observations are
authored after direct inspection and retained separately; they are not automatic
judgments reproduced by this command. Figure byte hashes can depend on PDF
timestamps/backend/fonts; numeric table contents are deterministic. The final
analysis distinguishes the immutable execution HEAD from later analysis HEADs
without relaxing numerical-code or environment identity checks.

Focused analysis tests: **16 passed in 2.47 s**. They cover equal-document
weighting, nonfinite clean PSNR/directions, coverage denominators, pairing and
unpaired rejection, matched matrices, all timing repetitions/outlier retention,
clock scopes and legitimate analysis-commit versus numerical-code drift.
Compatible regression: **28 passed, 10 numerical-path cases deselected in 9.78 s**
(12 recovery tests and 16 metadata-only freeze tests). Both actual held-out reader
exclusions remain in the harness. The full numerical regression suite was not
rerun because it executes restoration/scoring fixtures forbidden by Phase 8D;
the historical 1,121-pass result is not represented as new verification.

No new held-out source/input content access, scoring, timing or restoration
occurred. Human visual approval is pending. Final preservation passed:
**6,704 of 6,705 protected pre-existing files are byte-identical**; the sole
authorized existing-file change is one appended FORMAL_EXP5 log row, with its
entire previous byte prefix unchanged. The frozen pipeline and all historical
results, including the recovered manifest/snapshot/ledger/receipt, remain unchanged.

The final analysis has **62 files: 20 CSVs, four JSONs, 19 PNGs and 19 PDFs**,
8,622,583 bytes (~8.22 MiB). All 61 listed derived-file hashes and both analysis
source hashes were checked against the final manifest. New project files are
the two analysis modules, `tests/test_experiment_5_analysis.py`, this report and
the separate derived directory. Only `docs/joint_experiment_log.csv` is modified
among existing project files. Earlier recovery files/run outputs were already
untracked at phase start and were not edited. Draft analysis renders and audit/
reproduction receipts are ignored under `.pytest_cache/phase8d_*`.
`git diff --check` and new-file whitespace checks passed; HEAD/branch are unchanged.

## Recommended manual commit groups

These commands are recommendations only and were not executed. Review each group
before committing; the run evidence was already untracked at phase start.

```powershell
# a. Recovery utility and tests
git add -- experiments/recover_experiment_5.py tests/test_experiment_5_recovery.py
git commit -m "Add auditable metadata-only Experiment 5 recovery"

# b. Original run evidence and recovery documentation
git add -- outputs/formal_experiments/experiment_5/full/phase8c_exp5 outputs/formal_experiments/experiment_5/inputs/phase8c_exp5/generation_manifest.json docs/experiment_5_recovery.md
git commit -m "Preserve original Experiment 5 evidence and verified recovery"

# c. Analysis implementation and tests
git add -- experiments/analyze_experiment_5.py experiments/experiment_5_figures.py tests/test_experiment_5_analysis.py
git commit -m "Analyze frozen MG held-out results without reprocessing"

# d. Derived results, documentation and append-only log
git add -- outputs/formal_experiments/experiment_5_analysis/phase8d_exp5 docs/experiment_5_results.md docs/joint_experiment_log.csv
git commit -m "Document held-out findings, failures and visual-review limits"
```

Do not broad-add the inputs directory or ignored audit drafts/authorization.
All 184 prepared input PNGs remain preserved on disk; their separate archive/Git
policy is not changed here. Existing source images and other experiment outputs
need no restaging. No dashboard integration or further experiment is started.
