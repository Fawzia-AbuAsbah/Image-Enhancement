"""Presentation of existing Experiment 4/5 analysis; no processing dependencies."""
import streamlit as st
from app_services import experiments as evidence
from .experiment_dashboard import read, show_image
from .evidence_tables import display_table


def saved_table(study, name, columns=None, frame=None, suffix=''):
    frame=read(study,name) if frame is None else frame
    if frame is not None:
        display_table(frame if columns is None else frame[[c for c in columns if c in frame]],
                     hide_index=True)
        st.download_button('Download '+name.replace('_',' '),frame.to_csv(index=False).encode(),
                           study+'_'+name+'.csv',key=study+'_download_'+name+suffix)
    return frame


def scientific_figures(study):
    name=st.selectbox('Saved scientific figure',evidence.STUDIES[study].figures,key=study+'_figure')
    show_image(study,name+'.png')
    st.caption('Existing scientific figure; no restoration, rescoring or experiment execution on this page.')


def exp4():
    st.success('Final development selection: MG — Median 3×3 → Gamma 0.5. Human trade-off acceptance recorded in Phase 7; configuration v1 is frozen.')
    st.caption('M = Median 3×3; G = Gamma 0.5; S = Contrast Stretching. Letter order is processing order. Baseline is untreated and untimed.')
    tabs=st.tabs(['All configurations','Selection and sensitivity','Visual evidence and runtime'])
    with tabs[0]:
        st.subheader('All 12 configurations: equal-document pooled results')
        saved_table('exp4','pooled_summary',['config_id','documents','mse_mean','psnr_db_mean','ssim_mean',
                     'edge_f1_t0_mean','edge_f1_t1_mean','runtime_median_ms_median'])
        st.subheader('Degradation and severity cells')
        cfg=read('exp4','configuration_summary')
        if cfg is not None:
            a,b=st.columns(2)
            degradation=a.selectbox('Mixed degradation',sorted(cfg.degradation_type.unique()),key='exp4_noise')
            severity=b.selectbox('Mixed severity',sorted(cfg.severity.unique()),key='exp4_severity')
            saved_table('exp4','configuration_summary',frame=evidence.filtered(cfg,degradation,severity))
    with tabs[1]:
        st.markdown('**Approved practical engineering tolerances, not statistical equivalence:** pooled SSIM gain ≥0.005 over baseline; each cell ΔSSIM ≥−0.010, Δexact F1 ≥−0.020, ΔPSNR ≥−0.5 dB. Three-stage candidates need ≥0.005 pooled SSIM gain over every proper two-stage ablation, with cell harm gates retained.')
        st.write('Simplicity: eligible candidates within 0.005 SSIM, 0.5 dB PSNR and 0.010 exact F1 of the highest-SSIM candidate, pooled and in every cell, prefer fewer stages. Then break ties by SSIM, PSNR, exact F1, latency and identifier. All three-stage configurations failed added-stage justification; MG remained the recommendation.')
        saved_table('exp4','eligibility_candidates')
        with st.expander('Per-cell quality/harm gates, simplicity and ablations'):
            for name in ('eligibility_cells','simplicity_audit','ablation_cells'):
                st.markdown('**'+name.replace('_',' ').title()+'**'); saved_table('exp4',name)
        st.subheader('Prespecified n=15 sensitivity: exclude dev_clean_001')
        st.write('Recommendation unchanged: MG. SSIM 0.778117; PSNR 14.617172 dB; exact F1 0.787031; tolerant F1 0.865668; protocol latency 135.6832 ms. The historical analysis review predates human approval and is preserved unchanged.')
        saved_table('exp4','without_001_pooled_summary',['config_id','documents','mse_mean','psnr_db_mean','ssim_mean','edge_f1_t0_mean','edge_f1_t1_mean'])
    with tabs[2]:
        scientific_figures('exp4')
        saved_table('exp4','runtime_summary')
        st.caption('MG protocol latency 135.2744 ms; complete run checkpoint elapsed 4,090.23 s. These describe different scopes.')
        st.warning('Development visual review found fading on severe Gaussian/low-contrast text, fine-line and illustration-detail loss on source 014, and residual gradients. Strong impulse suppression does not imply lossless text preservation. Human acceptance was for a fixed academic pipeline, not universal optimality.')
        with st.expander('Existing representative case index and recorded visual observations'):
            saved_table('exp4','visual_index'); saved_table('exp4','visual_assessment')


