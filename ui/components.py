"""Shared session controls and consistent display geometry."""
from io import BytesIO
import streamlit as st
from PIL import Image
from app_services.image_io import DEMOS, decode, demo

S = st.session_state
PAGES = ["Overview", "Restoration Studio", "Degradation Lab", "Experiment Dashboard", "Methodology",
         "Image Analysis", "Frequency Lab"]
ICONS = ["space_dashboard", "tune", "science", "monitoring", "menu_book", "grid_on", "waves"]


def go(page):
    if page != S.page:
        for key in ("diagnostic", "diagnostic_zip", "analysis", "equalized", "exports"):
            S.pop(key, None)
    S.page = page


def heading(category, title, subtitle):
    st.html(f'<div class="eyebrow">{category}</div>')
    st.title(title)
    st.caption(subtitle)


def init():
    S.setdefault("page", PAGES[0])
    S.setdefault("prefs", {})
    S.setdefault("docs", {})
    S.setdefault("stages", [])
    S.setdefault("serial", 0)


def remember(key):
    S.prefs[key] = S["w_"+key]


def choose(key, label, options, default=0, **kwargs):
    options = list(options)
    value = S.prefs.get(key, options[default])
    index = options.index(value) if value in options else default
    return st.selectbox(label, options, index=index, key="w_"+key,
                        on_change=remember, args=(key,), **kwargs)


def toggle(key, label, default=False):
    return st.checkbox(label, S.prefs.get(key, default), key="w_"+key, on_change=remember, args=(key,))


def number(key, label, low, high, value, step):
    return st.number_input(label, low, high, S.prefs.get(key, value), step,
                           format="%.6g" if high is None else None,
                           key="w_"+key, on_change=remember, args=(key,))


def upload(key, label):
    widget = "file_"+key+str(S.get(key+"_reset", 0))

    def changed():
        S.docs.pop(key, None)
        S.pop(key+"_error", None)
        f = S[widget]
        if f is not None:
            try:
                S.docs[key] = decode(f.getvalue(), f.name)
            except ValueError as exc:
                S[key+"_error"] = str(exc)
    st.file_uploader(label, type=["png", "jpeg", "jpg", "tif", "tiff", "bmp"],
                     key=widget, on_change=changed)
    if S.get(key+"_error"):
        st.error(S[key+"_error"])
    if key in S.docs:
        if not S.get(widget):
            st.text(S.docs[key].name)
        if st.button("Clear file", key="clear_"+key):
            S.docs.pop(key)
            S[key+"_reset"] = S.get(key+"_reset", 0)+1
            st.rerun()
    return S.docs.get(key)


def source(area):
    lab = area != "studio"
    modes = ["Development demo", "Upload"]
    if area in ("analysis", "frequency"):
        modes.extend(("Studio input", "Studio final"))
    if not lab and "transfer" in S:
        modes.append("Lab result")
    mode = choose(area+"mode", "Source", modes)
    if mode != "Development demo":
        S.pop(area+"_demo_data", None)
    if mode == "Studio input":
        return S.get("studio_input"), None
    if mode == "Studio final":
        return S.get("studio_final"), None
    if mode == "Upload":
        st.caption("PNG, JPEG, TIFF or BMP · 25 MiB · 10 MP")
        return upload(area, "Document"), None
    if mode == "Lab result":
        return S.transfer[:2]
    name = choose(area+"demo", "Development document", DEMOS)
    if not lab:
        st.caption("Moderate salt-and-pepper noise")
    cache = area+"_demo_data"
    if S.get(cache, (None,))[0] != name:
        try:
            clean = demo(name)
            S[cache] = (name, clean if lab else demo(name, True), None if lab else clean)
        except ValueError as exc:
            st.warning(str(exc))
            return None, None
    return S[cache][1:]


def info(doc):
    im = doc.image
    h, w = im.shape
    st.text(doc.name)
    st.caption(f"{w:,} × {h:,} px · {im.size:,} pixels · {doc.mode} → uint8 · "
               f"range {im.min()}–{im.max()}  \n{doc.notes}")


def preview(im, height=500):
    view = Image.fromarray(im)
    view.thumbnail((900, height), Image.Resampling.LANCZOS)
    data = BytesIO()
    view.save(data, format="PNG", compress_level=1)
    with st.container(horizontal=True, horizontal_alignment="center"):
        st.image(data.getvalue(), width=min(view.width, 640))


def compare(before, after, label, key):
    h, w = before.shape
    st.caption(f"Resized page previews · full output {w:,} × {h:,} px · grayscale 0–255")
    for c, title, im in zip(st.columns(2), ["Input", label], [before, after]):
        with c:
            st.markdown("**"+title+"**")
            preview(im, 420)
    st.markdown("#### Matched detail")
    x, y = st.columns(2)
    px = x.slider("Horizontal position (%)", 0, 100, 50, key=key+"x")
    py = y.slider("Vertical position (%)", 0, 100, 40, key=key+"y")
    left, top = max(w-360, 0)*px//100, max(h-225, 0)*py//100
    st.caption(f"Top left ({left}, {top}) · {min(w,360)} × {min(h,225)} source pixels · enlarged to fit")
    for c, im in zip(st.columns(2), [before, after]):
        c.image(im[top:top+225, left:left+360], width="stretch")
