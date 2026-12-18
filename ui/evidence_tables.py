"""Readable dashboard headers without changing saved schemas, values or exports."""
import streamlit as st

LABELS = {
    'config_id': 'Configuration', 'source_image_id': 'Source document',
    'degradation_type': 'Degradation', 'noise_type': 'Noise', 'intensity_type': 'Intensity degradation',
    'documents': 'Documents (n)', 'records': 'Evaluation records', 'cases': 'Input cases',
    'samples': 'Measured timing samples', 'stages': 'Number of stages',
    'eligible': 'Baseline quality/harm eligible', 'added_stage_justified': 'Added stage justified',
    'latency_ms': 'Algorithm latency (ms)',
    'runtime_median_ms_median': 'Algorithm latency (ms; protocol)',
    'protocol_latency_ms': 'Algorithm latency (ms; protocol)',
    'baseline_mean': 'Input (document mean)', 'restored_mean': 'MG (document mean)',
    'delta_mean': 'Change (MG minus input; document mean)',
    'baseline_positive_infinite': 'Input +infinity count',
    'delta_negative_infinite': 'Change -infinity count',
    'pooled_ssim_pass': 'Pooled SSIM gate passed', 'cell_ssim_pass': 'Cell SSIM gate passed',
    'cell_exact_pass': 'Cell exact-edge gate passed', 'cell_psnr_pass': 'Cell PSNR gate passed',
    'cell_noninferiority': 'Cell simplicity margins passed',
    'pooled_noninferiority': 'Pooled simplicity margins passed',
    'development_restored': 'Development MG', 'heldout_restored': 'Held-out MG',
    'edge_f1_t0': 'Exact Edge F1', 'edge_f1_t1': 'Tolerant Edge F1',
    'psnr_db': 'PSNR (dB)', 'ssim': 'SSIM', 'mse': 'MSE',
}


def column_labels(columns):
    labels={}
    for name in columns:
        if name in LABELS:
            labels[name]=LABELS[name]
            continue
        for metric,title in (('mse','MSE'),('psnr_db','PSNR (dB)'),('ssim','SSIM'),
                             ('edge_f1_t0','Exact Edge F1'),('edge_f1_t1','Tolerant Edge F1')):
            if name==metric+'_mean': labels[name]=title+' (document mean)'; break
            if name=='delta_'+metric+'_mean': labels[name]='Change in '+title+' (mean)'; break
            if name=='delta_'+metric: labels[name]='Change in '+title; break
        else:
            labels[name]=name  # Keep unfamiliar statistical qualifiers explicit.
    return labels


def display_table(frame, **kwargs):
    st.dataframe(frame, column_config=column_labels(frame.columns), **kwargs)
