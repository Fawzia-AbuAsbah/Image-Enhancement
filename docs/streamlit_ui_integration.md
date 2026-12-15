# DocuRestore · Phase 4 UI integration

Starting commit 8cf28c84cfa722a4bfd6f19f02ee5624f7ee49df on integration.
Balsam's original application, development data, degradation and spatial
methods, evaluation and Experiment 2 remain in use. Fawzia developed the
analysis, histogram, intensity and frequency algorithms and earlier integration
through 3E. The 3F adapters and 3G numerical fix remain unchanged. Codex
assisted Balsam's Phase 4 implementation, testing and documentation.
Independent review is pending.

## Run locally

Use the repository root and Python 3.12.10 with the 52 requirements pins.
The approved isolated interpreter is used below.

```powershell
$p = ".\.venv-integration\Scripts\python.exe"
& $p -m pip check
& $p -m streamlit run app.py --server.address 127.0.0.1 --server.port 8525
```

The server is local. Use a free port if occupied. Demos require the existing
clean 002, 008 and 012 documents and moderate salt-and-pepper variants plus
both indexes. Uploads work without demos. The 25 MiB, 10 MP and 16,384 px
side limits and grayscale conversion remain in image_io. No source resizing
is performed for computation.

## Seven pages

1. Overview introduces the workflow and reads the existing inventory.
2. Image Analysis uses analyze_image and the histogram services for 256 bins,
   PDF, CDF, mapping and NumPy/OpenCV differences. Choose a demo, upload,
   Studio input or completed Studio final. Select Analyze image, then choose a
   zero-based center, four or eight neighbors and inclusive intensity range.
   Both center and neighbor must be in V. The grid is clipped at boundaries.
3. Restoration Studio runs one to four stages on demand. The registry supplies
   labels, schema defaults, choices and validation. Spatial filters take 3/5/7,
   Gaussian sigma zero is automatic. Gamma defaults to one. Stretch and
   histogram equalization have empty mappings. Both low-pass methods require
   a positive radius in centered FFT bins. 40 is an editable UI starting
   value only. Steps are 0.25 bins and 0.01 for gamma and sigma. No upper
   numerical cap was added. Zero gamma or cutoff fails validation. Repeated
   stages retain separate IDs through moves. Changing methods resets their
   controls. Inspect selected intermediates, matched crops, input and final
   distributions, timings and aligned-reference scores. Failure preserves
   only the completed prefix for inspection. Prepare downloads explicitly.
4. Degradation Lab retains five methods, presets, custom controls and seeds.
   Transfer a copy to Studio and opt into using the clean source separately.
5. Frequency Lab displays full-resolution analysis through bounded previews.
   Low-pass uses the approved centered FFT, mask, inverse and uint8 conversion.
   High-pass uses analyze_highpass. The signed range and at most 5×5 raw
   samples near a strongest response supplement the neutral-gray display.
   Neither the diagnostic nor its visualization is scored or sent to Studio.
6. Experiment Dashboard keeps Balsam's approved development Experiment 2
   separate from preliminary synthetic Experiments 1 and 3. No new rankings,
   experiments or final selection were made.
7. Methodology retains the convolution example and adds adjacency, tone
   mapping, frequency conventions, stability and evaluation limitations.

## Services and lifetime

app.py routes the seven pages. ui/components.py owns shared controls and
session initialization. ui/workspaces.py binds parameter mappings, runs the
production pipeline and preserves the restoration ZIP schema. ui/inspection.py
presents analysis and frequency results. ui/pages.py owns public pages.
Only historical tables are cached across sessions. Uploaded images and
results live in session memory. Clear workspace clears all app state.
Source tokens and settings gate each output. Navigation discards diagnostic,
equalization and download buffers. A Studio edit invalidates completed output
and exports. Reference confirmation is keyed to both documents. A mismatch
allows unscored processing. Reference inclusion is opt-in. Metrics remain
unavailable without alignment, SSIM requires at least 7×7, and JSON encodes
missing scores as null and infinite PSNR as "inf".

app_services/diagnostics.py uses a nonblocking process-local lock shared with
frequency stages in Studio. It stores no documents and releases on exceptions.
Admission estimates 192 bytes/pixel plus 64 MiB for FFT arrays, display
temporaries and overhead. This allows headroom over the 3G isolated results
and the 32 bytes/pixel held by the core high-pass object. On Windows the
budget is two thirds of GlobalMemoryStatusEx available physical RAM. Unknown
availability uses 512 MiB, which can reject large inputs. This estimate is
a conservative policy, not a memory guarantee. No automatic downsampling
or retry occurs. Raw complex arrays are local to a filter call. Only preview
PNGs, scalar metadata and the small signed sample patch persist. A widget
rerun or preparing a ZIP does not call the FFT again.

Diagnostic ZIP v1 contains full grayscale input.png, spectrum_preview.png,
filter_mask.png, filtered_spectrum_preview.png, visualization.png,
diagnostic_config.json and README.txt. Shape arrays are height then width.
The input hash uses str(shape) followed by C-order bytes. The configuration
stores method, pass band, cutoff, units, timing, normalization, dimensions,
software versions, resource estimate and response range. Spectra use log1p
magnitude with separate min-max contrast. Masks map gain to 0–255. Area
resampling caps the longest display side at 960 px. Signed high-pass is
scaled by its peak magnitude around 128, with near-zero response neutral.
PNG previews cannot recover raw floating-point arrays. No diagnostic PSNR
or SSIM is included. The original processing ZIP contract is unchanged.

## Verification

```powershell
& $p -m pytest tests/ -v --durations=20 --deselect=tests/test_dataset.py::test_images_and_duplicates --deselect=tests/test_dataset.py::test_manifest
& $p -m experiments.analyze_experiment_2 --check --replay
```

Baseline 919 collected, 917 passed in 37.36 s. Final 933 collected, 931
passed in 45.51 s. Both had zero failures, zero skips and two intentional
held-out deselections. The two registry assertions in the frequency and
intensity integration suites now expect all nine. The intensity Studio test
was renamed and still verifies execution. Fourteen added cases cover adapters,
session separation, tiny inputs, reference privacy, guard release and exports.
The measured full-resolution development cases and Chrome workflows are
documented in outputs/ui_integration_review/verification.md and measurements.json.
The largest isolated Phase 4 diagnostic peak was about 765 MiB on 008.
Application lifetime peak was about 860 MiB. These are single-session Windows
observations. Multi-user capacity, other browsers and exhaustive device
coverage remain unverified. Formal shared experiments and later phases remain pending.
