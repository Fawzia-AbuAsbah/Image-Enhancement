# Controlled Experiment 4 — implementation and preflight

Starting state: clean `integration` at `876a62b`. The user approved the exact
[Experiment 4 protocol](experiment_4_protocol.md) and numerical decisions, then
authorized implementation, preparation of all 128 mixed inputs, and a bounded
development-only smoke. The older protocol's “awaiting approval” heading is its
historical preparation status; it has not been rewritten. **The full experiment
has not been run. No pipeline has been selected or frozen.**

## Implemented scope

New package `experiments/controlled4/` reuses existing infrastructure without
editing it:

| Module | Responsibility |
|---|---|
| `design.py` | Fixed M/G/S definitions, three orders, five ablations, exact matrix, practical margins and deterministic schedule |
| `inputs.py` | Separate mixed-input generation, immutable source/parent links, byte/pixel verification, deterministic replay and resumable generation |
| `runner.py` | Production `Stage` parameter validation and registry operations, streaming complete-sequence timing, formal atomic checkpoint store, identity/recovery and resource monitoring |
| `analysis.py` | Canonical paired differences and equal-document summaries, shared-finite-cohort metric rankings, exact harm/added-stage/simplicity rules and explicit n=15 sensitivity |
| `exports.py` | Approved deterministic representative selection, streaming intermediate PNGs, matched page/detail/boundary comparisons, histograms and replay checks |
| `verify.py` | Read-only checkpoint/checksum, CSV/order, input/config/code, timing, prefix-hash inventory, resource and representative checks |
| `__main__.py` | Explicit plan, inputs, smoke, full, verify, analyze and recover-lock commands |
| `__init__.py` | Package declaration; no execution on import |

The numerical sequence calls the unchanged production registry methods rather
than the interactive Studio `run` wrapper, which retains full stage histories
and measures stages separately. All eleven sequences are tested against the
production pipeline's exact outputs. Parameters resolve before timing; every
timed call starts from the original mixed input and executes the entire order.
No prefix outputs, FFTs, metrics or previous calls are cached inside benchmarks.
One warmup and five samples use unchanged `evaluation.measure_runtime`; scoring
uses the existing canonical evaluator and formal score/edge adapter.

The full plan is **128 baselines + 384 singles + 640 pairs + 384 triples =
1,536 records**. Its 1,408 processed cases yield **7,040 samples, 8,448 successful
sequence calls and 16,896 primitive stage invocations**. Controls are M/G/S,
MG/MS/SM/GS/SG; primary orders are MGS/MSG/SMG. All quality and timing provenance
is new. Historical single-defect scores/timings are never reused on mixed inputs.

## Mixed inputs and reproducibility

Prepared input namespace:

`outputs/formal_experiments/experiment_4/inputs/phase5f_inputs/`

The separate input namespace permits reuse of the same verified 128 files by
the smoke and a later formal run without duplicating them in each run archive.
It contains `generation_manifest.json`, `combined_manifest.csv` and 128 PNGs.
No frozen dataset, historical variant or original degradation index is written.

Every input uses **clean → existing frozen intensity variant → new noise**.
The cross-product and exact parameters are those approved: 16 references × two
noise families × two intensity families × moderate/severe joint profiles.
Moderate uses sigma 15 / impulse .05 and contrast .50 / illumination .40;
severe uses sigma 30 / impulse .10 and contrast .25 / illumination .60. Gaussian
mean is zero, salt ratio .5, shading horizontal. Existing local RNG functions
use master 42 and the existing big-endian first-64-bit SHA-256 source/noise
effective seed, shared across intensity families and severity profiles.

Generation checks frozen metadata, source and parent provenance; every new
encoded PNG and decoded native uint8 array is hashed. All 128 are independently
regenerated from verified parents and compared by pixel hash. Input manifests
freeze generation code and NumPy/OpenCV versions. Strict path confinement and
the existing held-out audit guard precede image access. Completed input records
must match the CSV, approved parameters, seeds, generation order and parent links.

