# Formal Experiment 3: spatial versus frequency smoothing

Verified and analyzed on 2026-12-16 on `integration`, HEAD
`754d577c91194d68b6fd7c192d26d83844938b1a`. The user executed the formal run;
this phase only verified saved evidence and generated derived analysis. No
restoration, quality evaluation, or formal benchmark was rerun.

## Objective and approved design

Compare mean, median and spatial Gaussian smoothing (square kernels 3, 5, 7)
with ideal and Gaussian low-pass filtering (c = 40, 80, 160). The frozen design
uses 16 independent clean development references, Gaussian and salt-and-pepper
noise, and mild/moderate/severe degradation: 96 matching degraded inputs.
Each has one baseline and 15 restorations. The 1,536 records comprise 96
baselines, 864 spatial cases and 576 frequency cases. All spatial borders,
Gaussian defaults, FFT operations, quantization and evaluation definitions
remain those of the approved implementation and frozen configuration.

The cutoff is `D0 = (c / 700) * min(H, W)` in centered FFT-bin units, without
rounding D0. Relative scaling avoids applying the same small bin radius to
every native resolution and retains the historical 700-pixel interpretation.
It does not normalize text size, DPI, content, aspect ratio or physical spatial
frequency; circular bin-space masks need not be physically isotropic on a
rectangular page. Equal c does not mean equal attenuation for ideal and
Gaussian masks, nor is c comparable numerically with a spatial kernel size.
Neither the filter mathematics nor the approved grid was changed. High-pass
outputs are diagnostic-only and absent from restoration rankings.

## Integrity and provenance

Raw evidence: `outputs/formal_experiments/experiment_3/phase5d_exp3/`.
Derived evidence: `outputs/formal_experiments/experiment_3_analysis/phase5d_exp3/`.
The latter directory contains `integrity_verification.json` and
`analysis_manifest.json` with raw/derived hashes, analysis code identities,
environment versions and the development-only access audit.

| Check | Verified evidence |
|---|---|
| Completion | Complete; 1,536 unique expected cases; no unresolved failures or writer lock |
| Transactions | All 1,536 checkpoint bundles/checksums and schema validated; CSV values and order agree |
| Quality reuse | All 960 baseline/spatial quality records exactly match the approved CE2 receipt |
| New quality | All 576 frequency quality records have new calculation provenance |
| Fresh timing | 7,200 samples; five per restoration, one warmup each; 8,640 successful design calls |
| Inputs | Byte hashes, pixel contracts and dimensions checked for 16 references and 96 noisy variants |
| Configuration | Frozen manifest/configuration/environment/plan and numerical code identity match |
| Representatives | All 81 artifact files match hashes; 77 native restorations also match recorded pixel hashes |
| Resources | Complete segment, memory trace and export summaries; call and artifact counts agree |
| Held-out isolation | Zero denied access attempts; development allowlist only |

Configuration fingerprint:
`4b974c3144fe4b417d27bca7d55034247aecb4fdd62f406f25a2f4a8c37f8ec9`.
CE2 receipt `outputs/formal_experiments/experiment_2_verification/phase5b1/verification.json`
has SHA-256 `f698b53437543b6e4d4b9be37054da5c4a117d30d912ea897ea730baadb9d681`.
Historical quality and its original environment identity remain explicit. No
historical runtime is used in the comparisons below. Native pixel verification
checks saved images against the execution-time output hashes; it does not
constitute a new independent algorithm replay.

## Numerical procedures and reporting units

Canonical MSE, PSNR (dB), SSIM and exact/tolerance-1 Edge F1 come directly from
the verified records. Paired deltas are processed minus the matching noisy
baseline; negative MSE delta is improvement, whereas positive PSNR/SSIM/F1
delta is improvement. Tolerance 1 can conceal displacement and fine-detail
loss; it is interpreted alongside exact F1 and crops.

