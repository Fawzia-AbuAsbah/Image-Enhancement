# Final application integration — Phase 9

2026-12-18. Initial repository state: clean `integration`, HEAD
`1d720579f0df7edb01e2ecbd70d1b3d494d5ac48`, synchronized with the local
`origin/integration` tracking reference. No fetch or Git write was performed.

## Integrated behavior

The existing seven pages, navigation, colors and application entry point are
preserved. Restoration Studio now offers **Frozen Final Pipeline** alongside
the existing default **Exploratory pipeline**. Frozen mode calls the existing
`frozen_stages`/`run_frozen` loader and registry; it provides no stage or parameter
editors. It displays input, Median intermediate and final MG, matched details,
single-call stage timing, genuine-reference metrics when confirmed, and existing
full-resolution downloads. Frozen provenance is recorded in the export's source
metadata, and the exact frozen JSON can be downloaded independently. Changing
modes invalidates stale results and downloads. Exploratory settings are retained
but explicitly distinguished from the evaluated final pipeline.

The dashboard retains Experiments 1–3 and adds:

- Experiment 4: all 12 configurations; pooled and cell quality; original
  baseline/added-stage/simplicity gates; ablations; unchanged n=15 recommendation;
  matched runtime; saved success/failure contact sheets and visual index.
- Experiment 5: separate single, mixed, clean-control and unpaired sections;
  original before/after metrics, improvement counts, cells, document summaries,
  disagreements, matched development/test comparisons, timing and saved figures.
  Clean-control infinite PSNR and negative-infinite change remain explicit.
  Neither real document receives fabricated full-reference metrics.
- Explicit metadata-only recovery interpretation: two retained historical
  failures, zero unresolved failures, 388 checkpoints, 194 attempts, 305 exported
  artifacts, 61 representatives and 122 native stage images, as recorded in the
  receipt. The UI checks its checksum and completed manifest/analysis identity
  linkage; it does not repeat source/pixel/numerical verification.

Small CSVs and selected PNGs use bounded Streamlit caches. Figure/table hashes
are compared with the existing analysis inventory before display; Experiment 5
cache tokens include the recovered manifest and receipt. Path traversal is
rejected. Missing or inconsistent artifacts produce local messages, never a
fallback experiment or processing run. No new scientific figures are generated.

Overview and Methodology now describe all five completed experiments, the
20-development/10-testing source split (16/8 clean and 4/2 real), development-only
selection before freeze, and honest paired/unpaired conclusions. Earlier
historical quality and timing provenance remains distinct from fresh timing.

The [final visual review document](experiment_5_visual_review.md) records the
owner's supplied AI-assisted observations for V60/V61/V17/V26/V06/V09. It does not
assert a reviewer identity, OCR score, exhaustive preservation or final human
application approval.

## Verification

- Focused command, run under an ignored audit wrapper blocking all original
  held-out and generated held-out input reads:
  `python -B .pytest_cache/phase9_audit.py test -q tests/test_final_application_integration.py tests/test_formal_dashboard.py tests/test_ui_integration.py`.
  **39 passed in 34.76 seconds.** After clarifying the displayed two-stage
  ablation wording, the same focused suite passed again: **39 passed in 31.14
  seconds**. An earlier attempt failed during collection
  because the wrapper omitted the project import path; this was corrected before
  the successful test run.
- Complete safe suite, run through the same source-access-blocking wrapper:
  **1,163 passed, 2 deselected, 11 warnings in 168.42 seconds**. Both actual
  held-out reader tests were excluded: `tests/test_dataset.py::test_images_and_duplicates`
  and `tests/test_dataset.py::test_manifest`. The warnings are NumPy's existing
  optional-PyYAML configuration-output notice in `tests/test_experiment_5.py`;
  no dependency was installed or changed.
- `git diff --check` passed. Git reported ordinary LF/CRLF checkout notices;
  frozen JSON/configuration bytes remain unchanged.
