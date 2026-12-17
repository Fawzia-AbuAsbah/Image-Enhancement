# Controlled Experiment 4 — results and development recommendation

Phase 6C completed on 2026-12-17 on `integration`, HEAD `220359f`.
**Numerical recommendation: Median 3×3 → Gamma 0.5 (MG), for human review.**
The n=15 sensitivity also recommends MG. No pipeline is frozen; human visual
approval remains pending. The user executed the experiment in PowerShell.
This phase verified and analyzed saved evidence without regenerating experimental
restorations, development degradations, quality records or benchmark samples.
Regression tests retain their existing synthetic algorithm/evaluation fixtures.

## Design and integrity

The [approved protocol](experiment_4_protocol.md) fixes M=median 3×3, G=gamma .5,
S=min–max stretching; P1=MGS, P2=MSG, P3=SMG. Baseline, M/G/S singles and
MG/MS/SM/GS/SG pairs distinguish ordering benefits from unnecessary processing.
All operations/parameters, metric definitions and numerical thresholds remain
unchanged. Raw evidence is
`outputs/formal_experiments/experiment_4/full/phase5f_exp4/`; derived evidence is
`outputs/formal_experiments/experiment_4_analysis/phase6c_exp4/` (analysis folder).

All 16 clean development references supply Gaussian/impulse × low-contrast/
horizontal-illumination × moderate/severe inputs: 128 mixed inputs. Generation
was intensity then noise, using the existing presets, master 42 and fixed
source/noise seeds. Moderate parameters are sigma 15/impulse .05 and contrast
.50/shading .40; severe parameters are sigma 30/impulse .10 and contrast
.25/shading .60. These are joint profiles, not independently crossed severities.

| Integrity check | Actual outcome |
|---|---|
| Final state | Complete, no writer lock or unresolved failures |
| Evaluation inventory | **1,536 unique cases: 128 baselines, 384 singles, 640 pairs, 384 triples** |
| Fresh matched timings | **7,040 samples**, five per processed case; **8,448 successful-design sequence calls**, including 1,408 warmups |
| Primitive invocations | 16,896 benchmark stage calls; export work counted separately |
| Transactions | All checksums, exact expected case keys, CSV values/order and intermediate-prefix hash inventory verified |
| Configuration/provenance | Frozen plan/configuration, code identity, environment associations and new-quality/new-timing provenance match |
| Inputs | All 128 mixed PNG byte/pixel contracts verified; all 16 actual reference byte hashes and 64 actual intensity-parent byte hashes match |
| Representative exports | **128 native images**, all stage/final pixel and encoded artifact hashes verified; 31 triple sequences, no unavailable selection categories |
| Isolation | Recorded and current audits contain zero real held-out access attempts |

Each case's intermediate hashes resolve to independently measured same-input
prefix controls. Saved-stage replay verifies the actual pixels; Phase 6C did
not replay filters. All quality records are new to this mixed-input study;
historical Exp1–3 quality/timings were not substituted. `integrity_verification.json`
and `analysis_manifest.json` retain raw hashes and verification/code identities.

## Metrics, pairing and statistical scope

Canonical MSE, PSNR (range 255), uniform 7×7 SSIM, Sobel threshold 50 exact
Edge F1 and one-pixel-tolerant Edge F1 are read from verified records. MSE/PSNR
algebra and processed-minus-matching-baseline differences were checked without
rescoring images. No infinite PSNR or missing primary gate scores blocked this
run. Summaries retain all finite/missing/infinite coverage and edge statuses;
undefined values are not replaced with zero.

The independent unit is the **source document, n=16**. Pooled quality first
averages eight cells within each document, then weights documents equally.
Mean PSNR in dB is not PSNR computed from pooled MSE. Paired differences cover
all three order pairs, every processed candidate versus baseline, and each
triple versus its three stage deletions: **2,944 paired case comparisons**.
Tables include per-cell/per-document results, population SD, ranges, coverage
and win/tie/loss counts. The 128 inputs and timing repetitions are not independent
documents. No significance, population-generalization or statistical-equivalence
claim is made.

