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
