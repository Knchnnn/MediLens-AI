
from io import BytesIO
from typing import List, Tuple

import pydicom
import numpy as np


def organize_dicom_series(
    files: List[Tuple[str, bytes]]
) -> dict:

    series_groups = {}

    for filename, file_bytes in files:

        try:
            dicom = pydicom.dcmread(
                BytesIO(file_bytes),
                force=False
            )

            if "PixelData" not in dicom:
                continue

            study_uid = getattr(
                dicom, "StudyInstanceUID", None
            )

            series_uid = getattr(
                dicom, "SeriesInstanceUID", None
            )

            if not study_uid or not series_uid:
                continue

            group_key = (study_uid, series_uid)

            if group_key not in series_groups:
                series_groups[group_key] = []

            position = getattr(
                dicom, "ImagePositionPatient", None
            )

            orientation = getattr(
                dicom, "ImageOrientationPatient", None
            )

            position = (
                [float(x) for x in position]
                if position is not None else None
            )

            orientation = (
                [float(x) for x in orientation]
                if orientation is not None else None
            )

            series_groups[group_key].append({

                "filename": filename,

                "instance_number": getattr(
                    dicom, "InstanceNumber", None
                ),

                "position": position,

                "orientation": orientation,

                "rows": int(getattr(dicom, "Rows", 0)),

                "columns": int(getattr(dicom, "Columns", 0)),

                "modality": str(
                    getattr(dicom, "Modality", "Unknown")
                ),

                "image_type": [
                    str(value).upper()
                    for value in getattr(dicom, "ImageType", [])
                ],

                "series_description": str(
                    getattr(dicom, "SeriesDescription", "")
                ),

                "acquisition_number": getattr(
                    dicom, "AcquisitionNumber", None
                ),

                "slice_thickness": (
                    float(dicom.SliceThickness)
                    if hasattr(dicom, "SliceThickness")
                    else None
                )
            })

        except Exception:
            continue

    organized_series = []

    for group_key, slices in series_groups.items():

        first_slice = slices[0]

        orientation = first_slice["orientation"]

        if orientation and all(
            item["position"] is not None
            and item["orientation"] is not None
            for item in slices
        ):

            row_direction = np.array(
                orientation[:3]
            )

            column_direction = np.array(
                orientation[3:]
            )

            normal = np.cross(
                row_direction,
                column_direction
            )

            for item in slices:

                item["sort_position"] = float(
                    np.dot(
                        np.array(item["position"]),
                        normal
                    )
                )

            slices.sort(
                key=lambda item: item["sort_position"]
            )

            sort_method = "ImagePositionPatient"

        elif all(
            item["instance_number"] is not None
            for item in slices
        ):

            slices.sort(
                key=lambda item: int(
                    item["instance_number"]
                )
            )

            sort_method = "InstanceNumber"

        else:
            sort_method = "Upload order"

        duplicate_positions = 0

        if sort_method == "ImagePositionPatient":

            positions = [
                item["sort_position"] for item in slices
            ]

            duplicate_positions = sum(
                1 for i in range(1, len(positions))
                if abs(positions[i] - positions[i - 1]) < 0.001
            )

        dimensions_consistent = all(
            item["rows"] == first_slice["rows"]
            and item["columns"] == first_slice["columns"]
            for item in slices
        )

        organized_series.append({

            "modality": first_slice["modality"],

            "slice_count": len(slices),

            "image_dimensions": {
                "width": first_slice["columns"],
                "height": first_slice["rows"]
            },

            "sort_method": sort_method,

            "dimensions_consistent": dimensions_consistent,

            "duplicate_positions": duplicate_positions,

            "image_type": first_slice["image_type"],

            "series_description": first_slice["series_description"],

            "slice_thickness": first_slice["slice_thickness"],

            "slices": [
                {
                    "filename": item["filename"],
                    "instance_number": item["instance_number"],
                    "position": item["position"],
                    "orientation": item["orientation"],
                    "acquisition_number": item["acquisition_number"],
                    "image_type": item["image_type"]
                }
                for item in slices
            ]
        })

    return {

        "success": True,

        "total_series": len(organized_series),

        "total_slices": sum(
            item["slice_count"]
            for item in organized_series
        ),

        "series": organized_series,

        "message": (
            "DICOM series organization completed. "
            "No medical diagnosis performed."
        )
    }


def classify_dicom_series(series):

    classifications = []

    for item in series:

        slices = item.get("slices", [])

        slice_count = len(slices)

        image_types = [
            str(value).upper()
            for value in item.get("image_type", [])
        ]

        series_description = item.get(
            "series_description", ""
        ).upper()

        is_localizer = (
            "LOCALIZER" in image_types
            or "SCOUT" in image_types
            or "LOCALIZER" in series_description
            or "SCOUT" in series_description
            or "TOPOGRAM" in series_description
        )

        if is_localizer:

            classification = "localizer_series"

            message = (
                "Scout or localizer images detected. "
                "These are projection images, not a "
                "consecutive diagnostic slice stack."
            )

            candidate = False

        elif slice_count == 0:

            classification = "empty_series"

            message = "No valid image slices were found."

            candidate = False

        elif slice_count < 2:

            classification = "single_slice"

            message = "At least two slices are required."

            candidate = False

        else:

            positions = [
                tuple(
                    round(float(v), 3)
                    for v in s["position"]
                )
                for s in slices
                if s.get("position") is not None
            ]

            unique_positions = set(positions)

            missing_positions = slice_count - len(positions)

            duplicate_count = (
                len(positions) - len(unique_positions)
            )

            if not item.get("dimensions_consistent", False):

                classification = "inconsistent_dimensions"

                message = "Image dimensions differ between slices."

                candidate = False

            elif missing_positions > 0:

                classification = "incomplete_geometry"

                message = (
                    "Some images are missing physical position information."
                )

                candidate = False

            elif duplicate_count > 0:

                if len(unique_positions) == 1:
                    classification = "repeated_position"

                    message = (
                        "All images have the same physical position. "
                        "They may be repeated acquisitions rather than "
                        "consecutive anatomical slices."
                    )

                else:
                    classification = "duplicate_positions"

                    message = (
                        "Some images share physical positions. "
                        "Review the series before reconstruction."
                    )

                candidate = False

            else:

                classification = "3d_candidate"

                message = (
                    "Multiple distinct positions found. "
                    "Full geometry validation is still required."
                )

                candidate = True

        classifications.append({

            "modality": item.get("modality"),

            "slice_count": slice_count,

            "classification": classification,

            "reconstructable_candidate": candidate,

            "message": message
        })

    return {

        "success": True,

        "classifications": classifications,

        "message": "DICOM classification completed."
    }
