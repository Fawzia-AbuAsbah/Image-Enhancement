"""Studio and Lab. Widget changes never execute image transformations."""
import math
from contextlib import nullcontext

import streamlit as st
import degradation as deg
from app_services.diagnostics import LOW, ResourceError, admission
from .inspection import cutoff_control, distributions
from app_services.image_io import Document, frozen, png
from app_services.pipeline import MAX_STAGES, REGISTRY, Stage, run
from app_services.frozen_pipeline import (CONFIG_PATH, CONFIG_SHA256, FrozenPipelineError,
                                          frozen_stages, run_frozen)
from app_services.report import evaluate, bundle
from .components import (PAGES, S, choose, compare, go, heading, info, number,
                         preview, source, toggle, upload)

STUDIO_METHODS = tuple(REGISTRY)
FAMILIES = {"gamma": "Intensity transformation", "contrast_stretching": "Intensity transformation",
            "histogram_equalization": "Histogram enhancement", **dict.fromkeys(LOW, "Frequency restoration")}


def forget_parameters(uid):
    for field in ("kernel", "sigma", "gamma", "cutoff"):
        S.prefs.pop(field+uid, None)
        S.pop("w_"+field+uid, None)


def add():
    S.serial += 1
    S.stages.append(str(S.serial))


def move(uid, offset):
    i = S.stages.index(uid)
    S.stages.pop(i)
    if offset:
        S.stages.insert(i+offset, uid)
    else:
        forget_parameters(uid)
        S.prefs.pop("method"+uid, None)
        S.pop("last_"+uid, None)


def reset():
    for uid in S.stages.copy():
        move(uid, 0)
    S.pop("studio_run", None)
    S.pop("studio_final", None)
    S.pop("exports", None)


def editor(doc):
    st.subheader("Pipeline")
    stages = []
    for i, uid in enumerate(S.stages):
        with st.container(border=True):
            st.markdown(f"**Stage {i+1:02}**")
            method = choose("method"+uid, "Filter", STUDIO_METHODS, format_func=lambda k: REGISTRY[k].name)
            model = REGISTRY[method]
            if S.get("last_"+uid) != method:
                forget_parameters(uid)
                S["last_"+uid] = method
            st.caption(FAMILIES.get(method, "Spatial filtering")+" · "+model.description)
            params = {}
            for spec in model.parameter_specs:
                if spec.name == "kernel_size":
                    value = choose("kernel"+uid, "Kernel", spec.choices, spec.choices.index(spec.default),
                                   format_func=lambda v: f"{v} × {v}")
                    st.caption("Boundary · "+model.border)
                elif spec.name == "cutoff":
                    value = cutoff_control(uid, doc)
                else:
                    value = number(spec.name+uid, spec.name.title(), float(spec.minimum), None,
                                   spec.default, .01)
                    st.caption("Zero selects automatic sigma." if spec.name == "sigma" else
                               "Above 1 darkens. Use 1 for identity.")
                params[spec.name] = value
            if not model.parameter_specs:
                st.caption("No additional parameters.")
            for col, label, offset, icon, off in zip(
                    st.columns(3), ["Move up", "Move down", "Remove"], [-1, 1, 0],
                    ["arrow_upward", "arrow_downward", "delete"], [i == 0, i == len(S.stages)-1, False]):
                col.button(f":material/{icon}:", help=label, key=label+uid, disabled=off,
                           on_click=move, args=(uid, offset), width="stretch")
            try:
                stages.append(Stage(uid, method, parameters=params))
            except (TypeError, ValueError) as exc:
                st.error(str(exc))
    st.button("Add stage", on_click=add, disabled=len(stages) == MAX_STAGES,
              icon=":material/add:", width="stretch")
    if S.stages:
        st.button("Reset pipeline", on_click=reset, width="stretch")
    else:
        st.caption("Add a stage to begin. Up to four stages.")
    return tuple(stages) if len(stages) == len(S.stages) else ()


def display(value):
    if value is None:
        return "Unavailable"
    if math.isinf(value):
        return "∞" if value > 0 else "−∞"
    if 0 < abs(value) < 1 and abs(round(value, 6)) in (0, 1):
        return repr(value)
    return f"{value:.6f}"


def comparison(key, a, b):
    """Keep undefined numeric differences separate from the outcome."""
    if a is None or b is None:
        return None, "Unavailable"
    if a == b == math.inf:
        return None, "Unchanged"
    delta = b-a
    if abs(delta) <= 1e-12:
        return delta, "Unchanged"
    return delta, "Improved" if (delta < 0) == (key == "mse") else "Worsened"


def scores(metrics):
    before, after = metrics["input"], metrics["final"]
    if after["reference_status"] != "available":
        st.info("Quality metrics unavailable without a confirmed clean reference. "
                "Inspect residual noise, text edges, punctuation, background, contrast and artifacts.")
        return
    if after["ssim"] is None:
        st.warning("SSIM requires at least 7 × 7 pixels. Other scores remain available.")
    rows = []
    for key, label in zip(["mse", "psnr", "ssim", "exact", "tolerant"],
                          ["MSE ↓", "PSNR (dB) ↑", "SSIM ↑", "Exact F1 ↑", "Tolerant F1 ↑"]):
        a, b = before[key], after[key]
        delta, verdict = comparison(key, a, b)
        rows.append({"Metric": label, "Input": display(a), "Final": display(b),
                     "Change": display(delta), "Outcome": verdict})
    st.table(rows)
    st.caption(f"Edge status · input {before['edge_status']} · final {after['edge_status']}. "
               "Both empty means no informative edge overlap. ∞ PSNR indicates identical pixels.")


