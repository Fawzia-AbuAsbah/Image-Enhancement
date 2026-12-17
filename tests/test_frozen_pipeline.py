"""Freeze contract tests use synthetic arrays only; no dataset readers."""
from dataclasses import replace
import hashlib
import json

import numpy as np
import pytest

import app_services.frozen_pipeline as frozen
from app_services.pipeline import REGISTRY, Stage, run
from experiments.controlled4.runner import sequence


def test_exact_frozen_order_parameters_and_identity():
    configuration = frozen.load_frozen_config()
    assert configuration["status"] == "frozen"
    assert configuration["configuration_version"] == "1.0.0"
    assert configuration["selection"] == "MG" and configuration["adaptive"] is False
    stages = frozen.frozen_stages()
    assert [(s.uid, s.method, s.params()) for s in stages] == [
        ("1", "median", {"kernel_size": 3}), ("2", "gamma", {"gamma": .5})]
    assert [s["boundary"] for s in configuration["stages"]] == ["Replicate", "Not applicable"]
    assert configuration["human_approval"]["accepted"] is True
    assert configuration["human_approval"]["experiment_5_authorized"] is False
    assert configuration["provenance"]["records"] == 1536


def test_digest_sidecar_and_reproducible_serialization():
    raw = frozen.CONFIG_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == frozen.CONFIG_SHA256
    assert frozen.CONFIG_PATH.with_suffix(".json.sha256").read_text().split()[0] == frozen.CONFIG_SHA256
    configuration = frozen.load_frozen_config()
    assert frozen.serialize_configuration(configuration) == raw
    reordered = dict(reversed(list(configuration.items())))
    assert frozen.serialize_configuration(reordered) == raw
    assert frozen.serialize_configuration(json.loads(raw)) == raw


@pytest.mark.parametrize("change", ["gamma", "kernel", "order", "status", "provenance", "extra", "format"])
def test_tampering_and_parameter_drift_rejected(tmp_path, change):
    configuration = frozen.load_frozen_config()
    if change == "gamma":
        configuration["stages"][1]["parameters"]["gamma"] = .8
    elif change == "kernel":
        configuration["stages"][0]["parameters"]["kernel_size"] = 5
    elif change == "order":
        configuration["stages"].reverse()
    elif change == "status":
        configuration["status"] = "draft"
    elif change == "provenance":
        configuration["provenance"]["records"] = 128
    elif change == "extra":
        configuration["overrides"] = {"gamma": 1.}
    raw = frozen.serialize_configuration(configuration)
    if change == "format":
        raw += b" "
    path = tmp_path / "tampered.json"
    path.write_bytes(raw)
    with pytest.raises(frozen.FrozenPipelineError, match="integrity"):
        frozen.load_frozen_config(path)


@pytest.mark.parametrize("kind", ["random", "impulse", "ramp", "constant", "single", "noncontiguous", "readonly"])
def test_exact_equivalence_contract_and_input_immutability(kind):
    image = np.random.default_rng(72).integers(0, 256, (25, 31), dtype=np.uint8)
    if kind == "impulse":
        image[:] = 100
        image[::3, ::4] = 255
        image[1::4, 1::3] = 0
    elif kind == "ramp":
        image = np.tile(np.arange(256, dtype=np.uint8), (7, 1))
    elif kind == "constant":
        image[:] = 49
    elif kind == "single":
        image = np.array([[64]], dtype=np.uint8)
    elif kind == "noncontiguous":
        image = image[::2, ::-2]
    elif kind == "readonly":
        image.flags.writeable = False
    original = image.copy()
    was_writeable = image.flags.writeable
    actual = frozen.run_frozen(image)
    formal = sequence(image, "MG")
    production = run(image, (Stage("1", "median", parameters={"kernel_size": 3}),
                             Stage("2", "gamma", parameters={"gamma": .5})))
    assert np.array_equal(actual.final, formal)
    assert np.array_equal(actual.final, production.final)
    assert len(actual.images) == len(actual.timings) == 2
    assert actual.final.dtype == np.uint8 and actual.final.shape == image.shape
    assert actual.final.flags.c_contiguous and not actual.final.flags.writeable
    assert not np.shares_memory(actual.final, image)
    assert np.array_equal(image, original) and image.flags.writeable == was_writeable


def test_registry_drift_rejected(monkeypatch):
    monkeypatch.setitem(REGISTRY, "gamma", replace(REGISTRY["gamma"], apply=lambda image, **kw: image))
    with pytest.raises(frozen.FrozenPipelineError, match="registry drift"):
        frozen.frozen_stages()


def test_boundary_drift_rejected(monkeypatch):
    monkeypatch.setitem(REGISTRY, "median", replace(REGISTRY["median"], border="Reflect101"))
    with pytest.raises(frozen.FrozenPipelineError, match="registry drift"):
        frozen.frozen_stages()


def test_source_drift_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(frozen, "ROOT", tmp_path)
    # Existing path with incorrect bytes, not a mutation of production source.
    path = tmp_path / next(iter(frozen.load_frozen_config()["implementation_sha256"]))
    path.parent.mkdir()
    path.write_bytes(b"changed")
    with pytest.raises(frozen.FrozenPipelineError, match="implementation drift"):
        frozen.frozen_stages()


def test_dependency_drift_rejected(monkeypatch):
    monkeypatch.setattr(frozen.importlib.metadata, "version", lambda name: "changed")
    with pytest.raises(frozen.FrozenPipelineError, match="dependency drift"):
        frozen.frozen_stages()


def test_missing_source_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(frozen, "ROOT", tmp_path)
    with pytest.raises(frozen.FrozenPipelineError, match="implementation unavailable"):
        frozen.frozen_stages()


def test_python_drift_rejected(monkeypatch):
    monkeypatch.setattr(frozen.platform, "python_version", lambda: "changed")
    with pytest.raises(frozen.FrozenPipelineError, match="Python version drift"):
        frozen.frozen_stages()


def test_mutating_loaded_copy_cannot_change_execution():
    configuration = frozen.load_frozen_config()
    configuration["stages"][1]["parameters"]["gamma"] = 2.
    assert frozen.frozen_stages()[1].params() == {"gamma": .5}
    with pytest.raises(TypeError):
        frozen.frozen_stages()[1].parameters["gamma"] = 2.


@pytest.mark.parametrize("bad", [np.zeros((3, 3), float), np.zeros((3, 3, 3), np.uint8),
                                 np.zeros((0, 3), np.uint8)])
def test_invalid_image_contract_rejected(bad):
    with pytest.raises(ValueError):
        frozen.run_frozen(bad)
