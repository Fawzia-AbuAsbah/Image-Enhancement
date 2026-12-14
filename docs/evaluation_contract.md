# Evaluation methodology and compatibility — Phase 3B

## Canonical metrics and validation

`evaluation.py` remains the canonical implementation. It already reuses the
shared image validator from `src/validation.py`; no canonical formulas, defaults,
or validation rules needed changing. Public signatures remain:

```python
calculate_mse(original: Image, processed: Image) -> float
calculate_psnr(original: Image, processed: Image) -> float
calculate_ssim(original: Image, processed: Image, *, win_size: int = 7) -> float
evaluate_image(original: Image | None, processed: Image) -> Record
sobel_edges(image: Image, *, threshold: float = 50.0) -> Mask
compare_edge_maps(reference: Mask, processed: Mask, *, tolerance: int = 1) -> Record
calculate_edge_metrics(original: Image, processed: Image, *,
                       threshold: float = 50.0, tolerance: int = 1) -> Record
json_ready(scores: Record) -> Record
measure_runtime(function: Callable[..., T], *args: Any, warmup: int = 1,
                repetitions: int = 5, **kwargs: Any) -> RuntimeResult[T]
```

`Image` is a nonempty 2D grayscale `uint8` NumPy array. Pair validation checks
both images before requiring identical shapes. Read-only and strided arrays
are supported. Inputs are never resized, aligned, or mutated for scoring.
Shape equality alone cannot establish a valid reference relationship.

| Metric | Definition | Units/range | Interpretation |
| --- | --- | --- | --- |
| MSE | `mean((float64(I) - float64(R))**2)` | gray-level squared; 0–65025 for uint8 | Smaller is better. Casting before subtraction prevents unsigned wraparound. |
| PSNR | `10 * log10(255**2 / MSE)` | dB; 0 to positive infinity | Larger is better. MSE zero returns `math.inf`; there is no epsilon substitution or cap. |
| SSIM | Mean local luminance/contrast/structure similarity over valid window centers | Dimensionless; nominally −1 to 1 | Larger is better; negative similarity is retained. |

SSIM's local formula is

```text
((2 μR μI + C1) (2 σRI + C2)) /
((μR² + μI² + C1) (σR² + σI² + C2))
C1 = (0.01 × 255)²; C2 = (0.03 × 255)²
```

The implementation explicitly uses scikit-image, data range 255, no channel
axis, uniform rather than Gaussian weights, sample covariance, and a default
7×7 window. Window size must be an odd integer at least 3 and fit both image
dimensions. It is never automatically shrunk. Identical valid images return
MSE 0, PSNR infinity, and SSIM 1, including constant black/gray/white images.
Constant images with different intensities can still have matching gradients
while their fidelity metrics differ.

## Consumers, duplicates, and compatibility

| Consumer/entry point | Behavior and historical names |
| --- | --- |
| `evaluation.evaluate_image` | Returns `reference_status`, `mse`, `psnr`, `ssim`; strict core contract. |
| `experiments.experiment_1.evaluate_image(reference, processed)` | Returns only `mse`, `psnr`, `ssim`, in that order. Supported ordinary 2D uint8 arrays of at least 7 pixels per side now delegate to the canonical evaluator. |
| `experiments.experiment_3.evaluate_filter(reference, processed, baseline_noise)` | Uses the Experiment 1 wrapper and adds `edge_correlation`, `background_noise_std`, `noise_reduction_percent`. Specialized calculations remain in Experiment 3. |
| `experiments.experiment_2.scores(clean, edges, image)` | Already canonical; renames `psnr` to `psnr_db`, adds exact/tolerant edge columns and counts/status. Unchanged. |
| `app_services.report.score(ref, image)` | Already canonical; retains application keys `exact`, `tolerant`, and `edge_status`, and its small-image/unavailable policies. Unchanged. |
| `app_services.report.evaluate(result, ref)` | Returns scoring dictionaries for `input` and `final`. Export still preserves existing metrics/config/log structures. |
| Review scripts | `review_evaluation.py` already uses canonical metrics and separately compares against scikit-image for validation. No review script was executed or modified. |
| UI/history | Existing score presentation and CE2 historical projections consume the same keys (`ssim_mean`, `psnr_db_mean`, `edge_f1_t0_mean`, `edge_f1_t1_mean`, and runtime/delta columns). No presentation or controls changed. |

Experiment 1 previously calculated all three metrics independently. Its
compatible document path now calls `evaluation.evaluate_image`, calculating
MSE once and retaining only its three historical keys. Experiment 3 inherits
this delegation through its existing import; its file was not edited.