Means first aggregate within independent source document, then weight the 16
documents equally. Repeated severities/configurations/timing repetitions do
not create additional independent documents. Tables provide finite, missing
and signed-infinite counts, population SD, range, medians and gain counts.
Infinite PSNR remains explicit; both-infinite PSNR deltas are undefined, and
undefined F1 is not replaced with zero. Rankings use shared finite,
complete-document cohorts and disclose exclusions. Mean PSNR in dB is not
PSNR computed from pooled MSE, so those objectives are ranked separately.
Gain counts use paired cases (48 per noise/configuration), not independent
success probabilities. Parameter-family summaries pool configurations only
descriptively; they do not describe a single deployable filter.

Fresh latency follows the protocol: median of five complete algorithm calls
per case, median within source, then median across source documents. Raw sample
means and SD below additionally describe the measured workload, not uncertainty
over new documents. Every original timing sample is retained.

## Quantitative findings

The following pooled values give equal weight to documents and three severities.
All 15 configurations and baseline, all five metrics and paired gains are in
`degradation_config_summary.csv`; individual severities are in
`configuration_summary.csv`. MSE is in squared intensity units.

| Noise | Configuration | MSE | PSNR dB | SSIM | Exact F1 | Tolerant F1 |
|---|---|---:|---:|---:|---:|---:|
| Gaussian | Noisy baseline | 212.85 | 28.3450 | 0.58091 | 0.56926 | 0.61232 |
| Gaussian | Median 3 | 165.04 | 27.9719 | 0.81464 | 0.76727 | 0.82030 |
| Gaussian | Median 5 | 583.07 | 23.0100 | 0.86100 | 0.83474 | 0.94262 |
| Gaussian | Spatial Gaussian 7 | 614.95 | 21.6776 | 0.86758 | 0.77977 | 0.95379 |
| Gaussian | Gaussian LP 80 | 727.37 | 20.7912 | 0.86220 | 0.75234 | 0.92971 |
| Gaussian | Gaussian LP 160 | 285.36 | 24.7763 | 0.83157 | 0.74218 | 0.86756 |
| Gaussian | Ideal LP 160 | 399.78 | 23.4852 | 0.76172 | 0.59808 | 0.72618 |
| Salt-and-pepper | Noisy baseline | 1658.14 | 17.5597 | 0.48991 | 0.59779 | 0.62858 |
| Salt-and-pepper | Median 3 | 155.97 | 29.1886 | 0.98142 | 0.96991 | 0.99774 |
| Salt-and-pepper | Median 7 | 1273.60 | 19.6547 | 0.87862 | 0.78656 | 0.91329 |
| Salt-and-pepper | Spatial Gaussian 3 | 471.88 | 22.4272 | 0.54032 | 0.43455 | 0.52707 |
| Salt-and-pepper | Gaussian LP 40 | 1412.89 | 17.5735 | 0.76054 | 0.58690 | 0.79585 |
| Salt-and-pepper | Gaussian LP 160 | 468.04 | 22.4108 | 0.55650 | 0.43450 | 0.53379 |
| Salt-and-pepper | Ideal LP 160 | 559.54 | 21.6726 | 0.54339 | 0.39071 | 0.48770 |

Median 3 minimizes MSE and maximizes PSNR among restorations in every
noise/severity cell, but Gaussian-noise baseline mean PSNR (28.3450 dB) exceeds
the best restored pooled mean PSNR (27.9719 dB). Median 3 improves Gaussian
PSNR in 28/48 cases and SSIM in 48/48; spatial Gaussian 7 improves SSIM in
43/48 but PSNR in only 7/48. The lower pooled MSE and lower mean PSNR for
median 3 relative to baseline are compatible because of logarithmic averaging.

For salt-and-pepper noise median 3 leads all five quality objectives at every
severity; it improves SSIM in 48/48 and PSNR in 47/48 cases. Gaussian LP 160
has slightly lower pooled MSE than spatial Gaussian 3 (468.04 versus 471.88),
but lower mean PSNR, with similar low edge scores and much longer runtime.
Frequency filtering therefore offers no single across-metric advantage here.