Actual preparation: **128/128 generated and independently replay-verified in
162.13 seconds; 515,901,599 PNG bytes (~492 MiB); zero held-out access attempts.**
Generation's recorded time is preparation work, not formal restoration runtime.

## Intermediate hashes without benchmark histories

The approved matrix is closed under nonempty prefixes: for example, M and MG
are independently measured controls for MGS, while S and SM are controls for
SMG. Thus every intermediate can be identified by its same-input prefix
control's final pixel hash. No extra computation or retained full-resolution
history is needed inside numerical timing.

Each immutable checkpoint stores its own final hash and exact prefix case IDs.
`stage_hash_inventory.csv` and the CSV projection resolve those links after
the corresponding controls commit. During a paused input, unresolved links are
explicitly `pending_prefix_controls`; completion requires all links resolved.
No successful checkpoint is rewritten to fill a later dependency. The original
checksum-protected transactions and prefix references remain authoritative.
Representative replay checks the **actual stage pixels** against every resolved
hash. Synthetic tests also verify prefix equivalence. The earlier operational
buffer question was resolved this way: the implementation retains no stage
histories in benchmarks and makes no extra all-case provenance replay.

## Checkpoints, resume and analysis

Run identity freezes the full configuration/order, input inventory, code and
requirements/protocol hashes, numerical environment, thread settings and stage-
hash policy. Operational timestamps/resources are not mutable identity fields.
The existing exclusive lock, atomic checksummed result-plus-five-sample bundles,
duplicate prevention and partial-transaction quarantine are reused. Completed
runs are immutable; changed inputs/code/environment require a different run.
An interrupted in-flight case restarts all six calls under a new attempt ID.
Aborted/failed attempts remain in the manifest separately from successful data,
with resolution links; their unknown interrupted-call counts are not presented
as successful-design calls. Export-only recovery preserves numerical checkpoints.

`analyze` accepts only a fully verified **full** run and a new analysis directory.
It writes cell/noise/intensity/profile/pooled/document summaries, paired
differences and win/tie/loss counts, separate metric rankings and a development
review record. MSE changes improve downward; other quality gains upward.
Missing/infinite values retain counts and statuses. Shared finite document
cohorts are disclosed in rankings; selection cannot hide incomplete coverage.

The primary decision uses all 16 documents with equal weight after averaging
their eight cells. The same procedure is rerun from rows excluding only
`dev_clean_001` (n=15), not by deleting a summary row. The exact approved gates
are encoded: pooled SSIM gain ≥.005; every-cell SSIM ≥−.010, exact F1 ≥−.020,
PSNR ≥−.5 dB; triples need ≥.005 SSIM over each proper deletion and pass the
same harm margins. Simpler eligible controls use .005 SSIM / .5 dB PSNR /
.010 exact-F1 noninferiority margins pooled and in every cell. Ranking/ties,
stage-count preference and baseline/no-improvement rejection follow the protocol.
Floating comparisons allow only 1e-12 arithmetic tolerance at boundary values.

These are practical engineering tolerances, **not statistical equivalence or
significance claims**. Nonfinite gate comparisons require an amendment; they
are not silently omitted. Changed n=15 selection and erased legible characters
block automatic freeze. Visual review defaults to pending; human approval is
always required. There is no pipeline-freeze command or per-cell oracle.
No real Experiment 4 development-selection analysis was executed in this phase.

## Representative retention

The exact approved anchor/extrema/tolerance rules and stable-ID ties are used.
At most 37 selected triples retain all three native stage images; matched best
proper ablations retain final images, plus nine anchor single-control finals:
at most 157 native PNGs, 83 replay sequences and 194 replay primitive calls.
Replay, plotting and histogram work are outside benchmark/sample/evaluation
counts. Missing eligible categories are recorded explicitly. Every artifact has
case/stage/reason and encoded/pixel provenance; retained native pixels are
verified. Page previews, fixed native 256×256 interior/boundary crops and
absolute residuals share display scales. Histogram vectors describe reference,
input and all retained triple stages. Human observations remain pending until
actually made; no OCR or readability claims are fabricated.