def downloads(result, metrics, ref, provenance):
    st.subheader("Export")
    include = ref is not None and st.checkbox("Include clean reference in ZIP", value=False)
    if "exports" in S and S.exports[0] != include:
        S.pop("exports")
    if st.button("Prepare downloads", icon=":material/download:"):
        S.pop("exports", None)
        try:
            files = bundle(result, metrics, ref, include, provenance)
            # These three members are available only within the prepared ZIP.
            for member in ("input.png", "reference.png", "README.txt"):
                files.pop(member, None)
            S.exports = (include, files)
        except Exception:
            st.error("Could not prepare files. Try fewer stages or a smaller document.")
    if "exports" in S and S.exports[0] == include:
        files = S.exports[1]
        for name in ["final.png", "processing.zip", "pipeline_config.json", "metrics.json",
                     "processing_log.csv"] + [x for x in files if x.startswith("intermediate/")]:
            filename = name.split("/")[-1]
            st.download_button(filename, files[name], filename, on_click="ignore",
                               icon=":material/download:", key="save_"+filename)


def studio():
    heading("Workspace  /  01", "Restoration Studio", "Build an ordered pipeline. Run it only when ready.")
    if "initialized" not in S:
        add()
        S.initialized = True
    controls, canvas = st.columns([1, 2.15], gap="large")
    with controls:
        mode = choose('pipeline_mode', 'Pipeline mode',
                      ['Exploratory pipeline', 'Frozen Final Pipeline'])
        locked = mode == 'Frozen Final Pipeline'
        doc, known = source("studio")
        candidate = None
        confirmed = False
        if known is not None:
            ref = known if toggle("known", "Evaluate with paired clean source") else None
        elif toggle("provide", "Provide a clean reference"):
            candidate = upload("reference", "Aligned reference")
            st.caption("Equal dimensions alone do not establish correspondence.")
            if candidate and doc:
                confirmed = st.checkbox("I confirm clean, aligned content",
                                        key="aligned_"+candidate.token+doc.token)
            ref = candidate if confirmed else None
        else:
            ref = None
        if ref and doc and ref.image.shape != doc.image.shape:
            st.error("Reference dimensions differ. Replace the reference. Restoration remains available.")
            ref = None
        S.studio_input = doc
        if locked:
            st.subheader('Frozen MG · v1')
            st.markdown('**Input → Median 3×3 → Gamma 0.5 → Output**')
            st.caption('Fixed stage order and parameters. Median uses replicate boundaries. '
                       'This is the evaluated final pipeline; no overrides or adaptive selection.')
            try:
                stages = frozen_stages()
            except FrozenPipelineError as exc:
                stages = ()
                st.error('Frozen integrity validation failed: '+str(exc))
            st.caption('Configuration SHA-256: '+CONFIG_SHA256)
            if stages:
                st.download_button('Frozen configuration',CONFIG_PATH.read_bytes(),
                                   'final_pipeline_v1.json',on_click='ignore')
            st.warning('Known limitations: Gaussian blur is not repaired. Severe Gaussian noise '
                       'with low contrast can fade. Median can remove fine text, Arabic dots '
                       'and illustration detail; Gamma can further reduce text contrast. '
                       'Residual illumination may remain. Clean documents can deteriorate. '
                       'Improved fidelity scores do not guarantee readability.')
        else:
            st.caption('Custom exploratory settings are not the evaluated frozen final pipeline.')
            stages = editor(doc)
        execute = st.button("Run pipeline", type="primary", width="stretch",
                            disabled=not stages or doc is None, icon=":material/play_arrow:")
    token = (doc, ref, stages, mode, S.prefs.get("studiomode"), candidate, confirmed,
             S.prefs.get("provide") if known is None else S.prefs.get("known"))
    if S.get("studio_run", (None,))[0] != token or execute:
        S.pop("studio_run", None)
        S.pop("studio_final", None)
        S.pop("exports", None)
    with canvas:
        if doc is None:
            st.info("Select a document to start.")
            return
        info(doc)
        if execute:
            with st.spinner("Processing full-resolution pixels…"):
                try:
                    guard = admission(doc.image) if any(s.method in LOW for s in stages) else nullcontext()
                    with guard:
                        result = run_frozen(doc.image) if locked else run(doc.image, stages)
                    metrics = None if result.error else evaluate(result, ref.image if ref else None)
                    S.studio_run = (token, result, metrics)
                    if not result.error:
                        S.studio_final = Document("Studio final", "L", "Full-resolution restoration", result.final)
                except ResourceError as exc:
                    st.error(str(exc))
                except MemoryError:
                    st.error("Insufficient memory. Clear the workspace and try a smaller source.")
                except Exception:
                    st.error("Processing failed. Check the document, reference and settings.")
        if "studio_run" not in S:
            st.markdown("#### Input preview")
            preview(doc.image)
            st.caption("Resized for display only. Run the pipeline to compare results.")
            return
        _, result, metrics = S.studio_run
        if result.error:
            st.error(result.error)
            for i, im in enumerate(result.images):
                st.caption(f"Partial result · stage {i+1}")
                preview(im)
            return
        count = len(stages)
        st.success(f"Complete · {count} {'stage' if count == 1 else 'stages'} · {result.total_ms:.4f} ms filter time")
        if locked:
            st.subheader('Frozen pipeline stages')
            for col, title, pixels in zip(st.columns(3),
                    ('Input', 'Median 3×3 intermediate', 'Final MG · Gamma 0.5'),
                    (result.original, result.images[0], result.final)):
                with col:
                    st.markdown('**'+title+'**')
                    preview(pixels, 360)
            st.caption('Display previews only; downloads preserve full resolution. '
                       'Use the matched detail below to inspect punctuation and weak strokes.')
        options = ["Final output"]+[f"Stage {i+1} · {REGISTRY[s.method].name}"
                                    for i, s in enumerate(stages[:-1])]
        target = st.selectbox("Compare input with", options)
        im = result.images[options.index(target)-1]
        compare(doc.image, im, target, "studio")
        if st.checkbox("Compare input and final histograms"):
            distributions({"Input": doc.image, "Final": result.final})
        st.subheader("Run details")
        st.caption("One call per stage · filter time only · quality always compares input and final")
        st.table([{"Stage": i, "Method": REGISTRY[s.method].name, "Parameters": str(s.params()),
                   "ms": f"{ms:.5f}"} for i, (s, ms) in enumerate(zip(stages, result.timings), 1)])
        scores(metrics)
        origin = S.transfer[2] if S.prefs.get("studiomode") == "Lab result" else None
        if locked:
            origin = {'mode':'Frozen Final Pipeline', 'configuration_version':'1.0.0',
                      'configuration_sha256':CONFIG_SHA256, 'source':origin}
        downloads(result, metrics, ref.image if ref else None, origin)


