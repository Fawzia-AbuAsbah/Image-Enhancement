# Document Image Enhancement and Restoration System

**Student contribution** Balsam

**Development branch** `balsam-restoration`

## Phase 0 environment

The Windows workspace uses Python 3.13.14 and pip 26.3.1 in an isolated
`.venv` with system site packages disabled. Git ignores this directory.

## Direct dependencies

| Package | Installed version | Intended use |
| --- | --- | --- |
| numpy | 2.5.5 | Represent grayscale images as uint8 arrays |
| opencv-python | 5.1.0.95 | Read and process images through cv2 |
| matplotlib | 3.11.2 | Plot images and comparisons |
| scikit-image | 0.26.0 | Calculate image quality metrics such as SSIM |
| pandas | 3.1.2 | Organize measurements in tables |
| streamlit | 1.68.0 | Build the planned user interface |
| pytest | 9.2.0 | Run future unit and integration tests |

[`requirements.txt`](requirements.txt) pins all 52 direct and transitive
dependencies, including `rpds-py==2026.9.1`. pip is versioned separately.

## Reproduce in a fresh Windows checkout

From the project root in PowerShell, set `$python` to the full path of a
Python 3.13.14 executable. Confirm the version before creating a new environment.
Skip these setup commands in the existing workspace.

