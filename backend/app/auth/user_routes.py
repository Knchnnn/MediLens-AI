from fastapi import APIRouter, Depends, HTTPException
from pymongo.errors import DuplicateKeyError
from app.auth.database import db
from app.auth.dependencies import get_current_user
from app.auth.schemas import UserResponse, UserUpdate

router = APIRouter(prefix="/api/users", tags=["Users"])

def view(user):
    return {"id": user["_id"], "username": user["username"], "email": user["email"]}

@router.get("/me", response_model=UserResponse)
def me(user=Depends(get_current_user)):
    return view(user)

@router.put("/me", response_model=UserResponse)
def update(body: UserUpdate, user=Depends(get_current_user)):
    try:
        db.users.update_one({"_id": user["_id"]}, {"$set": body.model_dump()})
    except DuplicateKeyError:
        raise HTTPException(400, "Username or email is already in use.")
    return view({**user, **body.model_dump()})

@router.delete("/me")
def erase(user=Depends(get_current_user)):
    for name in ("reports", "test_results", "explanations", "conversations", "report_comparisons"):
        db[name].delete_many({"user_id": user["_id"]})
    db.users.delete_one({"_id": user["_id"]})
    return {"success": True}
