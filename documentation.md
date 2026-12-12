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
