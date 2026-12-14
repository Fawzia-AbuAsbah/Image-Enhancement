# Pipeline parameter foundation — Phase 3C

## Existing architecture and compatibility requirements

The pipeline previously exposed frozen `Algorithm` metadata, a four-field
`Stage(uid, method, kernel_size=3, sigma=0.0)`, and four spatial algorithms.
Every Stage validated kernel/sigma even if a future algorithm needed neither.
Registry parameters were only a tuple of field names, so there was no schema
for defaults, required/optional values, ranges, gamma, cutoff, or parameterless
methods.

Consumers were inspected before changes. `ui.workspaces.editor` constructs
stages with four positional arguments and reads `kernel_size`; invalidation
uses stage equality. `app_services.report.bundle` serializes `Stage.params()`
and registry boundary metadata, not raw dataclass fields. Tests also use
`dataclasses.replace` on registry entries. History/dashboard code reads
historical CE2 schemas independently. These existing consumers were preserved
without changing UI, reporting, history, or algorithm mathematics.

## Immutable numeric specifications

`app_services/parameters.py` adds a frozen dataclass and a binding function:

```python
ParameterSpec(name: str, kind: type, default: int | float | None = None,
              required: bool = True, minimum: int | float | None = None,
              maximum: int | float | None = None,
              exclusive_minimum: bool = False, exclusive_maximum: bool = False,
              choices: tuple = (), description: str = "")
ParameterSpec.validate(self, value) -> int | float
bind_parameters(specs: tuple[ParameterSpec, ...], supplied: Mapping | None = None) -> dict
```

`kind` is the builtin `int` or `float` type. Integer specifications accept
Python/NumPy integral scalars except booleans; real specifications reuse
`src.validation.validate_finite_real`. Invalid booleans, strings, complex
values, arrays (including 0D), and incompatible scalar types raise `TypeError`.
Nonfinite real values, violated bounds/choices, unknown names, and missing
required values raise `ValueError`. Definition errors fail when constructing
the specification. Names must be identifiers; policy flags must be booleans.

Accepted values are normalized to immutable Python `int`/finite `float` for
kwargs and JSON. This is validation followed by normalization of legitimate
scalars, not coercion of strings or arrays. A real value must be representable
as a finite Python float. Choices are defensively copied to a tuple; defaults
are validated immediately. Descriptions are strings. Numeric bounds are
optional and inclusive unless the corresponding exclusive flag is set.

`default=None` means **no default**, not a nullable numeric value. An absent
required value without a default fails. An absent optional value without a
default is omitted from kwargs, allowing the callable's own default. An
explicit numeric default is included. An empty schema accepts empty/omitted
values and rejects supplied unknown keys. Binding snapshots the supplied
mapping and returns a fresh dictionary in schema order.

Gamma-like and cutoff-like specs can require a finite value strictly above
zero without any arbitrary numerical upper cap. Image-dependent frequency
rules, adapters, and FFT memory policies are separate future concerns.

## Registry and Stage extensions

Existing constructors retain all previous positional arguments/defaults;
extensions are keyword-only:

```python
Algorithm(name: str, description: str, border: str, apply: Callable,
          parameters: tuple = ("kernel_size",), available: bool = True, *,
          parameter_specs: tuple[ParameterSpec, ...] | None = None)
Algorithm.validate_parameters(self, parameters: Mapping | None = None) -> dict

Stage(uid: str, method: str, kernel_size: int = 3, sigma: float = 0.0, *,
      parameters: Mapping | None = None)
Stage.params(self)
run(image, stages)
```

`Result(original, stages, images, timings, error="")`, `Result.final`, and
`Result.total_ms` retain their original signatures/structures. The Stage and
Algorithm constructors gain only the two documented keyword-only extensions;
their legacy positional prefixes, defaults, and annotations were checked.

An explicit Algorithm schema is copied to a tuple; its ordered names become
the backward-compatible `parameters` tuple. Conflicting explicitly supplied
names and duplicate names fail. Omitting the schema retains the original
spatial constructor by deriving known kernel/sigma specs; new non-spatial
names require an explicit schema. Empty parameter tuples remain supported.
`Algorithm` and each `ParameterSpec` are frozen. The registry dictionary
remains mutable for explicit entry replacement, including isolated tests;
caller-owned schema lists cannot mutate an existing entry.

