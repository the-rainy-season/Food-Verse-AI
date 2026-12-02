
"""Extract basic visual features from a normalized image."""

from io import BytesIO

import numpy as np
from PIL import Image, ImageFilter, ImageStat


def extract_image_features(image_bytes: bytes) -> dict:
    """
    Extract image-level colour, brightness, contrast, saturation,
    histogram, and sharpness features.

    These are visual measurements, not food or freshness predictions.
    """
    with Image.open(BytesIO(image_bytes)) as source:
        image = source.convert("RGB")

    # Resize a working copy to make feature extraction efficient.
    image.thumbnail((512, 512), Image.Resampling.LANCZOS)

    rgb_array = np.asarray(image, dtype=np.float32)

    # Average RGB colour.
    average_rgb = [
        round(float(value), 2)
        for value in rgb_array.mean(axis=(0, 1))
    ]

    # Brightness and contrast from grayscale intensity.
    grayscale = image.convert("L")
    gray_stats = ImageStat.Stat(grayscale)

    brightness = round(float(gray_stats.mean[0]), 2)
    contrast = round(float(gray_stats.stddev[0]), 2)

    # Average colour saturation (HSV saturation channel).
    hsv_image = image.convert("HSV")
    hsv_array = np.asarray(hsv_image, dtype=np.float32)
    saturation = round(float(hsv_array[:, :, 1].mean()), 2)

    # Eight-bin histogram for each RGB channel.
    histogram = image.histogram()
    color_histogram = {
        "red": histogram[0:256:32],
        "green": histogram[256:512:32],
        "blue": histogram[512:768:32],
    }

    # Sharpness proxy: variance of the Laplacian response.
    # This is a relative image-detail measure, not a guaranteed blur score.
    edges = grayscale.filter(ImageFilter.FIND_EDGES)
    edge_array = np.asarray(edges, dtype=np.float32)
    sharpness = round(float(edge_array.var()), 2)

    width, height = image.size

    return {
        "width": width,
        "height": height,
        "aspect_ratio": round(width / height, 3),
        "average_rgb": average_rgb,
        "brightness": brightness,
        "contrast": contrast,
        "saturation": saturation,
        "color_histogram": color_histogram,
        "sharpness": sharpness,
    }
