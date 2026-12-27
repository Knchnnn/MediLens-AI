
import numpy as np


def analyze_image_type(image, selected_kind):
    """
    Analyze basic image characteristics.
    This is not an AI medical image classifier.
    """

    if len(image.shape) == 3:
        color_channels = image.shape[2]
        grayscale = np.mean(image, axis=2)
    else:
        color_channels = 1
        grayscale = image

    brightness = float(np.mean(grayscale))
    contrast = float(np.std(grayscale))

    is_grayscale = color_channels == 1

    return {
        "selected_category": selected_kind,
        "technical_properties": {
            "is_grayscale": is_grayscale,
            "brightness": round(brightness, 2),
            "contrast": round(contrast, 2)
        },
        "classification": "manual_category_confirmation_required",
        "automatic_medical_classification": False,
        "message": (
            "Technical image properties analyzed. "
            "Medical modality cannot be confirmed from these properties."
        )
    }
