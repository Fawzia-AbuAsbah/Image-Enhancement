# Spatial filter consolidation — Phase 3F

Balsam's integration work starts at `a4ae136e881978d69ef45c626080848e1eb8458f`,
after Fawzia's Phase 3E. Codex performed the implementation and automated
verification. Independent review is pending.

## Compatibility decision

Experiment 3 keeps its three public adapters in `experiments/experiment_3.py`.
Each validates the image first and kernel second, then calls the corresponding
`spatial_filters.py` function. Category 2 means equivalent for the historical
configurations, with different public validation or parameter policies.

| Experiment 3 function | Original operation | Canonical behavior | Category |
|---|---|---|---|
| `mean_filter(image, kernel_size=3)` | cv2.blur | Reflect101, normalized square mean | 2 |
| `median_filter(image, kernel_size=3)` | cv2.medianBlur | Replicate, square median | 2 |
| `gaussian_filter(image, kernel_size=3)` | cv2.GaussianBlur, sigmaX=0 | Reflect101, sigmaX=sigmaY=0.0 (automatic) | 2 |

OpenCV's default linear filter border equals Reflect101. Median uses implicit
replication. All accept nonempty 2D uint8 NumPy arrays including smaller-than-
kernel, strided and read-only inputs. Outputs are independent uint8 arrays
of unchanged dimensions. No conversion or in-place writes are needed.

Experiment 3 accepts Python and NumPy integers, odd and at least 3, including
9. It raises ValueError for invalid images and kernels, including booleans.
The canonical API also permits 1, uses TypeError for wrong types and ValueError
for invalid dimensions or ranges, and accepts finite nonnegative Gaussian
sigma. Explicit sigma remains exclusive to the canonical API. OpenCV resource
and kernel limits still apply. No additional size cap was introduced.

`get_methods()` binds each family at 3, 5 and 7 for evaluation and benchmarking.
Existing Experiment 3 tests cover properties, constants, impulses, known mean,
OpenCV Gaussian, dispatch and synthetic experiment output. New tests check
signatures, validation order, delegation, explicit sigma, borders, immutability
and full-resolution dispatch. The separate floating-point Gaussian degradation,
Sobel derivatives, signed NumPy convolution with kernel flipping, and NumPy
mean retain their distinct roles. No other duplicate restoration calls were found.

## Numerical evidence

On Windows x64 with Python 3.12.10 and the 52 pinned packages, the review
runner saved pixel arrays before editing. For each of 19 inputs it compared
the nine historical calls to canonical outputs and nine explicit Gaussian
calls (0.5, 1.3, 2.0 at each size) to OpenCV. A fresh process compared the
new outputs to those saved arrays and repeated the independent checks.

Inputs were a gradient, constant, checkerboard, corner impulse, single row,
single column, tiny matrix, reversed strided view, synthetic text, read-only
array and nine full-resolution development images. IDs dev_clean_002,
dev_clean_008 and dev_clean_012 each supplied a clean source and moderate
Gaussian noise and salt-and-pepper variants.

All 342 before/after comparisons were exact, including 162 full-resolution
cases. Maximum and mean absolute differences and different pixel counts were
zero. Shape, dtype, input snapshots and 27 invalid-call exception records
matched. The review CSVs retain pixel hashes and the original implementation.
These checks establish compatibility on the tested inputs only.

## Reproduction and history

Run from the repository root in the isolated environment described in
`development_setup.md` (local directory here is `.venv-integration`).

```powershell
.\.venv-integration\Scripts\python.exe -m pytest tests/ -v --deselect=tests/test_dataset.py::test_images_and_duplicates --deselect=tests/test_dataset.py::test_manifest
.\.venv-integration\Scripts\python.exe -m experiments.analyze_experiment_2 --check --replay
```

The baseline collected 871 and passed 869. The final run collected 879 and
passed 877, retaining every baseline ID and adding eight. Both had two
deselections, zero failures and zero skips. Existing tests exercised four
spatial entries, legacy and mapping parameters, mixed intensity and frequency
stages, intermediates, timings and export serialization.

All 20 development source hashes and 240 generated variants matched, including
deterministic encoded replay of every variant. Held-out content stayed excluded.
Experiment 2 checks covered 864 restorations, 96 baselines, 4,320 historical
samples, 26 tables and three representative restorations with their baselines.
The output tree contains 45 files. No formal experiments ran and no historical
output was rewritten. Runtime equivalence and restoration quality were not assessed.
