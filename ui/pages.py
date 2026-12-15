"""Public project overview, CE2 browser and teaching notes."""
from pathlib import Path
import pandas as pd
import streamlit as st
from app_services.history import ROOT, KEYS, METRICS, history, select
from app_services.image_io import demo
from .components import go, heading, choose, PAGES


@st.cache_data(show_spinner=False, max_entries=2)
def historical(version):
    return history()


def data():
    version = tuple((p.name, p.stat().st_mtime_ns) for p in sorted(ROOT.glob("*.*")))
    return historical(version)


def stats_row(stats):
    with st.container(key="numbers"):
        cells = "".join(f'<div>{title}<strong>{int(value):,}</strong></div>'
                        for title, value in stats.items())
        st.html('<div class="counts">'+cells+'</div>')


def overview():
    heading("An-Najah National University   /   Digital Image Processing", "DocuRestore",
            "Document Image Enhancement & Restoration System")
    with st.container(key="intro"):
        a, b = st.columns([1.05, 1], gap="large")
        with a:
            st.subheader("Restore a document")
            st.write("Build up to four stages with nine restoration methods across spatial, "
                     "intensity, histogram and frequency processing. Compare with a confirmed "
                     "clean reference and export full-resolution images and replay settings.")
            st.button("Open Restoration Studio", type="primary", on_click=go, args=(PAGES[1],),
                      icon=":material/arrow_forward:")
        with b:
            try:
                cols = st.columns(2)
                for col, noisy, caption in zip(cols, [True, False], ["Impulse noise", "Clean reference"]):
                    im = demo("Arabic document", noisy).image
                    col.image(im[630:985, 695:1105], width="stretch")
                    col.caption(caption)
                st.caption("Development sample 008 · matched details")
            except ValueError:
                st.info("Demo unavailable. You can still upload a document.")
    st.markdown("**Input image → Analysis → Restoration pipeline → Evaluation → Export**")
    a, b = st.columns(2)
    a.button("Image Analysis", key="inspect", on_click=go, args=("Image Analysis",), width="stretch")
    b.button("Frequency Lab", key="spectra", on_click=go, args=("Frequency Lab",), width="stretch")
    a.caption("Explore pixel neighborhoods, histograms and equalization.")
    b.caption("Inspect spectra with two high-pass diagnostics separate from restoration.")
    st.markdown("#### Controlled Experiment 2")
    try:
        s = data()[0]
        docs = len(pd.read_csv("dataset/metadata.csv", usecols=["image_id"]))
        variants = len(pd.read_csv("outputs/degradations/degradation_metadata.csv", usecols=["variant_id"]))
        stats_row({"Source files": docs, "Variants": variants, **{k: s[k] for k in
                   ("Restorations", "Records", "Configurations")}})
        if docs < 30 or variants < 240:
            st.caption("Source and variant counts reflect the local review subset.")
    except Exception:
        st.info("Project inventory unavailable. Studio and Lab accept uploads independently.")
    for col, i, desc in zip(st.columns(3), [2, 3, 4], [
        "Add Gaussian or impulse noise, uneven lighting, blur or low contrast.",
        "Compare the observed effects of kernel size, severity and filter cost.",
        "Explore convolution, padding, image fidelity and the evaluation protocol."]):
        col.button(PAGES[i], key="open"+str(i), on_click=go, args=(PAGES[i],), width="stretch")
        col.write(desc)
    st.caption("Development demos use documented sources 002, 008 and 012. "
               "Five controlled defects are generated from clean development references. "
               "Held-out documents remain excluded. No final pipeline has been selected.")


def figure(name):
    path = ROOT/"figures"/(name+".png")
    if path.is_file():
        st.image(str(path), width="stretch")
    else:
        st.warning("Historical figure unavailable.")