```powershell
& $python --version
& $python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pip==26.3.1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

## Phase 0 verification

All seven imports passed. NumPy created a 16 by 16 grayscale uint8 array
spanning 0 to 255. OpenCV's horizontal flip matched NumPy slicing.
Scikit-image returned an SSIM of 1 for identical arrays with `data_range=255`.
Pandas preserved the array shape in a DataFrame. Matplotlib used Agg to
render a PNG in memory, and the test checked its signature.
`streamlit.write` and `pytest.main` were callable. These were environment
checks only. No application or project test suite ran.

## Known limitations

Global Python discovery failed in the setup shell. Calling the virtual
environment's interpreter directly worked without activation. The initial
network restriction required approved PyPI access. pip check passed and
an offline dry run accepted the pins in the existing environment.
A fresh installation and other operating systems remain unverified.

## AI assistance

ChatGPT assisted with planning, technical requirements, and review guidance.
Codex assisted with local implementation, environment configuration, and
automated verification. These results describe automated checks and do
not establish independent student verification or understanding.

## Task 1 - Dataset preparation

Balsam's development branch now has a fixed corpus of 30 distinct documents.
Development contains 16 clean and four naturally degraded pages. Testing
contains eight clean and two naturally degraded pages. Keep testing isolated
from algorithm design, parameter selection and comparative trials during development.

See [dataset notes](dataset/README.md) for provenance, conversion, seed 42,
review limits and integrity checks. The [contact sheet](outputs/dataset_review/development_contact_sheet.png)
shows only development pages. The [activity log](experiment_log.csv) records
preparation and validation. Future synthetic variants must inherit the parent
document ID and split and never count as additional independent sources.

Codex assisted with source research, rights and visual screening, conversion,
split assignment, metadata, documentation and automated checks. ChatGPT's
planning and review guidance is described above. This record does not certify
student review, legal clearance or independent verification of visual labels.

### Task 1 refinement before approval

The first review found 14 development title pages and several weak references.
The revised selection retains 17 documents, including all six naturally
degraded pages. Ten development and three testing slots now hold distinct
240 DPI PDF excerpts. The split retains the seed 42 draw and all original
slot assignments. New documents were selected deliberately to improve
coverage of dense print, Arabic, tables, blank forms and technical diagrams.
No testing page informed algorithm design or performance tuning.

The [change record](outputs/dataset_review/refinement_log.csv) preserves
previous identities, reasons and final sources. The [development audit](outputs/dataset_review/dataset_quality_audit.csv)
separates measurements and visual judgments. The Arabic manuscript in
dev_clean_001 remains conditional. No missing paper or characters were
reconstructed. The metadata-only Git attribute preserves the CSV bytes for
the SHA-256 manifest. See the dataset README for reproduction and licensing.

Codex assisted with the follow-up review, rights checks, PDF rendering,
metadata revision, audit, validation and review packaging. The human review
of the first selection informed this revision. Final approval remains pending.

The subsequent Task 1 human approval and publication are recorded by
commit `c11191a55a6c9901d56f3f48809966d6ec466f4c`.

## Task 2 - Controlled document degradation

The purpose is to vary one defect at a time against the same clean pixels.
Every variant starts from the frozen reference. No variants are chained.
Only the 16 clean development records are eligible. The four naturally
degraded development pages have no paired ground truth. The ten testing
pages remain isolated. The pre-existing dataset integrity tests still
check all 30 source pages. No testing page enters the generator or review.
The conditional manuscript dev_clean_001 retains its original paper texture.

### Models and settings

`degradation.py` exports independent array transforms, METHODS, LEVELS and
PRESETS. These levels are experimental design choices, set before restoration
work. Names and actual numeric parameters are stored in the generated index.

| Method | Mild | Moderate | Severe |
| --- | --- | --- | --- |
| gaussian_noise, standard deviation | 5 | 15 | 30 |
| salt_and_pepper, fraction selected | 0.01 | 0.05 | 0.10 |
| uneven_illumination, strength | 0.2 | 0.4 | 0.6 |
| gaussian_blur, kernel width and sigma | 7 and 0.8 | 11 and 1.5 | 19 and 3.0 |
| low_contrast, factor | 0.75 | 0.50 | 0.25 |

Input must be a nonempty 2D NumPy uint8 array. Each transform returns
a new uint8 array of the same shape, including singleton axes. Floating
operations use float64. Saturate to [0,255], then round to nearest with
ties to even (NumPy rint) before casting. Impulses use exact endpoint
assignments. Count rounding is separate from intensity rounding.

1. **Gaussian noise.** For each pixel use g = f + mean + sigma Z, where
   Z is standard normal, mean is zero in the presets and sigma is measured
   in gray levels. Increasing sigma covers light to pronounced perturbations.
   Clipping creates probability mass at the endpoints and biases observed
   residuals on very dark or bright areas.
2. **Salt and pepper.** For N pixels select the first floor(amount N + 0.5)
   indices from a seeded random permutation in row-major order. At prefix k
   the desired white count is floor(k salt_ratio + 0.5). Assign white on
   an increment, black otherwise. This gives disjoint sets, with an extra
   white assignment for odd counts at ratio 0.5. Locations are random,
   polarity follows the rank rule. An existing endpoint may not change.
   The levels select one in 100, one in 20 and one in 10 pixels on average.
3. **Uneven illumination.** g = f L with L = 1 - strength + strength t,
   where t runs from 0 to 1 left to right in the batch. The helper
   `illumination_map(shape, strength, direction=...)` also supports top to
   bottom. A singleton gradient axis uses t = 0.5. The darkest side keeps
   80%, 60% or 40% of input intensity. This is a linear shading model.
4. **Gaussian blur.** g = G * f with normalized weights proportional to
   exp(-(x²+y²)/(2 sigma²)). OpenCV GaussianBlur uses the same sigma in both
   axes and BORDER_REFLECT_101, reflecting without repeating the edge pixel.
   Kernel radii 3, 5 and 9 cover at least three sigma as the spread grows.
   This degradation does not implement the later mean convolution task.
5. **Low contrast.** g = 128 + factor (f - 128). Successive levels retain
   approximately three quarters, half and one quarter of the range. A factor
   of one preserves the original and zero yields constant 128.

### Reproduction and selection

Use the existing environment from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe generate_degradations.py --help
.\.venv\Scripts\python.exe generate_degradations.py
.\.venv\Scripts\python.exe generate_degradations.py --image-id dev_clean_002 --method gaussian_noise --level mild severe
.\.venv\Scripts\python.exe generate_degradations.py --verify
.\.venv\Scripts\python.exe review_degradations.py
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

Selectors accept space-separated lists. The CLI pins the approved source
metadata SHA-256 and validates canonical paths and source bytes. Filtered
runs update only selected cases and preserve other index rows. Run without
filters to obtain a complete batch. Verification requires the complete
Cartesian product and rejects unexpected files. The generator writes one
PNG at a time and publishes the sorted CSV last. After interruption, rerun
generation and verification. Do not run concurrent writers.

For each stochastic pair, encode `42:<source_image_id>:<degradation_type>`
as UTF-8, take the first eight SHA-256 bytes as an unsigned big-endian integer
and initialize a local NumPy default_rng. Public noise functions used directly
default to seed 42. Severity is excluded from the batch seed. Resetting the
generator reproduces the same Gaussian field or the same ordered permutation
prefix regardless of processing order. Levels are paired and statistically
dependent. One realization per document and method does not characterize
variation across seeds. Deterministic methods leave both seed fields blank.

### Results and storage

The initial run generated 240 distinct PNGs (16 references × 5 methods ×
3 levels), totaling 379,354,758 bytes. The raw estimate was 1,650,258,735
bytes with 83,443,367,936 bytes free before writing. The only new ignore
rule covers `outputs/degradations/development/`. Retain the compact
generation index, review artifacts, tests and scripts for review.

`outputs/degradations/degradation_metadata.csv` records variant_id,
source_image_id, document_id, source_path, source_sha256, split,
degradation_type, severity, parameters (sorted JSON), master_seed,
effective_seed, output_path, width, height, dtype and output_sha256.
Paths are repository-relative. source_sha256 here identifies the frozen clean
PNG, not the original remote PDF or scan. Timestamps are in experiment_log.csv.

All 240 rows matched their expected source, settings, file bytes, dimensions
and format. The complete check replays all 15 cases for dev_clean_001.
A separate review replay also matched all five moderate outputs for each of
dev_clean_002, dev_clean_008 and dev_clean_012. All 30 comparisons matched
decoded pixels and encoded bytes locally. Platform, library and encoder
differences can change bytes. Cross-platform equality was not tested.
The full pytest run collected 32 tests (8 dataset, 24 degradation), all passed,
none failed or skipped. These are integrity and behavior checks only.

`outputs/degradation_review/` contains the per-level storage summary,
three contact sheets and illumination_map.png. The sheets show aligned
native crops for small defects and whole-page previews for shading. The
gain map uses fixed black at zero and white at one. Only horizontal shading
was included in the batch. Review labels and previews do not modify samples.

### Credits and AI assistance

The sheets and review pairs adapt the Task 1 grayscale pages by applying
the labeled synthetic defects and making display crops or previews. Retain
the individual credits and notices in dataset/metadata.csv when sharing.
The review archive includes the three applicable records separately.
The World Bank excerpt is an adaptation of an original work by the World
Bank. Views and opinions in the adaptation are the sole responsibility of
its author and are not endorsed by the World Bank.

Codex assisted with model implementation, preset configuration, batch
generation, tests, verification, review sheets, documentation and packaging.
Independent student review of Task 2 remains pending.

Task 2 was subsequently approved and published in commit
`51e306152edacf492ac9432d93aed47450b44755`.

## Task 3 - Spatial filters and convolution

This stage checks implementation correctness on synthetic arrays and selected
development inputs. It does not select a restoration setting or run Experiment 2.
All image APIs in `spatial_filters.py` require nonempty two-dimensional NumPy
uint8 grayscale input. They accept strided arrays, preserve the shape, and
allocate independent results. Width 1 is an exact copy for the four filters.

### What the neighborhood computes

- `mean_filter(image, kernel_size=3)` uses OpenCV blur. For a positive odd
  width k, sum the k² samples and divide by k². Equal weights sum to one,
  preserving a constant field. Before quantization this linear low-pass
  operation averages away rapid local changes, including fine text edges.
- `median_filter(image, kernel_size=3)` uses OpenCV medianBlur. Order the
  k² samples conceptually and select the middle one. The selected location
  depends on the data, so the operation is nonlinear. For example, two
  disjoint patterns of four white pixels on black in a 3 by 3 window each
  have median zero. Their sum has median 255. An isolated extreme pixel can
  disappear, as can a narrow stroke. OpenCV fixes the border at REPLICATE.
- `gaussian_filter(image, kernel_size=3, sigma=0.0)` uses GaussianBlur.
  For positive sigma in pixels, weights are proportional to
  exp(-(x²+y²)/(2 sigma²)), normalized to sum to one. Sigma sets spread
  and k limits spatial support. This is linear before output quantization.
  Zero selects OpenCV's automatic kernel for k. The review always uses
  zero. Increasing k can therefore also change the weights' spread.
  `gaussian_weights(kernel_size=3, sigma=0.0)` returns the outer product of
  the normalized one-dimensional OpenCV weights. For k=3 and automatic
  selection the row vector is [1,2,1]/4. The uint8 implementation may use
  fixed-point arithmetic. These settings are separate from Task 2 blur.
- `mean_filter_from_scratch(image, kernel_size=3)` constructs ones((k,k))/k²
  in float64 and passes it through the general convolution below. Only then
  does `response_to_uint8(response)` clip to 0 through 255 and round to
  nearest with ties to even. For integer input and odd k, the exact mean
  cannot be a half-integer because its denominator is odd.

### Signed mathematical convolution

`convolve2d_from_scratch(image, kernel, *, padding="reflect101")` computes
g(y,x) = sum over centered offsets i,j of h(i,j) f(y-i,x-j). It returns
float64, allowing signed and fractional responses. It neither rescales
nor clips the kernel or response. Both kernel axes must have positive odd
lengths. Coefficients must be finite and real. The center is the anchor.

A forward sliding window uses f(y+i,x+j). Multiplying that window by h
directly gives correlation. Reverse both axes of h to obtain convolution.
For a manually checkable example with zero padding, use

```text
input       kernel        reversed       output
1 2 3       0  1  2       -1  0  0       4  13 16
4 5 6       0  0  0        0  0  0       7  21 23
7 8 9       0  0 -1        2  1  0       0  -4 -5
```

At the center the reversed weights give -1 + 2×7 + 8 = 21. Correlation
gives 2 + 2×3 - 9 = -1. At the bottom right only -5 survives. The separate
kernel [[-0.5]] gives -127.5 on a pixel of 255. A symmetric mean kernel
alone cannot demonstrate which operation was implemented.

### Boundary extension

For the row [10,20,40] and a horizontal all-ones kernel of width three:

| Mode | Extended row | Output sums |
| --- | --- | --- |
| reflect101 | 20 10 20 40 20 | 50 70 80 |
| replicate | 10 10 20 40 40 | 40 70 100 |
| zero | 0 10 20 40 0 | 30 70 60 |

NumPy reflect matches OpenCV BORDER_REFLECT_101. Mirror without repeating
the edge, repeatedly if needed. For length n > 1 reduce the coordinate
modulo 2(n-1) to t and use min(t, 2(n-1)-t). For n = 1 use index 0.
Replicate clamps each index to the closest endpoint. Zero supplies black
for any out-of-range sample. Apply the rules to both axes. Mean and
Gaussian use REFLECT_101. The median wrapper cannot change OpenCV's
internal replication. The demonstration is in [padding.png](outputs/spatial_filter_review/padding.png).

### Implementation and resource estimates

Pad the input by half the kernel width and height using NumPy. Allocate
an H by W double response. Process up to 64 rows at once, including the
needed overlap in the padded input. Convert this band to float64 before
multiplication to prevent uint8 wraparound. For each reversed coefficient,
multiply the corresponding shifted image slice into a reusable scratch
buffer and add to the band of the response. No individual pixel loop,
built-in convolution or materialized four-dimensional window array is used.

For an R by C kernel, time is O(H W R C) plus padding. The main storage
is the padded byte array (H+R-1)(W+C-1), an 8HW-byte response, the double
band with its halo, the 64-row scratch buffer and the kernel. A 2550 by
3300 page needs about 64.2 MiB for the response alone. Quantization can
hold input, response, clipped double array and byte result together, about
144.5 MiB of array data. These are estimates, excluding allocator, Python,
OpenCV, temporary copies and other review images. A dense double window
tensor for this page at 7 by 7 would alone require about 3.07 GiB.

### Reproducing the checks

From the repository root in the existing environment run

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
.\.venv\Scripts\python.exe generate_degradations.py --verify
.\.venv\Scripts\python.exe review_spatial_filters.py
```