## Eligibility for every candidate

Pooled values below weight documents/cells equally. Latency is the median of
case five-call medians within source, then median across sources, in ms.

| Config | MSE ↓ | PSNR dB ↑ | SSIM ↑ | Exact F1 ↑ | Tolerant F1 ↑ | Latency ms ↓ | Baseline gates | Added-stage justification |
|---|---:|---:|---:|---:|---:|---:|---|---|
| Baseline | 6701.56 | 10.2984 | .23349 | .31160 | .37410 | — | Reference | — |
| M | 5669.56 | 11.0297 | .68671 | .68758 | .75442 | 3.735 | Pass | Not applicable |
| G | 3453.21 | 13.3599 | .29967 | .36890 | .43267 | 131.252 | Pass | Not applicable |
| S | 6709.31 | 10.2888 | .23310 | .31139 | .37390 | 129.245 | **Fail pooled gain** | Not applicable |
| MG | 2407.02 | 14.8360 | **.77635** | **.77391** | **.85807** | **135.274** | Pass | Not applicable |
| MS | 5373.89 | 11.4337 | .66644 | .66035 | .72772 | 131.989 | Pass | Not applicable |
| SM | 5676.72 | 11.0210 | .68601 | .68614 | .75297 | 133.332 | Pass | Not applicable |
| GS | 3457.89 | 13.3579 | .29716 | .36588 | .42968 | 259.989 | Pass | Not applicable |
| SG | 3452.54 | 13.3633 | .29908 | .36812 | .43188 | 264.980 | Pass | Not applicable |
| MGS | 2497.48 | 14.9397 | .73537 | .71374 | .79581 | 265.280 | Pass | **Fail** |
| MSG | **2257.78** | **15.1835** | .75790 | .74753 | .82984 | 266.540 | Pass | **Fail** |
| SMG | 2406.21 | 14.8403 | .77599 | .77356 | .85739 | 268.739 | Pass | **Fail** |

“Pass” here is eligibility against baseline, not a final recommendation. S's
pooled SSIM gain is **−.00038695**, below the required +.005. Every candidate
passes the cell harm margins in this run; S fails the separate pooled benefit
requirement. Ten candidates are baseline-eligible, but all triples fail the
additional justification test. `eligibility_candidates.csv`, `eligibility_cells.csv`
and `ablation_cells.csv` expose the literal decisions, including n=15 versions.

MG improves pooled SSIM by **+.54286**, PSNR by **+4.5376 dB**, exact F1 by
**+.46231** and tolerant F1 by **+.48397**, while lowering MSE by **4294.54**.
At case level, MG improves SSIM and both F1 scores in **128/128** inputs;
PSNR/MSE improve in **127/128**. The one PSNR loss is **−.2554 dB**, on
014/Gaussian/low-contrast/moderate (MG_14), despite SSIM gain **+.17816**.
These are paired-case counts, not 128 independent-document success probabilities.

## Per-cell MG results

Each row contains all 16 documents. Full results for every candidate are in
`configuration_summary.csv` and the four family comparison figures.

| Noise / intensity | Joint profile | MSE | PSNR dB | SSIM | ΔSSIM vs baseline | Exact F1 | Tolerant F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Gaussian / low contrast | Moderate | 2060.06 | 15.1911 | .75581 | +.44391 | .88160 | .95994 |
| Gaussian / low contrast | Severe | 3909.91 | 12.3703 | .46338 | +.34212 | .37989 | .47034 |
| Gaussian / illumination | Moderate | 1209.47 | 17.4058 | .82427 | +.46062 | .88400 | .95288 |
| Gaussian / illumination | Severe | 2680.74 | 13.9524 | .57898 | +.37491 | .46464 | .54488 |
| Impulse / low contrast | Moderate | 2002.48 | 15.3091 | .88611 | +.61633 | .90568 | .98862 |
| Impulse / low contrast | Severe | 3748.07 | 12.5541 | .82341 | +.72505 | .79795 | .96324 |
| Impulse / illumination | Moderate | 1143.24 | 17.6469 | .95103 | +.62345 | .94472 | .99362 |
| Impulse / illumination | Severe | 2502.19 | 14.2585 | .92784 | +.75650 | .93282 | .99108 |