def transfer(doc, clean, config):
    S.transfer = (doc, clean, config)
    S.studio_input = doc
    S.pop("studio_final", None)
    S.prefs.update(studiomode="Lab result", known=clean is not None, provide=False)
    S.pop("studio_run", None)
    S.pop("exports", None)
    go(PAGES[1])


def lab():
    heading("Workspace  /  02", "Degradation Lab", "Simulate a single defect on a fresh copy of your input.")
    controls, canvas = st.columns([1, 2.15], gap="large")
    with controls:
        doc, _ = source("lab")
        trusted = S.prefs.get("labmode", "Development demo") == "Development demo"
        st.subheader("Simulation")
        method = choose("defect", "Degradation", deg.METHODS, 1,
                        format_func=lambda k: k.replace("_", " ").title())
        level = choose("strength", "Preset", [*deg.LEVELS, "custom"], 1)
        params = deg.PRESETS[method][level if level != "custom" else "moderate"].copy()
        limits = {"mean": (-255., 255., 1.), "sigma": (.01 if method == "gaussian_blur" else 0., 100., .1)}
        if level == "custom":
            for key, v in params.items():
                if key == "direction":
                    params[key] = choose("direction", "Direction", ["horizontal", "vertical"])
                elif key == "kernel_size":
                    params[key] = choose("blur_k", "Odd kernel", range(1, 52, 2), v//2)
                else:
                    low, high, step = limits.get(key, (0., 1., .01))
                    params[key] = number(method+key, key.replace("_", " ").title(), low, high, float(v), step)
        if method in deg.STOCHASTIC:
            params["seed"] = number("seed", "Random seed", 0, 2**32-1, 42, 1)
        st.caption(" · ".join(f"{k} = {v}" for k, v in params.items()))
        apply = st.button("Apply degradation", type="primary", width="stretch", disabled=doc is None)
    token = (doc, method, params)
    if S.get("lab_run", (None,))[0] != token or apply:
        S.pop("lab_run", None)
    with canvas:
        if doc is None:
            st.info("Choose a source document.")
            return
        info(doc)
        if apply:
            try:
                image = frozen(deg.METHODS[method](doc.image, **params))
                S.lab_run = (token, Document(method+".png", "L", str(params), image), png(image))
            except Exception:
                st.error("Cannot apply degradation. Check parameters and image dimensions.")
        if "lab_run" not in S:
            preview(doc.image)
            st.caption("Resized input preview")
            return
        _, output, data = S.lab_run
        compare(doc.image, output.image, "Degraded", "lab")
        st.download_button("Download degraded PNG", data, output.name, "image/png", on_click="ignore")
        consent = st.checkbox("Use original as clean reference" if trusted else
                              "I confirm my original is clean and may serve as reference",
                              key="use_"+doc.token)
        st.button("Open in Restoration Studio", type="primary", on_click=transfer,
                  args=(output, doc if consent else None, dict(method=method, parameters=params)))
