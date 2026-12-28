import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pymongo.errors import DuplicateKeyError
from app.auth.database import db
from app.auth.schemas import UserCreate, UserResponse
from app.auth.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse, status_code=201)
def register(body: UserCreate):
    if not body.consent:
        raise HTTPException(400, "Consent is required to store and process your reports.")
    user = {"_id": uuid.uuid4().hex, "username": body.username, "email": body.email,
            "hashed_password": hash_password(body.password), "consented_at": datetime.now(timezone.utc)}
    try:
        db.users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(400, "Username or email already registered.")
    return {**user, "id": user["_id"]}

@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    user = db.users.find_one({"username": form.username})
    if not user or not verify_password(form.password, user["hashed_password"]):
        raise HTTPException(401, "Incorrect username or password.")
    return {"access_token": create_access_token({"sub": user["_id"]}), "token_type": "bearer"}
