# Final application reliability and usability — Phase 10A

Date: 2026-12-18. **READY FOR HUMAN APPLICATION REVIEW.** The scoped application
fixes and verification are complete. This is not final academic submission
approval, a new pipeline freeze or permission to rerun any experiment.

The existing uncommitted Phase 9 changes were preserved. No branch/index/history
write, dependency installation, original held-out access or formal experiment
execution was performed. A separate guarded local server on port 8519 was used;
the owner's port 8501 was not replaced.

## Findings and corrections

| Issue | Established evidence / root cause | Action and result |
|---|---|---|
| Preview HTTP 404s | A registered synthetic Studio preview returned HTTP 200; after switching to Methodology, that now-unreferenced URL returned 404; returning to Studio registered its images again and all loaded. Installed Streamlit `MediaFileManager` removes orphaned media, and its ScriptRunner clears session references on full reruns. | No speculative application rendering/cache change. An intentionally delayed preview request reproduced an obsolete-URL 404 after leaving Studio, while the active Methodology page remained intact. No persistent visible defect was reproduced. |
| Selected experiment reset | The Study selector was backed only by its widget key. Streamlit discards widget state when that page is unmounted; no durable selection existed in the application's `prefs`. | Retained the existing `formal_study` widget key and added its durable preference, callback and initial/default synchronization using the existing state architecture. All five studies now survive leaving and returning. |
| Technical table headers | Canonical CSV names such as `config_id`, `edge_f1_t0_mean` and `runtime_median_ms_median` were displayed directly. | Added `ui/evidence_tables.py` and display-only `column_config` labels across both dashboard renderers. Configuration, exact/tolerant edges, document means, timing units and gates are clearer. Values, dtypes, canonical DataFrame keys and CSV downloads remain unchanged. Unfamiliar statistical qualifiers remain explicit. |
| Outdated current onboarding | The root README was minimal, while historical root documentation contains Python 3.13.14 setup instructions incompatible with the frozen environment. | Replaced the current README with Python 3.12.10 setup, launch/pages/modes, repository/evidence locations, safe tests, guarded development-input recovery, held-out restrictions and limitations. Historical documentation was not rewritten. |

## Media investigation and remaining uncertainty

The prior audit observed preview-resource 404s during navigation but no persistent
broken displayed image; its three fresh Overview/Studio return cycles passed.
Phase 10A established the lifecycle mechanism independently:

1. `http://127.0.0.1:8519/media/0b4fa27d1bc4c7c87dde40ab89120988.jpg`
   was an active synthetic Studio preview and returned 200.
2. After leaving Studio for Methodology, a direct request to the obsolete URL
   returned 404. On return, all seven rendered Studio image elements loaded.
3. Using Chrome request interception, one request for that exact synthetic
   preview was deliberately held until navigation to Methodology completed,
   then released. It returned 404. The active page's images all loaded.
4. Interception was disabled. Five ordinary frozen rerun → Overview navigation
   cycles, with browser cache disabled, had all Studio images loaded and no
   recorded network/console errors. Three earlier ordinary return cycles also
   passed. The subsequent seven-page desktop/mobile re-audit recorded no errors.

The forced 404 is a **diagnostic reproduction of an obsolete request**, not a
natural application failure or evidence that a currently displayed image broke.
The precise timing of every original audit 404 cannot be reconstructed from its
logs. A rare visible race outside the bounded checks is not ruled out. Errors
were neither suppressed nor filtered to claim success; forced and natural cases
are reported separately. No inline-image workaround, media-manager patch,
dependency change or application architecture change was justified.

## Automated verification

Commands below were run using the ignored
`.pytest_cache/phase10a_audit.py test` wrapper. Its Python file-open guard rejects
original `dataset/testing/` content and generated Experiment 5 input PNGs. The
two actual held-out dataset readers remained deselected. The guard is an
additional Python-level safeguard, not a claim of universal native-I/O tracing.

