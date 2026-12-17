# Experiment 5 metadata-only recovery

Date: 2026-12-17. Outcome: **complete, verified by the approved metadata-only
recovery procedure**. This is distinct from the original ordinary verifier.
Execution HEAD remains `75db9f1a47654440b5c87e182f06f93f4e8ea987` on `integration`.
No Git write operation was performed.

## Incident and root cause

The owner's initial run stopped at 124/388 records while Windows denied atomic
replacement of `run_manifest.json.part` with `run_manifest.json`. The affected
case was `full__exp5__test_clean_003__single__gaussian_blur__moderate__MG`.
Its successful checkpoint was written at **20:31:47.938121 UTC**, before the
metadata failure recorded at **20:31:47.958143 UTC**. The checkpoint contains
five original samples and attempt `bc699fad44084b848a5e32a2609467a3`.

Checkpoint SHA-256:
`c8f115c4614e628ff331f5e40304ca4ff820d0f9469d949adf433e435d0909a2`.
Its path is `checkpoints/0e1296b8c28f31887e168acea6153b3cdbd578d9c8fc1b22c2567ef6f4203f78.json`
relative to the run directory below.

The original runner commits the case transaction before saving progress.
Resume correctly loaded and skipped all 124 valid checkpoints, but also skipped
the code that resolves failures for those case IDs. It completed the remaining
264 records and exported representatives. The final failure gate then rejected
the stale case failure. The resulting export exception was attributed to the
last loop case (`test_real_002`), although that numerical case was successful.

This is a recovery/bookkeeping defect, not evidence of numerical corruption.
The specific process or permission condition responsible for Windows' initial
denial was not established. No antivirus, monitoring process or filesystem cause
is asserted without evidence.

## Approval, tool and scope

The owner explicitly approved metadata-only finalization and verification of
existing exported artifacts, including encoded byte hashes and applicable native
pixel hashes. Original source and prepared-input images remained inaccessible.

Tool: [`experiments/recover_experiment_5.py`](../experiments/recover_experiment_5.py).
It is outside `experiments/heldout5/` and `experiments/formal/`, so adding it does
not alter the original execution's hashed implementation files. Tool SHA-256:
`f8c618dd17741be5a18fea3059fc8bc44b0aa2a3cc256dad5090edb6e7ddb81d`.

The utility never instantiates/reopens an execution catalog and never calls
generation, restoration, metric evaluation, benchmark or representative replay.
It uses metadata-only freeze/provenance checks and the existing transaction
validator, selection rule and CSV projection logic. Arithmetic checks on saved
PSNR/MSE and deltas do not rescore images. The original held-out guard remains
active; a separate image-read allowlist permits only the 305 existing export
paths. Prepared input PNGs and original testing images are not opened or hashed.

The exact original configuration, authorization, plan, input-provenance snapshot,
environment, execution identity and code hashes were verified. Preparation
metadata was checked against the original identity without reading its images.
The frozen MG configuration remains
`80749f0500e1ede84708968ea6b5490f57c8a29ad735e87b7b6c1d675c17cc45`.
No authorization was regenerated and no original runner/frozen source was edited.

## Verified evidence and reconciliation

Run directory: `outputs/formal_experiments/experiment_5/full/phase8c_exp5/`.

| Evidence | Independently verified outcome |
|---|---|
| Input/record design | 194 inputs, 388 unique successful checkpoints/records |
| Configurations | 194 untreated baselines, 194 frozen MG records |
| Reference status | 384 paired records, four unpaired records with unavailable full-reference scores |
| Timing | All 970 original samples; repetition/attempt/environment association and stored statistics valid |
| Benchmark attempts | All 194 original attempt files match their checkpoint samples |
| Successful-design calls | Original 1,164 sequence calls / 2,328 primitive calls under the frozen warmup/repetition design; none added |
| Numerical projections | Raw numerical and timing CSV values/order exactly match validated checkpoints |
| Exports | All 305 entries: exact required roles, paths, sizes and encoded byte hashes |
| Native stages | All 122 native PNGs: shape, uint8 dtype and recorded canonical pixel hashes valid; final hashes match quality checkpoints |
| Representatives | 61 selected cases, recomputed from the unchanged deterministic selection rule |
| Historical failures | Both original dictionaries retained exactly; separate resolutions appended |
| Remaining unresolved failures | **0** |
| Additional numerical work | **0 restorations, 0 metric evaluations, 0 runtime measurements, 0 input generations** |

Failure index 0 is reconciled with the existing successful checkpoint and its
original attempt: `checkpoint_committed_before_manifest_failure`. No replacement
samples or later fictional processing attempt were created.

Failure index 1 is reconciled only after all existing exports passed independent
verification: `secondary_failure_gate_after_completed_exports`. The tool did
not rerun the exporter or overwrite any image, table or attempt record.

The manifest's original `failures` array is unchanged. New
`recovery_resolutions` entries reference original failure fingerprints and the
validated checkpoint/export evidence. Its new `recovery` object links the exact
before-image and the independent receipt; original execution identity, segments,
counts, timings and provenance fields are unchanged.

## Transaction, locks and receipt semantics

The utility exclusively holds both its own metadata lock and the original
`writer.lock`, preventing a concurrent ordinary execution writer. It snapshots
the failed manifest byte-for-byte, inventories original files, validates all
evidence, and checks hashes again before publication. Image bytes are processed
sequentially; no restoration arrays are accumulated.