The last command reads existing moderate Gaussian noise (mean 0, sigma 15)
and salt and pepper (amount 0.05, salt ratio 0.5) for dev_clean_002,
dev_clean_008 and dev_clean_012. It checks SHA-256, lineage and shape before
filtering. Each method sees the same full noisy image. The sheets use the
same native 488 by 240 region from each output plus a page locator.
Only the locator is reduced. The six full-size academic examples use k=5
to limit storage, without any quality ranking. Only their reproducible
subdirectory is ignored. The [difference panel](outputs/spatial_filter_review/mean_difference.png)
uses absolute differences directly, black at 0 and white at 255. The black
panel is the measured zero difference. The sheets illustrate that a wider
window can also soften or erase fine type and dots.

The review ZIP uses the same paths with only three source records and six
Task 2 rows. In an extracted copy use the review script and run
`python -m pytest tests/test_spatial_filters.py -v` with NumPy 2.5.5,
OpenCV Python 5.1.0.95, Pillow 13.0.0 and pytest 9.2.0 on Python 3.13.14.
Full previous-stage checks require the repository. Running the review again
refreshes the sheets and timing CSV. Preserve the original for comparison.
Retain the accompanying source credits for the grayscale and filtered
derivatives. The World Bank page is adapted from its original work.
Views expressed in the adaptation are the author's alone and are not
endorsed by the World Bank.

