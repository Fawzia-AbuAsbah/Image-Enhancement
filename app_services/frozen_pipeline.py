"""Approved MG freeze: identity checks and dispatch, with no new mathematics.

Loading configuration never reads image files. Execution accepts arrays only.
Changing the pinned configuration or implementation requires a reviewed version.
"""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform

import spatial_filters
from src.intensity import gamma_correction
from .pipeline import REGISTRY, Stage, run

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "configs/final_pipeline_v1.json"
CONFIG_SHA256 = "80749f0500e1ede84708968ea6b5490f57c8a29ad735e87b7b6c1d675c17cc45"


class FrozenPipelineError(ValueError):
    """Frozen identity, environment or execution no longer matches approval."""


def serialize_configuration(configuration):
    """Canonical UTF-8 JSON: sorted keys, two-space indent, LF and final newline."""
    return (json.dumps(configuration, sort_keys=True, indent=2,
                       ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")


def load_frozen_config(path=CONFIG_PATH):
    """Return a fresh configuration after checking the pinned whole-file digest."""
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONFIG_SHA256:
        raise FrozenPipelineError("Frozen configuration integrity mismatch; no overrides allowed.")
    configuration = json.loads(raw)
    if serialize_configuration(configuration) != raw:
        raise FrozenPipelineError("Frozen configuration is not canonically serialized.")
    return configuration


def _verify_runtime(configuration):
    for relative, expected in configuration["implementation_sha256"].items():
        try:
            actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
        except OSError as error:
            raise FrozenPipelineError(f"Frozen implementation unavailable: {relative}") from error
        if actual != expected:
            raise FrozenPipelineError(f"Frozen implementation drift: {relative}")
    environment = configuration["environment"]
    if platform.python_version() != environment["python"]:
        raise FrozenPipelineError("Frozen Python version drift.")
    for name in environment["enforced_packages"]:
        try:
            actual = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError as error:
            raise FrozenPipelineError(f"Frozen dependency unavailable: {name}") from error
        if actual != environment["packages"][name]:
            raise FrozenPipelineError(f"Frozen dependency drift: {name}")
    for method, implementation, boundary in (
        ("median", spatial_filters.median_filter, "Replicate"),
        ("gamma", gamma_correction, "Not applicable"),
    ):
        algorithm = REGISTRY.get(method)
        if (algorithm is None or not algorithm.available
                or algorithm.apply is not implementation or algorithm.border != boundary):
            raise FrozenPipelineError(f"Frozen registry drift: {method}")


def frozen_stages():
    """Validate approval identity and return the exact two ordered registry stages."""
    configuration = load_frozen_config()
    _verify_runtime(configuration)
    return tuple(Stage(s["uid"], s["method"], parameters=s["parameters"])
                 for s in configuration["stages"])


def run_frozen(image):
    """Return the production Result; its final image is Result.final.

    No decoding, resizing, parameter overrides, classification or adaptation.
    Configuration/source/version checks are outside the historical timing scope.
    Existing pipeline validation and size bounds are preserved.
    """
    result = run(image, frozen_stages())
    if result.error:
        raise FrozenPipelineError(result.error)
    return result
