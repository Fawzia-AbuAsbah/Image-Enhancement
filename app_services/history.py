"""Read-only CE2 projections with explicit schema and inventory checks."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path("outputs/experiment_2")
KEYS = ["degradation_type", "severity", "processing_method", "kernel_size"]
METRICS = {"SSIM": "ssim_mean", "PSNR (dB)": "psnr_db_mean", "Exact F1": "edge_f1_t0_mean",
           "Tolerant F1": "edge_f1_t1_mean", "Latency (ms)": "runtime_median_ms_median",
           "SSIM change": "delta_ssim_mean", "PSNR change (dB)": "delta_psnr_db_mean"}


def table(root, name, columns, count=None):
    path = root/(name+".csv")
    df = pd.read_csv(path)
    if not set(columns) <= set(df.columns) or (count and len(df) != count):
        raise ValueError("Unexpected CE2 schema or record count.")
    return df


def history(root=ROOT):
    manifest = json.loads((root/"run_manifest.json").read_text(encoding="utf8"))
    raw = table(root, "raw_results", KEYS+["split", "case_id", "document_id", "record_type"], 960)
    timing = table(root, "runtime_samples", ["case_id", "runtime_ms", "repetition_index"], 4320)
    cfg = table(root, "configuration_summary", KEYS+list(METRICS.values())+["documents"], 54)
    rank = table(root, "parameter_rankings", KEYS+["rank_ssim", "ssim_mean", "psnr_db_mean"], 72)
    change = table(root, "conditional_reference_sensitivity", KEYS+["ssim_rank16", "ssim_rank15",
                   "edge_f1_t1_rank16", "edge_f1_t1_rank15"], 72)
    cases = table(root, "failure_cases", ["case_id", "rule", "delta_psnr_db", "delta_ssim"], 7)
    counts = raw.record_type.value_counts().to_dict()
    if (manifest["status"] != "complete" or manifest["records"] != len(raw)
            or manifest["samples"] != len(timing) or not raw.case_id.is_unique
            or set(raw.split) != {"development"} or raw.document_id.nunique() != 16
            or counts != {"baseline": 96, "restoration": 864} or not cfg.documents.eq(16).all()
            or cfg.duplicated(KEYS).any() or not timing.groupby("case_id").size().eq(5).all()):
        raise ValueError("Incomplete historical data.")
    stats = {"Documents": raw.document_id.nunique(), "Baselines": counts["baseline"],
             "Restorations": counts["restoration"], "Records": len(raw),
             "Configurations": len(cfg), "Timings": len(timing)}
    return stats, cfg, rank, change, cases


def select(data, noise, level, method="All", size="All"):
    result = data
    for key, value in zip(KEYS, (noise, level, method, size)):
        if value != "All":
            result = result[result[key] == value]
    return result.copy()