### Observed implementation validation

[Float checks](outputs/spatial_filter_review/float_convolution.csv) compare
against cv2.filter2D with CV_64F, reversed kernel and identical border.
The manual case and a seed-42 rectangular 3 by 5 kernel on a 131 by 97
image covered all three padding modes. Maximum absolute error was 0 in
all six cases. Absolute tolerance 1e-10 and relative tolerance zero allow
for differing double summation orders. Even 35 terms bounded by 255 each
give a first-order roundoff scale of about 35 × 255 × 35 × 2^-53 per sum.

[Full-page checks](outputs/spatial_filter_review/mean_comparison.csv) cover
six inputs at three widths. All 18 had zero mismatches, zero mean absolute
difference and zero maximum difference. perf_counter measured one call
per implementation per case, OpenCV first, including validation, allocation
and output conversion but excluding file access, comparison and display.
Median call times across the six inputs in milliseconds were

| k | OpenCV | NumPy |
| --- | ---: | ---: |
| 3 | 12.251 | 191.874 |
| 5 | 22.515 | 405.244 |
| 7 | 8.662 | 834.431 |

These single-run feasibility checks depend on machine load and library
dispatch. They are not a benchmark or formal restoration experiment.
All 60 tests passed (8 dataset, 24 degradation, 28 spatial), none failed
or skipped. Task 2 verification checked 240 files and 15 deterministic
replays. All 31 frozen manifest entries matched. Held-out pages were
excluded from spatial filtering and visual review.