### Leaders by severity

Values are document means; restoration candidates only. The baseline remains
in plots and paired comparisons. `rankings.csv` records full rankings and cohorts.

| Noise/severity | Lowest MSE; highest PSNR | Highest SSIM | Highest exact F1 | Highest tolerant F1 |
|---|---|---|---|---|
| Gaussian mild | Median 3: 119.73; 30.4646 dB | Median 3: 0.96478 | Median 3: 0.97281 | Spatial Gaussian 3: 0.99884 |
| Gaussian moderate | Median 3: 145.08; 28.2288 dB | Spatial Gaussian 5: 0.88343 | Median 5: 0.87781 | Median 5: 0.98731 |
| Gaussian severe | Median 3: 230.32; 25.2224 dB | Gaussian LP 80: 0.81959 | Spatial Gaussian 7: 0.77305 | Spatial Gaussian 7: 0.94735 |
| Salt-and-pepper mild | Median 3: 122.61; 30.7916 dB | Median 3: 0.98500 | Median 3: 0.97801 | Median 3: 0.99820 |
| Salt-and-pepper moderate | Median 3: 148.42; 29.3128 dB | Median 3: 0.98241 | Median 3: 0.97134 | Median 3: 0.99816 |
| Salt-and-pepper severe | Median 3: 196.88; 27.4614 dB | Median 3: 0.97684 | Median 3: 0.96037 | Median 3: 0.99686 |

The severe-Gaussian frequency result is substantive: Gaussian LP 80 SSIM
0.81959 exceeds the best spatial SSIM, Gaussian 7 at 0.80752. Its PSNR is
19.9939 dB, below Gaussian 7 (20.6333) and the noisy baseline (21.2174).
Thus neither a universal spatial winner nor a universal frequency winner is
supported. Across severities, spatial Gaussian 7 has the highest Gaussian-noise
SSIM (0.86758) and tolerant F1, while median 5 leads exact F1 (0.83474).

### Parameters, sensitivity and independent documents

`paired_parameter_effects.csv` contains 480 within-input endpoint comparisons:
kernel 7 minus 3 or c160 minus c40, for each of 96 inputs and five families,
with all five quality deltas and fresh latency differences. The kernel/cutoff
plots retain intermediate levels. Larger spatial kernels remove more noise
but can erase fine strokes: salt-and-pepper median SSIM falls from 0.98142
at k3 to 0.87862 at k7. Increasing Gaussian-noise Gaussian LP cutoff from
40 to 160 raises pooled PSNR (17.7161 to 24.7763), while intermediate c80
has higher SSIM (0.86220) than either endpoint. Ideal LP has lower pooled
SSIM than Gaussian LP at the same c in both noise families. These measured
curves do not imply monotonic behavior for every document.

The prespecified sensitivity analysis excludes only the conditional manuscript
reference `dev_clean_001` and keeps the remaining 15 documents equally weighted.
All primary quality leaders above persist except moderate-Gaussian tolerant F1,
whose leader changes from median 5 to mean 3 (0.99487). Severe-Gaussian SSIM
still favors Gaussian LP 80 (0.82015); salt-and-pepper still favors median 3
for every quality objective. This sensitivity matters for tolerant-edge claims.
`without_001_*.csv` preserves the complete alternative summaries/rankings/fronts;
`document_summary.csv` preserves each source's configuration results.

## Visual evidence and failures

`visual_case_index.csv` maps 24 deterministic selections to immutable saved
artifacts and crop coordinates. Each has a four-panel page and matched native
256-by-256 crop: clean reference, noisy input, saved restoration and absolute
error (fixed 0–255 scale). Page previews are downsampled only for display.
Selections combine the frozen export's objective success/failure/disagreement
rules with an explicit fixed source-002 moderate-noise parameter comparison.
They are illustrative examples, not an estimate of artifact prevalence.

Observed findings from the generated native crops:

