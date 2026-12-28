
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    consent: bool


class UserUpdate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr


class UserResponse(BaseModel):
    id: str
    username: str
    email: EmailStr

    model_config = {
        "from_attributes": True
    }
