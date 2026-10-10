"""Technical quality checks and an explicitly uncalibrated acceptance policy."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from maize_common import open_rgb

QUALITY_MESSAGE = (
    "Image quality is too low for reliable analysis. Please upload a clearer, "
    "closer image of a maize leaf."
)
UNCERTAINTY_MESSAGE = (
    "Unable to make a reliable prediction. Please upload a clear, close image of a maize leaf."
)


def check_quality(source):
    """Return (decoded RGB image, failure reason); never classify image contents."""
    try:
        image = open_rgb(source)
        image.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None, "Unreadable or corrupted image."
    if min(image.size) < 64:
        return None, "Image width and height must each be at least 64 pixels."
    gray = image.convert("L")
    gray.thumbnail((256, 256), Image.Resampling.BILINEAR)
    pixels = np.asarray(gray, dtype=np.float32)
    if float(pixels.mean()) < 10:
        return None, "Image is extremely dark."
    laplacian = (pixels[:-2, 1:-1] + pixels[2:, 1:-1]
                 + pixels[1:-1, :-2] + pixels[1:-1, 2:]
                 - 4 * pixels[1:-1, 1:-1])
    if laplacian.size == 0 or float(laplacian.var()) < 2:
        return None, "Image has extremely little sharp detail (severe blur or flat content)."
    return image, None


def accepts_prediction(probabilities, config_path):
    """Abstention is disabled when unset; otherwise compare original softmax."""
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    threshold = config.get("min_top_probability")
    if threshold is None:
        return True
    if (isinstance(threshold, bool) or not isinstance(threshold, (int, float))
            or not math.isfinite(threshold) or not 0 <= threshold <= 1):
        raise ValueError("min_top_probability must be null or a finite number in [0, 1].")
    return float(np.max(probabilities)) >= threshold