- `case_03_detail` (002, moderate Gaussian, Gaussian LP 40) blurs small serif
  strokes and merges fine features. `case_02_detail` at c160 retains much
  sharper strokes, with more residual texture. The numerical SSIM/PSNR values
  for c40 are 0.71701/15.2073 dB versus 0.85782/22.2599 at c160.
- `case_05_detail` (same input, ideal LP 40) shows repeated gray ripples and
  halos adjacent to text; `case_04_detail` at c160 shows finer ripple texture
  around sharp boundaries. These are observed ringing patterns. The sharp
  mask discontinuity is a theoretical explanation consistent with them, not
  a separately measured causal experiment.
- `case_07_detail` (median 7) removes thin parts of small characters that are
  preserved better by median 3 (`case_06_detail`). Its PSNR is 14.8927 versus
  23.2044 dB for median 3, despite substantial noise reduction.
- `case_14_detail` (002, moderate salt-and-pepper, median 3) removes most
  impulses while retaining text. `case_17_detail` (004, severe, median 3)
  similarly preserves the heading and decorative strokes; that objectively
  selected success has SSIM gain +0.85217 and PSNR gain +21.3965 dB.
- `case_23_page` (014, mild Gaussian, ideal LP 40) visibly loses illustration
  detail and text sharpness and introduces broad ripples. It is the selected
  worst SSIM-gain example: delta SSIM −0.49190 and delta PSNR −24.4714 dB.
- `case_22_detail` (013, mild Gaussian, mean 5) softens fine interior marks in
  the large letter; SSIM improves +0.06332 while exact F1 falls −0.28956 and
  PSNR falls −12.5282 dB. This is a tolerance/metric-disagreement warning,
  not evidence that SSIM alone measures text fidelity.

The crops support loss of fine textual features; they do not establish
handwriting-recognition performance. No distinct wraparound/periodic FFT edge
artifact is positively identified by these interior crops and page previews.
Periodic extension is a theoretical property of the unpadded FFT, not a claimed
observed cause for every halo or ripple. No new boundary experiment or human
rating study was performed.

`spectra_masks_gaussian_noise` and `spectra_masks_salt_and_pepper` show centered
native-size masks and input/saved-output log-magnitude spectra for all six
frequency configurations on source 002, moderate severity. Each column labels
actual D0; all masks use gain 0–1 and spectra share the input maximum. Output
spectra describe saved uint8 images after clipping/rounding, rather than raw
pre-quantization products. Generating these diagnostics used 14 forward FFTs
and 12 masks, zero restoration calls and zero quality evaluations.

## Fresh runtime, resources and anomalies

Every configuration has 96 cases and 480 fresh samples. Times below are ms.
The protocol median weights source documents equally; raw sample mean/SD
additionally describe variability across all pages and repetitions.

| Configuration | Protocol median | Raw mean | Raw population SD |
|---|---:|---:|---:|
| Mean 3 | 8.263 | 8.244 | 3.829 |
| Mean 5 | 10.092 | 10.349 | 4.702 |
| Mean 7 | 6.712 | 7.298 | 6.452 |
| Median 3 | 4.045 | 3.693 | 3.340 |
| Median 5 | 12.263 | 12.770 | 8.639 |
| Median 7 | 268.120 | 260.302 | 97.545 |
| Spatial Gaussian 3 | 5.598 | 5.081 | 2.631 |
| Spatial Gaussian 5 | 7.665 | 7.301 | 3.836 |
| Spatial Gaussian 7 | 8.914 | 9.226 | 4.642 |
| Ideal LP 40 | 1435.631 | 1597.768 | 709.764 |
| Ideal LP 80 | 1474.725 | 1589.903 | 687.743 |
| Ideal LP 160 | 1415.197 | 1576.270 | 691.641 |
| Gaussian LP 40 | 1541.590 | 1690.801 | 753.512 |
| Gaussian LP 80 | 1539.352 | 1661.697 | 717.532 |
| Gaussian LP 160 | 1541.210 | 1701.110 | 721.285 |