The original shape-mismatch error remains
`Reference and processed shapes must match.` It is checked before delegation.
The original wrapper also accepts some non-uint8, mixed-dtype, 1D, and ndarray
subclass inputs that the strict canonical document contract does not cover.
These retain the original NumPy/scikit-image compatibility path, including
its arithmetic, return types, and errors. That duplicate code remains
intentionally; replacing it wholesale would narrow a public API and can alter
float32/mixed-dtype behavior. Canonical validation is not silently imposed on
these legacy callers. This compatibility does not endorse such inputs as the
preferred document representation.

Small-image policies remain different by design:

- Canonical MSE/PSNR support any core image size, including 1×1.
- Canonical default SSIM and the combined evaluator raise when a side is
  below 7. An explicit fitting smaller odd window is diagnostic opt-in.
- Experiment 1 retains its scikit-image small-image error text through the
  compatibility path; Experiment 3 encounters that error before ROI scoring.
- Application scoring returns `ssim=None` below 7, retaining available MSE,
  PSNR, and edge results. It does not shrink the SSIM window.

No numerical or return-structure change was intended. Canonical PSNR uses
`math.log10` whereas the legacy library path uses NumPy logarithms; general
last-bit differences are possible. All captured Phase 3B results happened to
match exactly. The canonical identity branch also avoids scikit-image's
divide-by-zero warning while retaining infinite PSNR. Equivalence checks
compare values, types, structures, signatures, and exception messages, not
warning emission.

## Distinct edge and background measures

Gradient correlation and edge F1 measure different properties and are not
substitutes:

- Experiment 3's `gradient_magnitude(image)` computes `sqrt(gx² + gy²)` from
  float64 3×3 OpenCV Sobel responses with default reflected borders.
  `edge_preservation(reference, processed)` returns the Pearson correlation
  of flattened, centered gradient magnitudes, clipped to [−1, 1]. If its
  denominator is below `1e-12`, it returns 1 when the magnitude arrays are
  `np.allclose`, otherwise 0. Identical constant gradients therefore yield 1
  even when the page intensities differ. This is not OCR accuracy.
- Canonical `sobel_edges` thresholds raw Sobel magnitude at **≥50** by default,
  with explicit REFLECT_101 borders. `compare_edge_maps` requires nonempty
  equal-shaped boolean maps. Precision is matched processed edges / processed
  edges; recall is matched reference edges / reference edges; F1 is their
  harmonic mean, or zero when their sum is zero.
- Radius 0 is coordinate-exact matching. Radius 1 matches a 3×3 neighborhood
  using separate directional dilation counts. Tolerant matching is
  many-to-many, not a one-to-one correspondence. Scores lie in [0, 1]. Both
  maps empty yields `None` and `both_empty`; one empty yields zero and
  `reference_empty` or `processed_empty`.

Experiment 3 retains these additional entry points:

```python
gradient_magnitude(image)
edge_preservation(reference, processed)
get_background_roi(image)
background_noise_std(image)
noise_reduction_percentage(baseline_std, processed_std)
evaluate_filter(reference, processed, baseline_noise)
```

The fixed background ROI is
`image[int(.80*h):int(.95*h), int(.70*w):int(.95*w)]`. An empty ROI raises
`Background ROI is empty.` Background noise is the population standard
deviation (`ddof=0`) of float64 ROI pixels, in gray levels. The ROI can contain
text, texture, shading, or marks in a real document; their variance is not
automatically acquisition noise. A synthetic-document blank region must not
be generalized into a universal background detector or quality score.

Noise reduction is `100 * (1 - processed_std / baseline_std)`, in percent.
Zero processed variation gives 100%; increased variation gives a negative
result. A baseline below `1e-12` yields NaN, including zero. No new clamping,
missing-value conversion, or specialized parameter validation was added.

## Missing references, undefined values, and improvements

With `original=None`, canonical `evaluate_image` validates the processed image
and returns unavailable reference status with MSE/PSNR/SSIM all `None`.
Application scoring likewise returns unavailable fidelity/edge values; its
existing early-return behavior is unchanged. The experiment wrapper still
requires a reference and retains its legacy exception for `None`.

No PSNR/SSIM is calculated for an unpaired real degraded document. Existing
UI guidance directs visual inspection of residual noise, strokes, punctuation,
background, contrast, and artifacts when a clean aligned reference is absent.
Visual judgment is not a numeric full-reference score. The existing review
workflow uses explicit clean development pairs, not unpaired real scans.

Improvement policies also remain distinct:

- Experiment 1 records raw `processed - baseline` PSNR/SSIM differences;
  baseline-row deltas are zero, but `inf - inf` for a processed identity case
  remains NaN. It is not changed to a fabricated finite value.
- CE2's `delta(x, y)` returns `x-y`, or `None` for missing operands or equal
  positive infinities. Its analysis distinguishes missing, infinite, and
  finite observations; smaller MSE means improvement.
