# Frequency restoration and diagnostics — Phase 3E

## Original mathematics and cutoff convention

`src/frequency_filters.py` is unchanged. Integration reuses its existing
`forward_fft`, `inverse_fft`, `create_filter_mask`, `magnitude_spectrum`,
`frequency_filter`, `to_uint8`, and `highpass_visualization` functions.

The original workflow converts image values to float64, applies `fft2`, and
centers DC with `fftshift`. For shape `(h, w)`, distance is
`D = sqrt((row - h//2)**2 + (column - w//2)**2)`. The masks are:

| Method | Original mask |
| --- | --- |
| Ideal low-pass | `1` where `D <= cutoff`, otherwise `0` |
| Ideal high-pass | `1` where `D > cutoff`, otherwise `0` |
| Gaussian low-pass | `exp(-D**2 / (2*cutoff**2))` |
| Gaussian high-pass | `1 - exp(-D**2 / (2*cutoff**2))` |

Multiplication is in the centered spectrum. Reconstruction uses `ifftshift`,
`ifft2`, and the real component, exactly as before. The original mathematical
API returns `(signed_float_response, float_mask, complex_filtered_spectrum)`.
Low-pass image conversion retains rounding with `rint`, clipping to 0–255,
and uint8 casting. The raw response is not clipped for analysis.

Cutoff is an **absolute Euclidean FFT-bin distance**, not a percentage, spatial
kernel width, or physical frequency. A fixed cutoff has different relative
effects at different image dimensions; on non-square images the row/column
bin distances correspond to different cycles-per-pixel increments. There is
no normalization, implicit resizing, relative-cutoff helper, or new cutoff cap.
Historical Experiment 3 cutoffs 40/80/160 and all original formulas remain
unchanged; that historical experiment was not rerun.

Log-magnitude arrays are float64 `log1p(abs(centered_spectrum))`, not dB or
already scaled PNGs. Original high-pass display scaling is
`128 + 127 * response / max(abs(response))`, followed by the original uint8
conversion. Zero is 128; signed extremes map to 1/255. Responses below the
original `1e-10` max-absolute threshold display as constant 128. This
image-dependent visualization is a diagnostic, not restored document intensity.

## Production restoration entries and usage

The restoration registry now contains exactly:

```text
median, mean, gaussian, numpy_mean, gamma, contrast_stretching,
histogram_equalization, ideal_lowpass, gaussian_lowpass
```

The two low-pass adapters are `functools.partial` bindings of the original
`frequency_filter`, fixing only `filter_type`. They do not duplicate FFT or
filter mathematics. Each shares this schema from `app_services.frequency`:

```python
CUTOFF = ParameterSpec("cutoff", float, minimum=0, exclusive_minimum=True,
                       description="Positive Euclidean distance from centered DC in FFT bins.")
```

Cutoff is required: the underlying mathematical API has no default, and none
was invented. Shared parameter policies reject missing/unknown values,
booleans, strings, arrays (including 0D), complex/nonfinite values, and
nonpositive cutoffs. Appropriate NumPy scalars are normalized to Python floats
by the existing parameter model. No arbitrary upper cutoff was introduced.

Verified backend construction uses explicit mappings:

```python
Stage("a", "ideal_lowpass", parameters={"cutoff": 40.0})
Stage("b", "gaussian_lowpass", parameters={"cutoff": 80.0})
```

Missing cutoff in `parameters={}` raises `ValueError`. Use the mapping API,
not the old spatial-field-only adapter. Existing seven-method metadata,
mathematics, positional Stage compatibility, ordering, image contracts,
immutability, and export structures are preserved. Pipeline low-pass outputs
are nonempty 2D uint8 images with the original dimensions. Invalid numerical
or diagnostic stage returns are not silently cast into restoration images.

The tested mixed composition was gamma 0.5 → Mean 3 → Ideal LP 40 → Gaussian
LP 80. It verifies mixed dispatch and intermediate order only; it is not an
optimal pipeline or a recommendation for document restoration.

