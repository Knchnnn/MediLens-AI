
from io import BytesIO

import numpy as np
import pydicom
from pydicom.pixel_data_handlers.util import apply_modality_lut


def reconstruct_dicom_volume(files):

    datasets = []

    # 1. Read DICOM files
    for filename, file_bytes in files:

        ds = pydicom.dcmread(
            BytesIO(file_bytes),
            force=False
        )

        if "PixelData" not in ds:
            raise ValueError(
                f"Pixel data missing in {filename}."
            )

        if str(ds.get("Modality", "")) not in ["CT", "MR"]:
            raise ValueError(
                f"{filename} is not a CT or MRI image."
            )

        if int(getattr(ds, "NumberOfFrames", 1)) != 1:
            raise ValueError(
                f"Multi-frame DICOM is not supported: {filename}"
            )

        datasets.append((filename, ds))

    if len(datasets) < 2:
        raise ValueError(
            "At least two DICOM slices are required."
        )

    first = datasets[0][1]

    # 2. Validate study and series
    for filename, ds in datasets:

        if (
            ds.get("StudyInstanceUID") != first.get("StudyInstanceUID")
            or ds.get("SeriesInstanceUID") != first.get("SeriesInstanceUID")
        ):
            raise ValueError(
                f"{filename} belongs to a different DICOM series."
            )

        if ds.Modality != first.Modality:
            raise ValueError(
                f"Different modalities detected in {filename}."
            )

    # 3. Validate image dimensions
    rows = int(first.Rows)
    columns = int(first.Columns)

    for filename, ds in datasets:

        if (
            int(ds.Rows) != rows
            or int(ds.Columns) != columns
        ):
            raise ValueError(
                f"Inconsistent image dimensions in {filename}."
            )

    # 4. Validate orientation
    reference_orientation = np.asarray(
        first.ImageOrientationPatient,
        dtype=float
    )

    if (
        reference_orientation.size != 6
        or not np.all(np.isfinite(reference_orientation))
    ):
        raise ValueError("Invalid reference orientation.")

    row_direction = reference_orientation[:3]
    column_direction = reference_orientation[3:]

    # Validate direction cosine vectors
    if (
        not np.isclose(np.linalg.norm(row_direction), 1.0, atol=1e-4)
        or not np.isclose(np.linalg.norm(column_direction), 1.0, atol=1e-4)
        or not np.isclose(
            np.dot(row_direction, column_direction),
            0.0,
            atol=1e-4
        )
    ):
        raise ValueError("Invalid orientation direction vectors.")

    for filename, ds in datasets:

        orientation = np.asarray(
            ds.ImageOrientationPatient,
            dtype=float
        )

        if (
            orientation.size != 6
            or not np.all(np.isfinite(orientation))
            or not np.allclose(
                orientation,
                reference_orientation,
                atol=1e-4
            )
        ):
            raise ValueError(
                f"Inconsistent orientation in {filename}. "
                "Use slices with the same orientation."
            )

    # 5. Calculate slice direction
    normal = np.cross(
        row_direction,
        column_direction
    )

    normal_length = np.linalg.norm(normal)

    if normal_length == 0:
        raise ValueError("Invalid slice direction.")

    normal = normal / normal_length

    # 6. Validate pixel spacing
    reference_pixel_spacing = np.asarray(
        first.PixelSpacing,
        dtype=float
    )

    if (
        reference_pixel_spacing.size != 2
        or not np.all(np.isfinite(reference_pixel_spacing))
        or np.any(reference_pixel_spacing <= 0)
    ):
        raise ValueError("Invalid pixel spacing.")

    for filename, ds in datasets:

        pixel_spacing = np.asarray(
            ds.PixelSpacing,
            dtype=float
        )

        if (
            pixel_spacing.size != 2
            or not np.all(np.isfinite(pixel_spacing))
            or not np.allclose(
                pixel_spacing,
                reference_pixel_spacing,
                atol=1e-4
            )
        ):
            raise ValueError(
                f"Inconsistent pixel spacing in {filename}."
            )

    # 7. Read physical positions
    positioned_slices = []

    for filename, ds in datasets:

        position = np.asarray(
            ds.ImagePositionPatient,
            dtype=float
        )

        if (
            position.size != 3
            or not np.all(np.isfinite(position))
        ):
            raise ValueError(
                f"Invalid image position in {filename}."
            )

        projected_position = float(
            np.dot(position, normal)
        )

        positioned_slices.append(
            (projected_position, filename, ds, position)
        )

    # 8. Sort slices by physical position
    positioned_slices.sort(
        key=lambda item: item[0]
    )

    positions = np.array(
        [item[0] for item in positioned_slices],
        dtype=float
    )

    differences = np.diff(positions)

    # 9. Detect duplicate positions
    duplicate_slices = []

    for i, difference in enumerate(differences):

        if difference <= 0.001:

            duplicate_slices.append({
                "first_file": positioned_slices[i][1],
                "second_file": positioned_slices[i + 1][1],
                "difference_mm": round(
                    float(difference), 6
                )
            })

    if duplicate_slices:

        raise ValueError(
            f"Duplicate slice positions detected: {duplicate_slices}"
        )

    # 10. Validate slice spacing
    spacing_values = np.abs(differences)

    average_spacing = float(
        np.mean(spacing_values)
    )

    spacing_consistent = np.allclose(
        spacing_values,
        average_spacing,
        rtol=0.01,
        atol=0.01
    )

    if not spacing_consistent:

        raise ValueError(
            "Irregular slice spacing detected. "
            "Check for missing slices or mixed acquisitions."
        )

    # 11. Extract pixel arrays
    image_slices = []

    for position, filename, ds, image_position in positioned_slices:

        try:
            pixel_array = ds.pixel_array

            if pixel_array.ndim != 2:
                raise ValueError(
                    f"Unsupported pixel array in {filename}."
                )

            pixel_array = apply_modality_lut(
                pixel_array,
                ds
            )

            pixel_array = np.asarray(
                pixel_array,
                dtype=np.float32
            )

            if not np.all(np.isfinite(pixel_array)):
                raise ValueError(
                    f"Invalid pixel values in {filename}."
                )

            image_slices.append(pixel_array)

        except ValueError:
            raise
        except Exception as error:
            raise ValueError(
                f"Could not decode {filename}: {error}"
            )

    # 12. Construct 3D NumPy volume
    volume = np.stack(
        image_slices,
        axis=0
    )

    # 13. Preserve physical geometry
    origin = positioned_slices[0][3]

    # Array axes: (slice, row, column)
    # DICOM PixelSpacing: (row spacing, column spacing)
    affine = np.eye(4, dtype=float)

    affine[:3, 0] = normal * average_spacing
    affine[:3, 1] = column_direction * reference_pixel_spacing[0]
    affine[:3, 2] = row_direction * reference_pixel_spacing[1]
    affine[:3, 3] = origin

    geometry = {
        "origin": origin.tolist(),
        "row_direction": row_direction.tolist(),
        "column_direction": column_direction.tolist(),
        "slice_direction": normal.tolist(),
        "pixel_spacing_mm": reference_pixel_spacing.tolist(),
        "slice_spacing_mm": round(average_spacing, 4),
        "affine_matrix": affine.tolist()
    }

    # 14. Return reconstructed volume
    return {
        "volume": volume,

        "metadata": {
            "modality": str(first.Modality),
            "volume_shape": list(volume.shape),
            "number_of_slices": len(image_slices),
            "image_height": rows,
            "image_width": columns,
            "geometry": geometry,
            "orientation_valid": True,
            "spacing_consistent": True,
            "duplicate_positions": 0,
            "reconstruction_success": True
        }
    }
