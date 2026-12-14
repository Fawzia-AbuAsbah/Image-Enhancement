# Shared document image contract — Phase 3A

## Representation and guarantees

Public document enhancement/restoration inputs are nonempty, two-dimensional
NumPy ndarrays with dtype `np.uint8`. This dtype represents intensities in
0–255; validation does not rescale, clip, convert, copy, or scan pixels.
Single-pixel, non-square, non-contiguous, and read-only arrays are valid core
inputs. Image-to-image algorithms preserve dimensions/dtype and leave inputs
unchanged. Those processing guarantees are checked by tests; the input
validator alone cannot enforce what an arbitrary algorithm does afterward.

`src/validation.py` provides:

```python
validate_grayscale_image(image: NDArray[np.uint8], *, name: str = "image") -> None
validate_finite_real(value: Real, *, name: str = "value") -> None
```

The image helper raises `TypeError` for non-ndarray inputs or other dtypes,
then `ValueError` for empty/non-2D arrays. It neither requires contiguous
storage nor writable memory, and returns `None`. The optional name labels
errors. Wrong dtype takes precedence over wrong shape in the shared helper.

The scalar helper accepts finite Python/NumPy real scalars without converting
their precision. It rejects Python/NumPy booleans, strings, complex values,
lists, and arrays (including zero-dimensional arrays) with `TypeError`.
NaN and either infinity raise `ValueError`. This is a real-scalar contract,
not a conversion API for arbitrary numeric objects such as Decimal or arrays.
Gamma and frequency cutoff must additionally be strictly positive. Existing
sigma, kernel-size, seed, probability, and other bounds remain method-specific.

## Compatibility and deliberate differences

| Entry point | Retained behavior |
| --- | --- |
| `src.intensity.validate_image(image)` | Public wrapper remains; all four legacy `ValueError` messages and dimension-before-dtype precedence are preserved. Package and direct-script imports remain supported. |
| `spatial_filters._validate(image)` | Delegates to shared image validation with its original error types/messages/order. |
| `degradation._check(image)` | Delegates, retaining its original shape-error wording. |
| `evaluation._image(a, name)` | Delegates, retaining named type/shape errors. Pair validation still requires equal dimensions; metrics are not consolidated. |
| `app_services.image_io.frozen(image)` | Delegates core checks, retaining the original generic `ValueError`; application limits, C-contiguous copying, and read-only output remain local. |
| Histogram functions | Continue through the existing intensity wrapper; no histogram implementation was edited. |

The only deliberate tightening of existing parameter behavior is gamma and
cutoff type validation. Previously, booleans and zero-dimensional or some
single-element arrays could pass numerical checks. All arrays and booleans
now raise `TypeError`, as do strings/complex/non-real parameters. Nonfinite,
zero, and negative real values retain the original method-specific
`ValueError` wording. Valid NumPy real scalars remain supported and are not
converted before the mathematical expressions. Image validation still occurs
before gamma validation. No public signatures or mathematical formulas changed.

Specialized contracts were inspected and retained:

- Loading/decoding and color conversion remain separate in `image_io.decode`
  and existing loaders. Some OpenCV loaders intentionally read as grayscale;
  shared validation never performs that conversion.
- Application limits remain 10,000,000 pixels and 16,384 pixels per side in
  `frozen`, with file-size/format checks in decoding. The core helper has no
  UI size restriction.
- Reference pairs require aligned equal shapes; SSIM has its existing window
  size requirements. Matching dimensions alone do not establish alignment.
- FFT spectra are complex; masks and reconstructed signed responses are
  floating-point arrays. `inverse_fft`, spectrum helpers, and high-pass
  visualization retain their numerical contracts. They do not receive core
  grayscale validation indiscriminately.
- Convolution kernels are independent real numerical arrays; convolution
  returns a signed `float64` response. `response_to_uint8` keeps its specialized
  finite-array checks and explicit clipping/rounding.