MG's per-cell PSNR gains range **+2.8205 to +6.0277 dB**, exact-F1 gains
**+.16066 to +.60899**. All exceed the approved harm floors. Nevertheless,
severe Gaussian/contrast SSIM .46338 and exact F1 .37989 show that large relative
improvement does not imply recovery of clean text or acceptable readability.

## Orders, ablations, simplicity and sensitivity

The approved pooled SSIM gain floor is +.005; every-cell harm floors are
−.010 SSIM, −.020 exact F1 and −.5 dB PSNR. Each triple additionally needs
≥+.005 pooled SSIM over **each** proper deletion, without violating those cell
harm floors against the deletion. Practical margins are unchanged.

| Triple minus MG (remove S) | ΔSSIM | ΔPSNR dB | Δexact F1 | Outcome |
|---|---:|---:|---:|---|
| MGS − MG | −.04098 | +.1037 | −.06017 | Fails added-stage benefit |
| MSG − MG | −.01846 | +.3475 | −.02638 | Fails added-stage benefit |
| SMG − MG | −.000365 | +.0043 | −.000351 | Fails minimum +.005 benefit |

Failure against MG alone is sufficient to reject added-stage justification;
all nine deletion comparisons and all cells remain in the audit tables. MSG
leads mean PSNR/MSE, but this does not authorize changing the prespecified SSIM
priority or ignoring its edge/detail cost. SMG is almost the same quality as
MG while taking about twice its latency. Every primary-order pair has identical
final pixels on **95/128** inputs; these zero effects are retained.

Stretching alone is exactly identical to baseline on **123/128** inputs;
SMG and MG likewise match on **123/128**. Added noise can pin the range at
0/255, making early stretching an identity. This is consistent with the unchanged
min/max implementation and the fixed intensity-then-noise acquisition model,
not a claim that stretching is universally useless. Its excellent Exp1 affine
single-defect result did not establish benefit on these noisy mixed inputs.

Among justified eligible configurations, MG has the highest pooled SSIM.
The simpler-control rule permits losses of at most .005 SSIM, .5 dB PSNR and
.010 exact F1, pooled **and in every cell**. No single control qualifies.
M is about 36 times faster, but its pooled SSIM is **.08964 below MG**, already
outside the .005 margin. G and S are much farther below. Thus fewest-stage
preference cannot replace MG with a single operation. Quality ordering uses
SSIM, PSNR, exact F1, lower fresh latency, then stable ID; no tie changes this
decision. `simplicity_audit.csv` preserves the checks.

The full procedure rerun without only `dev_clean_001` still recommends **MG**:
SSIM **.77812**, PSNR **14.6172 dB**, exact F1 **.78703**, tolerant F1 **.86567**
and fresh protocol latency **135.683 ms**. S remains ineligible, all triples remain unjustified,
and no simplicity substitution becomes permissible. The primary population is
still n=16; the sensitivity is not a replacement study or a held-out estimate.

The recommendation is bounded to these 16 documents, correlated fixed noise
realizations and eight moderate/severe joint cells. Mild, mismatched-severity,
blur and unpaired real cases were not tested here. Median and fixed monotone
gamma commute under the approved assumptions, so MG is a canonical processing
sequence, not proof that M must precede G for better pixels. No automatic
defect classifier or adaptive per-cell parameter policy is inferred. Independent
held-out performance remains for Experiment 5 only after an approved freeze.

## Visual failures and metric disagreements

The analysis inspected all **19 separately retained MG final-case outputs**
using eight contact sheets: matched 256×256 interior and top-left boundary
crops with reference, mixed input, saved MG and fixed-scale absolute error.
The raw MGS stages also expose MG as their second stage. Saved representative
triple detail/boundary panels were copied rather than regenerated. Visual IDs,
source artifacts, coordinates and actual observations are in `visual_index.csv`
and `visual_assessment.csv`; reviewer is Codex, not a blinded human-rater study.