## Actual smoke and validation

Engineering smoke namespace:
`outputs/formal_experiments/experiment_4/smoke/phase5f_smoke/`.
It uses precisely two approved-cell inputs: 002/Gaussian/low-contrast/moderate
and 014/impulse/illumination/severe. All twelve configurations run on each.
This two-shape smoke is not a balanced scientific study and cannot select a
pipeline or establish mixed-degradation quality conclusions.

Actual smoke outcomes:

- **24 records: 2 baselines, 22 processed; 110 fresh samples; 132 successful
  sequence calls / 264 primitive invocations.**
- Intentional stop after five committed cases, then resume to completion.
  All five saved checkpoint hashes remained identical; no duplicate cases.
- **17 native representative images** passed pixel/byte verification, with
  **9 replay sequences / 19 primitive calls**, zero extra scoring/samples.
  Two anchors absent from this bounded smoke are explicitly unavailable.
- Recorded execution segments total **78.25 seconds**, including representative
  export; numerical algorithm phase **21.28 s**, quality **36.04 s**, pixel
  hashing **.236 s**, load/reference-edge preparation **.538 s**. Segment totals
  exclude the intentional between-process pause and CLI input-validation startup.
  Manifest UTC timestamps separately expose elapsed time including that pause.
- Observed peak working set **1,283,551,232 bytes (~1.20 GiB)**. Recorded smoke
  storage snapshot **81,978,296 bytes (~78.18 MiB)**; inputs plus finished smoke
  tree occupied **598,144,818 bytes (~570.43 MiB)** at audit.
- Zero denied held-out access attempts in preparation, execution and read-only
  verification. The documented `verify --mode smoke` CLI also passed.

Focused tests: **34 passed in 9.47 seconds**. They cover counts, all eleven
production-stage sequences, generation order/seeds/replay and resumable inputs,
tamper rejection, median/gamma commutation, prefix-control hash resolution,
canonical sample counts/provenance, checkpoint corruption/identity/duplicates,
in-flight interruption and export-only recovery, all selection/harm/simplicity
and rejection paths, equal-document sensitivity, retention and held-out denial.
Complete safe regression suite: **1,048 passed, 2 deselected in 91.89 seconds**.
The exact excluded tests were
`tests/test_dataset.py::test_images_and_duplicates` and
`tests/test_dataset.py::test_manifest`. Both focused and safe-suite real-root
guard receipts have zero denied attempts; the deliberate rejection test uses
a nonexistent synthetic held-out path in a temporary root.
Final preservation audit: **all 3,635 pre-existing inventoried files unchanged**;
`git diff --check` passed. HEAD remains `876a62b` on `integration`.
The two held-out dataset-reader tests remain deselected; existing tests and
assertions are unchanged. Ignored `.pytest_cache/phase5f_*` files retain the
baseline, JUnit/guard receipts, smoke hashes, verification and cost calculations.

## Cost estimate and full-run instructions — not executed

Metadata/pixel-scaled extrapolation from these two shapes gives approximately
**1,794 s numerical calls + 3,038 s scoring + 20 s hashing + 45 s input work**,
about **81.6 minutes** before checkpoint/manifest/export and startup overhead.
Using the two observed per-pixel rates gives roughly 29–34 minutes for calls
and 43–52.5 minutes for scoring. These ranges are neither prediction intervals
nor guarantees; content, noise, shape, thermal/load and timing conditions remain
uncertain. Keep the approved **1.5–2.5 hour** planning allowance. Generation is
already complete; a future input-only replay verification costs separate time.
The smoke provides no grounds for changing algorithms, grids or repetitions.