- Tests exercise synthetic Studio input, exact frozen stage arrays, read-only
  configuration controls, confirmed-reference versus unavailable metrics, output
  labels, full-resolution exports/provenance, mode invalidation, exploratory
  compatibility, saved tables/figures, receipt tampering, missing-artifact handling
  and processing functions patched to fail during dashboard opening.
- Original held-out source contents and generated held-out inputs were not read,
  hashed, decoded, displayed or processed. Synthetic/development processing in
  application tests is distinct from running an experiment. No experiment was
  rerun and no new restoration evidence was generated.

Manual safe-suite command, from the project directory:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q --deselect tests/test_dataset.py::test_images_and_duplicates --deselect tests/test_dataset.py::test_manifest
```

### Interface screenshots and remaining review

**No new interface screenshots are available from this session.** Launch of the
local Streamlit server for headless-browser screenshots was rejected at the
execution approval step. It was not retried or bypassed. Automated Streamlit
AppTest verification is not a browser screenshot or a human visual sign-off.
Screenshot capture and final human application review remain outstanding.

The owner can launch the app locally:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Capture Overview; Studio in Frozen Final Pipeline mode after an approved
development demo run (input/Median/final); Experiment 4 pooled configurations;
Experiment 5 paired and unpaired tabs; and Methodology. Review desktop and narrow
layouts, downloads and matched-detail controls. These requested screenshots must
come from the actual integrated interface; existing scientific PNGs are not
substitutes. Do not upload or select original held-out source images.

## Preservation

Frozen configuration SHA-256 remains
`80749f0500e1ede84708968ea6b5490f57c8a29ad735e87b7b6c1d675c17cc45`.
The nine frozen implementation paths were inspected before editing. None was
modified; the frozen loader, original runners and dependency requirements also
remain unchanged.

An ignored SHA-256 preservation baseline covers 6,403 pre-existing tracked files,
excluding original `dataset/testing/` contents and generated held-out input PNGs.
Comparison finds only the five intended existing application/test edits listed
below. Every other inventoried file, including previous documentation, historical
outputs, dataset manifests and frozen implementations/configuration, is byte-for-
byte unchanged. This is not a claim of fresh held-out source hash verification:
those files were deliberately excluded and no code wrote to dataset paths.

## Changed files and manual commit groups

Modified: `app_services/experiments.py`, `ui/experiment_dashboard.py`,
`ui/pages.py`, `ui/workspaces.py`, `tests/test_formal_dashboard.py`.

Created: `ui/final_experiment_dashboard.py`,
`tests/test_final_application_integration.py`,
`docs/experiment_5_visual_review.md`, `docs/final_application_integration.md`.
Ignored audit helpers under `.pytest_cache/` are not deliverables and must not be
staged. No historical output, dataset, frozen configuration, algorithm, metric or
requirement file is part of these commit groups.

After human application review, recommended manual commands are:

```powershell
git add -- app_services/experiments.py ui/experiment_dashboard.py ui/final_experiment_dashboard.py ui/pages.py ui/workspaces.py tests/test_formal_dashboard.py tests/test_final_application_integration.py
git commit -m "Integrate frozen MG and final experimental evidence into Streamlit"

git add -- docs/experiment_5_visual_review.md docs/final_application_integration.md
git commit -m "Document final visual observations and application integration"
```

These commands were not executed. Final human application approval and screenshot
review remain pending. No tuning, adaptive selection, new freeze or experiment
execution is authorized or performed by this integration.

## Known scientific and presentation limits

MG is the best overall fixed configuration among those evaluated, not a universal
restoration solution. Severe Gaussian/low-contrast text can fade; Median can lose
fine strokes, Arabic marks and illustration detail; illumination gradients remain;
blur is not reversed; clean controls and real small text can deteriorate. PSNR,
SSIM and tolerant edges do not certify readability. The real documents have no
aligned references. Small cohorts, fixed noise realizations and descriptive
aggregates support neither OCR accuracy nor statistical-equivalence claims.
Studio timing is one call per stage, not the formal warmup/five-repetition
benchmark. Formal algorithm timing excludes metrics/I/O/export and frozen-loader
validation; interrupted wall time and metadata recovery have separate scopes.
