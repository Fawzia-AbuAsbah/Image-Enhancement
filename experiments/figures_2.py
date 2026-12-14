"""Report panels from saved full-page scores. Reproduce only selected images."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image

from . import experiment_2 as e
from .analyze_experiment_2 import OUT, NOISE, LEVEL, METHOD, K, TIME, T0, T1, restore

FIG = OUT / "figures"
COLORS = {"mean": "#155BA5", "median": "#007962", "gaussian": "#C34A1F"}
NAMES = dict(gaussian_noise="Gaussian noise", salt_and_pepper="Salt and pepper")
PANELS = {"psnr": ("psnr_db", "PSNR (dB)"), "ssim": ("ssim", "SSIM"),
          "exact_edges": (T0, "Exact edge F1"), "tolerant_edges": (T1, "Tolerant edge F1"),
          "latency": (TIME, "Median latency (ms)")}


def save(fig, name, title, note):
    fig.suptitle(title, x=.065, ha="left", fontsize=17, weight="bold", color="#122F48", y=.975)
    fig.text(.065, .025, note, fontsize=10, color="#41586B")
    fig.tight_layout(rect=(.03, .065, .99, .9))
    fig.savefig(FIG / (name+".png"), dpi=210, facecolor="white")
    plt.close(fig)


def panels(results):
    cells = results["configuration_summary"]
    for name, (field, title) in PANELS.items():
        fig, axes = plt.subplots(2, 3, figsize=(12, 6.7), sharey=True, sharex=True)
        for i, noise in enumerate(NAMES):
            for j, level in enumerate(e.C["severity"]):
                ax = axes[i, j]
                ax.set_title(NAMES[noise]+"  /  "+level, fontsize=11)
                ax.set_xticks([3, 5, 7])
                for method, color in COLORS.items():
                    series = [r for r in cells if (r[NOISE], r[LEVEL], r[METHOD]) == (noise, level, method)]
                    ax.plot([int(r[K]) for r in series],
                            [r[field+("_median" if field == TIME else "_mean")] for r in series],
                            marker="o", color=color, label=method.title(), lw=2)
                if field != TIME:
                    base = next(r for r in results["baseline_summary"]
                                if r[NOISE] == noise and r[LEVEL] == level)
                    ax.axhline(base[field+"_mean"], color="#566B78", ls=":", label="Noisy")
                if not j:
                    ax.set_ylabel(title)
                if i:
                    ax.set_xlabel("Kernel side (px)")
                ax.grid(axis="y", alpha=.22)
        if field == TIME:
            axes[0, 0].set_ylim(bottom=0)
        if field in (T0, T1):
            axes[0, 0].set_ylim(0, 1.04)
        handles, labels = axes[0, 0].get_legend_handles_labels()
        fig.legend(handles, labels, ncol=4, loc="upper right", frameon=False, bbox_to_anchor=(.98,.98))
        save(fig, name, title+" by kernel size",
             ("Median of 16 document medians, five timed calls each." if field == TIME else
              "Mean over 16 paired development pages. Dotted line shows the unfiltered input."))
    pooled = results["noise_method_kernel_summary"]
    for name in ("tradeoff", "tolerance"):
        fig, axes = plt.subplots(1, 2, figsize=(11, 5.6), sharex=True, sharey=True)
        cost = name == "tradeoff"
        for ax, noise in zip(axes, NAMES):
            ax.set_title(NAMES[noise])
            if not cost:
                ax.plot([0, 1], [0, 1], ls=":", color="gray")
            for method, color in COLORS.items():
                data = [r for r in pooled if r[NOISE] == noise and r[METHOD] == method]
                for r, marker in zip(data, ["o", "s", "^"]):
                    x = r[TIME+"_median" if cost else T0+"_mean"]
                    y = r["ssim_mean" if cost else T1+"_mean"]
                    ax.scatter(x, y, marker=marker, color=color, s=80, edgecolor="white",
                               label=method.title() if marker == "o" else None)
            ax.set_xlabel("Median latency (ms, log scale)" if cost else "Exact F1")
            ax.set_ylabel("Mean SSIM" if cost else "Tolerant F1")
            ax.grid(alpha=.2)
            if cost:
                ax.set_xscale("log")
        fig.legend(*axes[0].get_legend_handles_labels(), ncol=3, loc="upper right", frameon=False)
        save(fig, name, "Quality and latency" if cost else "Allowance for a one-pixel shift",
             "Circles 3 px   /   Squares 5 px   /   Triangles 7 px     •     16 pages across three severities. "
             + ("Times pooled by page median." if cost else "Dotted line indicates equality."))


def crop(ref):
    # Anchor a fixed crop to the densest 420 x 310 reference edge tile.
    w, h = 420, 310
    mask = e.ev.sobel_edges(ref)
    return max(((x, y, w, h) for y in range(0, len(ref)-h+1, h)
                for x in range(0, ref.shape[1]-w+1, w)),
               key=lambda p: mask[p[1]:p[1]+h, p[0]:p[0]+w].sum())


def examples(rows, selected):
    index = {r["case_id"]: r for r in rows}
    for item in selected:
        r = index[item["case_id"]]
        b = index[r["input_variant_id"]+"__baseline"]
        ref, noisy, image = restore(r)
        x, y, w, h = crop(ref)
        images = [ref, noisy, image]
        labels = ["Clean reference", "Noisy input", f'{r[METHOD].title()} {r[K]} px']
        scores = [None, b, r]
        if item["comparison_case"]:
            other = index[item["comparison_case"]]
            images.insert(2, restore(other)[2])
            labels.insert(2, other[METHOD].title()+" 3 px")
            scores.insert(2, other)
        fig, axes = plt.subplots(1, len(images)+1, figsize=(4*len(images)+2, 4.8),
                                 gridspec_kw={"width_ratios": [.53]+[1]*len(images)})
        axes[0].imshow(ref, cmap="gray", vmin=0, vmax=255)
        axes[0].add_patch(Rectangle((x, y), w, h, fill=False, color="#F54B19", lw=2))
        axes[0].set_title("Page overview")
        axes[0].axis("off")
        for ax, im, label, s in zip(axes[1:], images, labels, scores):
            ax.imshow(im[y:y+h, x:x+w], cmap="gray", vmin=0, vmax=255, interpolation="nearest")
            ax.set_title(label, color=COLORS.get(label.lower().split()[0], "#122F48"))
            ax.set_xticks([])
            ax.set_yticks([])
            if s:
                ax.set_xlabel(f'{s["psnr_db"]:.2f} dB   |   SSIM {s["ssim"]:.4f}\n'
                              f'F1 exact {s[T0]:.4f}   |   tolerant {s[T1]:.4f}')
        title = r["source_image_id"]+"    /    "+NAMES[r[NOISE]]+"    /    "+r[LEVEL]
        save(fig, item["rule"], title,
             f'{item["rule"].replace("_", " ").title()}    •    Full-page scores. Matched enlarged '
             f'{w} × {h} px crops from ({x}, {y}). Source {ref.shape[1]} × {len(ref)} px.')


def render(rows, results):
    FIG.mkdir(exist_ok=True)
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
    panels(results)
    examples(rows, results["failure_cases"])


def verify(results):
    for name in list(PANELS)+["tradeoff", "tolerance"]+[r["rule"] for r in results["failure_cases"]]:
        with Image.open(FIG / (name+".png")) as im:
            e.check(im.width > 1800, name)
            im.verify()
