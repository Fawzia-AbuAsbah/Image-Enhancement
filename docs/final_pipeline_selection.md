# Final fixed pipeline selection and freeze — Phase 7

Date: 2026-12-17. Status: **FROZEN following explicit human approval**.
Pipeline: **MG = Median 3×3 → Gamma 0.5**, in that exact order.
Version: `docurestore.fixed.MG.v1`, configuration version `1.0.0`.

## Repository and approval provenance

Preflight: clean `integration`, HEAD
`23c139c9ecc379786fea2ce40206925154c27e7e`, nine commits ahead of the local
`origin/integration` tracking ref. No fetch was performed; this is local tracking
state, not an independently refreshed remote observation. No branch or history
change was made during the freeze.

The user explicitly approved MG as the best overall fixed restoration pipeline
among the configurations evaluated in Controlled Experiment 4. The user accepted:

- Text fading in severe Gaussian noise with low contrast.
- Fine-stroke and illustration-detail loss after median filtering.
- Residual uneven illumination.
- Degradation-specific advantages of alternative methods.
- No guarantee of universally improved readability.

The approval explicitly accepts the visual trade-off for this academic
fixed-pipeline evaluation, without claiming universal optimality or lossless
restoration. This resolves the human decision pending in
[Phase 6D](experiment_4_visual_review.md); that earlier review and its observations
remain unchanged. Acceptance does not deny or repair the documented visual costs.
No confirmed whole previously legible character/punctuation erasure was identified
in the reviewed regions; there is no whole-dataset guarantee of preservation.

This approval authorizes the freeze only. Experiment 5 remains unstarted and
requires human review and manual commits before proceeding. Held-out contents
played no part in implementation, selection, verification or this approval.

## Frozen artifact and execution

- Configuration: [`configs/final_pipeline_v1.json`](../configs/final_pipeline_v1.json).
- SHA-256: `80749f0500e1ede84708968ea6b5490f57c8a29ad735e87b7b6c1d675c17cc45`.
- Checksum sidecar: `configs/final_pipeline_v1.json.sha256`.
- Entry point: `app_services.frozen_pipeline.run_frozen(image)`.

The configuration is canonical UTF-8 JSON with sorted keys, two-space indentation,
ASCII escaping, LF line endings and one final newline. Preserve these bytes;
reformatting or parameter changes are rejected. The loader pins the whole-file
digest and returns a fresh configuration copy. The dispatcher accepts no
parameter overrides. Any future approved change needs a separately reviewed
version and identity; do not silently update the v1 digest to accept drift.
`configs/.gitattributes` enforces LF for the configuration and checksum across
Git checkouts, including Windows, so automatic CRLF conversion cannot change
the frozen configuration identity.

| Order | Registry ID | Parameters | Existing implementation | Boundary |
|---|---|---|---|---|
| 1 | `median` | `kernel_size=3` | `spatial_filters.median_filter` | OpenCV medianBlur replicate |
| 2 | `gamma` | `gamma=0.5` | `src.intensity.gamma_correction` | Pointwise; not applicable |

The entry point reuses `app_services.pipeline.REGISTRY`, `Stage` and `run`; it
contains no new restoration mathematics. It returns the existing production
`Result`, with output at `.final`. Gamma retains float64 normalization/power,
`np.rint`, clipping and uint8 conversion. No contrast stretch, adaptive branch,
resizing, normalization, classifier, decoding or automatic color conversion is
introduced. The order is fixed even where monotone gamma and median can commute.

Input is a nonempty 2D NumPy uint8 grayscale array (0–255); read-only and
noncontiguous arrays are accepted. The existing production limits remain
10,000,000 pixels and 16,384 pixels per side. Output preserves dimensions/dtype,
is an independent C-contiguous read-only array, and input is unchanged. Oversize
or invalid input is rejected, not silently resized or converted. No future
held-out input-size compatibility claim is made by this development-only freeze.

Before dispatch, the loader checks nine recorded implementation-file hashes,
canonical registry function identities/availability/boundaries, Python 3.12.10,
NumPy 2.5.5, opencv-python 5.1.0.95 and Pillow 13.0.0. Additional analysis/testing
package versions are recorded, not imposed as new numerical requirements.
Missing/mismatched source or enforced dependencies fail closed. These checks
add deployment overhead and are outside the historical algorithm-only timing.
The loader does not change global thread settings; the original matched timing
provenance records OpenCV threads=1.

The configuration records the parent HEAD, Experiment 4 matrix/counts, source
configuration SHA-256, and hashes of raw numerical/timing tables, manifests,
environment, stage inventory, selection/ablation/sensitivity tables, protocol,
visual review and relevant execution code. These are development evidence
identities, not new measurements or held-out hashes. Historical evidence files
are not rewritten to mark the freeze; the new approval record and appended log
entry establish the later decision.