Codex assisted with implementation, mathematical examples, tests, review
images, local verification, documentation and packaging. These checks do
not establish independent student implementation or understanding.

## Task 4 ? Restoration evaluation and latency (Balsam)

### What the scores measure

Use evaluation.py with nonempty 2D uint8 arrays of equal shape. Confirm the
same source, geometry and pixel alignment first. Equal dimensions alone cannot
establish correspondence. The functions leave both inputs intact, including
strided views. They do no registration, resizing or intensity normalization.

* MSE = sum((x - y)^2) / N over N pixels. Convert both operands to float64
  before subtraction to prevent unsigned wraparound and overflow on squaring.
  Lower is better for pixel fidelity.
* PSNR = 10 log10(255^2 / MSE) dB. The fixed uint8 peak keeps pages comparable
  even when observed intensities span only a narrow interval. evaluate_image
  computes MSE once. Exact identity gives positive infinity without an epsilon.
* SSIM compares local luminance (means), contrast (standard deviations) and
  structure (correlation). Its local value is
  ((2 mx my + C1) / (mx^2 + my^2 + C1)) times
  ((2 cov(x,y) + C2) / (vx + vy + C2)), where v denotes local variance.
  Use scikit-image 0.26.0 structural_similarity with channel_axis=None,
  data_range=255, gaussian_weights=False and a uniform 7x7 window.
  Sample covariance and variances use denominator 48 for 49 samples.
  K1=0.01 and K2=0.03 give C1=(255 K1)^2=6.5025 and C2=(255 K2)^2=58.5225.
  The uniform filter reflects at boundaries. The scalar averages only valid
  centers after excluding three pixels per side, so a full map can have a
  different mean. Negative values remain valid. A dimension below seven
  raises ValueError by default. Explicit odd windows >=3 must fit and are
  for diagnostic use. Keep seven fixed for future comparisons.

### Reference policy and records

Strict functions require a reference. For real-degraded pages without one,
evaluate_image(None, processed) returns reference_status=unavailable and
None for MSE, PSNR and SSIM. Skip edge scoring too. Never use the noisy input
as truth. Use outputs/evaluation_review/visual_assessment_rubric.md for later
human review. No ratings were collected.

