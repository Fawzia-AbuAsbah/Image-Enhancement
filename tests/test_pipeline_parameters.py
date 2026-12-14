"""Synthetic pipeline/schema fixtures only; production registry changes are temporary."""
from dataclasses import FrozenInstanceError, replace
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import pytest

from app_services import pipeline as p
from app_services.parameters import ParameterSpec, bind_parameters
from app_services.report import bundle, evaluate


def image():
    return np.random.default_rng(42).integers(0, 256, (9, 13), dtype=np.uint8)


def isolated(monkeypatch, name, specs, apply):
    algorithm = p.Algorithm(name, "Synthetic fixture", "None", apply, parameter_specs=specs)
    monkeypatch.setitem(p.REGISTRY, name, algorithm)
    return algorithm


def test_production_registry_and_legacy_algorithm_constructor():
    spatial = ("median", "mean", "gaussian", "numpy_mean")
    assert tuple(p.REGISTRY) == spatial + ("gamma", "contrast_stretching", "histogram_equalization",
                                           "ideal_lowpass", "gaussian_lowpass")
    # Exact membership/order excludes high-pass diagnostics and unintended methods.
    schemas = {"median": ("kernel_size",), "mean": ("kernel_size",),
               "gaussian": ("kernel_size", "sigma"), "numpy_mean": ("kernel_size",),
               "gamma": ("gamma",), "contrast_stretching": (), "histogram_equalization": (),
               "ideal_lowpass": ("cutoff",), "gaussian_lowpass": ("cutoff",)}
    for key, algorithm in p.REGISTRY.items():
        assert algorithm.available is True
        expected = schemas[key]
        assert algorithm.parameters == expected
        assert tuple(spec.name for spec in algorithm.parameter_specs) == expected
    for key in spatial:
        kernel = p.REGISTRY[key].parameter_specs[0]
        assert kernel.kind is int and kernel.default == 3 and kernel.choices == (3, 5, 7)
    sigma = p.REGISTRY["gaussian"].parameter_specs[1]
    assert sigma.kind is float and sigma.default == 0.0
    assert sigma.minimum == 0 and not sigma.exclusive_minimum and sigma.maximum is None
    gamma, = p.REGISTRY["gamma"].parameter_specs
    assert gamma.kind is float and gamma.default == 1.0 and gamma.required
    assert gamma.minimum == 0 and gamma.exclusive_minimum and gamma.maximum is None
    assert gamma.choices == ()
    assert p.REGISTRY["gamma"].validate_parameters() == {"gamma": 1.0}
    assert gamma.validate(np.float32(0.5)) == 0.5
    for invalid in (0, -1, np.nan, np.inf, -np.inf):
        with pytest.raises(ValueError):
            gamma.validate(invalid)
    for invalid in (True, np.bool_(True), "0.5", np.array(0.5)):
        with pytest.raises(TypeError):
            gamma.validate(invalid)
    for key in ("contrast_stretching", "histogram_equalization"):
        assert p.REGISTRY[key].parameter_specs == ()
        assert p.REGISTRY[key].validate_parameters() == {}
        with pytest.raises(ValueError, match="Unknown parameters"):
            p.REGISTRY[key].validate_parameters({"kernel_size": 3})
    for key in ("ideal_lowpass", "gaussian_lowpass"):
        cutoff, = p.REGISTRY[key].parameter_specs
        assert cutoff.kind is float and cutoff.required and cutoff.default is None
        assert cutoff.minimum == 0 and cutoff.exclusive_minimum and cutoff.maximum is None
        assert cutoff.choices == ()
        with pytest.raises(ValueError, match="Missing required parameter: cutoff"):
            p.REGISTRY[key].validate_parameters()
    legacy = p.Algorithm("fixture", "description", "None", lambda x: x, (), False)
    assert legacy.parameters == legacy.parameter_specs == () and not legacy.available