- `src/image_analysis.py` utilities retain their existing assumptions and
  validation differences. They return statistics, histograms, or neighborhood
  information rather than restored images. For example, `analyze_image`
  assumes a usable 2D input instead of enforcing the new core contract.
- Low-level intensity histogram helpers, histogram PDF/CDF/mapping primitives,
  and save helpers retain their existing numerical/output responsibilities.
- Existing kernel rules differ intentionally: core spatial filters allow odd
  sizes from 1; Experiment 3 requires odd sizes from 3; pipeline stages allow
  only 3/5/7. Gaussian sigma zero selects automatic spatial weights, while
  degradation blur requires positive sigma. These rules were not unified.

## Changed files

New: `src/validation.py`, `tests/test_validation.py`, and this document.

Modified: `src/intensity.py`, `src/frequency_filters.py`, `spatial_filters.py`,
`degradation.py`, `evaluation.py`, and `app_services/image_io.py`. Changes are
limited to shared validation imports/delegation, compatibility wrappers, and
gamma/cutoff scalar checks. No pipeline registry, UI, experiment, dependency,
dataset, generated degradation, existing test, or original documentation file
was changed.

## Executed verification

Started from clean `integration` commit `6dff7e6`. Before edits, captured
deterministic synthetic outputs and signatures outside historical output
directories. Nine inputs covered a single pixel, one-row/one-column arrays,
a small 2×3 image, constant/ramp/edge/noisy non-square images, and a strided
view. All inputs were read-only during comparisons, with mutation checks.

All **302 result cases matched exactly** after the refactor, including shape
and dtype, `uint8` pixels, floating convolution/reconstruction responses,
frequency masks/complex spectra, degradation results, scoring results,
application snapshots, and pipeline images. Exact comparison passed even for
floating results; no tolerance was needed. All **67 captured function
signatures** from the six algorithm modules were unchanged. Timing values
were excluded because they are inherently variable. This is representative
equivalence evidence, not exhaustive verification over all possible inputs.

| Final run | Passed | Failed | Skipped | pytest time | Exit code |
| --- | ---: | ---: | ---: | ---: | ---: |
| New `tests/test_validation.py` | 153 | 0 | 0 | 1.33 s | 0 |
| Same safe Phase 2B selection | 351 | 0 | 0 | 18.27 s | 0 |

The focused tests cover invalid types/shapes/dtypes/scalars, legacy error
precedence/messages, read-only/strided public inputs, input preservation,
application-only limits, numerical primitives, and direct-script import
compatibility without executing the output-writing demonstration.

Both held-out readers remain deferred:

```text
tests/test_dataset.py::test_images_and_duplicates
tests/test_dataset.py::test_manifest
```

Only explicit safe files/nodes were selected. A Python audit hook rejected
file opens beneath the project's `dataset/testing/`; zero attempts were
recorded. Source auditing remains necessary because Python hooks do not
universally intercept native-library I/O. No held-out image bytes were read
or hashed. Preservation hashes exclude held-out paths before reading files
and include all existing generated development PNGs and historical outputs.

The executed local verification commands were:

```powershell
.\.venv\Scripts\python.exe .pytest_cache/phase3a_verify.py baseline
.\.venv\Scripts\python.exe .pytest_cache/phase3a_verify.py compare
.\.venv\Scripts\python.exe .pytest_cache/phase3a_verify.py focused
.\.venv\Scripts\python.exe .pytest_cache/phase3a_verify.py suite
.\.venv\Scripts\python.exe .pytest_cache/phase3a_verify.py preserve
```

The ignored verification runner/state are local evidence, not a new project
dependency. Per-test JUnit reports and the pre-edit pickle were stored in the
temporary evidence directory printed by the runner. The portable safe test
selection and held-out guard are documented in `development_setup.md`; use
that selection plus the new explicit `tests/test_validation.py` file for
future development checks, never unrestricted `pytest tests/`.

Pipeline registration, evaluation-metric consolidation, frequency integration,
UI controls, Experiments 4/5, and held-out evaluation remain future work and
were not performed in this phase.