Python math.inf becomes inf in CSV and the string "inf" through json_ready
for strict JSON. Missing scores use empty CSV fields and JSON null. Invalid
inputs raise errors. Summarize finite values at full precision, reporting
finite, infinite and unavailable counts separately. Round only for display.

### Supplementary edge overlap

Apply 3x3 Sobel derivatives in float64 with OpenCV BORDER_REFLECT_101.
Threshold raw Euclidean magnitude >=50 on both pages. With tolerance 0,
compare identical coordinates. At 1, dilate each mask with a 3x3 square
(zero outside) to allow one pixel in either axis. Precision P divides matched
processed pixels by processed edges. Recall R divides matched reference
pixels by reference edges. The counts can differ because multiple pixels may
match a neighbor. F1 = 2PR/(P+R), or zero if both scores are zero.
For both_empty all scores are unavailable. For reference_empty or
processed_empty alone all three scores are zero by convention.

Noise creates false contours and blur can remove faint strokes. The cutoff
affects both. Thick or adjacent strokes can inflate tolerant overlap. Use
these scores alongside fidelity, SSIM and visual inspection. They cannot
establish semantic readability or OCR accuracy.

### Validation and reuse

Run python -m pytest tests/test_evaluation.py -v and python review_evaluation.py
in the project environment. The latter replaces the three validation CSVs
and two preview sheets in outputs/evaluation_review. It verifies clean and
noisy hashes before use. Only previews use crops. Scores cover entire pages.

All 16 mathematical comparisons passed (6 MSE, 6 PSNR, 4 SSIM). Absolute
differences from scikit-image were zero, counting equal positive infinities
as matches. MSE is exact on these small integer cases. An absolute tolerance
of 1e-12 allows floating-point roundoff for logarithms and SSIM, including
identity. The direct SSIM call checks wrapper settings only. The manual 2x2
squared errors 100, 25, 100, 25 give 62.5 and 30.172003435238352 dB.
That array cannot support standard SSIM. Opposite extremes give MSE 65025
and 0 dB. The inverted seed-42 example gave SSIM -0.9766903744.

Task 4 integration validation only. Each row compares a moderate noisy
input and a preselected 3x3 median output against the same clean page.

| Development ID | Noise | MSE before / after | PSNR dB | SSIM | Edge F1 | Median ms |
|---|---|---|---|---|---|---|
| dev_clean_002 | Gaussian | 118.478 / 310.917 | 27.394 / 23.204 | .597231 / .848642 | .648480 / .965981 | 9.1113 |
| dev_clean_008 | Salt and pepper | 1611.933 / 74.804 | 16.057 / 29.392 | .397826 / .992246 | .537532 / .999958 | 8.5803 |
| dev_clean_012 | Gaussian | 136.033 / 136.634 | 26.794 / 26.775 | .550741 / .841706 | .580216 / .922121 | 8.2016 |

PSNR decreased on both Gaussian cases despite higher SSIM. A rounded F1
of 1.0000 on the second preview is below one in representative_metrics.csv.
These three examples cannot establish significance or select parameters.

measure_runtime excludes one warmup and times five calls using perf_counter_ns
differences divided by 1,000,000. Only the filter runs inside each interval.
The last output is retained. Errors propagate. No overhead is subtracted.
runtime_validation.csv records each latency in ms, median (less sensitive to
outliers), mean, extremes, population standard deviation and system details.
Windows 11 reported eight logical CPUs and eight OpenCV threads. Scheduling
and load affect latency. Keep the timing protocol and environment comparable
in future experiments. Latency alone cannot determine complexity or peak RAM.

Python 3.13.14 passed pip check. All 76 tests passed (60 previous and 16 new,
zero failures or skips). All 31 manifest entries and 240 variants verified,
including 15 pixel and byte replays. No held-out evaluation, parameter search
or formal Experiment 2 was performed.

Codex assisted with implementation, numerical checks, tests, review artifacts,
documentation and packaging. Independent student review remains pending.

## Task 5 ? Controlled Experiment 2 (Balsam)

See [scientific findings](outputs/experiment_2/experiment_findings.md) for
numerical tables, plots, development recommendations and exceptions. This
study measures the effects of filter, size, noise type and severity. Only the
16 clean development references and 96 aligned Task 2 variants were eligible.
The primary set keeps the conditional manuscript dev_clean_001. Testing and
real-degraded pages were excluded. File digests, metadata lineage, shape and
dtype are checked. No new noise is drawn.

