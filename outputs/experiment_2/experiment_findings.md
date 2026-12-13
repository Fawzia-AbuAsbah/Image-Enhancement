# Controlled Experiment 2 | Spatial filtering of document pages

## Question and controls

How do noise family, severity, spatial filter and kernel side affect noise suppression,
edge agreement and latency? Each of 16 development pages supplied six noisy inputs.
Gaussian additive noise had zero mean and SD 5, 15 or 30. Salt and pepper affected
nominal fractions 0.01, 0.05 or 0.10 with equal salt and pepper probabilities.
For each input, all nine independent candidates used the same pixels and clean,
aligned reference. No tuning or held-out evaluations were performed. The paired
unit is a source document. The 864 outputs include repeated measurements of those
16 units. See [raw results](raw_results.csv) and the [frozen plan](../../experiments/experiment_2_config.json).

Full-resolution MSE, PSNR, SSIM and Sobel edge agreement used one fixed evaluation
protocol. Times cover filtering alone. The primary ranking maximizes mean document
SSIM among the nine restorations. Baselines remain visible because the highest
ranked restoration can still reduce pixel fidelity. See [baseline summary](baseline_summary.csv),
[configuration summary](configuration_summary.csv) and [rankings](parameter_rankings.csv).
Entries below show mean per-image PSNR in dB and mean SSIM. Times are median ms.

| Noise | Level | SSIM leader | Noisy SSIM | Output SSIM | Noisy PSNR | Output PSNR | Exact F1 | Tolerant F1 | Time |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Gaussian | Mild | Median 3 | .88827 | .96478 | 36.659 | 30.465 | .97281 | .99783 | 5.633 |
| Gaussian | Moderate | Gaussian 5 | .53825 | .88343 | 27.159 | 23.784 | .83198 | .98524 | 6.137 |
| Gaussian | Severe | Gaussian 7 | .31622 | .80752 | 21.217 | 20.633 | .77305 | .94735 | 8.771 |
| Impulse | Mild | Median 3 | .82177 | .98500 | 23.221 | 30.792 | .97801 | .99820 | 7.131 |
| Impulse | Moderate | Median 3 | .41578 | .98241 | 16.234 | 29.313 | .97134 | .99816 | 7.113 |
| Impulse | Severe | Median 3 | .23219 | .97684 | 13.224 | 27.461 | .96037 | .99686 | 7.349 |

## Interpreting the rankings

Across severities, Gaussian 7 led Gaussian noise by SSIM (.86758) and tolerant
F1 (.95379). Median 3 led by PSNR (27.972 dB) and Median 5 by exact F1 (.83474).
For moderate Gaussian noise, Gaussian 5 and 7 differed by only about .00014 SSIM.
The descriptive ordering provides little basis to insist on a unique choice.
For salt and pepper, Median 3 led all four quality rankings at every severity
and pooled (.98142 SSIM, 29.189 dB, .96991 exact and .99774 tolerant F1).
A local median can reject isolated extremes while retaining the dominant local
intensity. Larger neighborhoods can also erase thin marks. These are plausible
mechanisms, not direct tests of how a given stroke was altered.

The [kernel curves](figures/ssim.png) illustrate the interaction. Across Gaussian
severities Gaussian filtering increased from .81833 to .85821 to .86758 SSIM,
while Mean peaked at 5 (.84695). On impulse inputs Median declined from .98142
to .93559 to .87862. Pooling methods obscures this decline because Mean and
Gaussian improved with size on impulse inputs. See [method cells](noise_method_kernel_summary.csv)
and [PSNR](figures/psnr.png).

Of 864 comparisons, 764 improved SSIM and 450 improved PSNR. In 326 SSIM increased
while PSNR decreased. The three Gaussian SSIM leaders worsened PSNR on 12, 14 and
11 pages respectively. On mild impulse noise Median 3 lost 2.563 dB on dev_clean_014
despite a positive mean gain. Global means can reward smoothing extensive blank
regions while relatively few dark strokes incur large squared errors.

