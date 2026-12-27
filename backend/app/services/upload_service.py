from pydicom.pixel_data_handlers.util import (
    apply_modality_lut,
    apply_voi_lut
)
from app.services.image_analysis import analyze_image_type
from app.services.image_quality import calculate_image_metrics
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
import pytesseract
from io import BytesIO

import fitz
import pydicom
import pytesseract
from PIL import Image, ImageOps


MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png", "dcm"}


def process_upload(
    file_bytes: bytes,
    filename: str,
    image_kind: str
) -> dict:

    if not file_bytes:
        raise ValueError("The uploaded file is empty.")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError("File must be smaller than 10 MB.")

    if "." not in filename:
        raise ValueError("Invalid filename.")

    extension = filename.rsplit(".", 1)[-1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file format.")

    if extension == "pdf":
        return process_pdf(file_bytes)

    if extension == "dcm":
        return process_dicom(file_bytes)

    return process_image(file_bytes, image_kind)

from collections import defaultdict

def extract_text_with_ocr_details(image):
    image = image.convert("L")

    image = image.resize(
        (image.width * 2, image.height * 2),
        Image.Resampling.LANCZOS
    )

    image = ImageOps.autocontrast(image)
    image = ImageEnhance.Contrast(image).enhance(1.5)
    image = image.filter(ImageFilter.SHARPEN)

    ocr_data = pytesseract.image_to_data(
        image,
        config="--oem 3 --psm 6",
        output_type=pytesseract.Output.DICT
    )

    lines = defaultdict(list)
    confidence_scores = []

    for i, raw_word in enumerate(ocr_data["text"]):
        word = raw_word.strip()

        try:
            confidence = float(ocr_data["conf"][i])
        except (ValueError, TypeError):
            continue

        if word and confidence >= 0:
            line_key = (
                ocr_data["block_num"][i],
                ocr_data["par_num"][i],
                ocr_data["line_num"][i]
            )

            lines[line_key].append(word)
            confidence_scores.append(confidence)

    extracted_text = "\n".join(
        " ".join(words) for words in lines.values()
    )

    average_confidence = (
        round(sum(confidence_scores) / len(confidence_scores), 2)
        if confidence_scores else 0
    )

    return {
        "extracted_text": extracted_text,
        "average_ocr_confidence": average_confidence,
        "recognized_word_count": len(confidence_scores),
        "confidence_source": "Tesseract word-level OCR confidence"
    }


def extract_text_with_ocr(image):
    result = extract_text_with_ocr_details(image)
    return result["extracted_text"]


def process_pdf(file_bytes: bytes) -> dict:
    extracted_pages = []

    try:
        document = fitz.open(
            stream=file_bytes,
            filetype="pdf"
        )

        if document.page_count > 50:
            document.close()
            raise ValueError("PDF cannot contain more than 50 pages.")

        try:
            for page in document:
                text = page.get_text().strip()

                # Scanned PDF pages may not contain selectable text.
                if not text:
                    pixmap = page.get_pixmap(dpi=300)
                    image = Image.open(
                        BytesIO(pixmap.tobytes("png"))
                    )
                    text = extract_text_with_ocr(image)

                extracted_pages.append(text)

        finally:
            document.close()

    except ValueError:
        raise
    except Exception as error:
        raise ValueError("Could not read this PDF file.") from error

    return {
        "file_type": "medical_report",
        "processing": "pdf_text_extraction_and_ocr",
        "page_count": len(extracted_pages),
        "extracted_text": "\n\n".join(extracted_pages).strip()
    }


def preprocess_medical_image(image, image_kind):
    """
    Prepare a medical image for future AI processing.
    The original uploaded image remains unchanged.
    """

    image = ImageOps.exif_transpose(image).convert("RGB")

    original_width, original_height = image.size

    # Limit the longest dimension to 2048 pixels.
    max_dimension = 2048

    scale = min(
        1.0,
        max_dimension / max(original_width, original_height)
    )

    new_width = max(1, round(original_width * scale))
    new_height = max(1, round(original_height * scale))

    image_array = np.array(image)

    if scale < 1.0:
        image_array = cv2.resize(
            image_array,
            (new_width, new_height),
            interpolation=cv2.INTER_AREA
        )

    preprocessing_steps = [
        "EXIF orientation correction",
        "RGB format conversion"
    ]

    # Preserve color for wound and scar photographs.
    # Convert radiology images to grayscale.
    if image_kind in ["xray", "mri", "ct"]:
        processed_image = cv2.cvtColor(
            image_array,
            cv2.COLOR_RGB2GRAY
        )

        preprocessing_steps.append(
            "Grayscale conversion"
        )

        color_mode = "grayscale"

    else:
        processed_image = image_array
        color_mode = "RGB"

    if scale < 1.0:
        preprocessing_steps.append(
            "Aspect-ratio-preserving resize"
        )

    return processed_image, {
        "original_dimensions": {
            "width": original_width,
            "height": original_height
        },
        "processed_dimensions": {
            "width": new_width,
            "height": new_height
        },
        "color_mode": color_mode,
        "preprocessing_steps": preprocessing_steps,
        "original_image_preserved": True
    }


def process_image(file_bytes: bytes, image_kind: str) -> dict:
    try:
        image = Image.open(BytesIO(file_bytes))
        image.verify()

        # Reopen after verify before accessing image properties.
        image = Image.open(BytesIO(file_bytes))
        image = ImageOps.exif_transpose(image)

        width, height = image.size

        if width * height > 25_000_000:
            raise ValueError("Image resolution is too large.")

        if image_kind == "document":
            ocr_result = extract_text_with_ocr_details(image)

            return {
                "file_type": "scanned_document",
                "processing": "ocr",
                "image_dimensions": {
                    "width": width,
                    "height": height
                },
                "extracted_text": ocr_result["extracted_text"],
                "ocr_confidence": {
                    "average_score": ocr_result["average_ocr_confidence"],
                    "recognized_word_count": ocr_result["recognized_word_count"],
                    "source": ocr_result["confidence_source"]
                }
            }
        allowed_kinds = {
            "wound", "scar", "xray", "mri", "ct", "other"
        }

        if image_kind not in allowed_kinds:
            raise ValueError("Please select a valid image category.")

        
        processed_image, preprocessing_info = preprocess_medical_image(
            image,
            image_kind
        )
        image_metrics = calculate_image_metrics(processed_image)
        image_analysis = analyze_image_type(
            processed_image,
            image_kind
        )

        return {
            "file_type": "medical_image",
            "image_kind": image_kind,
            "processing": "opencv_preprocessing",

            "image_dimensions": {
                "width": width,
                "height": height
            },

            "preprocessing": preprocessing_info,
            "image_metrics": image_metrics,
            "image_analysis": image_analysis,

            "message": (
                "Image validation and preprocessing completed. "
                "No medical image diagnosis or interpretation performed."
            )
        
        }


    except ValueError:
        raise
    except Exception as error:
        raise ValueError("Could not read this image file.") from error



def process_dicom(file_bytes: bytes) -> dict:
    try:
        dicom_data = pydicom.dcmread(
            BytesIO(file_bytes),
            force=True
        )

        if "PixelData" not in dicom_data:
            raise ValueError(
                "DICOM file was opened, but image pixel data is missing."
            )

        if not hasattr(dicom_data, "PixelData"):
            raise ValueError(
                "This DICOM file does not contain image pixel data."
            )

        # Extract image pixels
        pixel_array = dicom_data.pixel_array

        # Select the first frame if the scan contains multiple frames.
        if getattr(dicom_data, "NumberOfFrames", 1) > 1:
            pixel_array = pixel_array[0]

        # Apply modality transformation when available.
        pixel_array = apply_modality_lut(
            pixel_array,
            dicom_data
        )

        # Apply display window settings when available.
        try:
            pixel_array = apply_voi_lut(
                pixel_array,
                dicom_data
            )
        except (ValueError, TypeError, IndexError):
            pass

        # Convert to a NumPy array.
        pixel_array = np.asarray(
            pixel_array,
            dtype=np.float32
        )

        # Convert color images to grayscale.
        if pixel_array.ndim == 3:
            if pixel_array.shape[-1] not in (3, 4):
                raise ValueError(
                    "Unsupported DICOM image dimensions."
                )

            pixel_array = cv2.cvtColor(
                pixel_array[:, :, :3],
                cv2.COLOR_RGB2GRAY
            )

        if pixel_array.ndim != 2:
            raise ValueError(
                "Unsupported DICOM image format."
            )

        # Normalize pixel values to 0–255.
        pixel_array = np.nan_to_num(pixel_array)

        minimum = float(np.min(pixel_array))
        maximum = float(np.max(pixel_array))

        if maximum > minimum:
            display_image = (
                (pixel_array - minimum)
                / (maximum - minimum)
                * 255
            ).astype(np.uint8)
        else:
            display_image = np.zeros(
                pixel_array.shape,
                dtype=np.uint8
            )

        # Invert images with MONOCHROME1 photometric interpretation.
        if getattr(
            dicom_data,
            "PhotometricInterpretation",
            ""
        ) == "MONOCHROME1":
            display_image = 255 - display_image

        height, width = display_image.shape

        return {
            "file_type": "dicom_medical_image",
            "processing": "dicom_pixel_extraction",
            "modality": str(
                getattr(dicom_data, "Modality", "Unknown")
            ),
            "image_dimensions": {
                "width": int(width),
                "height": int(height)
            },
            "pixel_extraction": {
                "success": True,
                "display_format": "grayscale_uint8",
                "pixel_array_shape": list(
                    display_image.shape
                )
            },
            "message": (
                "DICOM pixel extraction completed. "
                "No medical diagnosis or interpretation performed."
            )
        }

    except ValueError:
        raise

    except Exception as error:
        import traceback
        traceback.print_exc()

        raise ValueError(
            f"DICOM processing error: {str(error)}"
        ) from error
