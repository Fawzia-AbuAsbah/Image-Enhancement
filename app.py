"""DocuRestore entry point."""
import streamlit as st
from ui.components import S, PAGES, ICONS, go, init
from ui.pages import overview, dashboard, methodology
from ui.workspaces import studio, lab
from ui.inspection import analysis, frequency_lab

st.set_page_config(page_title="DocuRestore", page_icon=":material/description:", layout="wide")
init()
st.html("""
<style>
.eyebrow {color:#006E67; font-size:0.8rem; font-weight:750; letter-spacing:.12em; text-transform:uppercase}
.brand {font-size:1.64rem; font-weight:760; letter-spacing:-.05em; color:white}
.brand span {color:#67DFCD}
.labnote {font-size:.9rem; color:#C4D6E4; line-height:1.6}
.st-key-navigation button {justify-content:flex-start; padding:.6rem .85rem}
.st-key-navigation button p {font-size:.98rem; font-weight:550}
.st-key-navigation button[kind="secondary"] {background:#10283E; border-color:#10283E}
.st-key-navigation button:hover {background:#235069}
.st-key-navigation button[kind="primary"] {background:#006E67; border-color:#269B91}
.st-key-intro {background:#F1F7F7; padding:1.5rem; border-radius:16px}
.st-key-numbers {border-block:1px solid #DAE5E9; padding:1rem 0}
.counts {display:grid; grid-template-columns:repeat(auto-fit,minmax(min(128px,100%),1fr));
         gap:1rem; font-size:.92rem; color:#35536A}
.counts strong {display:block; font-size:1.9rem; color:#10283E; font-weight:600}
h1 {letter-spacing:-.038em; font-size:clamp(1.8rem,3vw,2.45rem)!important}
h2,h3 {letter-spacing:-.025em}
.pixels {border-collapse:separate;border-spacing:4px;margin:0 auto}
.pixels td {background:#edf3f6;border:0!important;text-align:center;border-radius:7px;
            min-width:3rem;padding:.6rem!important;color:#25425a}
.pixels .selected {background:#10283e;color:white;font-weight:700}
.pixels .adjacent {background:#00786f;color:white}
.pixels .neighbor {box-shadow:inset 0 0 0 2px #75aea9}
.st-key-navigation {gap:.3rem}
@media (max-width:650px){.st-key-intro{padding:.8rem} .block-container{padding-inline:1rem}}
</style>""")
with st.sidebar:
    st.html('<div class="brand">Docu<span>Restore</span></div>'
            '<div class="labnote">Digital Image Processing</div>')
    st.divider()
    with st.container(key="navigation"):
        for index in (0, 5, 1, 2, 6, 3, 4):
            page, icon = PAGES[index], ICONS[index]
            st.button(page, icon=f":material/{icon}:", width="stretch", on_click=go,
                      args=(page,), type="primary" if S.page == page else "secondary")
    st.divider()
    st.html('<div class="labnote">An-Najah National University<br>Balsam &amp; Fawzia<br><br>'
            'Local session · Development build</div>')
    if st.button("Clear workspace", icon=":material/delete_sweep:"):
        S.clear()
        st.rerun()
dict(zip(PAGES, [overview, studio, lab, dashboard, methodology, analysis, frequency_lab]))[S.page]()
