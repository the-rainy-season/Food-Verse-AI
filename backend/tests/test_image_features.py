
from io import BytesIO

from PIL import Image

from app.services.image_features import extract_image_features


def test_extract_image_features_returns_expected_fields():
    image = Image.new("RGB", (200, 100), color=(255, 0, 0))
    buffer = BytesIO()
    image.save(buffer, format="JPEG")

    features = extract_image_features(buffer.getvalue())

    assert features["width"] == 200
    assert features["height"] == 100
    assert features["aspect_ratio"] == 2.0
    assert len(features["average_rgb"]) == 3
    assert 0 <= features["brightness"] <= 255
    assert features["contrast"] >= 0
    assert 0 <= features["saturation"] <= 255
    assert len(features["color_histogram"]["red"]) == 8
    assert features["sharpness"] >= 0


def test_extract_image_features_handles_grayscale_input():
    image = Image.new("L", (100, 100), color=128)
    buffer = BytesIO()
    image.save(buffer, format="PNG")

    features = extract_image_features(buffer.getvalue())

    assert features["width"] == 100
    assert features["height"] == 100
    assert len(features["average_rgb"]) == 3
