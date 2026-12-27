
import base64
from io import BytesIO

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


def render_slice(image, title):
    """
    Convert a 2D volume slice into a PNG image.
    """

    image = np.asarray(image, dtype=np.float32)

    if image.ndim != 2:
        raise ValueError("Expected a 2D image slice.")

    if not np.all(np.isfinite(image)):
        raise ValueError("Image contains invalid pixel values.")

    # Robust display contrast
    low, high = np.percentile(image, [1, 99])

    if high <= low:
        low = float(np.min(image))
        high = float(np.max(image))

    fig, ax = plt.subplots(figsize=(5, 5))

    ax.imshow(
        image,
        cmap="gray",
        vmin=low,
        vmax=high,
        origin="upper"
    )

    ax.set_title(title)
    ax.axis("off")

    buffer = BytesIO()

    fig.savefig(
        buffer,
        format="png",
        bbox_inches="tight",
        pad_inches=0.1
    )

    plt.close(fig)

    buffer.seek(0)

    encoded_image = base64.b64encode(
        buffer.read()
    ).decode("utf-8")

    return "data:image/png;base64," + encoded_image


def generate_volume_views(volume):

    volume = np.asarray(volume)

    if volume.ndim != 3:
        raise ValueError(
            "Volume must be a 3D NumPy array."
        )

    if any(size < 1 for size in volume.shape):
        raise ValueError("Volume cannot be empty.")

    depth, height, width = volume.shape

    # Middle slice from each plane
    axial_index = depth // 2
    coronal_index = height // 2
    sagittal_index = width // 2

    axial = volume[axial_index, :, :]

    coronal = volume[:, coronal_index, :]

    sagittal = volume[:, :, sagittal_index]

    return {
        "volume_shape": list(volume.shape),

        "selected_indices": {
            "axial": axial_index,
            "coronal": coronal_index,
            "sagittal": sagittal_index
        },

        "views": {
            "axial": render_slice(
                axial, "Axial View"
            ),
            "coronal": render_slice(
                coronal, "Coronal View"
            ),
            "sagittal": render_slice(
                sagittal, "Sagittal View"
            )
        }
    }
