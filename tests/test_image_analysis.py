
import numpy as np
import pytest
import cv2

from src.image_analysis import (
    load_image,
    analyze_image,
    calculate_histogram,
    get_neighborhood,
    get_adjacency,
    save_analysis,
    analyze_document_neighborhood
)


# Shared test image
@pytest.fixture
def example_image():
    return np.array([
        [200, 30, 180],
        [40,  20, 210],
        [10, 220,  50]
    ], dtype=np.uint8)


def test_image_statistics():
    image = np.array([
        [0, 100],
        [200, 255]
    ], dtype=np.uint8)

    result = analyze_image(image)

    assert result["height"] == 2
    assert result["width"] == 2
    assert result["total_pixels"] == 4
    assert result["bit_depth"] == 8
    assert result["minimum_intensity"] == 0
    assert result["maximum_intensity"] == 255
    assert result["intensity_range"] == 255
    assert result["mean_intensity"] == 138.75
    assert result["unique_intensities"] == 4


def test_histogram_counts():
    image = np.array([
        [0, 100],
        [100, 255]
    ], dtype=np.uint8)

    histogram = calculate_histogram(image)

    assert len(histogram) == 256
    assert histogram[0] == 1
    assert histogram[100] == 2
    assert histogram[255] == 1


def test_histogram_total(example_image):
    histogram = calculate_histogram(example_image)

    assert histogram.sum() == example_image.size


def test_four_neighborhood(example_image):
    neighbors = get_neighborhood(
        example_image, 1, 1, 4
    )

    assert set(neighbors) == {
        (0, 1), (2, 1),
        (1, 0), (1, 2)
    }


def test_eight_neighborhood(example_image):
    neighbors = get_neighborhood(
        example_image, 1, 1, 8
    )

    assert len(neighbors) == 8
    assert (1, 1) not in neighbors
    assert len(set(neighbors)) == 8


def test_corner_neighborhood(example_image):
    neighbors = get_neighborhood(
        example_image, 0, 0, 4
    )

    assert set(neighbors) == {
        (0, 1), (1, 0)
    }


def test_corner_eight_neighborhood(example_image):
    neighbors = get_neighborhood(
        example_image, 0, 0, 8
    )

    assert set(neighbors) == {
        (0, 1), (1, 0), (1, 1)
    }


def test_four_adjacency(example_image):
    result = get_adjacency(
        example_image, 1, 1, 4
    )

    assert set(result) == {
        (0, 1), (1, 0)
    }


def test_eight_adjacency(example_image):
    result = get_adjacency(
        example_image, 1, 1, 8
    )

    assert set(result) == {
        (0, 1), (1, 0),
        (2, 0), (2, 2)
    }


def test_invalid_center_intensity(example_image):
    result = get_adjacency(
        example_image, 0, 0, 4
    )

    assert result == []


def test_invalid_coordinates(example_image):
    with pytest.raises(ValueError):
        get_neighborhood(
            example_image, -1, 0, 4
        )


def test_invalid_connectivity(example_image):
    with pytest.raises(ValueError):
        get_neighborhood(
            example_image, 1, 1, 6
        )


def test_load_image(tmp_path, example_image):
    path = tmp_path / "test.png"

    assert cv2.imwrite(str(path), example_image)

    loaded = load_image(path)

    assert np.array_equal(
        loaded, example_image
    )


def test_missing_image(tmp_path):
    with pytest.raises(ValueError):
        load_image(tmp_path / "missing.png")


def test_save_analysis(tmp_path, example_image):
    save_analysis(
        example_image,
        "test_image",
        tmp_path
    )

    assert (
        tmp_path / "test_image_stats.json"
    ).exists()

    assert (
        tmp_path / "test_image_histogram.csv"
    ).exists()

    assert (
        tmp_path / "test_image_analysis.png"
    ).exists()


def test_document_neighborhood(
    tmp_path,
    example_image
):
    result = analyze_document_neighborhood(
        example_image,
        tmp_path
    )

    assert result["center_intensity"] == 20

    assert len(
        result["4_adjacency_local"]
    ) == 2

    assert len(
        result["8_adjacency_local"]
    ) == 4

    assert (
        tmp_path / "document_adjacency.png"
    ).exists()

    assert (
        tmp_path / "document_adjacency.json"
    ).exists()