- UI `comparison(key, a, b)` uses `b-a`, treats missing values as unavailable,
  equal positive infinities as unchanged with an undefined delta, and finite
  changes within `1e-12` as unchanged. Lower MSE and higher other scores are
  improvements. No UI implementation changed.
- `json_ready` converts positive-infinite PSNR to the string `"inf"`, leaving
  `None` as JSON null. It does not claim to sanitize arbitrary NaN records.
  Legacy experiment NaN values retain their existing table/CSV treatment.

## Runtime conventions

Canonical `measure_runtime` uses `perf_counter_ns / 1e6`, default one warmup
and five measured repetitions. It returns the last output, all durations,
median, arithmetic mean, minimum, maximum, and population standard deviation.
Earlier outputs are released outside timed intervals. Errors propagate.

Experiment 1's `benchmark_method(method, image, repeats=5)` uses one warmup,
`perf_counter` seconds converted to milliseconds, and returns `(last_output,
median_ms)`. Experiment 3 reuses it. This smaller return API and its validation
are retained. CE2 already uses canonical timing; application pipelines time
one filter call per stage and sum those durations. Scoring and file writes
remain outside filter timing. No timing function or boundary changed.

## Executed verification and preservation

Started clean on `integration` at `cb591a6`. Before edits, the guarded local
runner captured **437 synthetic result/exception cases** and **64 function
signatures** outside historical output directories. Inputs included identity,
black/gray/white, offsets, extrema, shifted/blurred edges, seeded Gaussian and
impulse noise, non-square and strided/read-only pairs, differing dimensions,
small images, invalid/legacy dtypes, empty/RGB/1D/non-NumPy/missing inputs.
Captures included metric dictionaries, ROI responses, NaN/infinity/None,
exception names/messages, serializers, deltas, and clock-driven timing.

Post-change comparison: **437 exact matches; 0 tolerance-based cases**.
Across **556 finite scalar comparisons**, maximum absolute and relative
differences were both **0**. Array comparisons included exact shape/dtype/value
checks. Exceptions, ordered dictionary keys, return types, and all 64 captured
signatures were preserved. An allowed comparison threshold of `atol=1e-13`,
`rtol=1e-14` was available for last-bit logarithm differences but was not needed.
Input mutation checks passed. This is representative, not exhaustive evidence.

| Final test run | Passed | Failed | Skipped | pytest time | Exit code |
| --- | ---: | ---: | ---: | ---: | ---: |
| New `test_evaluation_consistency.py` | 65 | 0 | 0 | 3.91 s | 0 |
| Existing safe baseline, including 153 validation tests | 504 | 0 | 0 | 23.25 s | 0 |

The two held-out readers remain deferred:

```text
tests/test_dataset.py::test_images_and_duplicates
tests/test_dataset.py::test_manifest
```

New tests contain only synthetic fixtures; the experiment CSV/schema check
writes to `tmp_path`. Existing assertions were unchanged. No unrestricted
pytest run, full historical experiment, or review-script regeneration occurred.
Python file-open guards recorded zero attempts under `dataset/testing/`;
native-library paths were also inspected because Python hooks alone do not
intercept every native I/O operation. Held-out paths are excluded from content
hashing. Existing historical outputs and all 240 development PNGs are covered
by before/after preservation hashes.

Relevant executed commands (explicit existing virtual environment):

```powershell
.\.venv\Scripts\python.exe .pytest_cache/phase3b_verify.py baseline
.\.venv\Scripts\python.exe .pytest_cache/phase3b_verify.py compare
.\.venv\Scripts\python.exe .pytest_cache/phase3b_verify.py focused
.\.venv\Scripts\python.exe .pytest_cache/phase3b_verify.py suite
.\.venv\Scripts\python.exe .pytest_cache/phase3b_verify.py preserve
```

The ignored runner/state, pre-change pickle, and JUnit evidence are local
verification artifacts. The exact explicit pytest selection is recorded in
the runner state. The reusable development test-selection/guard procedure is
in `development_setup.md`; add the new explicit consistency-test file for
future checks. Do not run unrestricted tests that read held-out images.

Only `experiments/experiment_1.py` was modified. This document and
`tests/test_evaluation_consistency.py` are new. No canonical metric code,
Experiment 2/analysis/configuration, specialized Experiment 3 functions,
application scoring/UI, dataset, generated variants, dependencies, historical
results, existing tests, or original documentation were modified. No Git
staging, commits, pushes, merges, or branch changes were performed.

Remaining limits include representative rather than exhaustive equivalence,
legacy input/undefined-value policies, alignment supplied by the caller,
fixed-ROI assumptions, and metric quality not implying OCR accuracy. Pipeline
parameter models, algorithm registration, UI integration, later experiments,
and held-out evaluation remain outside Phase 3B.