Frequency medians are about 350–381 times median 3 on this workload and
environment. Kernel 7 median filtering is much slower than kernels 3/5;
mean 7 is faster than mean 5. These observations do not prove an internal
library optimization or machine-load cause. Frequency time varies little with
cutoff relative to its across-page variation; changing a cutoff does not
change the native transform dimensions.

`runtime_dimensions.png` relates case medians to pixel count and exact shape.
For ideal LP, pooled case medians for 2551×3295 pages are 2940.66 ms versus
1458.73 ms for 2550×3300 pages despite nearly equal area (Gaussian LP:
3021.47 versus 1552.62 ms). Dimension factorization may affect FFT performance,
but source content, order and background load are confounded; no causal
benchmark was performed. Smaller-page ideal LP medians are 591.81 ms for
1171×1739 and 585.40 ms for 1282×1972. Area alone does not predict latency.

The screening rule flags one sample: source 006, severe Gaussian, median 3,
repetition 5, 66.679 ms versus its case median 4.6771 ms (14.26×). It remains
in every raw mean and sample plot. Maximum observed sample across all methods
is 4825.8472 ms. No observer gap exceeds the helper's five-second threshold;
this does not establish uninterrupted CPU utilization at finer time scales.
The 138 quality-phase rate flags are all historical-score copies, at most
0.0000974 seconds each; none is a new frequency metric calculation. Their
relative rates are not scientific quality anomalies. New-score phases are
screened separately from these microsecond copies. No cause is inferred for
the timing outlier; no sleep/interruption report was supplied for this run.

| Recorded phase | Seconds |
|---|---:|
| Complete timestamp wall time | **7009.390643** (116.823 minutes) |
| Recorded execution segment | 7008.878963 |
| Algorithm benchmark phase, including warmups | 5849.812439 |
| Five measured samples summed across cases | 4868.069456 |
| Quality phase | 987.329435 |
| Of quality: new frequency evaluation | 987.322139 |
| Of quality: historical-score copying | 0.007297 |
| Input loading | 7.847254 |
| Hashing | 14.531304 |
| Checkpoint phase | 10.502463 |
| Representative export | 104.860059 |
| Residual segment overhead | 33.996009 |

Measured-sample sum is a subset of benchmark-phase time; quality-origin rows
are subsets of quality time. Do not add those subsets twice. Benchmark phase
contains warmups and harness work; its difference from measured samples is
not a direct isolated warmup timer. Residual overhead includes unisolated
manifest/projection/validation/loop work, with no separate disk-only timer.
The timestamp/segment difference is approximately 0.512 seconds. The terminal's
6903.81-second numerical checkpoint excludes the final export/finalization and
is not the complete experiment duration.

Observed peak process working set is 1,293,422,592 bytes (1.205 GiB). The
resource snapshot records 227,802,813 bytes and 1,629 files before its own final
summary; the verified finished raw directory has 227,813,413 bytes (217.260 MiB)
and 1,630 files. Exported artifacts account for 211,579,757 bytes (201.778 MiB).
The export's 77 additional restoration calls and one diagnostic FFT are outside
the 8,640 design benchmark calls. Analysis adds 143 files (about 50.15 MiB),
including 57 figure pairs in PNG/PDF; the analysis manifest inventories each
derived file except itself. These are observed file sizes, not compressed Git
transfer estimates or a universal resource guarantee.

## Quality–runtime interpretation and limitations

`quality_runtime_tradeoffs` plots pooled PSNR/SSIM against fresh protocol
latency. `quality_runtime_pareto.csv` also covers exact/tolerant F1 and separate
severity cells. Fronts require complete valid document coverage and compare
quality means with latency medians. They are descriptive grid comparisons,
without confidence intervals, significance tests or universal dominance claims.
The untimed baseline appears as a quality reference, not a zero-cost timed
candidate.

For salt-and-pepper, median 3 is the sole pooled nondominated candidate for
each plotted quality objective. For pooled Gaussian SSIM, median 3 and spatial
Gaussian 3/5/7 form the front; all frequency candidates are dominated on that
pooled objective. This does not negate Gaussian LP 80's severe-noise SSIM
advantage. Different objectives, severities and fine-detail requirements must
remain visible when considering future candidates.