## Edges, cost and robustness

A one-pixel allowance raised F1 by .12916 on average among restorations.
Of 72 ranked rows (six severity-specific and two pooled lists of nine),
35 changed edge rank. Gaussian mild favored Gaussian 3 at tolerance one and
Median 3 at zero. Overlapping neighborhoods can match multiple points to one
nearby edge. These measurements depend on the raw threshold of 50 and cannot
establish character identity or OCR performance. See [exact](figures/exact_edges.png),
[tolerant](figures/tolerant_edges.png), [paired scores](figures/tolerance.png)
and [rank changes](edge_sensitivity.csv).

Removing the conditional historical reference dev_clean_001 in the secondary
analysis preserved every SSIM, PSNR, exact F1 and speed leader. Only the moderate
Gaussian tolerant F1 leader changed, from Median 5 to Mean 3. Pooled Gaussian 7
SSIM was .86758 with all pages and .86754 with 15. See [paired ranks](conditional_reference_sensitivity.csv)
and [secondary rankings](without_001_parameter_rankings.csv).

Gaussian 3 was fastest in each ranking. Across the six inputs per page the
median of document medians was 3.688 ms for Gaussian 3, 7.038 ms for Median 3
and 1023.858 ms for Median 7. For Gaussian noise, Gaussian 5 offered .85821
SSIM at 5.427 ms versus .86758 at 8.787 ms for Gaussian 7. Latency depends on
page dimensions, load, threading and implementation. The longer Median 7 times
also compress the linear plot, so the [trade-off figure](figures/tradeoff.png)
uses a log time axis. See [latency](figures/latency.png), [method and size](method_kernel_summary.csv)
and [individual samples](runtime_samples.csv).

## Failure analysis and positive controls

The [selection table](failure_cases.csv) applies the frozen extrema and tie rules.
Figures select the first densest nonoverlapping 420 by 310 clean Sobel tile
in raster order. A page overview locates the enlarged detail. Metrics cover
the complete page. No human rating scale was applied.

* On mild Gaussian dev_clean_014, [Median 7](figures/minimum_delta_psnr_db.png)
  lost 23.423 dB and [Mean 7](figures/minimum_delta_ssim.png) lost .32329 SSIM.
  Separate diagonal hatch lines appear blurred together in the Mean crop.
* With the same noise on dev_clean_009, [Mean 7](figures/minimum_delta_edge_f1_t0.png)
  lost .43062 exact F1. [Median 7](figures/disagreement.png) gained .01567 SSIM
  and lost 19.808 dB.
* On mild Gaussian dev_clean_013, [Mean 5](figures/tolerant_gap.png) produced
  softer script outlines. Tolerant F1 was .94628 versus .70607 exact.
* No same-filter change from 3 to 7 increased PSNR while decreasing exact F1.
  A separate exploratory adjacent-size scan found one such 3 to 5 comparison,
  Gaussian on moderate impulse dev_clean_013 (+.76473 dB, -.00023 exact F1).
  This tiny difference is insufficient evidence of perceptible damage.
* Both maximum SSIM gains occurred on severe dev_clean_004. [Mean 7](figures/max_gain_gaussian_noise.png)
  gained .68861 with Gaussian noise. [Median 3](figures/max_gain_salt_and_pepper.png)
  gained .85217 with impulses. The latter crop shows fewer isolated specks around
  the date. These extremes illustrate the range of outcomes.

## Limits of inference

One random realization per source and noise family was shared across severity
levels. Page characteristics and noise realizations are therefore confounded.
OpenCV auto sigma varies with Gaussian kernel size. Median replicates boundary
pixels whereas Mean and Gaussian reflect without repeating the boundary.
The conditional reference may contain intrinsic texture. All recommendations
are descriptive development findings. There is no significance test, independent
test-set estimate, or final pipeline selection.
