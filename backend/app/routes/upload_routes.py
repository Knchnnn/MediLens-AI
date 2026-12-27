from fastapi import Depends
from sqlalchemy.orm import Session

from app.auth.database import get_db
from app.auth.dependencies import get_current_user
from app.auth.models import User, MedicalReport
from typing import List, Optional, Any

import numpy as np

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException
)

from pydantic import BaseModel, Field

from app.rag.answer_generator import generate_contextual_answer

from app.services.report_summary import generate_report_summary

from app.services.volume_store import (
    get_volume,
    save_volume
)

from app.services.report_analysis import (
    classify_report_type,
    analyze_report_text
)

from app.services.upload_service import (
    process_upload,
    MAX_FILE_SIZE
)

from app.services.ocr_validation import validate_ecg_text

from app.services.dicom_series import (
    organize_dicom_series,
    classify_dicom_series
)

from app.services.volume_reconstruction import (
    reconstruct_dicom_volume
)

from app.services.volume_visualization import (
    generate_volume_views
)


router = APIRouter(
    prefix="/api",
    tags=["Medical Upload"]
)

def make_json_safe(value):
    """Convert nested report data into values SQLite JSON can store."""

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
            if key != "extracted_text"
        }

    if isinstance(value, (list, tuple)):
        return [make_json_safe(item) for item in value]

    if isinstance(value, np.ndarray):
        return value.tolist()

    if isinstance(value, np.generic):
        return value.item()

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


# --------------------------------------------------
# 1. RAG REQUEST MODELS
# --------------------------------------------------

class ConversationMessage(BaseModel):
    role: str = Field(
        ...,
        description="Message role: user or assistant"
    )

    content: str = Field(
        ...,
        max_length=1500
    )


class ReportParameter(BaseModel):
    test_name: Optional[str] = Field(
        default=None,
        max_length=150
    )

    value: Optional[Any] = None

    unit: Optional[str] = Field(
        default=None,
        max_length=50
    )

    reference_range: Optional[str] = Field(
        default=None,
        max_length=150
    )

    status: Optional[str] = Field(
        default=None,
        max_length=100
    )


class ReportFlaggedParameter(BaseModel):
    test_name: Optional[str] = Field(
        default=None,
        max_length=150
    )

    value: Optional[Any] = None

    unit: Optional[str] = Field(
        default=None,
        max_length=50
    )

    status: Optional[str] = Field(
        default=None,
        max_length=100
    )


class ECGMeasurement(BaseModel):
    label: Optional[str] = Field(
        default=None,
        max_length=150
    )

    raw_value: Optional[Any] = None

    status: Optional[str] = Field(
        default=None,
        max_length=100
    )

    reason: Optional[str] = Field(
        default=None,
        max_length=300
    )


class ReportSummaryContext(BaseModel):
    summary: Optional[str] = Field(
        default=None,
        max_length=1000
    )

    total_parameters: Optional[int] = Field(
        default=None,
        ge=0
    )

    flagged_parameters: List[ReportFlaggedParameter] = Field(
        default_factory=list,
        max_length=50
    )


class ReportContext(BaseModel):
    file_type: Optional[str] = Field(
        default=None,
        max_length=100
    )

    report_type: Optional[str] = Field(
        default=None,
        max_length=100
    )

    report_summary: Optional[ReportSummaryContext] = None

    laboratory_parameters: List[ReportParameter] = Field(
        default_factory=list,
        max_length=50
    )

    ecg_measurements: List[ECGMeasurement] = Field(
        default_factory=list,
        max_length=30
    )


# IMPORTANT:
# QuestionRequest must be defined AFTER ReportContext.

class QuestionRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Medical information question"
    )

    conversation_history: List[ConversationMessage] = Field(
        default_factory=list,
        max_length=6
    )

    report_context: Optional[ReportContext] = None


# --------------------------------------------------
# 2. MEDICAL REPORT AND IMAGE UPLOAD
# --------------------------------------------------