Limitations include 16 development documents, one degradation realization per
cell, a fixed finite grid, historical spatial-quality reuse, one machine and
execution schedule, no repeated whole-run timing experiment, and no held-out,
OCR or blinded readability evaluation. Finite-only statistics always retain
coverage counts. Visual selections and the 15-document sensitivity cannot
establish population-wide generalization. Spatial and frequency implementations
have different boundary/quantization behavior; this phase does not change
either to equalize their mechanics.

For future Experiment 4 discussion, evidence supports considering median 3 for
impulse noise, different spatial Gaussian strengths for Gaussian-noise SSIM,
and Gaussian LP 80 specifically for severe-Gaussian SSIM. Preserve baseline
and edge/detail checks because stronger smoothing can worsen PSNR or exact
edges. These are descriptive candidate considerations; no final pipeline,
parameter choice or Experiment 4 implementation is approved or frozen here.

## Reproduction, validation and file inventory

From the repository root in PowerShell, verify without writing analysis:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.analyze_formal_experiment_3 --verify-only
```

To regenerate derived evidence, choose a new, nonexistent sibling directory;
the module refuses overwrite and verifies raw evidence before analysis:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.analyze_formal_experiment_3 --output outputs/formal_experiments/experiment_3_analysis/phase5d_exp3_reproduction
```

Numerical tables are deterministic given the frozen records. Figure rendering
can vary across Matplotlib/font/backend versions; saved hashes identify the
actual artifacts, rather than promise cross-version byte-identical PDFs.

Validation completed: **15 focused tests passed** in 2.06 seconds;
**1,003 safe regression tests passed, 2 deselected** in 62.42 seconds.
The cleaned verification-only CLI also exited successfully. The excluded tests remain
`tests/test_dataset.py::test_images_and_duplicates` and
`tests/test_dataset.py::test_manifest`. Tests ran under the development-only
access guard; existing assertions and tests were unchanged. Focused coverage
includes equal-document aggregation, paired baselines, MSE versus mean-PSNR
ranking, undefined/infinite scores, inherited quality/fresh timing provenance,
cutoff units/scaling, Pareto eligibility, parameter pairing and saved-only
visual selection, plus a single CLI entrypoint and unique top-level definitions.
Reproducibility checks compare all 21 regenerated analysis tables and all
manifest hashes without another experiment or metric calculation. Final source
review removed an accidental duplicate trailing definition/entrypoint block.
The retained first definitions are those that generated the figures and all
26 CSVs; the cleaned imported module reproduces all 21 analysis tables, with
runtime tables checked separately. The manifest retains the generation source
hash and records the cleaned source hash and reason. The added regression test
prevents recurrence. No raw evidence changed during that correction.

New source/documentation files:

- `experiments/analyze_formal_experiment_3.py`: strict read-only verification,
  document-weighted summaries, rankings, paired effects and timing diagnostics.
- `experiments/formal_exp3_figures.py`: comparative plots, saved native page/crop
  examples and display-only spectra/masks.
- `tests/test_formal_experiment_3_analysis.py`: 15 focused tests.
- `docs/formal_experiment_3_results.md`: this report.

The only changed existing project file is `docs/joint_experiment_log.csv`, with
one appended entry. All raw, historical, pilot and previous-analysis files are
preserved. New derived output includes 26 CSVs, three JSONs and 114 figure
files; `analysis_manifest.json` is the authoritative full inventory. Ignored
`.pytest_cache/phase5d_*` files hold audit/test scratch evidence.

Recommended manual commit groups: (1) user-executed raw Exp3 evidence with its
frozen manifests; (2) analysis/figure modules and focused tests; (3) derived
analysis, this report and appended joint log. No staging, commit, push, branch
change or other Git mutation was performed. Stop here for human review before
any subsequent experimental work.
