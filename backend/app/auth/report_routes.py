import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from app.auth.database import db
from app.auth.dependencies import get_current_user
from app.services.report_analysis import analyze_report_text, status_of
from app.services.upload_service import extract_lines, MAX_FILE_SIZE

router = APIRouter(prefix="/api/reports", tags=["Reports"])

class Parameter(BaseModel):
    test_name: str = Field(min_length=1, max_length=150)
    value: float = Field(allow_inf_nan=False)
    unit: str = Field(default="", max_length=50)
    low: Optional[float] = None
    high: Optional[float] = None
    confidence: Optional[float] = None

class Verification(BaseModel):
    report_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    parameters: List[Parameter] = Field(min_length=1, max_length=100)

def view(r):
    rows = db.test_results.find({"report_id": r["_id"]}, {"_id": 0, "user_id": 0})
    return {"id": r["_id"], **{k: r[k] for k in ("filename", "uploaded_at", "verified", "report_date")},
            "parameters": list(rows)}

def owned(report_id, user):
    r = db.reports.find_one({"_id": report_id, "user_id": user["_id"]})
    if not r: raise HTTPException(404, "Report not found.")
    return r

def store(report, rows, verified):
    db.test_results.delete_many({"report_id": report["_id"]})
    if rows:
        db.test_results.insert_many([{**p, "report_id": report["_id"], "user_id": report["user_id"],
            "reference_range": {"min": p["low"], "max": p["high"]}, "verified": verified} for p in rows])

@router.post("")
def upload(file: UploadFile = File(...), user=Depends(get_current_user)):
    try:
        lines = extract_lines(file.file.read(MAX_FILE_SIZE + 1), file.filename or "")
    except ValueError as error:
        raise HTTPException(400, str(error))
    rows = [{**p, "confidence": c} for line, c in lines for p in analyze_report_text(line)]
    report = {"_id": uuid.uuid4().hex, "user_id": user["_id"], "filename": file.filename[:255],
              "uploaded_at": datetime.now(timezone.utc), "verified": False, "report_date": None}
    db.reports.insert_one(report)
    store(report, rows, False)
    return view(report)

@router.get("")
def list_reports(user=Depends(get_current_user)):
    return [view(r) for r in db.reports.find({"user_id": user["_id"]}).sort("uploaded_at", -1)]

@router.get("/compare")
def compare(user=Depends(get_current_user)):
    series = {}
    for r in db.reports.find({"user_id": user["_id"], "verified": True}).sort("report_date", 1):
        for p in db.test_results.find({"report_id": r["_id"]}):
            key = f'{" ".join(p["test_name"].lower().split())} ({p["unit"].lower()})'
            series.setdefault(key, []).append({"date": r["report_date"], "value": p["value"]})
    db.report_comparisons.replace_one({"user_id": user["_id"]},
        {"user_id": user["_id"], "series": [{"test": k, "points": v} for k, v in series.items()]}, upsert=True)
    return series

@router.put("/{report_id}")
def verify(report_id: str, body: Verification, user=Depends(get_current_user)):
    r = owned(report_id, user)
    changes = {"verified": True, "report_date": body.report_date}
    store(r, [{**p.model_dump(), "status": status_of(p.value, p.low, p.high)} for p in body.parameters], True)
    db.reports.update_one({"_id": report_id}, {"$set": changes})
    return view({**r, **changes})

@router.delete("/{report_id}")
def delete(report_id: str, user=Depends(get_current_user)):
    owned(report_id, user)
    db.reports.delete_one({"_id": report_id})
    for name in ("test_results", "explanations", "conversations"):
        db[name].delete_many({"report_id": report_id})
    return {"success": True}