@router.post("/upload")
async def upload_medical_file(
    file: UploadFile = File(...),
    image_kind: str = Form(default="other"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    filename = file.filename or ""

    if not filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required."
        )

    file_bytes = await file.read(MAX_FILE_SIZE + 1)

    try:
        # Step 1: Process the uploaded file.
        result = process_upload(
            file_bytes=file_bytes,
            filename=filename,
            image_kind=image_kind
        )

        # Step 2: Analyze medical reports.
        if result.get("file_type") in [
            "medical_report",
            "scanned_document"
        ]:
            extracted_text = result.get("extracted_text", "")

            result["report_classification"] = classify_report_type(
                extracted_text
            )

            ecg_result = validate_ecg_text(extracted_text)

            if ecg_result["is_ecg_report"]:
                result["ecg_validation"] = ecg_result

                result["analysis"] = {
                    "parameters": [],
                    "flags": [],
                    "review_required": False
                }
            else:
                result["analysis"] = analyze_report_text(
                    extracted_text
                )

                result["report_summary"] = generate_report_summary(
                    result["analysis"]
                )

        # Step 3: Extract a readable report type.
        classification = result.get("report_classification")

        if isinstance(classification, dict):
            report_type = (
                classification.get("report_type")
                or classification.get("type")
                or classification.get("classification")
                or "Unknown"
            )
        elif isinstance(classification, str):
            report_type = classification
        else:
            report_type = "Unknown"

        # Step 4: Store structured results only.
        safe_report_data = make_json_safe({
            "analysis": result.get("analysis"),
            "report_summary": result.get("report_summary"),
            "ecg_validation": result.get("ecg_validation"),
            "report_classification": classification,
            "image_kind": image_kind
        })

        # Step 5: Save the report under the logged-in user.
        report = MedicalReport(
            user_id=current_user.id,
            filename=filename[:255],
            file_type=str(result.get("file_type", "Unknown"))[:100],
            report_type=str(report_type)[:100],
            report_data=safe_report_data
        )

        db.add(report)
        db.commit()
        db.refresh(report)

        # Step 6: Return the processing result.
        return {
            "success": True,
            "report_id": report.id,
            "uploaded_at": report.uploaded_at,
            "filename": filename,
            "result": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:
        await file.close()

# --------------------------------------------------
# 3. ORGANIZE DICOM SERIES
# --------------------------------------------------

@router.post("/dicom-series")
async def upload_dicom_series(
    files: List[UploadFile] = File(...)
):

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload DICOM files."
        )

    if len(files) > 200:
        raise HTTPException(
            status_code=400,
            detail="Maximum 200 files allowed per upload."
        )

    file_data = []

    try:

        for file in files:

            filename = file.filename or ""

            if not filename.lower().endswith(".dcm"):
                raise HTTPException(
                    status_code=400,
                    detail="Only DICOM files are accepted."
                )

            content = await file.read(MAX_FILE_SIZE + 1)

            if len(content) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail=f"{filename} exceeds the file size limit."
                )

            file_data.append((filename, content))

        result = organize_dicom_series(file_data)

        return result

    except HTTPException:
        raise

    finally:

        for file in files:
            await file.close()


# --------------------------------------------------
# 4. CLASSIFY DICOM SERIES
# --------------------------------------------------

@router.post("/classify-dicom-series")
async def classify_uploaded_dicom_series(
    files: List[UploadFile] = File(...)
):

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload DICOM files."
        )

    if len(files) > 200:
        raise HTTPException(
            status_code=400,
            detail="Maximum 200 DICOM files allowed."
        )

    file_data = []

    try:

        for file in files:

            filename = file.filename or ""

            if not filename.lower().endswith(".dcm"):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid DICOM file: {filename}"
                )

            content = await file.read(MAX_FILE_SIZE + 1)

            if len(content) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail=f"{filename} exceeds the 10 MB limit."
                )

            file_data.append((filename, content))

        organized = organize_dicom_series(file_data)

        classification = classify_dicom_series(
            organized["series"]
        )

        return {
            "success": True,
            "total_series": organized["total_series"],
            "total_slices": organized["total_slices"],
            "classification": classification["classifications"]
        }

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:

        for file in files:
            await file.close()


# --------------------------------------------------
# 5. RECONSTRUCT 3D DICOM VOLUME
# --------------------------------------------------