Observed evidence:

- **MG_04, 002/Gaussian/contrast/moderate:** noise reduces but printed words and
  small serif edges become pale/soft. The visible comma-like mark remains
  discernible; complete erasure was not confirmed.
- **MG_01, 001/Gaussian/contrast/severe:** broad manuscript strokes remain very
  faint amid residual texture. The input already strongly obscures the same
  strokes; this is failed clean-reference recovery, not demonstrated new erasure
  of an input-legible character. The saved MGS panel shows subsequent stretching
  also amplifying residual texture.
- **MG_13, 008/impulse/illumination/severe:** substantial impulse suppression;
  Arabic letter forms/dots, visible comma, digits and boundary page number 21
  remain identifiable in the examined crops. Some edges soften.
- **MG_14–18, source 014:** dense illustration hatching and short dotted-line
  segments weaken or disappear; large letters remain. Under severe contrast
  loss the candidate remains especially pale. This is real fine-detail loss,
  but those illustration marks are not certified as erased punctuation.
- **Source 004 severe-contrast examples:** heading/decoration remain recognizable
  but very low contrast; an isolated tiny mark becomes faint. Its semantic role
  is ambiguous, so no definite punctuation-erasure claim is made.
- **Source 014 MGS failure panels:** noise removal can coexist with reduced fine
  hatch detail and large gray-level residuals. Border crops often contain blank
  margins; they cannot establish text preservation elsewhere on a page.

No newly erased **whole previously legible character or punctuation mark was
confirmed in the inspected MG crops**. This does not prove absence over all
128 complete outputs. Human full-page visual review remains pending; if it
identifies the approved erasure veto, recommendation/freeze must be stopped
without changing thresholds or trying untested settings. No OCR accuracy,
readability score, human rating or absence of artifacts is inferred from SSIM.
`visual_review_summary.json` preserves this limited conclusion. The numerical
review remains `human_review_required`, with automatic freeze disabled.

Across processed cases there are **26 SSIM gains with PSNR losses**, and
**21 SSIM gains with exact-edge losses** (overlap is possible). MG accounts
for one of the former and none of the latter. There are 536 cases with tolerant
F1 ≥.90 and a lower exact score; this is a descriptive listing, not a new gate.
The complete table retains differences and selection reasons. MSG's better
pooled PSNR alongside lower SSIM/exact F1 is another direct metric disagreement.

## Actual runtime and resources

All 7,040 samples are fresh matched complete-sequence measurements in the
recorded one-thread environment. Each configuration has 128 cases and 640
samples. `runtime_summary.csv` includes raw mean/population SD, quartiles, MAD
and extrema in addition to the protocol medians above. MG's raw sample mean
is **127.893 ms**, population SD **56.843 ms**, versus protocol median
**135.274 ms**. These describe the workload/page-size mixture, not uncertainty
over independent documents. No sample exceeded the screening rule of ten times
its own case median; no original sample was excluded or replaced. This does
not prove an absence of smaller execution delays or identify a causal source.

| Recorded component | Seconds |
|---|---:|
| Timestamp-based run elapsed, including export | **4166.291974** |
| Resource-recorded execution segment | **4166.580271** (~69.44 minutes) |
| Complete algorithm benchmark phase, including warmups | 1446.687471 |
| Sum of five measured samples per case | 1197.636857 |
| Canonical quality evaluation | 2569.158836 |
| Pixel hashing | 14.376212 |
| Input loading/reference-edge preparation | 11.350240 |
| Atomic checkpoint phase | 14.477796 |
| Representative export | **75.830508** |
| Other unisolated segment overhead | 34.699208 |

Measured samples are a subset of the algorithm phase, not another additive
component. The timestamp/segment difference (~.288 s) reflects different
measurement scopes around finalization. The terminal's **4090.23 s checkpoint**
preceded export and is not full duration. These clocks exclude separately
prepared mixed-input generation and CLI preflight. No sleep/interruption cause
is assumed. Complete phase evidence is in `timing_phases.json`.

