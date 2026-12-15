"""Phase 4 per-session, UI-to-export and diagnostic contracts."""
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from app_services import diagnostics as diag, image_io, pipeline
from src import frequency_filters as ff
from ui import components, pages


def document(shape=(21, 31)):
    a = np.arange(np.prod(shape), dtype=np.uint8).reshape(shape)
    return image_io.Document("fixture.png", "L", "fixture", image_io.frozen(a))


def launch(monkeypatch, target, shape=(21, 31)):
    def demo(*_):
        return document(shape)
    monkeypatch.setattr(components, "demo", demo)
    monkeypatch.setattr(pages, "demo", demo)
    app = Path(__file__).resolve().parents[1]/"app.py"
    at = AppTest.from_file(str(app), default_timeout=30).run()
    press(at, target)
    return at


def press(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception


def select(at, key, value):
    at.selectbox(key="w_"+key).set_value(value).run()
    assert not at.exception


def test_editor_all_schemas_and_reset(monkeypatch):
    at = launch(monkeypatch, "Restoration Studio")
    assert len(components.PAGES) == 7
    assert len(at.selectbox(key="w_method1").options) == 9
    for method, model in pipeline.REGISTRY.items():
        select(at, "method1", method)
        assert {w.key for w in at.number_input} == {
            "w_"+name+"1" for name in model.parameters if name != "kernel_size"}
        assert ("w_kernel1" in {w.key for w in at.selectbox}) == ("kernel_size" in model.parameters)
        press(at, "Run pipeline")
        press(at, "Prepare downloads")
        files = at.session_state["exports"][1]
        row, = json.loads(files["pipeline_config.json"])["stages"]
        assert row["algorithm"] == method and tuple(row["parameters"]) == model.parameters
        assert "psnr" in json.loads(files["metrics.json"])["final"]
    at.number_input(key="w_cutoff1").set_value(0.).run()
    assert at.error and "exports" not in at.session_state and "studio_run" not in at.session_state
    select(at, "method1", "gamma")
    at.number_input(key="w_gamma1").set_value(.7).run()
    select(at, "method1", "contrast_stretching")
    select(at, "method1", "gamma")
    assert at.number_input(key="w_gamma1").value == 1.


def test_repeated_order_and_mixed_replay(monkeypatch):
    at = launch(monkeypatch, "Restoration Studio")
    for _ in range(3):
        press(at, "Add stage")
    assert next(b for b in at.button if b.label == "Add stage").disabled
    select(at, "method2", "gamma")
    at.number_input(key="w_gamma2").set_value(.8).run()
    select(at, "method3", "gaussian_lowpass")
    select(at, "kernel4", 7)
    at.button(key="Move up4").click().run()
    press(at, "Run pipeline")
    press(at, "Prepare downloads")
    with ZipFile(BytesIO(at.session_state["exports"][1]["processing.zip"])) as z:
        config = json.loads(z.read("pipeline_config.json"))
        x = image_io.decode(z.read("input.png"), "input.png").image
        assert [m["id"] for m in config["stages"]] == ["1", "2", "4", "3"]
        for i, m in enumerate(config["stages"], 1):
            x = pipeline.REGISTRY[m["algorithm"]].apply(x, **m["parameters"])
            assert image_io.digest(x) == m["output_sha256"]
            np.testing.assert_array_equal(x, image_io.decode(
                z.read(f"intermediate/stage_{i:02}.png"), "step.png").image)
        np.testing.assert_array_equal(x, image_io.decode(z.read("final.png"), "final.png").image)
    at.checkbox(key="w_known").check().run()
    assert "studio_run" not in at.session_state and "exports" not in at.session_state


@pytest.mark.parametrize("shape", [(1, 1), (1, 4), (4, 1), (5, 6)])
def test_inspection_boundaries(monkeypatch, shape):
    at = launch(monkeypatch, "Image Analysis", shape)
    press(at, "Analyze image")
    for n in range(2):
        at.number_input[n].set_value(0).run()
    at.selectbox[-1].set_value(8).run()
    assert not at.exception
    count = min(shape[0], 2)*min(shape[1], 2)-1
    assert any(f"{count} adjacent" in x.value for x in at.caption)
    press(at, "Compare implementations")
    assert at.session_state["equalized"][3]["total_pixels"] == np.prod(shape)
    select(at, "analysismode", "Studio final")
    assert "equalized" not in at.session_state and "analysis" not in at.session_state


@pytest.mark.parametrize("method", diag.LOW + diag.HIGHPASS_METHODS)
def test_diagnostic_zip(method):
    x = document().image
    config, files = diag.inspect_frequency(x, method, 4.)
    with ZipFile(BytesIO(diag.diagnostic_zip(x, config, files))) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == 7
        cfg = json.loads(z.read("diagnostic_config.json"), parse_constant=pytest.fail)
        assert cfg == config and cfg["input_sha256"] == image_io.digest(x)
        assert cfg["algorithm"] == method and "psnr" not in cfg and "ssim" not in cfg
        np.testing.assert_array_equal(image_io.decode(z.read("visualization.png"), "v.png").image,
                                      ff.frequency_filter(x, 4., method))
        if method in diag.HIGHPASS_METHODS:
            y, col = cfg["sample_origin"]
            response = ff.apply_frequency_filter(x, 4., method)[0]
            np.testing.assert_array_equal(response[y:y+5, col:col+5], cfg["signed_samples"])
    with pytest.raises(ValueError):
        diag.diagnostic_zip(x[::-1], config, files)


def test_frequency_session_and_no_rerun(monkeypatch):
    calls = []
    original = ff.forward_fft

    def spy(x):
        calls.append(x.shape)
        return original(x)
    monkeypatch.setattr(ff, "forward_fft", spy)
    at = launch(monkeypatch, "Frequency Lab")
    select(at, "passband", "High-pass")
    press(at, "Run frequency analysis")
    at.run()
    press(at, "Prepare diagnostic ZIP")
    assert len(calls) == 1 and at.session_state["diagnostic_zip"]
    other = launch(monkeypatch, "Frequency Lab")
    assert "diagnostic" not in other.session_state
    at.number_input[0].set_value(2.).run()
    assert "diagnostic" not in at.session_state and "diagnostic_zip" not in at.session_state
    press(at, "Run frequency analysis")
    select(at, "family", "Ideal")
    assert len(calls) == 2 and "diagnostic" not in at.session_state
    monkeypatch.setattr(diag, "available", lambda: 100)
    press(at, "Run frequency analysis")
    assert at.error and len(calls) == 2 and "diagnostic" not in at.session_state


def test_guard_releases_on_failure(monkeypatch):
    x = document().image
    monkeypatch.setattr(diag, "available", lambda: None)
    with diag.admission(x):
        with pytest.raises(diag.ResourceError):
            diag.inspect_frequency(x, "ideal_lowpass", 3)
    with pytest.raises(MemoryError):
        with diag.admission(x):
            raise MemoryError()
    with diag.admission(x) as plan:
        assert plan["available_bytes"] is None


def test_reference_confirmation_and_export_privacy(monkeypatch):
    from ui import workspaces
    candidate = document((14, 8))
    monkeypatch.setattr(workspaces, "source", lambda area: (doc, None))
    monkeypatch.setattr(workspaces, "upload", lambda *args: candidate)
    doc = document()
    at = launch(monkeypatch, "Restoration Studio")
    press(at, "Run pipeline")
    assert at.session_state["studio_run"][2]["final"]["psnr"] is None
    at.checkbox(key="w_provide").check().run()
    assert "studio_run" not in at.session_state
    at.checkbox(key="aligned_"+candidate.token+doc.token).check().run()
    assert "dimensions differ" in at.error[0].value
    candidate = document()
    at.run()
    at.checkbox(key="aligned_"+candidate.token+doc.token).check().run()
    press(at, "Run pipeline")
    press(at, "Prepare downloads")
    assert "reference.png" not in ZipFile(BytesIO(at.session_state["exports"][1]["processing.zip"])).namelist()
    next(c for c in at.checkbox if "Include clean" in c.label).check().run()
    assert "exports" not in at.session_state
    press(at, "Prepare downloads")
    assert "reference.png" in ZipFile(BytesIO(at.session_state["exports"][1]["processing.zip"])).namelist()
    at.checkbox(key="aligned_"+candidate.token+doc.token).uncheck().run()
    assert "exports" not in at.session_state and "studio_run" not in at.session_state


def test_diagnostics_release_on_source_change(monkeypatch):
    at = launch(monkeypatch, "Frequency Lab")
    press(at, "Run frequency analysis")
    press(at, "Prepare diagnostic ZIP")
    select(at, "frequencymode", "Upload")
    assert "diagnostic" not in at.session_state and "diagnostic_zip" not in at.session_state
    with pytest.raises(ValueError):
        image_io.decode(b"not a PNG", "scan.png")
    press(at, "Restoration Studio")
    press(at, "Run pipeline")
    press(at, "Image Analysis")
    select(at, "analysismode", "Studio final")
    press(at, "Analyze image")
    assert at.session_state["analysis"]["total_pixels"] == 21*31
    press(at, "Restoration Studio")
    select(at, "method1", "contrast_stretching")
    press(at, "Image Analysis")
    assert "analysis" not in at.session_state
    assert not any(b.label == "Analyze image" for b in at.button)