@pytest.mark.parametrize("method", ["mean", "median", "gaussian", "numpy_mean"])
@pytest.mark.parametrize("kernel", [3, 5, 7])
def test_legacy_and_mapping_stage_outputs_are_identical(method, kernel):
    sigma = 1.3 if method == "gaussian" else 0.
    legacy = p.Stage("a", method, kernel, sigma)
    keyword = p.Stage(uid="a", method=method, kernel_size=kernel, sigma=sigma)
    values = {"kernel_size": kernel, **({"sigma": sigma} if method == "gaussian" else {})}
    explicit = p.Stage("a", method, parameters=values)
    assert legacy == keyword
    assert legacy.params() == explicit.params() == values
    assert explicit.kernel_size == kernel and explicit.sigma == sigma
    source = image()
    a, b = p.run(source, [legacy]), p.run(source, [explicit])
    np.testing.assert_array_equal(a.final, b.final)
    assert type(p.Stage("x", "gaussian", 3, 0).params()["sigma"]) is int


@pytest.mark.parametrize("value", [1, -2, 0, np.int32(3), np.int64(5), np.uint64(7)])
def test_integer_parameters(value):
    result = ParameterSpec("count", int).validate(value)
    assert result == value and type(result) is int


@pytest.mark.parametrize("value", [True, np.bool_(False), 3., np.float32(3), "3", None, [3], np.array(3), np.array([3]), np.nan, np.inf])
def test_invalid_integer_parameters(value):
    with pytest.raises(TypeError):
        ParameterSpec("count", int).validate(value)


@pytest.mark.parametrize("value", [0, 1, -2.5, np.int64(3), np.float16(.5), np.float32(.5), np.float64(.5)])
def test_real_parameters(value):
    result = ParameterSpec("amount", float).validate(value)
    assert result == value and type(result) is float


@pytest.mark.parametrize("value", [True, np.bool_(True), "1", None, 1j, [1], np.array(1.), np.array([1.])])
def test_invalid_real_parameter_types(value):
    with pytest.raises(TypeError, match="real number"):
        ParameterSpec("amount", float).validate(value)


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf, np.float32(np.nan)])
def test_nonfinite_real_parameters(value):
    with pytest.raises(ValueError, match="finite"):
        ParameterSpec("amount", float).validate(value)


def test_required_optional_defaults_and_unknown_parameters():
    specs = (ParameterSpec("required", int), ParameterSpec("optional", float, required=False),
             ParameterSpec("defaulted", float, default=.5))
    assert bind_parameters(specs, {"required": np.int64(2)}) == {"required": 2, "defaulted": .5}
    assert bind_parameters(specs, {"required": 2, "optional": 0, "defaulted": 1}) == {
        "required": 2, "optional": 0., "defaulted": 1.}
    with pytest.raises(ValueError, match="Missing required parameter: required"):
        bind_parameters(specs)
    with pytest.raises(ValueError, match="Unknown parameters: unexpected"):
        bind_parameters(specs, {"required": 2, "unexpected": 3})
    with pytest.raises(TypeError, match="mapping"):
        bind_parameters(specs, [("required", 2)])
    with pytest.raises(TypeError):
        bind_parameters(specs, {"required": 2, "optional": None})


@pytest.mark.parametrize("spec,value", [
    (ParameterSpec("x", int, minimum=1), 0),
    (ParameterSpec("x", float, minimum=0, exclusive_minimum=True), 0),
    (ParameterSpec("x", float, maximum=1), 2),
    (ParameterSpec("x", int, maximum=3, exclusive_maximum=True), 3),
    (ParameterSpec("x", int, choices=(3, 5, 7)), 9),
])
def test_parameter_ranges_and_choices(spec, value):
    with pytest.raises(ValueError):
        spec.validate(value)


def test_inclusive_range_endpoints_and_no_arbitrary_positive_upper_limit():
    bounded = ParameterSpec("fraction", float, minimum=0, maximum=1)
    assert bounded.validate(0) == 0. and bounded.validate(1) == 1.
    for name in ("gamma", "cutoff"):
        positive = ParameterSpec(name, float, minimum=0, exclusive_minimum=True)
        assert positive.validate(1e-100) == 1e-100
        assert positive.validate(1e100) == 1e100