The production registry still contains exactly:

| Identifier | Schema/defaults | Constraints |
| --- | --- | --- |
| `median` | `kernel_size=3` | 3, 5, or 7 |
| `mean` | `kernel_size=3` | 3, 5, or 7 |
| `gaussian` | `kernel_size=3`, `sigma=0.0` | Kernel 3/5/7; finite sigma ≥0 |
| `numpy_mean` | `kernel_size=3` | 3, 5, or 7 |

`KERNEL` and `SIGMA` are shared immutable specs. Gaussian zero sigma retains
automatic weighting. No enhancement or frequency implementation was registered.

Existing usage is unchanged:

```python
Stage("a", "mean")
Stage("b", "gaussian", 5, 1.3)
Stage(uid="c", method="median", kernel_size=7, sigma=0.0)
```

The new explicit-mapping API is:

```python
Stage("a", "mean", parameters={"kernel_size": 5})
Stage("b", "gaussian", parameters={"kernel_size": 7, "sigma": 1.3})
Stage("c", "gaussian", parameters={})  # materializes schema defaults
```

Explicit mappings are validated/snapshotted at construction, stored behind a
read-only mapping proxy, and revalidated by `params()` before dispatch. Values
are scalar snapshots; later caller dictionary mutations cannot change a
stage. `params()` returns a fresh dictionary. Legacy `kernel_size`/`sigma`
accessors reflect bound spatial values. Non-default legacy arguments supplied
alongside a mapping must agree with it; default 3/0 values serve as unset
compatibility values. Stage equality includes explicit parameters, so parameter
changes are observable. Hashing remains supported; the mapping is excluded
from hashing (unequal stages can legitimately have hash collisions).

Legacy construction still defers validation until `params()`/`run`, preserves
the original ValueError messages/order, rejects previously rejected NumPy
kernel/sigma scalar types, and returns original scalar types. In particular,
an explicitly supplied integer Gaussian sigma remains an integer in legacy
export JSON. New mapping APIs accept appropriate NumPy scalars and normalize
them, with the new TypeError/ValueError policy described above. These are API
extensions, not changes to old accepted spatial values.

Use `params()` and the existing report exporter for serialization. Raw
dataclass field dumps now include the additional fields; explicit mapping
proxies are not general-purpose deepcopy/pickle payloads. Raw dataclass
serialization is not the application export format and had no inspected
consumer. `dataclasses.replace` remains supported for legacy stages and
registry entries; replacing a mapping must also keep any non-default legacy
spatial fields consistent.

## Isolated future-capability examples

The tests install temporary entries with pytest monkeypatch and remove them
after each test. No such entry is added to the production registry. For example:

```python
identity = Algorithm("Test identity", "fixture", "None", lambda image: image.copy(),
                     parameter_specs=())
gamma_like = Algorithm("Test scalar", "fixture", "None",
                       lambda image, gamma: image.copy(),
                       parameter_specs=(ParameterSpec("gamma", float, minimum=0,
                                                       exclusive_minimum=True),))
cutoff_like = ParameterSpec("cutoff", float, minimum=0, exclusive_minimum=True)
```

These scalar callables only prove validation/kwargs/image dispatch; they do
not implement gamma correction or frequency filtering. A test-only registered
identity accepts `Stage("a", "test_identity", parameters={})`. A test-only
scalar method accepts `Stage("b", "test_gamma", parameters={"gamma": .5})`.

## Pipeline image, order, timing, and export contracts

Execution remains unchanged. It validates one to four stages with unique IDs,
preflights their parameters, copies the source into an immutable contiguous
image, then dispatches in order. Empty pipelines retain their existing error.
Every successful stage must return a nonempty 2D uint8 array with the original
dimensions. The existing `image_io.frozen` checks also retain application size
limits of 10 MP and 16,384 pixels per side. Read-only and strided sources work;
source pixels are preserved and intermediates are immutable copies.

Invalid float/complex arrays, changed dimensions, empty outputs, masks/tuples,
or raised exceptions retain the original failure behavior: a partial Result
with completed images/timings, `final=None`, and
`Stage N failed. Check its settings. No final output.` Failed runs cannot be
exported. Parameter preflight errors still propagate before processing. No new
output conversion, clipping, resizing, normalization, or output error policy
was introduced.