## Separate high-pass diagnostic API

`app_services/frequency.py` provides:

```python
analyze_highpass(image, cutoff, filter_type) -> HighpassDiagnostic

HighpassDiagnostic(filter_type: str, cutoff: float,
                   original_spectrum: np.ndarray, mask: np.ndarray,
                   signed_response: np.ndarray, runtime_ms: float,
                   cutoff_units: str = "FFT-bin distance")
```

Use the factory, which validates/copies the image through the existing
application boundary and accepts only `ideal_highpass` or `gaussian_highpass`:

```python
from app_services.frequency import analyze_highpass

diagnostic = analyze_highpass(image, 40.0, "ideal_highpass")
raw = diagnostic.signed_response
display_only = diagnostic.visualization
```

`HighpassDiagnostic` is a frozen dataclass with distinct numerical/display
properties. Factory-produced arrays are read-only:

| Artifact | Semantics | Storage |
| --- | --- | --- |
| `filter_type`, `cutoff`, `cutoff_units` | Method and absolute FFT-bin cutoff | Retained scalar metadata |
| `original_spectrum` | Full centered complex128 spectrum, including phase | Retained, 16 bytes/pixel |
| `mask` | Original float64 high-pass gain mask | Retained, 8 bytes/pixel |
| `signed_response` | Original real spatial response, signed float64 | Retained owned array, 8 bytes/pixel |
| `original_log_magnitude` | Original spectrum's log magnitude | Fresh lazy float64 array |
| `filtered_spectrum` | Original spectrum multiplied by mask | Fresh lazy complex128 array |
| `filtered_log_magnitude` | Filtered spectrum's log magnitude | Fresh lazy float64 array |
| `visualization` | Original signed-response visualization | Fresh lazy uint8 array |
| `retained_bytes` | Sum of the three retained arrays' nbytes | Computed integer |
| `runtime_ms` | Initial numerical computation time | Retained scalar |

One forward FFT is performed per diagnostic call. Lazy properties are
uncached and never repeat the FFT; filtered-spectrum access recomputes a
multiplication. The initial filtered complex array is not retained. The real
response is copied to an owned float64 array because the original inverse
function returns a real view backed by a larger complex allocation. This
ownership copy changes no values and avoids retaining its imaginary storage.
No source-image array is retained in the diagnostic object.

Runtime includes FFT, mask construction, inverse transform, and real ownership
copy. It excludes input validation/copying and lazy artifacts. Pipeline filter
timing continues to include the full original low-pass call and uint8
conversion, while excluding pipeline freezing/exports. These different timing
boundaries are not interchangeable benchmark measurements.

High-pass methods are **not** restoration-registry entries, diagnostic results
are not pipeline `Result` objects, and no PSNR/SSIM is calculated on their
visualizations. The service adds no sharpening operation. No diagnostic export
format was introduced; raw arrays and display arrays remain distinct in memory.
They are not bundled as ordinary restoration PNGs. A future diagnostic export
must label raw units and display scaling explicitly.

## Memory and application availability

Both restoration pipelines and diagnostics retain the existing application
limits: 10,000,000 pixels and 16,384 pixels per side, checked before FFT work.
The original mathematical API remains unrestricted by those application
limits. No extra frequency-specific limit, crop, resize, or downsample was
introduced. Selected full-resolution documents were feasible on this host.

Factory results retain **32 bytes/pixel**: 320,000,000 bytes (about 305 MiB) at
the application's 10 MP limit. This is not peak working memory. Each requested
complex spectrum adds 16 bytes/pixel, each log-magnitude array adds 8, and a
visualization adds 1 if the caller retains them. FFT outputs, shifted copies,
inverse arrays, distance-grid mesh arrays, multiplication/rounding temporaries,
and library workspaces raise peak requirements substantially. Retaining all
lazy outputs or executing multiple requests concurrently increases memory.