Peak working set was **1,290,584,064 bytes (~1.202 GiB)**. The recorded storage
snapshot is 283,463,724 bytes; the finished raw directory has **1,802 files,
283,464,689 bytes (~270.33 MiB)**. Shared prepared inputs are separate, not charged
again as new full-run output. Export used **66 additional sequences / 154
primitive calls**, outside the 8,448/16,896 benchmark counts, with zero additional
quality records or measured timing samples. Phase 6C only creates derived tables,
figures and review annotations; no new restoration/benchmark call occurs.

## Reproduction, tests, preservation and next decision

New modules `experiments/analyze_experiment_4.py` and
`experiments/experiment_4_figures.py` live outside the frozen execution package.
They reuse its approved decision implementation unchanged, expose each gate
and ablation inequality, and check raw hashes after figure generation. Scientific
figures include all-family quality/latency comparisons, paired order and ablation
heatmaps, harm-gate audit, quality/runtime tradeoffs and timing distributions.
Saved-pixel contact sheets support the qualitative review. No FFT or restoration
diagnostic is introduced for this spatial/intensity study.

To reproduce numerical tables/figures, choose a **new nonexistent** output folder:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.analyze_experiment_4 --output outputs/formal_experiments/experiment_4_analysis/phase6c_exp4_reproduction
```

The script verifies raw evidence first and refuses overwrite. Source hashes,
analysis library versions and derived hashes are in the analysis manifest.
Numerical content is deterministic; font/backend/PDF timestamps can affect
rendering bytes. Qualitative annotations are authored after actual inspection,
not automatically regenerated judgments. `development_review.json` records the
unaltered numerical outcome; `visual_review_summary.json` records scope and
human-review limitations, without marking a pipeline frozen.

Validation: **9 new focused analysis tests passed in 1.93 s; 1,057 safe regression
tests passed, 2 deselected, in 138.33 s**. Exclusions remain exactly
`tests/test_dataset.py::test_images_and_duplicates` and
`tests/test_dataset.py::test_manifest`. Tests exercise document weighting,
pair alignment, exact agreement with frozen gates/ablations at n=16/n=15,
indeterminate nonfinite gates, simplicity, equal outputs, disagreement handling,
timing retention and output confinement. Existing tests/criteria were not edited.
Ignored `.pytest_cache/phase6c_*` files retain hashes, verification, test/guard
receipts and review audit. All prior joint-log bytes are preserved with one
appended FORMAL_EXP4 row.

Final numerical reproduction check matched **all 30 generated numerical tables**,
the unaltered decision/timing records, **1,802 raw-file hashes** and **111 derived
hashes**. The analysis tree has **112 files: 33 CSVs, 5 JSONs, 17 PDFs and 57 PNGs**,
about 43.83 MiB. Qualitative review annotations are included in that inventory.
The preservation audit confirms all **5,649 other pre-existing files unchanged**;
the joint log is the sole allowed existing-file change and retains its exact
previous byte prefix. `git diff --check` passed; HEAD/branch remain unchanged.

Changed/created files: the two new analysis modules; new
`tests/test_experiment_4_analysis.py`; this `docs/experiment_4_results.md`;
appended `docs/joint_experiment_log.csv`; and the separate Phase 6C analysis tree
inventoried by its manifest. The user-generated raw full-run directory remains
unchanged and is separately untracked at this phase's start.

Recommended manual commit groups: (1) user-completed raw full-run evidence;
(2) new analysis/figure modules and focused tests; (3) derived analysis, this
report and appended log. No staging, commit, push, merge or branch change was
performed. No held-out image contents or Experiment 5 were accessed/executed.

**Next decision:** review MG's saved full-page/crop evidence and the reported
severe-Gaussian/fine-detail limitations, then explicitly approve or reject a
future pipeline freeze. MG is the quantitatively justified candidate, not a
frozen or held-out-validated system. Stop here for human approval.
