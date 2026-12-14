"""Unit and isolated pipeline tests. No frozen project images are needed."""
import csv
import hashlib
import json

import cv2
import numpy as np
import pytest

import degradation as dg
import generate_degradations as batch


@pytest.mark.parametrize("fn", dg.METHODS.values())
def test_contract(fn):
    image = np.arange(120, dtype=np.uint8).reshape(10, 12)[:, ::2]
    before = image.copy()
    image.flags.writeable = False
    result = fn(image)
    assert result.shape == image.shape and result.dtype == np.uint8
    assert not np.shares_memory(image, result)
    np.testing.assert_array_equal(image, before)
    for shape in [(0, 3), (2, 0), (5,), (2, 3, 1)]:
        with pytest.raises(ValueError):
            fn(np.empty(shape, np.uint8))
    for bad in (None, [[23]], image.astype(float), image.astype(np.uint16)):
        with pytest.raises(TypeError):
            fn(bad)
    for shape in [(1, 1), (1, 5), (3, 1)]:
        assert fn(np.ones(shape, np.uint8)).shape == shape


@pytest.mark.parametrize("method,parameter,invalid", [
    ("gaussian_noise", "sigma", [-1, np.inf, np.nan, True]),
    ("gaussian_noise", "mean", ["0", np.nan, -np.inf]),
    ("salt_and_pepper", "amount", [-0.1, 1.1, np.nan, True]),
    ("salt_and_pepper", "salt_ratio", [-1, 2, None]),
    ("uneven_illumination", "strength", [-1, 2, np.inf]),
    ("uneven_illumination", "direction", ["diagonal", 4]),
    ("gaussian_blur", "sigma", [0, -0.1, np.inf, np.nan]),
    ("gaussian_blur", "kernel_size", [2, 0, -1, 3.5, True]),
    ("low_contrast", "factor", [-1, 2, np.nan, "0.5"]),
])
def test_invalid_parameters(method, parameter, invalid):
    for value in invalid:
        with pytest.raises((ValueError, TypeError)):
            dg.METHODS[method](np.zeros((3, 4), np.uint8), **{parameter: value})


@pytest.mark.parametrize("method", sorted(dg.STOCHASTIC))
def test_randomness(method):
    fn = dg.METHODS[method]
    a = np.full((64, 64), 128, np.uint8)
    state = np.random.get_state()
    x = fn(a, seed=12)
    np.testing.assert_array_equal(x, fn(a, seed=12))
    assert not np.array_equal(x, fn(a, seed=13))
    after = np.random.get_state()
    assert state[0] == after[0] and state[2:] == after[2:]
    np.testing.assert_array_equal(state[1], after[1])
    for seed in (-1, True, None, 1.5):
        with pytest.raises((TypeError, ValueError)):
            fn(a, seed=seed)


def test_gaussian_statistics_and_clipping():
    a = np.full((512, 512), 128, np.uint8)
    result = dg.add_gaussian_noise(a, mean=2, sigma=10)
    # Mean SE ~0.020, SD SE ~0.014. Allow >=5 SE and quantization.
    assert abs(result.mean() - 130) < 0.11
    assert abs(result.std() - 10) < 0.1
    for shift, expected in [(0, 128), (-300, 0), (300, 255), (0.5, 128)]:
        np.testing.assert_array_equal(dg.add_gaussian_noise(a, shift, 0), expected)
    z = np.random.default_rng(42).standard_normal(a.shape)
    for s in (5, 15, 30):
        np.testing.assert_array_equal(dg.add_gaussian_noise(a, sigma=s),
                                      np.rint(np.clip(a + s*z, 0, 255)))


def test_impulse_counts_and_nested_locations():
    a = np.full((5, 10), 127, np.uint8)
    prev = a
    for amount, count in [(0, 0), (0.05, 3), (0.1, 5), (0.5, 25), (1, 50)]:
        x = dg.add_salt_and_pepper_noise(a, amount)
        assert (x != a).sum() == count
        assert (x == 255).sum() == (count + 1) // 2
        assert (x == 0).sum() == count // 2
        np.testing.assert_array_equal(x[prev != a], prev[prev != a])
        prev = x
    for ratio in (0, 1):
        np.testing.assert_array_equal(dg.add_salt_and_pepper_noise(a, 1, ratio), ratio * 255)
    np.testing.assert_array_equal(dg.add_salt_and_pepper_noise(a*0, 1, 0), 0)


