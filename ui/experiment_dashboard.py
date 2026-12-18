"""Experiment Dashboard: saved development and held-out evidence only."""
import pandas as pd
import streamlit as st
from app_services import experiments as evidence
from .components import heading
from .evidence_tables import display_table


def remember_study():
    st.session_state.prefs['formal_study'] = st.session_state.formal_study


def tokens(study, relative):
    name='run_manifest.json' if study=='exp2' else 'analysis_manifest.json'
    receipt=evidence.ROOT/'outputs/formal_experiments/experiment_2_verification/phase5b1/verification.json'
    stamp=None
    if study=='exp2' and receipt.is_file():
        s=receipt.stat(); stamp=(s.st_mtime_ns,s.st_size)
    if study=='exp5':
        root=evidence.ROOT/'outputs'/evidence.EXP5_RUN
        stamp=tuple((p.stat().st_mtime_ns,p.stat().st_size) if p.exists() else None
                    for p in (root/'run_manifest.json',root/'recovery/integrity_receipt.json'))
    return evidence.version(study,relative),evidence.version(study,name),stamp


@st.cache_data(show_spinner=False, max_entries=32)
def table(study, name, version):
    return evidence.load_table(study,name)


@st.cache_data(show_spinner=False, max_entries=8)
def image(study, name, version):
    return evidence.load_image(study,name)


def read(study,name):
    try:
        return table(study,name,tokens(study,name+'.csv'))
    except (OSError,ValueError,KeyError,TypeError) as exc:
        st.warning(f'Saved {name} unavailable or inconsistent: {exc}')
        return None


def show_image(study,name):
    try:
        st.image(image(study,name,tokens(study,'figures/'+name)),width='stretch')
    except (OSError,ValueError,KeyError,TypeError) as exc:
        st.info(f'Saved figure unavailable: {name}. {exc}')


def dashboard():
    heading('Formal evidence / Five completed experiments','Experiment Dashboard',
            'Saved scientific results · development selection and frozen held-out evaluation')
    studies=list(evidence.STUDIES)
    prefs=st.session_state.setdefault('prefs',{})
    remembered=prefs.get('formal_study',studies[0])
    study=st.selectbox('Study',studies,index=studies.index(remembered) if remembered in studies else 0,
                       format_func=lambda k:evidence.STUDIES[k].title,
                       key='formal_study',on_change=remember_study)
    prefs['formal_study']=study
    spec=evidence.STUDIES[study]
    if study in evidence.FINAL_TABLES:
        from .final_experiment_dashboard import render
        render(study)
        return
    st.subheader(spec.title)
    st.badge('Historical formal evidence' if study=='exp2' else 'Formal experimental evidence',color='green')
    a,b=st.columns(2); a.metric('Approved evaluation records',f'{spec.records:,}'); b.metric('Independent development documents','16')
    st.write(spec.quality)
    st.info(spec.timing)
    st.caption('Preliminary synthetic Experiments 1 and 3 are separate earlier evidence and are excluded from these formal tables and rankings. Edge correlation is not Edge F1.')
    cfg=read(study,'configuration_summary')
    if cfg is None:
        st.info('Restore the committed evidence artifacts to view this study. Other studies remain available.')
        return
    a,b,c=st.columns(3)
    noise=a.selectbox('Degradation',sorted(cfg.degradation_type.unique()),key=study+'_noise')
    severity=b.selectbox('Severity',['mild','moderate','severe'],key=study+'_severity')
    metric=c.selectbox('Measure',list(evidence.METRICS),key=study+'_metric')
    selected=evidence.filtered(cfg,noise,severity); field=evidence.METRICS[metric]
    st.subheader('Algorithm and parameter comparison')
    finite=pd.to_numeric(selected[field],errors='coerce').replace([float('inf'),float('-inf')],float('nan'))
    chart=selected[['config_id']].assign(value=finite).dropna()
    if not chart.empty:
        st.bar_chart(chart.set_index('config_id'),y='value',color='#007962',y_label=metric,height=280)
    st.caption('Lower MSE and latency are better; higher PSNR, SSIM and F1 are better. Nonfinite values are omitted only from the chart and remain in the saved tables. Baselines are untimed.')
    columns=['config_id',*evidence.METRICS.values()]
    columns += [x for x in selected if x.startswith('delta_') and x.endswith('_mean')]
    display_table(selected[columns],hide_index=True)
    st.download_button('Download selected configurations',selected.to_csv(index=False).encode(),study+'_selection.csv')
    with st.expander('Coverage, variability and full saved summary'):
        st.caption('Equal document weighting. Counts of missing/infinite values and variability remain as saved; finite-only means do not imply complete coverage. Tolerant F1 can conceal displacement and fine-detail loss.')
        display_table(selected,hide_index=True)
    st.caption('Parameters: gamma 0.5/0.8/1/1.5/2, stretching and NumPy equalization (Experiment 1); spatial kernels 3/5/7 (Experiments 2–3); ideal/Gaussian low-pass c40/80/160 (Experiment 3). D0=(c/700)×min(H,W), in centered FFT bins. No filter is recomputed here.')
    with st.expander('Saved rankings and conditional-reference sensitivity'):
        name='parameter_rankings' if study=='exp2' else 'rankings'
        ranks=read(study,name)
        if ranks is not None: display_table(evidence.filtered(ranks,noise,severity),hide_index=True)
        name='conditional_reference_sensitivity' if study=='exp2' else 'without_001_configuration_summary'
        sensitivity=read(study,name)
        st.caption('Prespecified sensitivity excludes dev_clean_001: 15 equally weighted source documents. Rankings are descriptive, not significance tests.')
        if sensitivity is not None: display_table(evidence.filtered(sensitivity,noise,severity),hide_index=True)
    st.subheader('Scientific figures and runtime')
    chart=st.selectbox('Saved scientific figure',spec.figures,key=study+'_figure')
    show_image(study,chart+'.png')
    st.caption('Algorithm-only runtime: one warmup, five measured complete calls per restoration; case median, within-document median, then median across documents. Scoring, export and I/O are excluded. Wall time includes these phases; timing repetitions are not independent documents.')
    if study!='exp2':
        with st.expander('Fresh timing sample statistics'):
            runtime=read(study,'runtime_sample_summary')
            if runtime is not None: display_table(runtime,hide_index=True)
    st.subheader('Representative before/after and failure cases')
    examples=read(study,'failure_cases' if study=='exp2' else 'visual_case_index')
    if examples is not None and not examples.empty:
        i=st.selectbox('Saved representative',list(range(len(examples))),
            format_func=lambda n:str(examples.iloc[n]['case_id']),key=study+'_case')
        case=examples.iloc[i]
        display_table(examples.iloc[[i]],hide_index=True)
        if study=='exp2': show_image(study,str(case['rule'])+'.png')
        else:
            tag=str(case['visual_id'])
            show_image(study,tag+'_page.png'); show_image(study,tag+'_detail.png')
        st.caption('Objectively selected successes, failures and metric disagreements are illustrative, not an estimate of artifact prevalence. Page previews and matched native crops were generated during analysis.')
    st.subheader('Scientific limitations')
    st.write(spec.limitations)
    st.write('These 16 development documents, fixed grids and single noise realizations do not establish OCR accuracy or statistical significance. Experiment 4 selected MG using development evidence; the frozen pipeline was evaluated separately in Experiment 5. Preliminary results remain separate from formal evidence.')
    st.caption('All data and figures are loaded from existing evidence. Missing or inconsistent artifacts are reported locally; the dashboard never reruns an experiment, filter or metric.')
