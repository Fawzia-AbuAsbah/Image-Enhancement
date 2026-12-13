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
