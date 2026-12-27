
import cv2
import numpy as np


def calculate_image_metrics(image):
    """
    Calculate basic technical image metrics.
    These metrics do not indicate medical findings.
    """

    if len(image.shape) == 3:
        grayscale = cv2.cvtColor(
            image,
            cv2.COLOR_RGB2GRAY
        )
    else:
        grayscale = image

    brightness = float(np.mean(grayscale))
    contrast = float(np.std(grayscale))

    height, width = grayscale.shape

    return {
        "width": int(width),
        "height": int(height),
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
        "analysis_type": "technical_image_metrics",
        "medical_interpretation_performed": False
    }