def dashboard():
    heading("Historical data  /  Development only", "Experiment Dashboard",
            "Controlled Experiment 2 · full-page measurements · descriptive comparisons")
    try:
        stats, cfg, ranks, changed, examples = data()
    except Exception:
        st.error("Missing or inconsistent Experiment 2 files. Restore the approved outputs to continue.")
        return
    st.badge("Balsam · Experiment 2 · shared development set", color="green")
    st.caption("Fawzia’s preliminary Experiments 1 and 3 used synthetic data. Formal shared-corpus "
               "Experiments 1 and 3 are pending. Edge correlation and Edge F1 are distinct measures.")
    stats_row(stats)
    with st.container(horizontal=True):
        a, b, c, d = [st.container(width=w) for w in (205, 150, 150, 115)]
    with a:
        noise = choose("noise", "Noise", ["gaussian_noise", "salt_and_pepper"],
                       format_func=lambda s: s.replace("_", " ").title())
    with b:
        level = choose("level", "Severity", ["mild", "moderate", "severe"], 1)
    with c:
        method = choose("filter", "Method", ["All", "mean", "median", "gaussian"])
    with d:
        size = choose("size", "Kernel", ["All", 3, 5, 7])
    chosen = select(cfg, noise, level, method, size)
    metric = choose("metric", "Measure", METRICS)
    field = METRICS[metric]
    plot = chosen.pivot(index=KEYS[3], columns=KEYS[2], values=field)
    st.bar_chart(plot, x_label="Kernel side (px)", y_label=metric,
                 color=[{"mean": "#155BA5", "median": "#007962", "gaussian": "#C34A1F"}[k]
                        for k in plot.columns], stack=False, height=270)
    st.caption("Mean per page · change = restored minus noisy · latency is the median of "
               "five-call medians after one warmup. These observations apply to development pages only.")
    st.dataframe(chosen[KEYS[2:]+list(METRICS.values())].rename(columns={v:k for k,v in METRICS.items()}),
                 hide_index=True)
    st.download_button("Download filtered table", chosen.to_csv(index=False).encode(), "selection.csv")
    st.subheader("Development rankings")
    st.caption("All nine configurations for the selected noise and severity. Rank 1 maximizes mean SSIM. "
               "Check exact edges and latency before interpreting small differences.")
    st.dataframe(select(ranks, noise, level).sort_values("rank_ssim"), hide_index=True)
    with st.expander("Conditional reference sensitivity · 16 vs 15 pages"):
        st.write("Excluding dev_clean_001 preserves all SSIM leaders. The moderate Gaussian "
                 "tolerant F1 leader changes from Median 5 to Mean 3.")
        st.dataframe(select(changed, noise, level), hide_index=True)
    st.subheader("Study figures")
    chart = choose("chart", "All conditions", ["tradeoff", "tolerance", "psnr", "ssim", "latency"])
    figure(chart)
    st.subheader("Success and failure examples")
    example = choose("example", "Selection rule", examples.rule)
    st.dataframe(examples.loc[examples.rule == example, ["case_id", "delta_psnr_db", "delta_ssim"]],
                 hide_index=True)
    if example in {"minimum_delta_ssim", "minimum_delta_psnr_db", "minimum_delta_edge_f1_t0",
                   "tolerant_gap", "disagreement", "max_gain_salt_and_pepper", "max_gain_gaussian_noise"}:
        figure(example)
    for name in ("configuration_summary", "parameter_rankings", "raw_results", "runtime_samples"):
        st.download_button("Download "+name+".csv", (ROOT/(name+".csv")).read_bytes(), name+".csv")