@router.post("/reconstruct-volume")
async def reconstruct_volume(
    files: List[UploadFile] = File(...)
):

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload DICOM files."
        )

    if len(files) > 200:
        raise HTTPException(
            status_code=400,
            detail="Maximum 200 DICOM files allowed."
        )

    file_data = []

    try:

        for file in files:

            filename = file.filename or ""

            if not filename.lower().endswith(".dcm"):
                raise HTTPException(
                    status_code=400,
                    detail="Only DICOM files are accepted."
                )

            content = await file.read(MAX_FILE_SIZE + 1)

            if len(content) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail=f"{filename} exceeds file size limit."
                )

            file_data.append((filename, content))

        reconstruction = reconstruct_dicom_volume(file_data)

        return {
            "success": True,
            "message": "3D volume reconstruction completed.",
            "metadata": reconstruction["metadata"]
        }

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:

        for file in files:
            await file.close()


# --------------------------------------------------
# 6. GENERATE VOLUME VISUALIZATION
# --------------------------------------------------

@router.post("/visualize-volume")
async def visualize_volume(
    files: List[UploadFile] = File(...)
):

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload DICOM files."
        )

    if len(files) > 200:
        raise HTTPException(
            status_code=400,
            detail="Maximum 200 DICOM files allowed."
        )

    file_data = []

    try:

        for file in files:

            filename = file.filename or ""

            if not filename.lower().endswith(".dcm"):
                raise HTTPException(
                    status_code=400,
                    detail="Only DICOM files are accepted."
                )

            content = await file.read(MAX_FILE_SIZE + 1)

            if len(content) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail=f"{filename} exceeds file size limit."
                )

            file_data.append((filename, content))

        # Reconstruct the 3D volume.
        reconstruction = reconstruct_dicom_volume(file_data)

        volume = reconstruction["volume"]

        # Save volume temporarily.
        volume_id = save_volume(volume)

        # Generate initial axial, coronal and sagittal views.
        visualization = generate_volume_views(volume)

        return {
            "success": True,
            "message": "Volume visualization generated.",
            "volume_id": volume_id,
            "metadata": reconstruction["metadata"],
            "visualization": visualization
        }

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:

        for file in files:
            await file.close()


# --------------------------------------------------
# 7. GET INDIVIDUAL VOLUME SLICE
# --------------------------------------------------

@router.get("/volume-slice/{volume_id}")
async def get_volume_slice(
    volume_id: str,
    view: str,
    index: int
):

    volume = get_volume(volume_id)

    if volume is None:
        raise HTTPException(
            status_code=404,
            detail="Volume not found. Please upload the DICOM series again."
        )

    if view not in ["axial", "coronal", "sagittal"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid view. Use axial, coronal or sagittal."
        )

    depth, height, width = volume.shape

    dimensions = {
        "axial": depth,
        "coronal": height,
        "sagittal": width
    }

    if index < 0 or index >= dimensions[view]:
        raise HTTPException(
            status_code=400,
            detail="Slice index is outside the volume dimensions."
        )

    if view == "axial":

        image = volume[index, :, :]

    elif view == "coronal":

        image = volume[:, index, :]

    else:

        image = volume[:, :, index]

    visualization = generate_volume_views(
        image[np.newaxis, :, :]
    )

    return {
        "success": True,
        "volume_id": volume_id,
        "view": view,
        "slice_index": index,
        "total_slices": dimensions[view],
        "image": visualization["views"]["axial"]
    }


# --------------------------------------------------
# 8. ASK MEDICAL QUESTIONS USING RAG
# --------------------------------------------------

@router.post("/ask")
def ask_medical_question(
    request: QuestionRequest
):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:

        # Convert conversation messages into dictionaries.
        conversation_history = [
            message.model_dump()
            for message in request.conversation_history
        ]

        # Convert uploaded report context into a dictionary.
        report_context = (
            request.report_context.model_dump(
                exclude_none=True
            )
            if request.report_context
            else None
        )

        # Generate the answer using RAG, conversation history
        # and uploaded medical report context.
        result = generate_contextual_answer(
            question=question,
            conversation_history=conversation_history,
            report_context=report_context
        )

        return {
            "success": True,

            "question": result["question"],

            "answer": result["answer"],

            "sources": result["sources"],

            "source_references": result.get(
                "source_references",
                []
            ),

            "retrieval_quality": result.get(
                "retrieval_quality",
                {}
            ),

            "disclaimer": (
                "This information is educational only "
                "and is not a medical diagnosis. "
                "Consult a qualified healthcare professional."
            )
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        import traceback

        print("\nMEDILENS AI ERROR:")

        traceback.print_exc()

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to generate an answer currently. "
                "Please try again later."
            )
        )