import numpy as np
from streamlit.testing.v1 import AppTest
from app_services.image_io import Document
from ui import components


def launch(monkeypatch):
    def demo(name, noisy=False):
        return Document("demo.png", "L", "fixture", np.eye(80, dtype="uint8")*255)
    monkeypatch.setattr(components, "demo", demo)
    return AppTest.from_file("../app.py", default_timeout=25).run()


def press(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception


def test_navigation(monkeypatch):
    at = launch(monkeypatch)
    assert not at.exception and at.title[0].value == "DocuRestore"
    for label in components.PAGES[1:]:
        press(at, label)
        assert at.title[0].value == label


def test_invalidate(monkeypatch):
    at = launch(monkeypatch)
    press(at, "Restoration Studio")
    assert not at.success
    press(at, "Run pipeline")
    assert at.success
    at.selectbox(key="w_kernel1").set_value(5).run()
    assert not at.exception and not at.success
    press(at, "Add stage")
    press(at, "Run pipeline")
    assert len(at.session_state["studio_run"][1].images) == 2
    press(at, "Reset pipeline")
    assert not at.success and not at.session_state["stages"]


def test_lab_transfer(monkeypatch):
    at = launch(monkeypatch)
    press(at, "Degradation Lab")
    press(at, "Apply degradation")
    press(at, "Open in Restoration Studio")
    assert at.session_state["transfer"][1] is None
    assert at.title[0].value == "Restoration Studio"


def test_error(monkeypatch):
    at = launch(monkeypatch)
    def missing(*args):
        raise ValueError("Demo missing")
    monkeypatch.setattr(components, "demo", missing)
    press(at, "Restoration Studio")
    assert at.warning and not at.success