## Quantitative basis and all evaluated alternatives

The [Experiment 4 results](experiment_4_results.md) verify 1,536 records:
128 baselines and 1,408 processed cases, with 7,040 measured timing samples and
8,448 warmup/measured sequence calls. The independent unit is 16 development
documents, equally weighted after averaging eight cells within document.
There was no new experiment execution in Phase 7.

| Config | MSE ↓ | PSNR dB ↑ | SSIM ↑ | Exact F1 ↑ | Tolerant F1 ↑ | Latency ms ↓ | Baseline eligible | Added-stage justification |
|---|---:|---:|---:|---:|---:|---:|---|---|
| Baseline | 6701.56 | 10.2984 | .23349 | .31160 | .37410 | — | Reference | — |
| M | 5669.56 | 11.0297 | .68671 | .68758 | .75442 | 3.735 | Yes | N/A |
| G | 3453.21 | 13.3599 | .29967 | .36890 | .43267 | 131.252 | Yes | N/A |
| S | 6709.31 | 10.2888 | .23310 | .31139 | .37390 | 129.245 | No | N/A |
| **MG** | **2407.02** | **14.8360** | **.77635** | **.77391** | **.85807** | **135.274** | **Yes** | N/A |
| MS | 5373.89 | 11.4337 | .66644 | .66035 | .72772 | 131.989 | Yes | N/A |
| SM | 5676.72 | 11.0210 | .68601 | .68614 | .75297 | 133.332 | Yes | N/A |
| GS | 3457.89 | 13.3579 | .29716 | .36588 | .42968 | 259.989 | Yes | N/A |
| SG | 3452.54 | 13.3633 | .29908 | .36812 | .43188 | 264.980 | Yes | N/A |
| MGS | 2497.48 | 14.9397 | .73537 | .71374 | .79581 | 265.280 | Yes | Fails |
| MSG | **2257.78** | **15.1835** | .75790 | .74753 | .82984 | 266.540 | Yes | Fails |
| SMG | 2406.21 | 14.8403 | .77599 | .77356 | .85739 | 268.739 | Yes | Fails |

Latency is median across documents of each document's median case latency,
where each case uses five fresh algorithm-only measurements after one warmup.
It excludes loading, metrics, export and freeze identity validation. It is not
total execution time. Mean PSNR is the mean of dB values, not PSNR of pooled MSE.

MG improves pooled SSIM by .54286, PSNR by 4.5376 dB, exact F1 by .46231 and
tolerant F1 by .48397, while lowering MSE by 4294.54. SSIM and both F1 scores
improve in 128/128 cases; PSNR improves in 127/128. The exception is source 014,
Gaussian/low-contrast/moderate (−.2554 dB), despite SSIM improvement. These are
descriptive development observations, not independent success probabilities.

### Approved rules applied without change

1. Require complete integrity/coverage and no unresolved execution failures;
   retain finite paired primary scores for all 16 documents in every cell.
2. Require pooled SSIM gain ≥.005 over baseline; every cell must have mean
   SSIM gain ≥−.010, exact-F1 gain ≥−.020 and PSNR gain ≥−.5 dB.
3. Rank eligible candidates by equal-document SSIM, then PSNR, exact F1, lower
   fresh protocol latency and stable ID. Each triple additionally needs ≥.005
   pooled SSIM improvement over **each** proper two-stage deletion, with the
   same cell harm floors against those deletions.
4. Prefer fewer stages only if an eligible simpler control loses no more than
   .005 SSIM, .5 dB PSNR and .010 exact F1, pooled **and in every cell**; then
   apply the approved quality/latency/ID tie breakers. No single control passes.
5. Report n=15 sensitivity and visual failures; unresolved trade-offs mean no
   robust global choice. A visual veto cannot introduce untested parameters.
6. Freeze only after separate human acceptance, now explicitly supplied.

These margins are practical engineering tolerances, not statistical-equivalence
claims. No thresholds, metric definitions, repetitions or quality priorities
were changed after observing results. S fails pooled gain; all candidates pass
the cell harm floors in the recorded study.

MG has the highest eligible pooled SSIM. M is about 36× faster but loses .08964
pooled SSIM, exceeding the simplicity tolerance. Other pairs have lower pooled
SSIM and provide no approved simpler replacement. Three-stage SSIM changes
relative to deleting S (MG) are −.04098 (MGS), −.01846 (MSG) and −.000365 (SMG):
all fail the required positive .005 gain. MSG's better PSNR/MSE does not override
the prescribed SSIM priority and its lower edge scores. SMG matches MG pixels
on 123/128 inputs while taking roughly twice the latency. Extra stages therefore
lack the approved justification.

### n=15 sensitivity