New immutable recovery files are prepared before the final manifest update.
Atomic writes flush/fsync and retry only `PermissionError`, at most six attempts
with .05/.10/.20/.40/.80-second backoff. Persistent denial leaves the old target
intact. Recovery-owned `.recovery.part` files are never mistaken for original
transactions and can be safely retried through the same procedure.

The **final atomic manifest replacement is the commit point**. The receipt is
effective only when the manifest is `complete` and references its matching
SHA-256. Thus an IO failure before publication cannot turn a prepared receipt
into a completed run. Repeated invocation verifies the same evidence and leaves
the published recovery files unchanged. The real repeated invocation returned
`idempotent=true`.

Receipt: `recovery/integrity_receipt.json`, status
`verified_complete_metadata_recovery`, method
`metadata_only_recovery_not_ordinary_verification`.

| Recovery artifact | SHA-256 |
|---|---|
| `recovery/original_run_manifest.json` | `b5c178838fc31af7b75ede38a965469c37adbdb1be60b0a5cc09d4b70b3e294c` |
| `recovery/preservation_inventory.json` | `eabf2324a757f7fbaf6b2956765efebf9730c1617d4f361aa3f73c5f670eae74` |
| `recovery/integrity_receipt.json` | `c711e6bd55f48a6a6919717ef5b5e2fe93bd7962b375281ec8432d0af252fe1f` |

This incident intentionally retains historical failures without inserting the
legacy `resolved_by_attempt` markers. The unchanged ordinary verifier does not
understand the new resolution ledger and also rereads source/input images.
**Do not use that ordinary verification command to characterize this recovery.**
Use the dedicated receipt and recovery verifier. Its current context check
requires unchanged execution HEAD/code/environment; changing HEAD for later
manual commits can make a fresh context check refuse, without invalidating the
sealed historical receipt. Do not regenerate authorization or rewrite execution
provenance to evade that refusal.

## Actual commands and tests

The following approved apply command was executed once from the repository root:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.recover_experiment_5 --run outputs/formal_experiments/experiment_5/full/phase8c_exp5 --apply-approved-metadata-recovery
```

The following command was executed before publication and again afterward;
afterward it verified idempotence and the complete recovery receipt:

```powershell
.\.venv\Scripts\python.exe -B -m experiments.recover_experiment_5 --run outputs/formal_experiments/experiment_5/full/phase8c_exp5
```

This command takes transient locks but does not rewrite completed recovery
evidence. No processing, preparation or ordinary execution command was used.

Focused tests: **12 passed in 9.46 s**. Manufactured transaction/PNG fixtures
cover successful recovery and byte preservation, missing/corrupt checkpoints
and exports, timing/attempt corruption, provenance mismatch, genuine unresolved
failures, repeated invocation, existing locks, persistent atomic-write failure
and subsequent retry. No filters, scores or benchmarks create these fixtures.

Safe metadata-only regression: **16 passed, 10 numerical-path cases deselected,
in 3.29 s**, using the existing freeze tests. Both actual dataset-reader
exclusions were retained; those files were not collected. The full numerical
regression suite was **not rerun**, because it executes restoration/scoring
fixtures prohibited by this recovery's scope. Its earlier 1,121-pass result
remains historical evidence, not a new recovery test result. Audit guards
recorded zero original held-out read attempts. NumPy's optional `pyyaml` build-
report suggestion did not require or cause any dependency change.

## Preservation, limitations and exact changed-file inventory

The independent before/after inventory covered **6,699 pre-existing protected
files**. **6,698 remain byte-identical**; the sole modified original file is the
approved run manifest. The exact failed manifest is preserved in its snapshot.
Every original numerical CSV, sample, checkpoint, attempt, export, historical
result, frozen implementation and previous document in the inventory is unchanged.
Original failure dictionaries are exactly equal to their before-image values.

Original testing images and 184 prepared-input PNGs were deliberately excluded
from fresh content hashing; they were neither read nor written. Their stored
provenance and preparation manifest remain unchanged. No new claim of source/
input pixel integrity, metric rescoring, Median replay or readability assessment
is made. Contact-sheet bytes were hash-verified; only native stages have the
recorded canonical pixel hashes. Human visual review remains pending.

Created project files:

- `experiments/recover_experiment_5.py`
- `tests/test_experiment_5_recovery.py`
- `docs/experiment_5_recovery.md`

Created run metadata (under the run directory):

- `recovery/original_run_manifest.json`
- `recovery/preservation_inventory.json`
- `recovery/integrity_receipt.json`

Modified original file: only `run_manifest.json` (`status`, plus new `recovery`
and `recovery_resolutions`). No original failure/identity/segment field changed.
Transient locks were removed. Ignored audit helpers/receipts live under
`.pytest_cache/phase8c_*`; no other project, input or result file was edited.

Recommended manual commit groups after review (not executed):

```powershell
git add -- experiments/recover_experiment_5.py tests/test_experiment_5_recovery.py
git commit -m "Add auditable metadata-only Experiment 5 recovery"
git add -- docs/experiment_5_recovery.md outputs/formal_experiments/experiment_5/full/phase8c_exp5 outputs/formal_experiments/experiment_5/inputs/phase8c_exp5/generation_manifest.json
git commit -m "Preserve Experiment 5 evidence and record verified recovery"
```

The second group includes the owner's previously untracked run evidence and its
bounded representative exports, not newly generated results. Prepared input PNGs
remain preserved on disk; the command stages their metadata only, not the entire
inputs directory. Decide any separate large-input archive/Git policy explicitly.
Do not add ignored audit files or the original authorization file. Stop here;
no scientific analysis, tuning, dashboard work or further evaluation is performed.
