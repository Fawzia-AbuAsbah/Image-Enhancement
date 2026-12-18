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
    'exp4': Study('Experiment 4: Controlled Pipeline Ordering', 1536,
        'formal_experiments/experiment_4_analysis/phase6c_exp4',
        'Formal development selection: 128 mixed inputs, 128 baselines and 1,408 restorations; 12 configurations on 16 clean sources.',
        'Fresh matched timing: 7,040 samples, one warmup and five repetitions. Algorithm-only latency excludes metrics, export and I/O.',
        'MG was approved and frozen after human acceptance of fading, fine-detail loss and residual illumination. A fixed pipeline is not universally optimal.',
        ('paired_orders', 'paired_ablations', 'harm_gates', 'quality_runtime', 'runtime_distribution',
         'quality_gaussian_noise_low_contrast', 'MG_sheet_1_detail', 'MG_sheet_3_detail', 'MG_sheet_4_detail')),
    'exp5': Study('Experiment 5: Frozen Held-out Evaluation', 388,
        'formal_experiments/experiment_5_analysis/phase8d_exp5',
        'Formal held-out evaluation: 194 inputs, 388 baseline/MG records; 8 clean sources and 2 unpaired real documents. No tuning or reselection.',
        '970 original measured samples and 1,164 benchmark calls, including warmups. Algorithm-only runtime is separate from interrupted wall-clock execution and metadata recovery.',
        'Blur is not repaired; severe Gaussian/low-contrast inputs retain mottling and fading. Clean controls deteriorate. Real small text and manuscript detail can fade despite improved paired metrics.',
        ('single_before_after', 'mixed_before_after', 'single_severity_changes', 'mixed_severity_changes',
         'paired_change_distributions', 'development_heldout_mixed', 'development_heldout_cells',
         'clean_control_damage', 'runtime_analysis', 'visual_V06', 'visual_V09', 'visual_V17',
         'visual_V23', 'visual_V26', 'visual_V33', 'visual_V46', 'visual_V49', 'visual_V60', 'visual_V61')),
}
METRICS = {'PSNR (dB)': 'psnr_db_mean', 'SSIM': 'ssim_mean', 'MSE': 'mse_mean',
           'Exact Edge F1': 'edge_f1_t0_mean', 'Tolerant Edge F1': 'edge_f1_t1_mean',
           'Algorithm latency (ms)': 'runtime_median_ms_median'}
TABLES = {'configuration_summary', 'parameter_rankings', 'rankings',
          'conditional_reference_sensitivity', 'without_001_configuration_summary',
          'runtime_sample_summary', 'visual_case_index', 'failure_cases'}
FINAL_TABLES = {
    'exp4': {'pooled_summary', 'configuration_summary', 'eligibility_candidates', 'eligibility_cells',
             'simplicity_audit', 'ablation_cells', 'without_001_pooled_summary',
             'without_001_eligibility_candidates', 'runtime_summary', 'visual_index', 'visual_assessment'},
    'exp5': {'stratum_quality', 'cell_quality', 'family_quality', 'severity_quality', 'document_quality',
             'development_heldout', 'clean_controls', 'runtime_summary', 'runtime_flags',
             'metric_disagreements', 'visual_figure_index', 'visual_assessment'},
}
FINAL_JSON = {'exp4': {'development_review.json'}, 'exp5': {'timing_analysis.json'}}
EXP5_RUN = 'formal_experiments/experiment_5/full/phase8c_exp5'


def recovery():
    """Interpret the existing receipt, without repeating its image/pixel verification."""
    root=ROOT/'outputs'/EXP5_RUN
    raw=(root/'run_manifest.json').read_bytes()
    run=json.loads(raw)
    analysis=json.loads(artifact('exp5','analysis_manifest.json').read_bytes())
    if sha256(raw).hexdigest()!=analysis['raw_manifest_sha256'] or run.get('status')!='complete':
        raise ValueError('Completed recovered manifest differs from the analysis provenance.')
    metadata=run['recovery']
    if metadata['receipt_path']!='recovery/integrity_receipt.json':
        raise ValueError('Unexpected recovery receipt path.')
    saved=(root/metadata['receipt_path']).read_bytes()
    if sha256(saved).hexdigest()!=metadata['receipt_sha256']:
        raise ValueError('Recovery receipt checksum differs.')
    receipt=json.loads(saved)
    if (receipt.get('method')!='metadata_only_recovery_not_ordinary_verification'
            or receipt.get('status')!='verified_complete_metadata_recovery'
            or receipt.get('original_execution_identity_sha256')!=analysis['execution_identity_sha256']
            or not receipt.get('original_failures_preserved')
            or receipt['verification']['unresolved_failures']!=0
            or len(run.get('failures',[]))!=len(run.get('recovery_resolutions',[]))):
        raise ValueError('Inconsistent metadata recovery receipt.')
    return {'method':receipt['method'], 'historical_failures':len(run['failures']),
            'remaining_unresolved_failures':receipt['verification']['unresolved_failures'],
            'verified_counts':{k:receipt['verification'][k] for k in
                ('checkpoints','attempt_files','artifact_entries','representative_cases','native_stage_images')},
            'limitations':receipt['limitations'], 'receipt_sha256':metadata['receipt_sha256'],
            'scope':'Receipt interpretation and metadata hashes only; no fresh source, pixel or numerical verification.'}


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
    if study=='exp5':
        recovery()
        return data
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
    return data['derived_hashes' if study in FINAL_TABLES else
                'derived_files' if study=='exp1' else 'derived_file_hashes']


def load_table(study, name):
    if name not in FINAL_TABLES.get(study,TABLES):
        raise ValueError('Unsupported dashboard table.')
    evidence=inventory(study)
    raw=artifact(study,name+'.csv').read_bytes()
    expected=evidence.get(name+'.csv')
    if expected is None or sha256(raw).hexdigest()!=expected:
        raise ValueError('Saved table differs from the verified analysis inventory.')
    frame=pd.read_csv(BytesIO(raw))
    if name=='configuration_summary' and study not in FINAL_TABLES:
        required={'degradation_type','severity','documents',*METRICS.values()}
        if not required<=set(frame) or len(frame)!={'exp1':48,'exp2':54,'exp3':96}[study] or not frame.documents.eq(16).all():
            raise ValueError('Unexpected configuration summary schema or document coverage.')
        if study=='exp2':
            frame=frame.copy()  # Consolidate the wide historical CSV before adding a label.
            frame['config_id']=frame.processing_method+'_'+frame.kernel_size.astype(int).astype(str)
        if frame.duplicated(['degradation_type','severity','config_id']).any():
            raise ValueError('Duplicate configuration summaries.')
    return frame


def load_json(study, name):
    if name not in FINAL_JSON.get(study,set()):
        raise ValueError('Unsupported dashboard metadata.')
    raw=artifact(study,name).read_bytes()
    if sha256(raw).hexdigest()!=inventory(study).get(name):
        raise ValueError('Saved metadata differs from the verified inventory.')
    return json.loads(raw)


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
