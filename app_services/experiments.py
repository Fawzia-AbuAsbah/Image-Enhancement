"""Small, read-only projections of committed experimental evidence.

No dataset, restoration, evaluation or experiment-runner imports belong here.
"""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Study:
    title: str
    records: int
    folder: str
    quality: str
    timing: str
    limitations: str
    figures: tuple


STUDIES = {
    'exp1': Study('Experiment 1: Intensity Enhancement', 768,
        'formal_experiments/experiment_1_analysis/phase5b2_exp1',
        'Formal development results: 96 baselines and 672 newly evaluated restorations.',
        'Fresh Experiment 1 timing: 3,360 measured samples. Laptop sleep affected wall time; algorithm-only latency is separate.',
        'Enhancement can increase contrast while worsening fidelity or exact edges. Gamma 1 is an identity control; no universal best gamma is implied.',
        ('psnr_ssim_comparison', 'edge_comparison', 'paired_gains', 'runtime_distributions', 'document_ssim_gains')),
    'exp2': Study('Experiment 2: Spatial Filtering', 960, 'experiment_2',
        'Historical formal evidence: 96 baselines and 864 spatial restorations, verified against the approved CE2 receipt.',
        'Historical Experiment 2 timing: 4,320 samples. Do not compare these latencies directly with later runs; Experiment 3 provides fresh matched spatial/frequency timing.',
        'Larger kernels can erase punctuation and thin strokes. Conditional-reference sensitivity can change the tolerant-edge leader.',
        ('psnr', 'ssim', 'tolerance', 'latency', 'tradeoff')),
    'exp3': Study('Experiment 3: Spatial versus Frequency Filtering', 1536,
        'formal_experiments/experiment_3_analysis/phase5d_exp3',
        '960 inherited baseline/spatial quality records exactly match CE2; 576 frequency quality records were newly calculated. These are not 1,536 new independent observations.',
        'Fresh matched Experiment 3 timing for every restoration: 7,200 samples. Historical CE2 timing is excluded. Complete wall time: 7,009.39 seconds, including export.',
        'Ideal low-pass examples show ringing and halos. Strong smoothing loses fine text. Periodic FFT boundary artifacts were not positively identified. High-pass diagnostics are not restoration candidates.',
        ('psnr_ssim_comparison', 'edge_comparison', 'kernel_cutoff_effects', 'fresh_runtime_distributions', 'quality_runtime_tradeoffs', 'spectra_masks_gaussian_noise', 'spectra_masks_salt_and_pepper')),
}
METRICS = {'PSNR (dB)': 'psnr_db_mean', 'SSIM': 'ssim_mean', 'MSE': 'mse_mean',
           'Exact Edge F1': 'edge_f1_t0_mean', 'Tolerant Edge F1': 'edge_f1_t1_mean',
           'Algorithm latency (ms)': 'runtime_median_ms_median'}
TABLES = {'configuration_summary', 'parameter_rankings', 'rankings',
          'conditional_reference_sensitivity', 'without_001_configuration_summary',
          'runtime_sample_summary', 'visual_case_index', 'failure_cases'}


def folder(study):
    return ROOT/'outputs'/STUDIES[study].folder


def artifact(study, relative):
    """Confine UI reads to the selected committed evidence directory."""
    base=folder(study).resolve(); path=(base/relative).resolve()
    if not path.is_relative_to(base):
        raise ValueError('Artifact path leaves the study directory.')
    return path


def version(study, relative):
    """Cache token changes when an artifact appears, disappears or is replaced."""
    path=artifact(study,relative)
    try:
        s=path.stat(); return s.st_mtime_ns,s.st_size
    except FileNotFoundError:
        return None


def manifest(study):
    name='run_manifest.json' if study=='exp2' else 'analysis_manifest.json'
    data=json.loads(artifact(study,name).read_text(encoding='utf-8'))
    if data.get('status')!='complete':
        raise ValueError('The saved study is not marked complete.')
    return data


def inventory(study):
    data=manifest(study)
    if study=='exp2':
        receipt=json.loads((ROOT/'outputs/formal_experiments/experiment_2_verification/phase5b1/verification.json').read_text(encoding='utf-8'))
        if receipt.get('status')!='passed' or receipt.get('records')!=960 or data.get('records')!=960:
            raise ValueError('Historical verification receipt is unavailable or inconsistent.')
        return {Path(k).relative_to('outputs/experiment_2').as_posix():v for k,v in receipt['historical_files'].items()}
    return data['derived_files' if study=='exp1' else 'derived_file_hashes']


def load_table(study, name):
    if name not in TABLES:
        raise ValueError('Unsupported dashboard table.')
    evidence=inventory(study)
    raw=artifact(study,name+'.csv').read_bytes()
    expected=evidence.get(name+'.csv')
    if expected is None or sha256(raw).hexdigest()!=expected:
        raise ValueError('Saved table differs from the verified analysis inventory.')
    frame=pd.read_csv(BytesIO(raw))
    if name=='configuration_summary':
        required={'degradation_type','severity','documents',*METRICS.values()}
        if not required<=set(frame) or len(frame)!={'exp1':48,'exp2':54,'exp3':96}[study] or not frame.documents.eq(16).all():
            raise ValueError('Unexpected configuration summary schema or document coverage.')
        if study=='exp2':
            frame=frame.copy()  # Consolidate the wide historical CSV before adding a label.
            frame['config_id']=frame.processing_method+'_'+frame.kernel_size.astype(int).astype(str)
        if frame.duplicated(['degradation_type','severity','config_id']).any():
            raise ValueError('Duplicate configuration summaries.')
    return frame


def filtered(frame, degradation, severity):
    return frame.loc[(frame.degradation_type==degradation)&(frame.severity==severity)].copy()


def load_image(study, name):
    """Only pre-generated PNGs, never dataset inputs or native restorations."""
    if Path(name).name!=name or not name.endswith('.png'):
        raise ValueError('Expected a generated figure basename.')
    raw=artifact(study,'figures/'+name).read_bytes()
    expected=inventory(study).get('figures/'+name)
    if expected is None or sha256(raw).hexdigest()!=expected:
        raise ValueError('Saved figure differs from the verified evidence inventory.')
    return raw
