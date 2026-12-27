
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.database import get_db
from app.auth.dependencies import get_current_user
from app.auth.models import User, MedicalReport


router = APIRouter(
    prefix="/api/reports",
    tags=["Medical Report History"]
)


@router.get("")
def get_my_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    reports = (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == current_user.id)
        .order_by(MedicalReport.uploaded_at.desc())
        .all()
    )

    return {
        "success": True,
        "total_reports": len(reports),
        "reports": [
            {
                "id": report.id,
                "filename": report.filename,
                "file_type": report.file_type,
                "report_type": report.report_type,
                "report_data": report.report_data,
                "uploaded_at": report.uploaded_at
            }
            for report in reports
        ]
    }

@router.delete("/{report_id}")
def delete_my_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    print("DELETE REQUESTED REPORT ID:", report_id)
    print("DELETE REQUESTED BY USER ID:", current_user.id)

    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.id == report_id)
        .first()
    )

    if not report:
        print("REPORT DOES NOT EXIST")
        raise HTTPException(
            status_code=404,
            detail="Medical report does not exist."
        )

    if report.user_id != current_user.id:
        print("REPORT BELONGS TO ANOTHER USER")
        raise HTTPException(
            status_code=403,
            detail="You cannot delete another user's report."
        )

    db.delete(report)
    db.commit()

    return {
        "success": True,
        "message": "Medical report deleted successfully."
    }