The exact recorded procedure excludes only `dev_clean_001`, repeats document/cell
summaries and the same gates, ranking, triple and simplicity rules, and retains
n=16 as primary. It still selects **MG**: SSIM .7781173274, PSNR 14.6171720220 dB,
exact F1 .7870314508, tolerant F1 .86566769 and latency 135.6832 ms. S remains
ineligible, all triples remain unjustified and no simpler substitution qualifies.

## Visual findings and scope of the accepted compromise

The existing native-stage review distinguishes pre-existing low contrast/noise
from additional M smoothing and G fading. MG_01 and MG_15 show significant
additional fading; MG_04, MG_14 and MG_19 have weaker ink contrast; source 014
loses fine illustration structure. MG_13 strongly removes impulses while
retaining inspected Arabic dots, comma and digits. Some illumination gradients
remain. Original native filenames, crop coordinates and review limitations are
in the unchanged [visual-review document](experiment_4_visual_review.md).

Severe Gaussian/low-contrast MG cell SSIM .46338 and exact F1 .37989 show that
large baseline improvements do not imply clean recovery or reliable readability.
Existing M/SM and MGS outputs can have darker lettering, but do not establish
better overall quality under the approved rules. For moderate impulse/contrast,
M has higher SSIM (.90098 vs .88611) and exact F1 (.93743 vs .90568); MG improves
PSNR. A fixed global compromise is therefore different from a per-cell optimum.

SSIM/PSNR summarize image similarity/error, including large paper areas; neither
recognizes words or punctuation. Edge metrics do not certify correct character
identity. There is no OCR accuracy measurement, blinded human rating or proof
that every fine mark survives. Native review was representative, not exhaustive.

The approved fixed policy applies MG without a defect classifier or per-image
parameter selection. Evidence covers 16 development references, fixed correlated
seeds and eight moderate/severe joint cells with intensity-before-noise generation.
It does not establish performance on mild or mismatched severities, blur,
arbitrary acquisition orders or all natural documents. No held-out generalization
claim is made; later evaluation may expose further failures without retuning.

## Verification and preservation

Focused freeze verification: **26 passed in 2.24 s**, synthetic fixtures only.
Tests cover exact order/parameters, canonical byte serialization/checksum,
configuration/parameter tampering, registry/boundary/source/dependency/Python
drift, exact equivalence to existing Experiment 4 MG and production dispatch,
dtype/shape, single-pixel/noncontiguous/read-only inputs, input immutability and
independent output storage. Complete safe regression: **1,083 passed,
2 deselected in 101.54 s**. Both runs recorded zero held-out access attempts.
Experiments 1–4 were not rerun; numerical execution was limited to synthetic
test fixtures and the existing approved safe regression coverage.

The unchanged exclusions are
`tests/test_dataset.py::test_images_and_duplicates` and
`tests/test_dataset.py::test_manifest`. A held-out access guard is installed
before running tests; this phase does not inspect, hash or process held-out
images. Synthetic guard-rejection tests in the existing suite remain isolated
from real held-out image content.

The start-of-phase inventory covers 5,767 pre-existing non-held-out project,
development dataset and output files. The joint log may receive exactly one
new freeze row; its entire earlier byte prefix must remain identical. All other
inventoried files, including previous documentation and experimental manifests,
must match their initial SHA-256 values. New freeze files live separately from
historical results.

Final preservation audit passed: **5,766 files unchanged**, plus the joint log
with its **entire previous byte prefix unchanged and exactly one appended
`PIPELINE_FREEZE_MG_V1` row**. All 5,767 protected pre-existing files are thus
accounted for. No held-out content access attempts were recorded. Git whitespace
checks passed; HEAD, branch and local ahead count remain unchanged. Audit
inventories and test receipts are ignored under `.pytest_cache/phase7_*`.

Created: `configs/.gitattributes`, configuration and checksum, the new dispatch
guard, its focused tests and this document. Modified: only the appended joint
log. Algorithm implementations, registry, UI, datasets, historical outputs,
manifests, existing tests and earlier documentation remain unchanged.

## Manual commits and next action

Recommended groups: (1) frozen configuration/checksum, dispatch guard and focused
tests; (2) this selection/approval record and the appended joint log. From the
repository root, after human review:

```powershell
git add -- configs/.gitattributes configs/final_pipeline_v1.json configs/final_pipeline_v1.json.sha256 app_services/frozen_pipeline.py tests/test_frozen_pipeline.py
git commit -m "Freeze approved MG pipeline with provenance and drift checks"
git add -- docs/final_pipeline_selection.md docs/joint_experiment_log.csv
git commit -m "Document human-approved MG selection and record pipeline freeze"
```

These commands are recommendations only and were not executed. Ignored audit
files are not commit inputs. No push, merge, rebase or branch change is included.
Stop for human review/manual commits; do not start Experiment 5 in this phase.
