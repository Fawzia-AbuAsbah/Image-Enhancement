# DocuRestore

Digital Image Processing semester project by **Balsam and Fawzia**, An-Najah
National University. The application restores scanned documents with classical
spatial, intensity, histogram and frequency processing. All five controlled
experiments are complete; their existing evidence is displayed without rerunning
experiments. AI assistance is disclosed in the project documentation.

## Current environment and launch

Use **Python 3.12.10**, not merely any Python 3.12 installation. Frozen MG checks
that exact Python version, its implementation hashes and the enforced NumPy,
OpenCV and Pillow versions. `requirements.txt` pins the integration dependencies.
Historical setup notes describing Python 3.13.14 are historical evidence and are
not the current installation instructions.

From the repository root in Windows PowerShell, with Python 3.12.10 installed
and registered with the Windows Python launcher:

```powershell
py -3.12 -c "import platform; assert platform.python_version() == '3.12.10', platform.python_version()"
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Do not recreate an existing verified `.venv`. If `py` is unavailable, use the
installed Python 3.12.10 executable to perform the first two commands. Activation
is optional; explicit `.venv` paths avoid execution-policy changes. Open
`http://localhost:8501`; keep the terminal running. The audit also verified a
separate headless local server on port 8519. Fresh installation commands are
instructions, not a claim that dependencies were reinstalled during final QA.

## Seven application pages

| Page | Purpose |
|---|---|
| Overview | Project workflow, frozen pipeline, dataset split and findings |
| Restoration Studio | Explicitly run frozen MG or a customizable exploratory pipeline; compare stages, score confirmed references and download results |
| Degradation Lab | Apply seeded Gaussian/impulse noise, low contrast, uneven illumination or blur to development/synthetic inputs |
| Experiment Dashboard | Read verified saved results, tables, figures, failure cases and provenance for Experiments 1–5 |
| Methodology | Image contract, mathematics, boundaries, metrics, timing and scientific limitations |
| Image Analysis | Intensity statistics, histogram/PDF/CDF, pixel neighborhoods, 4-/8-adjacency and NumPy/OpenCV equalization comparison |
| Frequency Lab | Centered spectra, masks, low-pass reconstruction and signed high-pass diagnostics |

Studio's **Frozen Final Pipeline** is immutable **Median 3×3 → Gamma 0.5**.
It loads `configs/final_pipeline_v1.json` through the existing frozen loader;
parameters, stage order and algorithms cannot be overridden. Exploratory mode
offers nine methods and up to four stages; its customized settings are not the
evaluated final pipeline. Processing runs only on explicit user action.

Uploads accept PNG/JPEG/TIFF/BMP within the existing 25 MiB, 10 MP and 16,384-pixel
side limits. Images become 2D uint8 grayscale; alpha is composited on white, EXIF
orientation is applied and only the first TIFF frame is used. Convert high-depth
images explicitly. Full-reference MSE, PSNR, SSIM and exact/tolerant Edge F1 need
a genuinely aligned clean reference; matching dimensions alone are insufficient.
Without a confirmed reference, scores remain unavailable. Download bundles retain
native input/intermediates/final, parameters, hashes, metrics and timing logs.

## Repository and existing evidence

| Location | Contents |
|---|---|
| `app.py`, `ui/`, `app_services/` | Seven-page Streamlit application and production services |
| `src/`, `spatial_filters.py`, `degradation.py`, `evaluation.py` | Canonical mathematics, degradation functions and metrics |
| `configs/final_pipeline_v1.json` | Pinned frozen MG configuration; never reformat to bypass its checksum |
| `dataset/metadata.csv`, `dataset/README.md` | 30-source provenance and fixed split: 20 development (16 clean/4 real), 10 testing (8 clean/2 real) |
| `generate_degradations.py`, `outputs/degradations/` | Development-only generation and frozen 240-variant index; reproducible PNGs are ignored |
| `experiments/` | Formal orchestration, analysis and recovery infrastructure; opening the dashboard does not invoke it |
| `outputs/experiment_2/` | Original historical Experiment 2 evidence |
| `outputs/formal_experiments/` | Completed runs, verified analyses, manifests, timing, representative figures and recovery receipts |
| `tests/`, `docs/` | Regression contracts, protocols, actual results, freeze/recovery records and QA documentation |