@pytest.mark.parametrize("direction", ["horizontal", "vertical"])
def test_illumination(direction):
    for shape in [(1, 1), (1, 7), (4, 1), (4, 7)]:
        a = np.full(shape, 200, np.uint8)
        gain = dg.illumination_map(shape, 0.6, direction=direction)
        assert gain.shape == shape and 0.4 <= gain.min() <= gain.max() <= 1
        oriented = gain if direction == "horizontal" else gain.T
        np.testing.assert_allclose(oriented, np.broadcast_to(oriented[0], oriented.shape))
        if oriented.shape[1] == 1:
            np.testing.assert_allclose(oriented, 0.7)
        else:
            assert (np.diff(oriented, axis=1) > 0).all()
            np.testing.assert_allclose(oriented[0, [0, -1]], [0.4, 1])
        np.testing.assert_array_equal(dg.apply_uneven_illumination(a, 0), a)
        np.testing.assert_array_equal(dg.apply_uneven_illumination(a, 0.6, direction=direction),
                                      np.rint(gain * a))


def test_blur():
    a = np.full((25, 25), 183, np.uint8)
    np.testing.assert_array_equal(dg.apply_gaussian_blur(a), a)
    a.fill(0)
    a[12, 12] = a[0, 1] = 255
    b = dg.apply_gaussian_blur(a)
    assert 0 < b[12, 13] < b[12, 12] < 255
    ref = cv2.GaussianBlur(a.astype(float), (11, 11), sigmaX=1.5, sigmaY=1.5,
                           borderType=cv2.BORDER_REFLECT_101)
    np.testing.assert_array_equal(b, np.rint(ref))


def test_contrast():
    a = np.array([[0, 1, 3, 128, 200, 255]], np.uint8)
    np.testing.assert_array_equal(dg.apply_low_contrast(a, 1), a)
    np.testing.assert_array_equal(dg.apply_low_contrast(a, 0), 128)
    b = dg.apply_low_contrast(a)
    np.testing.assert_array_equal(b, [[64, 64, 66, 128, 164, 192]])
    assert np.ptp(b) < np.ptp(a)


@pytest.fixture
def workspace(tmp_path):
    root = tmp_path / "مستندات"
    folder = root / "dataset/development/clean"
    folder.mkdir(parents=True)
    rows = []
    for i, key in enumerate(["dev_clean_001", "dev_clean_002", "dev_real_001", "test_clean_001"]):
        data = batch.encode(np.arange(240, dtype=np.uint8).reshape(12, 20) + i)
        if i < 2:
            (folder / f"{key}.png").write_bytes(data)
        rows.append(dict(image_id=key, document_id=f"doc-{i}", width=20, height=12,
                         file_path=f"development/clean/{key}.png", sha256=batch.digest(data),
                         split="testing" if i == 3 else "development",
                         image_type="real_degraded" if i == 2 else "clean"))
    with (root / "dataset/metadata.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return root


def test_selection_and_safety(workspace):
    assert list(batch.sources(workspace)) == ["dev_clean_001", "dev_clean_002"]
    for bad in ("dev_real_001", "test_clean_001", "../bad"):
        with pytest.raises(ValueError):
            batch.generate(workspace, ids=[bad])
    assert not (workspace / batch.BASE).exists()
    path = workspace / "dataset/metadata.csv"
    path.write_text(path.read_text().replace("development/clean/", "../"), encoding="utf-8")
    with pytest.raises(ValueError):
        batch.generate(workspace)


def test_order_seed_index_and_integrity(workspace):
    key = "dev_clean_001"
    method = "gaussian_noise"
    expected = int.from_bytes(hashlib.sha256(b"42:dev_clean_001:gaussian_noise").digest()[:8], "big")
    assert batch.effective_seed(key, method) == expected
    assert batch.generate(workspace, [key], [method], ["mild"]) == 1
    index = workspace / batch.INDEX
    row, = batch.read_rows(index)
    assert row["effective_seed"] == str(expected)
    assert json.loads(row["parameters"]) == {"mean": 0, "sigma": 5}
    assert batch.generate(workspace) == batch.verify(workspace) == 30
    saved = index.read_bytes()
    batch.generate(workspace, ["dev_clean_002", key], reversed(dg.METHODS), reversed(dg.LEVELS))
    assert saved == index.read_bytes()
    assert batch.verify(workspace) == 30
    (workspace / row["output_path"]).write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="hash mismatch"):
        batch.verify(workspace)