### Reproduction from the repository root

Use the pinned Python 3.13.14 environment. The following commands run a
temporary smoke test, a fresh experiment, analysis and verification respectively.

```powershell
.\.venv\Scripts\python.exe -m experiments.experiment_2 --smoke
.\.venv\Scripts\python.exe -m experiments.experiment_2
.\.venv\Scripts\python.exe -m experiments.analyze_experiment_2
.\.venv\Scripts\python.exe -m experiments.analyze_experiment_2 --check --replay
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

For existing results use the fourth command. The runner refuses to overwrite
a complete run. For a fresh run use a separate copy without outputs/experiment_2
and with the full local Task 2 inputs. Rerunning an interrupted job resumes at
the last atomic ten-row checkpoint with the same design and environment.
Keep inputs and code fixed. Each completed block stores one baseline and nine
independent candidates. The manifest records segments and exceptions.
Only a complete run is eligible for analysis. Running analysis without --check
rebuilds tables and plots. The written interpretation describes this particular run.

### Protocol and data dictionary

The version 1 JSON design is digest-checked. Python Random(42) orders sources,
then inputs within sources and candidates within inputs. This random stream
is independent of the archived degradation seeds. execution_order starts at 1.
One immutable noisy array feeds each of three OpenCV methods at 3, 5 and 7 px.
Gaussian sigma 0 requests automatic selection. The separately validated NumPy
Mean demonstrates convolution and would duplicate the Mean treatment.

Task 4 full-resolution settings apply, including fixed peak 255, uniform
7x7 sample SSIM, K1 .01, K2 .03, Sobel 3 threshold 50, tolerant F1 at 1
and exact F1 at 0. The reference mask is reused. Blank scores denote missing
values and inf denotes exact PSNR. Baselines omit runtime and changes.
All deltas equal restored minus noisy. Lower MSE and higher other scores
indicate improvement. The output hash covers the ASCII prefix
`uint8:{height}x{width}:C:` with decimal dimensions followed by raw row-major
bytes. Source and input hashes cover encoded files.

Under outputs/experiment_2, raw_results.csv records 96 baselines and 864 outputs.
runtime_samples.csv contains 4,320 filter-only durations, indexed from 1 per
case. One unmeasured warmup plus five measured calls gave 5,184 invocations.
The official segment ran for 4957.12 s. The ten-row smoke test used 54 extra
calls. The initial figure rendering used seven and the representative replay
used three. Each subsequent replay adds three. Packaging renders three more.
Unit tests are separate. Historical runtime includes no loading, scoring or
plotting. See environment.json and run_manifest.json for system and timing.

Summary files group by the factors in their names. For each metric, first
average finite values within document (median for times), then report count
of valid documents, mean, median, population SD and extrema across documents.
PSNR is averaged in dB without pooling squared errors. Missing and infinite
counts and direction counts refer to individual records. Within 1e-12 of zero
counts as unchanged. The 54 primary cells each contain 16 distinct pages.
The without_001 tables repeat this process with 15. In parameter_rankings.csv,
rank 1 maximizes mean SSIM with ties by higher mean PSNR, higher exact F1,
lower median latency, then alphabetical method and smaller size. Other rankings
place the specified objective first and omit its duplicate. Speed is minimized.
Unavailable aggregates sort last. No composite score is used.

Median 3 led impulse SSIM (.98142 pooled). Gaussian noise favored Median 3,
Gaussian 5 and Gaussian 7 at increasing severities. Pooled Gaussian 7 led SSIM
(.86758) while Median 3 led PSNR. See edge_sensitivity.csv and
conditional_reference_sensitivity.csv for metric and reference dependence.
The failure table selects worst changes, disagreement, large tolerance gap
and maximum gains using the JSON rules. The preset 3 to 7 trade-off had no
qualifying pair. A separate adjacent-size check is labeled exploratory.
Repeated severity draws, boundary differences, large backgrounds, variable
system load and 16 documents limit interpretation. No OCR or held-out claims.

All 96 tests passed (76 previous and 20 new, zero failures or skips). All
240 existing variants verified with 15 deterministic replays. Codex assisted
with experimental code, execution, checks, analysis, plots, documentation
and review packaging. Independent student verification remains pending.