The smoke process started with 13,689,643,008 bytes of available physical RAM.
Windows process counters recorded a **1,156,751,360-byte peak working set
(about 1.08 GiB)** during full-resolution execution and independent direct
comparisons. This includes verification arrays/imports/allocator behavior;
it is not an isolated algorithm allocation measurement or a portable upper
bound. Final working set after cleanup was 127,172,608 bytes. Concurrent jobs
and lower-memory machines require future admission/concurrency policy; the
existing pixel limit alone is not a guarantee against every memory failure.

The Studio editor remains unchanged and exposes only Median, Mean, Gaussian
spatial, and NumPy Mean. Both low-pass methods are backend-callable/exportable;
both high-pass operations are Python diagnostic APIs only. No FFT controls or
diagnostic panels were exposed. Existing AppTests continued to verify the
spatial-only editor.

Restoration exports record low-pass method names, `{"cutoff": value}`, and
`Periodic FFT` boundary metadata. Existing JSON/CSV/PNG/ZIP structures remain
unchanged. Raw spectra, masks, and signed responses are not restoration image
exports. Generic dataclass deepcopy/pickle compatibility was not claimed.

## Numerical baseline and synthetic integration tests

Started clean on `integration` at `d65ca00`, without origin synchronization.
Before implementation changes, captured **173 result/exception cases** and
**18 public signatures** outside historical outputs. Six image cases covered
constant, ramp, edge, deterministic noise, odd/even dimensions, non-square,
single-pixel, and strided/read-only inputs. Captures included all seven existing
production algorithms, mixed pipelines/exports, centered FFT and inverse,
magnitudes, all four masks, raw responses, converted low-pass images, high-pass
visualizations, invalid cutoffs/methods, and ringing numerics.

All **173 cases matched exactly** after integration: pixels, shapes/dtypes,
raw responses, masks, complex spectra, exports/member contents, exceptions,
and existing seven-method metadata/functions. All 18 signatures were unchanged.
No pre/post numerical tolerance was needed. Clock-driven timings matched;
real elapsed times and ZIP container timestamps were not equivalence targets.

New diagnostic artifacts also matched their original direct computations
exactly across the synthetic fixtures. Mathematical reconstruction properties
use `atol=1e-10, rtol=0` for FFT roundoff; complementary mask sums use
`atol=1e-15`. These property tolerances are separate from exact pre/post
equivalence. The original 256×256 square (background 64, foreground 192,
cutoff 12) retains ideal-filter undershoot/overshoot and Gaussian behavior.
The existing ringing demo output test still writes only to pytest temporary
paths; historical plots were not regenerated.

## Real development smoke verification

The following metadata-selected inputs were processed at their full dimensions:

| Source ID | Inputs | Width × height | Fixed cutoffs |
| --- | --- | --- | --- |
| `dev_clean_002` | Clean + moderate Gaussian noise | 2551 × 3295 | Ideal 40; Gaussian 80 |
| `dev_clean_008` | Clean + moderate Gaussian noise | 2400 × 3150 | Ideal 40; Gaussian 80 |

The same values were used for corresponding high-pass diagnostics. Exact paths:

```text
dataset/development/clean/dev_clean_002.png
outputs/degradations/development/gaussian_noise/moderate/dev_clean_002__gaussian_noise__moderate.png
dataset/development/clean/dev_clean_008.png
outputs/degradations/development/gaussian_noise/moderate/dev_clean_008__gaussian_noise__moderate.png
```

Metadata source linkage, hashes, split, path confinement, dimensions, and dtype
were checked before processing. Each input ran both low-pass stages, both
diagnostics, and the mixed four-stage pipeline. Across four inputs, **80 exact
artifact/intermediate comparisons passed**, including raw/complex numerical
artifacts, magnitudes, visualization, and restoration pixels. Sources remained
unchanged; outputs retained required dimensions/dtypes and immutability.
There were 12 restoration pipeline runs and eight diagnostic calls.

Single-call runtime observations across clean/noisy inputs:

| Source ID | Low-pass filter calls | Diagnostic initial computation | Mixed pipeline wall time |
| --- | --- | --- | --- |
| `dev_clean_002` | 3.56–4.03 s | 3.65–4.30 s | 7.49–7.58 s |
| `dev_clean_008` | 1.52–1.64 s | 1.49–1.83 s | 3.39–3.75 s |

