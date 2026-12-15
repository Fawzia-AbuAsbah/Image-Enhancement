# DocuRestore UI integration

See [Phase 4](../docs/streamlit_ui_integration.md) for the current seven-page
application, registry editor, diagnostic service and reproduction steps.
The spatial-only constraints below describe the original Task 6 handoff.

## Historical Task 6 contract

The current registry exposes only working spatial filters. Future work with
Fawzia includes gamma transformation, contrast stretching, histogram
equalization, frequency low/high-pass filters and image analysis. Experiments
4 and 5 remain pending joint work. No branch integration is performed here.

Stage currently stores a unique ID, method, kernel size and sigma. Its
validator requires size 3, 5 or 7 even for a newly registered method.
Algorithm.parameters names existing Stage attributes for dispatch. It cannot
declare arbitrary parameter types, domains or controls. Registration alone
cannot enable an intensity or frequency algorithm. Each requires an approved
adapter and a method-specific parameter schema, including a way to omit
spatial fields. Until then, keep pending methods out of REGISTRY entirely.

1. Inspect the approved callable and its documented domains together. Agree
   on a stable registry ID and English display label. Provide an adapter in
   the service layer for any difference in calling convention. Avoid importing
   unmerged modules. Keep pending tools outside the executable selector.
2. Accept a read-only nonempty 2D NumPy uint8 image (0 to 255). Copy before
   calling code that writes to its input. Return a separate aligned image of
   the same dimensions and type. No implicit registration or normalization.
3. Extend Algorithm, Stage.params, the editor and export schema together.
   Define typed defaults, finite ranges, enum choices, boundary treatment and
   deterministic seed policy. Validate in the service even for non-UI callers.
   The current fields support spatial kernels and Gaussian sigma only.
4. For diagnostic producers, extend Result with a per-stage diagnostic mapping
   keyed by stable ID. Keep histogram counts and bin edges, spectra, signed
   responses and scale metadata separate from the pipeline image. Provide
   optional histogram and spectrum renderers in the intermediate viewer.
   A display-only logarithmic magnitude needs a labeled scale. Do not pass
   diagnostic arrays to later filters. Analysis without an output image belongs
   in a separate inspection view. No diagnostic renderer is active yet.
5. A floating-point frequency response needs an agreed physical interpretation,
   range, clipping and quantization policy before image export or scoring.
   Preserve signed values for analysis. Never silently cast a response to
   uint8. Reject incompatible outputs and identify the failed stage. Keep
   completed intermediates and withhold final export on failure.
6. Keep single-stage timing separate from diagnostic rendering and scoring.
   Compare with the same confirmed clean reference only when geometry remains
   aligned. Add fixture, mutation, range, ordering, failure and export tests
   before enabling the adapter. Review memory bounds for additional arrays.