def test_parameterless_fixture_runs_and_exports(monkeypatch):
    model = isolated(monkeypatch, "test_identity", (), lambda x: x.copy())
    assert model.parameters == () and model.validate_parameters() == {}
    stage = p.Stage("a", "test_identity", parameters={})
    source = image()
    result = p.run(source, [stage])
    np.testing.assert_array_equal(source, result.final)
    config = json.loads(bundle(result, evaluate(result, source))["pipeline_config.json"])
    assert config["stages"][0]["parameters"] == {}
    with pytest.raises(ValueError, match="Unknown parameters"):
        model.validate_parameters({"kernel_size": 3})


@pytest.mark.parametrize("name", ["gamma", "cutoff"])
def test_positive_scalar_fixtures_dispatch_only_declared_kwargs(monkeypatch, name):
    calls = []
    def fixture(x, **kwargs):
        assert not x.flags.writeable
        calls.append(kwargs)
        return x.copy()
    model = isolated(monkeypatch, "test_"+name,
                     (ParameterSpec(name, float, minimum=0, exclusive_minimum=True),), fixture)
    with pytest.raises(ValueError, match="Missing required"):
        p.Stage("a", "test_"+name, parameters={})
    stage = p.Stage("a", "test_"+name, parameters={name: np.float32(.5)})
    assert stage.params() == {name: .5}
    assert not p.run(image(), [stage]).error
    assert calls == [{name: .5}] and type(calls[0][name]) is float
    assert model.parameters == (name,)


def test_omitted_optional_parameter_leaves_callable_default_in_control(monkeypatch):
    calls = []
    def fixture(x, amount=7):
        calls.append(amount)
        return x.copy()
    isolated(monkeypatch, "test_optional", (ParameterSpec("amount", int, required=False),), fixture)
    stage = p.Stage("a", "test_optional", parameters={})
    assert stage.params() == {} and not p.run(image(), [stage]).error
    assert calls == [7]


def test_explicit_stage_defaults_and_legacy_rejection_stay_distinct():
    assert p.Stage("a", "gaussian", parameters={}).params() == {"kernel_size": 3, "sigma": 0.}
    assert p.Stage("a", "gaussian", parameters={"kernel_size": np.int64(5), "sigma": np.float32(1)}).params() == {"kernel_size": 5, "sigma": 1.}
    with pytest.raises(ValueError, match="Choose a kernel"):
        p.Stage("a", "mean", np.int64(5)).params()
    with pytest.raises(ValueError, match="automatic sigma"):
        p.Stage("a", "gaussian", 3, np.float32(1)).params()
    with pytest.raises(ValueError, match="Unknown parameters"):
        p.Stage("a", "mean", parameters={"sigma": 0})
    with pytest.raises(ValueError, match="Conflicting"):
        p.Stage("a", "mean", 5, parameters={"kernel_size": 7})


def test_stage_parameter_snapshots_equality_hash_and_replace():
    supplied = {"kernel_size": 5}
    stage = p.Stage("a", "mean", parameters=supplied)
    supplied["kernel_size"] = 7
    assert stage.params() == {"kernel_size": 5}
    with pytest.raises(TypeError):
        stage.parameters["kernel_size"] = 7
    with pytest.raises(FrozenInstanceError):
        stage.parameters = {}
    returned = stage.params()
    returned["kernel_size"] = 7
    assert stage.params() == {"kernel_size": 5}
    other = p.Stage("a", "mean", parameters={"kernel_size": 7})
    assert other != stage and isinstance(hash(stage), int)
    assert replace(stage, uid="b").params() == {"kernel_size": 5}
    assert replace(p.Stage("a", "mean"), kernel_size=7).params() == {"kernel_size": 7}


def test_specs_are_defensively_frozen():
    choices = [3, 5, 7]
    spec = ParameterSpec("kernel_size", int, default=3, choices=choices)
    schema = [spec]
    names = ["kernel_size"]
    model = p.Algorithm("Fixture", "fixture", "None", lambda x: x,
                        names, parameter_specs=schema)
    choices.append(9); schema.clear(); names.clear()
    assert spec.choices == (3, 5, 7) and model.parameter_specs == (spec,)
    assert model.parameters == ("kernel_size",)
    with pytest.raises(FrozenInstanceError):
        spec.default = 5
    with pytest.raises(FrozenInstanceError):
        model.parameter_specs = ()