Each diagnostic retained 268,977,440 bytes for document 002 or 241,920,000 bytes
for document 008. The process peak above includes direct-comparison overhead.
These are observations, not repeated benchmarks or algorithm rankings. No
formal PSNR/SSIM comparison, optimization, formal experiment, or pipeline
selection occurred. Only a JSON smoke summary was saved outside historical
outputs; no source/degradation files or historical PNGs were written.

## Tests, authorized expectation updates, and preservation

| Final run | Passed | Failed | Skipped | pytest time | Exit code |
| --- | ---: | ---: | ---: | ---: | ---: |
| New frequency integration tests | 115 | 0 | 0 | 2.64 s | 0 |
| All existing safe tests | 754 | 0 | 0 | 25.10 s | 0 |

Total: **869 passed, 0 failed, 0 skipped, 2 deferred**. The two deferred tests
read held-out image contents and were never executed:

```text
tests/test_dataset.py::test_images_and_duplicates
tests/test_dataset.py::test_manifest
```

Authorized existing-test edits were limited to:

- `test_pipeline.py::test_pending`: exact restoration set expanded to nine;
  explicitly excludes both high-pass IDs. Existing availability/unavailable
  behavior checks remain.
- `test_pipeline_parameters.py::test_production_registry_and_legacy_algorithm_constructor`:
  exact ordered registry and schema dictionary extended with the two cutoffs;
  checks required positive real cutoffs with no defaults. All prior seven
  schema entries, gamma/spatial checks, and legacy constructor checks remain.
- `test_intensity_pipeline_integration.py::test_registry_identity_and_schemas`:
  only the exact registry tuple was extended. Original intensity assertions
  and all parameterized tests remain unchanged.

AST comparison verified unchanged code outside those three functions and
preserved unrelated statements/schema entries inside them. No cases were
skipped, deleted, weakened, or marked xfail. New tests are synthetic/in-memory;
real development checks ran separately. Existing mathematical functions were
not modified. Explicit safe files/nodes and the retained held-out file-open
guard were used; native I/O paths were inspected too. Guards recorded zero
held-out access attempts. Held-out paths were excluded before content hashing.

Before/after hashes checked **672 existing files**. Only the intended pipeline
and three authorized test files changed; all 240 generated development PNGs,
original source/data/metadata/manifests, historical outputs, dependencies,
existing UI, and prior documentation were preserved.

Relevant executed commands:

```powershell
.\.venv\Scripts\python.exe .pytest_cache/phase3e_verify.py baseline
.\.venv\Scripts\python.exe .pytest_cache/phase3e_verify.py compare
.\.venv\Scripts\python.exe .pytest_cache/phase3e_verify.py focused
.\.venv\Scripts\python.exe .pytest_cache/phase3e_verify.py smoke
.\.venv\Scripts\python.exe .pytest_cache/phase3e_verify.py suite
.\.venv\Scripts\python.exe .pytest_cache/phase3e_verify.py preserve
git diff --check
git diff --stat
git status --short
```

The ignored runner/state contain exact pytest selections and per-test results.
Pre-change pickle, JUnit XML, and `frequency_smoke.json` are local temporary
evidence outside historical directories. Comparisons/preservation checks were
rerun after regression execution.

Modified files: `app_services/pipeline.py` and the three tests listed above.
New files: `app_services/frequency.py`, `tests/test_frequency_pipeline_integration.py`,
and this document. No Git staging, commits, pushes, merges, branch changes,
or origin synchronization occurred.

Remaining work is dedicated UI integration, explicit diagnostic export/display
design if desired, memory admission/concurrency policy, and separately
authorized formal evaluation. Representative equivalence and two-document
smoke coverage do not establish general restoration quality. No spatial-filter
consolidation, full UI redesign, formal Experiments 1–5, pipeline selection,
or held-out evaluation was started.