The dashboard has 768 Experiment 1 records, 960 historical Experiment 2 records,
1,536 Experiment 3 records, 1,536 Experiment 4 records and 388 Experiment 5
records. Experiment 3 includes 960 inherited quality records and 576 new frequency
quality records; historical timing is distinct from fresh matched timing.
Experiment 5 contains 194 inputs, 970 measured timing samples and two unpaired
real documents. Its recovery receipt describes metadata-only finalization,
preserving original failures and measurements; it is not fresh source/pixel or
ordinary runner verification.

Read the [final selection](docs/final_pipeline_selection.md),
[Experiment 4 results](docs/experiment_4_results.md),
[Experiment 5 results](docs/experiment_5_results.md),
[recovery incident](docs/experiment_5_recovery.md),
[final visual observations](docs/experiment_5_visual_review.md) and
[final QA report](docs/final_qa_report.md). Numerical CSV schemas and values are
unchanged by dashboard presentation labels.

## Safe testing

Restore missing ignored development demo inputs first using the procedure below.
The focused final-application tests and complete safe suite are:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_final_reliability.py tests/test_final_application_integration.py tests/test_formal_dashboard.py tests/test_ui_integration.py
.\.venv\Scripts\python.exe -B -m pytest -q --deselect tests/test_dataset.py::test_images_and_duplicates --deselect tests/test_dataset.py::test_manifest
```

Both excluded tests read original held-out images. Keep these exclusions even
though the authorized Experiment 5 is complete. Use synthetic/development inputs
for application tests; do not substitute unrestricted historical test commands.
Actual final-QA results and additional source-access guards are recorded in the
[QA report](docs/final_qa_report.md).

## Reproduce generated development inputs

Do not track regenerated full-resolution input PNGs or overwrite historical
indexes to make regeneration pass. The original single-degradation generator
writes the index as well as images; do not run it directly against the preserved
working evidence. Follow the complete
[guarded development recovery procedure and appendix](docs/development_setup.md#guarded-recovery-and-regression-procedure):
save the supplied recovery helper locally as `.pytest_cache/phase2b_recover.py`,
then, only when the ignored development PNG directory is absent, run:

```powershell
.\.venv\Scripts\python.exe -B .pytest_cache/phase2b_recover.py recover
```

That procedure generates in a temporary workspace, checks all metadata/output
hashes and installs only validated development PNGs, preserving the tracked
index. It refuses to replace an existing directory. Review its documented scope
before use; its historical test modes are not substitutes for the current safe
commands above.

For a separately requested reproduction of the 128 Experiment 4 mixed inputs,
after restoring their development parents, use a **new** confined destination:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.controlled4 inputs --output outputs/formal_experiments/experiment_4/inputs/local_reproduction
# Resume that same preparation only if interrupted, with identical code/environment:
.\.venv\Scripts\python.exe -B -m experiments.controlled4 inputs --output outputs/formal_experiments/experiment_4/inputs/local_reproduction --resume
```

These are input-preparation commands, not commands to rerun a formal experiment;
they were not executed during Phase 10A. Approved order, presets and seed policy
remain in [the Experiment 4 protocol](docs/experiment_4_protocol.md). Existing
formal output directories must remain unchanged. Prepared held-out inputs are
not covered by this development recovery workflow.

## Held-out safeguards and limitations

Never open, hash, upload or process original `dataset/testing/` images during
ordinary application development or QA. Formal held-out access needs separately
scoped authorization and the frozen loader/provenance gates; do not disable the
guards or regenerate authorization to replay a completed run. Do not regenerate
held-out inputs or execute ordinary held-out verification as a dashboard repair.
Use only existing verified exported artifacts to review Experiment 5. No tuning,
adaptive selection or candidate reselection is permitted from held-out evidence.

MG strongly suppresses impulse noise but does not reverse Gaussian blur. Severe
Gaussian noise with low contrast can retain mottling and fade text; Median can
lose fine strokes, Arabic dots, punctuation and illustration detail; residual
illumination remains. Already clean images and real small text can deteriorate.
PSNR/SSIM improvements do not guarantee readability or OCR accuracy. High-pass
displays are diagnostic, not restored documents. Studio timing is a single call
per stage, not the formal warmup/five-repetition benchmark or total wall time.
Student review, the final 6–10-page academic report and individual practical
defenses are separate from application readiness.