| Verification | Actual result |
|---|---|
| Focused reliability, final integration, dashboard and UI suite | **46 passed in 46.68 seconds** |
| Complete safe regression suite | **1,170 passed, 2 deselected, 11 warnings in 188.64 seconds** |
| Existing frozen loader/configuration/implementation/dependency checks | Passed; exact stages remain `median(kernel_size=3)` then `gamma(gamma=0.5)` |
| Python / pip consistency | **Python 3.12.10**; `pip check`: **No broken requirements found** |
| Saved evidence | All **45 dashboard-listed figures** and all whitelisted Experiment 4/5 tables passed existing inventory-hash checks; recovered Experiment 5 receipt still reports zero unresolved failures |
| Whitespace / manual split patch | `git diff --check` and read-only `git apply --reverse --check .pytest_cache/phase10a_dashboard.patch` passed |

The first focused attempt found one failure with 45 passes: selecting the already
default Experiment 1 does not invoke a change callback, so its initial durable
preference was absent. Explicit initial/default synchronization corrected that
case; the complete focused rerun and safe suite then passed. The 11 safe-suite
warnings are the existing NumPy optional-PyYAML configuration-output notices in
`tests/test_experiment_5.py`; no package was added to silence them.

Equivalent ordinary commands, retaining both exclusions:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_final_reliability.py tests/test_final_application_integration.py tests/test_formal_dashboard.py tests/test_ui_integration.py
.\.venv\Scripts\python.exe -B -m pytest -q --deselect tests/test_dataset.py::test_images_and_duplicates --deselect tests/test_dataset.py::test_manifest
```

Tests cover all five Study selections through Overview and Methodology unmounts,
unchanged canonical DataFrame columns, unmodified values/infinities/dtypes/CSV
serialization, distinct exact/tolerant-edge labels and the existing frozen,
exploratory, missing-artifact, unpaired-reference and recovery contracts.

## Browser re-audit and screenshots

Chrome was automated through its local DevTools protocol; Playwright/Selenium
were not installed. A **128×96 synthetic grayscale PNG** was used for processing;
development demos and existing verified figures were the only other image
evidence displayed. No original held-out or generated held-out input was read.

| Check | Result |
|---|---|
| Study selection 1–5 → Overview → Dashboard | All five returned to the selected experiment |
| Frozen pipeline | Two fixed stages ran and both intermediate/final previews loaded |
| Exploratory pipeline | Gamma 0.8 plus a second stage ran successfully; mode remains distinct |
| All seven pages, 1600×1100 | Zero Streamlit exceptions, zero broken displayed images, no page-level horizontal overflow |
| All seven pages, 390×844 | Same result; sidebar navigation and layout remained usable |
| Display labels / download | Readable Experiment 4 headers displayed; downloaded pooled-summary CSV retained `config_id`, original statistical keys and original export schema |
| Saved evidence | All five study inventories remained available; scientific values/provenance were not recomputed |

Actual screenshot directory:
`C:\Users\youse\AppData\Local\Temp\DocuRestore_Phase10A_20261218\`.
It contains the media diagnostic, new headers, custom/frozen runs, and fourteen
page screenshots named `06_desktop_<page>.png` / `07_mobile_<page>.png`.
These are new real browser captures, not synthetic interface illustrations.
They are outside historical evidence directories. The earlier audit screenshots
remain in `DocuRestore_Audit_20261218` and were not overwritten.

Fresh environment installation and regeneration commands in README were checked
against implemented entry points/documentation, **not executed**. Cross-browser,
physical-phone, exhaustive parameter/extreme-size and unrestricted held-out
testing are outside this bounded QA. Wide scientific tables still use normal
horizontal scrolling; no unrelated layout redesign was introduced.

## Preservation and file inventory

Frozen JSON SHA-256 remains:
`80749f0500e1ede84708968ea6b5490f57c8a29ad735e87b7b6c1d675c17cc45`.
All nine frozen implementation hashes and enforced versions remain valid.

A new pre-edit SHA-256 inventory included **6,407 existing tracked/untracked
nonignored files**, including the pending Phase 9 artifacts. Original testing
images and generated held-out input PNGs were excluded from hashing. Comparison
found changes only to `README.md`, `ui/experiment_dashboard.py` and
`ui/final_experiment_dashboard.py`. Other inventoried data, results, manifests,
previous documentation and implementations are byte-for-byte unchanged.
This does not claim fresh held-out source-image integrity verification.

Phase 10A modified those three files and created:

- `ui/evidence_tables.py`
- `tests/test_final_reliability.py`
- `docs/final_qa_report.md`

Ignored `.pytest_cache/phase10a_audit.py`, its preservation snapshot and the
manual split patch below are local audit artifacts, not production code or files
to stage. Temporary browser fixtures/screenshots/downloads are not historical
scientific results.

## Exact recommended manual commit groups

**No commands in this section were executed.** Phase 9 is still uncommitted, and
both phases edit the same two dashboard files. Whole-file staging alone would
mix the phases. An ignored patch, `.pytest_cache/phase10a_dashboard.patch`, was
therefore generated for **only** the Phase 10A changes in those two shared files.
Reversing it reconstructs their exact pre-Phase-10A bytes, independently checked
against the new preservation baseline. Its reverse applicability was checked
read-only. No Git index was modified by that check.

The following sequence keeps separate, coherent phase commits without altering
the current working files. It assumes the index is initially unstaged, the
reviewed working files are unchanged, and the ignored patch still exists. Stop
if a check fails; do not force application. These instructions supersede the
earlier Phase 9 whole-file staging suggestions for the shared dashboard files.

**Group 1 — Phase 9 application integration and focused tests:**

```powershell
git status --short
git add -- app_services/experiments.py ui/experiment_dashboard.py ui/final_experiment_dashboard.py ui/pages.py ui/workspaces.py tests/test_formal_dashboard.py tests/test_final_application_integration.py
git apply --cached --reverse --check .pytest_cache/phase10a_dashboard.patch
git apply --cached --reverse .pytest_cache/phase10a_dashboard.patch
git diff --cached --check
git diff --cached --stat
git commit -m "Integrate frozen MG and five formal experiments into Streamlit"
```

The reverse operation above is **index-only**, leaving Phase 10A modifications in
the working tree. The Phase 9 version has no dependency on the new label helper.

**Group 2 — Phase 9 documentation:**

```powershell
git add -- docs/experiment_5_visual_review.md docs/final_application_integration.md
git diff --cached --check
git commit -m "Document final visual observations and application integration"
```

**Group 3 — Phase 10A dashboard reliability and presentation:**

```powershell
git add -- ui/experiment_dashboard.py ui/final_experiment_dashboard.py ui/evidence_tables.py tests/test_final_reliability.py
git diff --cached --check
git commit -m "Retain dashboard study selection and clarify evidence table labels"
```

**Group 4 — Phase 10A current quick-start and actual QA evidence:**

```powershell
git add -- README.md docs/final_qa_report.md
git diff --cached --check
git commit -m "Update current quick-start and document final reliability verification"
```

Review each staged diff before committing. Do not add `.pytest_cache`, generated
inputs, frozen configuration or historical outputs to these groups. No push,
merge, branch change or academic-report generation is part of Phase 10A.

## Final readiness and limits

The targeted application work is ready for human review and manual commits.
No confirmed blocking rendering defect remains in the exercised workflows;
obsolete media URLs can still legitimately return 404 after their page disappears.
The original rare timing event is not claimed fully diagnosed or universally
eliminated. The fixed MG pipeline retains all documented scientific limitations.
The final 6–10-page academic report, joint contribution/disclosure review and
individual practical defenses remain separate pending work.
