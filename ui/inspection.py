"""Explicit per-session document analysis and frequency inspection."""
import pandas as pd
import streamlit as st

from app_services.diagnostics import ResourceError, diagnostic_zip, inspect_frequency
from app_services.frequency import CUTOFF, HIGHPASS_METHODS
from src import histogram as hist, image_analysis as analysis_api
from .components import S, choose, heading, info, number, preview, source


def cutoff_control(uid, doc):
    if doc:
        h, w = doc.image.shape
        st.caption(f"Positive radius from DC · center ({h//2}, {w//2}) in a {w} × {h} grid. "
                   "Larger radii pass more detail in low-pass mode.")
    return number("cutoff"+uid, "Cutoff (centered FFT bins)", float(CUTOFF.minimum), None, 40., .25)


def distributions(images, mapping=False):
    counts = {name: hist.calculate_histogram(im) for name, im in images.items()}
    pdf = {name: hist.calculate_pdf(h) for name, h in counts.items()}
    cdf = {name: hist.calculate_cdf(p) for name, p in pdf.items()}
    st.markdown("#### Histogram · 256 intensities")
    st.bar_chart(pd.DataFrame(counts), stack=False, height=200, x_label="Intensity", y_label="Pixels")
    for col, label, data in zip(st.columns(2), ["PDF", "CDF"], [pdf, cdf]):
        with col:
            st.markdown("**"+label+"**")
            st.line_chart(pd.DataFrame(data), height=180, x_label="Intensity")
    if mapping:
        st.markdown("#### NumPy mapping · input to output")
        st.line_chart(hist.build_mapping(counts["Original"]), height=175)


