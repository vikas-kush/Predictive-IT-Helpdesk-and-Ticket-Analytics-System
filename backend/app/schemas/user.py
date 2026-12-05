from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# Request schema for registering a new user
class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=100)
    department: Optional[str] = "General"
    role: Literal["customer", "agent", "admin"] = "customer"


# Request schema for JSON login (used by frontend Fetch API)
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# Safe response schema (never returns password_hash)
class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    department: Optional[str]
    role: str
    is_active: bool
    created_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


# JWT Token response schema
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# Schema for updating own profile (Customer, Agent, or Admin)
class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    department: Optional[str] = Field(None, min_length=2, max_length=100)


# Schema for changing own password securely
class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=100)


# Schema for Admin updating a user's role or active status
class AdminUserUpdate(BaseModel):
    role: Optional[Literal["customer", "agent", "admin"]] = None
    department: Optional[str] = Field(None, min_length=2, max_length=100)
    is_active: Optional[bool] = None