@pytest.mark.parametrize("kwargs", [dict(name=""), dict(name="bad-name"), dict(kind=str),
    dict(default=True), dict(default=np.array(1)), dict(minimum=np.inf), dict(minimum=2, maximum=1),
    dict(minimum=1, maximum=1, exclusive_minimum=True), dict(required=1),
    dict(description={}), dict(choices=[1, []])])
def test_invalid_specifications_fail_early(kwargs):
    options = dict(name="value", kind=int)
    options.update(kwargs)
    with pytest.raises((TypeError, ValueError)):
        ParameterSpec(**options)


def test_duplicate_or_conflicting_schema_names_fail():
    spec = ParameterSpec("gamma", float, default=1)
    with pytest.raises(ValueError, match="unique"):
        p.Algorithm("fixture", "fixture", "None", lambda x:x, parameter_specs=(spec, spec))
    with pytest.raises(ValueError, match="do not match"):
        p.Algorithm("fixture", "fixture", "None", lambda x:x, ("sigma",), parameter_specs=(spec,))


def test_order_intermediates_source_and_export_schema():
    source = image()[:, ::-1]
    before = source.copy()
    stages = [p.Stage("a", "mean", parameters={"kernel_size": 5}), p.Stage("b", "median")]
    result = p.run(source, stages)
    reverse = p.run(source, stages[::-1])
    assert result.stages == tuple(stages)
    assert len(result.images) == len(result.timings) == 2
    assert not np.array_equal(result.final, reverse.final)
    assert all(not x.flags.writeable and x.dtype == np.uint8 and x.shape == source.shape for x in (result.original, *result.images))
    assert not np.shares_memory(result.original, source)
    np.testing.assert_array_equal(source, before)
    np.testing.assert_array_equal(result.images[0], p.REGISTRY["mean"].apply(source, kernel_size=5))
    files = bundle(result, evaluate(result, source))
    config = json.loads(files["pipeline_config.json"])
    assert list(config) == ["dtype", "shape", "input_sha256", "source", "stages"]
    assert list(config["stages"][0]) == ["id", "algorithm", "parameters", "boundary", "output_sha256"]
    assert config["stages"][0]["parameters"] == {"kernel_size": 5}
    assert files["final.png"] == files["intermediate/stage_02.png"]
    with ZipFile(BytesIO(files["processing.zip"])) as z:
        assert z.read("pipeline_config.json") == files["pipeline_config.json"]


@pytest.mark.parametrize("bad", [lambda x:x.astype(float), lambda x:x.astype(complex),
    lambda x:x[:-1], lambda x:x[:0], lambda x:x[...,None], lambda x:{"image":x},
    lambda x:(x, np.ones(x.shape))])
def test_incompatible_outputs_retain_failure_contract(monkeypatch, bad):
    isolated(monkeypatch, "test_bad", (), bad)
    result = p.run(image(), [p.Stage("a", "median"), p.Stage("b", "test_bad", parameters={})])
    assert result.error == "Stage 2 failed. Check its settings. No final output."
    assert result.final is None and len(result.images) == len(result.timings) == 1
    with pytest.raises(ValueError, match="Only completed runs"):
        bundle(result, {})


def test_scalar_snapshot_is_revalidated_if_registry_entry_changes(monkeypatch):
    spec = ParameterSpec("gamma", float, minimum=0, exclusive_minimum=True)
    model = isolated(monkeypatch, "test_scalar", (spec,), lambda x, **kw:x.copy())
    stage = p.Stage("a", "test_scalar", parameters={"gamma": 1})
    monkeypatch.setitem(p.REGISTRY, "test_scalar", replace(model, available=False))
    with pytest.raises(ValueError, match="Algorithm unavailable"):
        stage.params()


def test_clock_measurement_still_times_one_call_per_stage(monkeypatch):
    ticks = iter([0, 2_000_000, 10_000_000, 13_000_000])
    monkeypatch.setattr(p, "perf_counter_ns", lambda: next(ticks))
    result = p.run(image(), [p.Stage("a", "mean"), p.Stage("b", "median", parameters={})])
    assert result.timings == (2., 3.) and result.total_ms == 5.