def methodology():
    heading("Study notes  /  Digital Image Processing", "Methodology",
            "An-Najah National University · Balsam and Fawzia · Integration in progress")
    st.subheader("From scan to grayscale")
    st.write("Every operation consumes a nonempty 2D uint8 image in [0, 255] and preserves dimensions. "
             "Apply EXIF orientation, composite alpha on white, then use Pillow luminance "
             "(0.299 R + 0.587 G + 0.114 B). Only the first TIFF page is used. Convert high-depth "
             "inputs explicitly before uploading. Preview scaling never affects processing.")
    st.subheader("Controlled defects")
    st.markdown("""
- **Gaussian noise** adds seeded normal deviations with a chosen mean and standard deviation.
- **Salt and pepper** replaces a seeded fraction with white or black according to the salt ratio.
- **Uneven illumination** multiplies by a smooth horizontal or vertical gain.
- **Gaussian blur** spreads local intensity using a weighted kernel.
- **Low contrast** contracts intensity differences around 128.
""")
    st.subheader("Spatial filtering and convolution")
    st.write("Mean uses equal weights. Gaussian gives more weight to nearby pixels. Both reflect "
             "without repeating the endpoint. Median ranks the local intensities and repeats border "
             "pixels. It can suppress impulses but can also remove small punctuation.")
    st.latex(r"g(y,x)=\sum_i\sum_j h(i,j) f(y-i,x-j)")
    st.write("Correlation uses the forward window directly. Convolution reverses both kernel axes "
             "for that window. The Task 3 zero-padded example gives 21 at the center "
             "(−1 + 2 × 7 + 8). Correlation gives −1 (2 + 2 × 3 − 9).")
    st.code("""Input       Kernel      Flipped     Output
1 2 3       0  1  2     -1  0  0     4  13 16
4 5 6       0  0  0      0  0  0     7  21 23
7 8 9       0  0 -1      2  1  0     0  -4 -5""", language=None)
    st.subheader("Reference and timing")
    st.latex(r"\mathrm{MSE}=\frac{1}{N}\sum_p (I_p-R_p)^2,\quad "
             r"\mathrm{PSNR}=10\log_{10}(255^2/\mathrm{MSE})")
    st.write("Only a clean, spatially aligned reference supports fidelity scores. Identity yields "
             "infinite PSNR. SSIM uses local luminance, contrast and structure with a uniform 7×7 "
             "window, sample covariance and fixed range 255. Negative values are valid. Sobel "
             "magnitude ≥50 defines edges. Exact F1 requires coordinate equality. Tolerance 1 "
             "accepts the surrounding 3×3 neighborhood, allowing multiple matches. Neither measures OCR.")
    st.write("Studio sums single filter calls. Experiment 2 timed five calls after a warmup and "
             "excluded scoring and file operations. Its 16 development pages share noise draws "
             "across three severities for each noise family. Testing pages remain held out.")
    st.subheader("Observed on development pages")
    st.write("Median 3 led salt-and-pepper SSIM. Gaussian noise favored Median 3, Gaussian 5 "
             "and Gaussian 7 with rising severity. Mean from scratch was checked against OpenCV "
             "and excluded as a duplicate method. Large backgrounds, threshold choice and shared "
             "realizations limit interpretation. These results establish no statistical significance.")
    figure("ssim")
    st.subheader("Pixels and tone")
    st.write("Black is 0 and white is 255. Four neighbors share a side. Eight also include "
             "diagonals. Adjacency requires both values in V. A histogram counts intensities. "
             "The PDF divides counts by the pixel count and the CDF accumulates those probabilities.")
    st.latex(r"g=255(f/255)^\gamma,\quad T(k)=255\,\frac{CDF(k)-CDF_{min}}{1-CDF_{min}}")
    st.write("Positive gamma below one brightens. Contrast stretching maps the observed minimum "
             "and maximum linearly to the full range. NumPy equalization uses the first occupied "
             "CDF value and a rounded lookup table. Constant inputs keep their intensity.")
    st.subheader("Centered frequency filters")
    st.latex(r"H_G(D)=e^{-D^2/(2c^2)},\quad H_I(D)=\mathbf{1}_{D\le c},\quad H_{HP}=1-H_{LP}")
    st.write("The FFT shifts DC to the center for inspection. D and cutoff c are radial distances "
             "in FFT bins. Ideal truncation can cause ringing near text edges. Gaussian attenuation "
             "is smooth. Extreme cutoffs use representable limiting gains to avoid overflow and "
             "preserve DC. Low-pass reconstructs a document. High-pass displays signed detail only.")
    st.caption("Without a reference inspect text and artifacts visually. Shared Experiments 1, 3, "
               "4 and 5 remain pending.")
    st.caption("Codex assisted with implementation, explanatory text, tests and verification. "
               "Independent student review remains pending.")