Signed responses, complex spectra, and masks belong outside ordinary
image-to-image processing. Normalized high-pass visualization is a diagnostic,
not a restored document. Shape/dtype checks alone cannot establish restoration
semantics for a uint8 visualization; future registration requires separate
semantic design and verification.

Timing remains one synchronous filter call per stage using `perf_counter_ns`
in milliseconds; validation/freezing and exports remain outside the filter
interval. Result timings retain order and sum through `total_ms`. Export keys,
stage order, intermediate PNG names, JSON keys, boundary metadata, hashes,
processing CSV schema, and ZIP member structures remain unchanged for existing
pipelines. `report.py` required no edits. The existing UI still constructs
legacy stages and presents its existing spatial controls.

## Executed verification

Started clean on `integration` at `bdb635f`; no comparison with or synchronization
to origin was required. Pre-edit synthetic baselines covered six source types
(single pixel, constant, ramp, edge, seeded noise, strided/read-only view), all
four production filters, all three kernels, automatic/integer-zero/positive
Gaussian sigma, different orders, repeated stages, and four-stage pipelines.
Captures also included empty/oversized/duplicate-ID pipelines, invalid values,
bad images, unavailable algorithms, invalid returns, errors, registry metadata,
result fields, legacy representation/hash support, exports, and signatures.

All **186 captured cases matched exactly**, including pixel values, shapes,
dtypes, source preservation, intermediate ordering/immutability, exception
types/messages, and export bytes/JSON/CSV/ZIP member content. Clock-driven
timing records were also identical. ZIP container timestamps were excluded by
comparing members; real elapsed times were not required to match. Existing
constructor positional prefixes/defaults and unchanged `Result`/`run`
signatures were checked; new keyword-only extensions were recorded separately.
This is representative equivalence, not a proof for every input.

| Final test run | Passed | Failed | Skipped | pytest time | Exit code |
| --- | ---: | ---: | ---: | ---: | ---: |
| New pipeline parameter tests | 85 | 0 | 0 | 1.17 s | 0 |
| Previous safe baseline | 569 | 0 | 0 | 39.95 s | 0 |

The 569-test baseline includes the original 351 cases, 153 validation cases,
and 65 evaluation-consistency cases, including existing Streamlit AppTests.
Both held-out readers remain deferred:

```text
tests/test_dataset.py::test_images_and_duplicates
tests/test_dataset.py::test_manifest
```

New tests contain only synthetic arrays, in-memory exports, and isolated
registry entries. Explicit safe files/nodes were selected; no unrestricted
pytest run occurred. The retained Python file-open guard recorded zero
held-out access attempts; source inspection also covered native I/O paths.
Held-out image contents were excluded before preservation hashing. All
historical results, existing documentation/tests/dependencies, and all 240
development PNGs are covered by the baseline preservation comparison.

Relevant executed commands:

```powershell
.\.venv\Scripts\python.exe .pytest_cache/phase3c_verify.py baseline
.\.venv\Scripts\python.exe .pytest_cache/phase3c_verify.py compare
.\.venv\Scripts\python.exe .pytest_cache/phase3c_verify.py focused
.\.venv\Scripts\python.exe .pytest_cache/phase3c_verify.py suite
.\.venv\Scripts\python.exe .pytest_cache/phase3c_verify.py preserve
```

The ignored local runner/state, pre-edit pickle, and temporary JUnit files are
verification evidence, not new runtime dependencies. Exact pytest arguments
are recorded in the state. For portable safe selection/guard instructions,
see `development_setup.md`; add the new explicit parameter-test file.

Changed implementation: `app_services/pipeline.py`. New files:
`app_services/parameters.py`, `tests/test_pipeline_parameters.py`, and this
document. No UI/report/image-IO, mathematical algorithm, dependency, dataset,
generated degradation, existing test, historical result, or original
documentation file changed. No Git staging, commits, pushes, merges, or branch
changes were performed.

Future work requires separately reviewed production adapters/registration,
algorithm-specific UI controls, frequency/image-dependent policies and memory
limits, and semantic separation of diagnostics. None of those, Experiments
4/5, or held-out evaluation was started in Phase 3C.