Keep the **4 GiB free-storage** reservation and ≥4 GiB available RAM admission
(with ≥2 GiB process headroom planned). Inputs measured ~.48 GiB; maximum native
representatives remain ~1.23 GiB raw, with numerical data, figures and staging
allowances. Actual PNG/export sizes must be monitored; do not discard required
numerical/selected evidence if estimates prove low. Processing stays sequential.

After explicit full-execution approval, run in the user's local PowerShell
terminal so execution does not depend on the Codex session. Close competing
processing/UI work and keep power/sleep conditions stable. From repository root:

```powershell
# Metadata-only matrix check (safe; no image processing).
.\.venv\Scripts\python.exe -B -m experiments.controlled4 plan --mode full

# Full execution: NEW destination; THIS COMMAND HAS NOT BEEN RUN.
.\.venv\Scripts\python.exe -B -m experiments.controlled4 full --inputs outputs/formal_experiments/experiment_4/inputs/phase5f_inputs --output outputs/formal_experiments/experiment_4/full/phase5f_exp4 --execute-full

# Resume the SAME interrupted run with identical inputs/code/environment.
.\.venv\Scripts\python.exe -B -m experiments.controlled4 full --inputs outputs/formal_experiments/experiment_4/inputs/phase5f_inputs --output outputs/formal_experiments/experiment_4/full/phase5f_exp4 --execute-full --resume

# Read-only completion/integrity check after execution.
.\.venv\Scripts\python.exe -B -m experiments.controlled4 verify --mode full --inputs outputs/formal_experiments/experiment_4/inputs/phase5f_inputs --run outputs/formal_experiments/experiment_4/full/phase5f_exp4
```

Ctrl+C produces an interrupted attempt/manifest when handled; a hard process
termination may leave a lock. Only after proving the old process is absent,
use the supported same-host dead-owner check, then resume:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.controlled4 recover-lock --output outputs/formal_experiments/experiment_4/full/phase5f_exp4
```

Check stdout's completed/expected count or count `checkpoints/*.json` for
progress. `run_manifest.json` states running/interrupted/failed/numerical_complete/
complete; numerical_complete alone is not full completion. `writer.lock` is
exclusive ownership, not evidence of progress; errors/failure history require
inspection. Completion requires 1,536 bundles, 7,040 samples, matching CSVs,
resolved stage hashes, complete resources and verified representative exports.
Expected files include configuration, plan, environment/input manifests,
checkpoints, raw results, timing samples, stage-hash inventory, resource/memory
segments, selection/artifact manifests, export summary and representative files.
Completed runs refuse resume/overwrite.

Only after full execution and verification, a separate analysis command is:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.controlled4 analyze --inputs outputs/formal_experiments/experiment_4/inputs/phase5f_inputs --run outputs/formal_experiments/experiment_4/full/phase5f_exp4 --output outputs/formal_experiments/experiment_4_analysis/phase5f_exp4
```

It creates development-review evidence, never a frozen pipeline. Do not run it
on the engineering smoke or use held-out contents in any of these steps.

## Manual review/commit groups

1. New `experiments/controlled4/` implementation and `tests/test_controlled4.py`.
2. Prepared mixed inputs and bounded smoke evidence under the new Experiment 4
   root (large reproducible PNGs may be archived with their manifests according
   to the project's existing retention practice).
3. This implementation report. Ignored audit scratch need not be committed.

No old algorithm, evaluator, formal infrastructure, UI, dataset, requirement,
protocol, historical result or existing test was edited. No Git write operation
was performed. Stop before the full experiment; no winner/freeze/Experiment 5.

**Readiness: READY for separately approved full execution**, conditional on
the recorded environment/code/input identity remaining unchanged and the
runtime RAM/storage admission checks passing. The full plan and CLI are
implemented; the bounded smoke and complete safe suite passed. No full-run
directory exists, and no full-data development decision or pipeline freeze was
performed. A two-input smoke does not establish complete-matrix runtime or
scientific outcomes; those remain to be measured during the authorized full run.