def neighborhood(image, token):
    st.subheader("Pixel neighborhood")
    st.caption("Zero-based coordinates. Both pixels must lie in the inclusive intensity set V.")
    a, b, c = st.columns(3)
    h, w = image.shape
    row = a.number_input("Row", 0, h-1, h//2, key="row_"+token)
    col = b.number_input("Column", 0, w-1, w//2, key="col_"+token)
    k = c.selectbox("Connectivity", [4, 8])
    low, high = st.slider("Intensity set V", 0, 255, (0, 127))
    try:
        neighbors = analysis_api.get_neighborhood(image, row, col, k)
        adjacent = analysis_api.get_adjacency(image, row, col, k, range(low, high+1))
    except ValueError as exc:
        st.error(str(exc))
        return
    grid, table = st.columns([1, 1.6])
    with grid:
        st.markdown(f"**({row}, {col}) · intensity {image[row, col]}**")
        rows = []
        for i in range(max(0, row-1), min(h, row+2)):
            cells = []
            for j in range(max(0, col-1), min(w, col+2)):
                pos = (i, j)
                style = ("selected" if pos == (row, col) else "adjacent" if pos in adjacent
                         else "neighbor" if pos in neighbors else "")
                cells.append(f'<td class="{style}">{int(image[pos])}</td>')
            rows.append("<tr>"+"".join(cells)+"</tr>")
        st.html('<table class="pixels">'+"".join(rows)+"</table>")
        st.caption("Navy · selected   /   Teal · adjacent   /   Outline · other neighbors")
    with table:
        st.caption(f"{len(adjacent)} adjacent · {len(neighbors)} valid neighbors")
        if neighbors:
            st.dataframe([dict(Row=i, Column=j, Intensity=int(image[i, j]),
                               Adjacent="Yes" if (i, j) in adjacent else "No")
                          for i, j in neighbors], hide_index=True, width="stretch")


def analysis():
    heading("Inspection  /  Intensity", "Image Analysis",
            "Inspect the selected image at native resolution. Nothing here changes the Studio pipeline.")
    controls, canvas = st.columns([1, 2], gap="large")
    with controls:
        doc, _ = source("analysis")
        token = (S.prefs.get("analysismode"), doc.token if doc else None)
        if S.get("analysis_id") != token:
            S.analysis_id = token
            S.pop("analysis", None)
            S.pop("equalized", None)
        if not doc:
            st.info("Choose an image or load one in Studio first.")
            return
        info(doc)
        if st.button("Analyze image", type="primary", width="stretch"):
            try:
                S.analysis = analysis_api.analyze_image(doc.image)
            except MemoryError:
                st.error("Not enough memory to analyze this source.")
        preview(doc.image, 320)
    with canvas:
        if "analysis" not in S:
            st.info("Select Analyze image to explore intensities, neighbors and equalization.")
            return
        stats = S.analysis
        st.subheader("Intensity profile")
        st.caption(f"{doc.name} · {stats['total_pixels']:,} pixels · "
                   f"{stats['minimum_intensity']} to {stats['maximum_intensity']}")
        for c, label, key in zip(st.columns(3), ("Range", "Mean", "Std. deviation"),
                                 ("intensity_range", "mean_intensity", "standard_deviation")):
            c.metric(label, round(stats[key], 2))
        distributions({"Selected": doc.image})
    st.divider()
    neighborhood(doc.image, doc.token)
    st.divider()
    st.subheader("Histogram equalization")
    st.caption("Compare the NumPy restoration method with OpenCV for this input only.")
    if st.button("Compare implementations"):
        with st.spinner("Equalizing full-resolution pixels…"):
            S.pop("equalized", None)
            try:
                S.equalized = hist.compare_implementations(doc.image)
            except MemoryError:
                st.error("Not enough memory to compare these images.")
    if "equalized" in S:
        custom, opencv, diff, values = S.equalized
        same = values["total_pixels"] - values["different_pixels"]
        st.write(f"**{same:,} matching pixels** of {doc.image.size:,} · "
                 f"maximum absolute difference {values['max_absolute_difference']}")
        for c, title, im in zip(st.columns(4), ["Original", "NumPy", "OpenCV", "Absolute difference"],
                                [doc.image, custom, opencv, diff.astype("uint8")]):
            with c:
                st.markdown("**"+title+"**")
                preview(im, 260)
        distributions({"Original": doc.image, "NumPy": custom, "OpenCV": opencv}, mapping=True)


def frequency_lab():
    heading("Inspection  /  Fourier domain", "Frequency Lab",
            "Inspect a centered spectrum and the effect of a radial filter at full resolution.")
    controls, canvas = st.columns([1, 2], gap="large")
    with controls:
        doc, _ = source("frequency")
        family = choose("family", "Filter family", ["Gaussian", "Ideal"])
        mode = choose("passband", "Pass band", ["Low-pass", "High-pass"])
        method = family.lower()+"_"+mode.lower().replace("-", "")
        high = method in HIGHPASS_METHODS
        cutoff = cutoff_control("lab", doc)
        key = (S.prefs.get("frequencymode"), doc.token if doc else None, method, cutoff)
        execute = st.button("Run frequency analysis", type="primary", width="stretch", disabled=not doc)
        if execute or S.get("frequency_id") != key:
            S.frequency_id = key
            S.pop("diagnostic", None)
            S.pop("diagnostic_zip", None)
        if high:
            st.info("High-pass shows signed detail. Its normalized display is not a restored document.")
        else:
            st.caption("Use Restoration Studio to process and evaluate low-pass stages.")
        if not doc:
            st.info("Select a source or open a document in Studio.")
            return
        info(doc)
        st.markdown("**Grayscale input**")
        preview(doc.image, 265)
    with canvas:
        if execute:
            with st.spinner("Computing the centered FFT and display previews…"):
                try:
                    S.diagnostic = inspect_frequency(doc.image, method, cutoff)
                except (ValueError, ResourceError) as exc:
                    st.error(str(exc))
                except MemoryError:
                    st.error("Not enough memory. Close other workloads and retry.")
                except Exception:
                    st.error("Frequency analysis failed. Check the document and cutoff.")
        if "diagnostic" not in S:
            st.caption("Run explicitly to calculate spectra. Changing settings clears prior results.")
            return
        config, files = S.diagnostic
        st.subheader(f"{family} {mode.lower()} · {cutoff:g} bins")
        st.caption(f"Full-resolution filter · {config['compute_ms']:.2f} ms · "
                   "Display previews only. Each log spectrum has its own contrast scale.")
        for c, name, label in zip([*st.columns(2), *st.columns(2)], files,
                                  ["Centered log spectrum", "Filter mask · white = pass",
                                   "Filtered log spectrum", "Normalized high-pass" if high else "Reconstruction"]):
            with c:
                st.markdown("**"+label+"**")
                st.image(files[name], width="stretch")
        if high:
            low, maximum = config["response_range"]
            st.markdown(f"**Signed response** · minimum {low:.5g} · maximum {maximum:.5g}")
            with st.expander("Signed samples around the strongest response"):
                row, col = config["sample_origin"]
                samples = config["signed_samples"]
                st.caption(f"Full-resolution values starting at row {row}, column {col}.")
                st.dataframe(pd.DataFrame(samples, index=range(row, row+len(samples)),
                                          columns=range(col, col+len(samples[0]))))
        st.caption(config["normalization"])
        if st.button("Prepare diagnostic ZIP"):
            try:
                S.diagnostic_zip = diagnostic_zip(doc.image, config, files)
            except (ValueError, MemoryError):
                st.error("Cannot package diagnostics. Check memory and rerun the filter.")
        if "diagnostic_zip" in S:
            st.download_button("diagnostics.zip", S.diagnostic_zip, "diagnostics.zip",
                               "application/zip", on_click="ignore")