def paired_section(stratum):
    names={'single':'Single degradations — 120 inputs', 'mixed':'Mixed degradations — 64 inputs',
           'clean':'Clean controls — 8 inputs'}
    st.subheader(names[stratum])
    frame=read('exp5','stratum_quality')
    if frame is not None:
        saved_table('exp5','stratum_quality',frame=frame.loc[frame.stratum==stratum],suffix=stratum,
                    columns=['metric','cases','documents','baseline_mean','restored_mean','delta_mean',
                             'improved','unchanged','worsened','baseline_positive_infinite','delta_negative_infinite'])
    if stratum=='clean':
        st.warning('All eight clean controls deteriorated. Baseline MSE is zero and PSNR is +∞; restored PSNR is finite and ΔPSNR is −∞. Nonfinite values are retained; do not treat finite-only averages as complete coverage.')
        saved_table('exp5','clean_controls')
    else:
        cell=read('exp5','cell_quality')
        if cell is not None:
            part=cell.loc[cell.stratum==stratum]
            a,b=st.columns(2)
            degradation=a.selectbox('Degradation family',sorted(part.degradation_type.unique()),key='exp5_'+stratum+'_noise')
            severity=b.selectbox('Severity',sorted(part.severity.unique()),key='exp5_'+stratum+'_severity')
            saved_table('exp5','cell_quality',frame=part.loc[(part.degradation_type==degradation)&(part.severity==severity)],suffix=stratum)


def exp5():
    st.caption('194 inputs = 120 single + 64 mixed + 8 clean + 2 real. 384 paired records and 4 unpaired records. The two real documents have no genuine aligned clean references.')
    tabs=st.tabs(['Single degradations','Mixed degradations','Clean controls','Unpaired real documents',
                  'Generalization and runtime','Visual review and recovery'])
    for tab,stratum in zip(tabs[:3],('single','mixed','clean')):
        with tab: paired_section(stratum)
    with tabs[3]:
        st.subheader('Unpaired real documents — visual assessment only')
        st.info('No full-reference MSE, PSNR, SSIM or Edge F1 is available for test_real_001 or test_real_002. Runtime remains measurable. No proxy reference or OCR score is substituted.')
        which=st.selectbox('Real document',['visual_V60','visual_V61'],key='exp5_real_figure')
        show_image('exp5',which+'.png')
        st.warning('V60: weak Arabic strokes, dots and diacritics fade. V61: small newspaper text becomes less readable after Median, then loses further contrast after Gamma; headings remain recognizable. No exhaustive character-preservation claim.')
    with tabs[4]:
        st.subheader('Development versus held-out: matching mixed cells only')
        st.caption('16 development versus 8 held-out clean sources, equal document weighting. Independent cohorts, not paired documents; no candidate reselection.')
        saved_table('exp5','development_heldout')
        st.subheader('Original measured runtime')
        saved_table('exp5','runtime_summary')
        saved_table('exp5','runtime_flags')
        st.caption('One warmup + five measured repetitions, sequential, OpenCV threads=1. Algorithm-only: excludes loading, scoring and export. Across 970 samples mean 115.3013 ms, median 86.3041 ms. Workload protocol latency 65.234725 ms uses document medians and is not the sample mean. The flagged real-document timing sample is retained.')
        st.caption('Numerical/export segments: 885.52 s; first-to-last timestamp span: 1,094.58 s, including the interruption gap. Preparation and metadata recovery have distinct scopes; do not sum overlapping intervals.')
        with st.expander('Per-document outcomes and metric disagreements'):
            saved_table('exp5','document_quality'); saved_table('exp5','metric_disagreements')
    with tabs[5]:
        scientific_figures('exp5')
        st.warning('Visual observations were supplied after AI-assisted inspection; they are distinct from formal human application approval. Better PSNR/SSIM can reflect background fidelity while strokes and punctuation fade. No OCR accuracy or exhaustive page-level preservation was measured.')
        st.write('V17 shows strong impulse removal with readable 1867/dash but residual gradient; V26 retains mottling and fades digits/grid lines; V06 does not reverse blur; V09 shows unnecessary clean-image damage.')
        with st.expander('Saved representative index and earlier assistant observations'):
            saved_table('exp5','visual_figure_index'); saved_table('exp5','visual_assessment')
        st.subheader('Metadata-only recovery provenance')
        try:
            receipt=evidence.recovery()
            st.json(receipt)
            st.caption('Two historical failures remain recorded. Their appended resolutions preserve all numerical records, timings and attempts. This display validates metadata linkage, not original source pixels or a fresh ordinary execution verification.')
        except (OSError,ValueError,KeyError,TypeError) as exc:
            st.warning('Recovery provenance unavailable or inconsistent: '+str(exc))


def render(study):
    spec=evidence.STUDIES[study]
    st.subheader(spec.title)
    a,b=st.columns(2)
    a.metric('Approved evaluation records',f'{spec.records:,}')
    b.metric('Independent sources','16 development' if study=='exp4' else '8 paired + 2 unpaired')
    st.write(spec.quality); st.info(spec.timing)
    st.caption('Formal saved evidence; preliminary synthetic results remain separate. Lower MSE/latency and higher PSNR/SSIM/Edge F1 are preferable, but fidelity is not readability.')
    (exp4 if study=='exp4' else exp5)()
    st.subheader('Scientific limitations'); st.write(spec.limitations)
    st.caption('Only verified saved CSV/JSON and existing analysis figures are loaded. Missing artifacts are reported locally. No experiments, restoration algorithms or metrics run when opening the dashboard.')
