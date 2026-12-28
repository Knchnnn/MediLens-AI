from datetime import datetime, timezone
from typing import List, Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.auth.database import db
from app.auth.dependencies import get_current_user
from app.auth.report_routes import owned, view
from app.services.answer_check import check_answer

router = APIRouter(prefix="/api", tags=["Assistant"])

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=20000)

class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_history: List[Message] = Field(default_factory=list, max_length=6)
    report_id: str | None = None
    language: Literal["English", "Hindi", "Punjabi"] = "English"

@router.post("/ask")
def ask(body: Question, user=Depends(get_current_user)):
    context = None
    if body.report_id:
        report = owned(body.report_id, user)
        if not report["verified"]: raise HTTPException(400, "Verify the report values first.")
        context = {"laboratory_parameters": [{"test_name": p["test_name"], "value": p["value"], "unit": p["unit"],
            "status": p["status"], "reference_range": f'{p["low"]} to {p["high"]}'} for p in view(report)["parameters"]]}
    try:
        from app.rag.answer_generator import generate_contextual_answer
        result = generate_contextual_answer(body.question, [m.model_dump() for m in body.conversation_history], context, body.language)
    except Exception as error:
        print("Answer generation failed:", type(error).__name__, error)
        raise HTTPException(503, "The assistant is unavailable. Check the Gemini key and knowledge base.")
    warnings = check_answer(result["answer"], result.pop("evidence", "") + str(context), bool(result["sources"]))
    record = {"user_id": user["_id"], "report_id": body.report_id, "asked_at": datetime.now(timezone.utc)}
    db.conversations.insert_one({**record, "question": body.question, "answer": result["answer"]})
    if context:
        db.explanations.insert_one({**record, "answer": result["answer"], "warnings": warnings})
    note = "Educational information only, not a medical diagnosis."
    return {**result, "disclaimer": " ".join(["Check: " + x for x in warnings] + [note])}
