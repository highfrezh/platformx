from pydantic import BaseModel, EmailStr, ConfigDict, Field
from typing import Optional, Annotated
from datetime import datetime


# ── Auth / Token Schemas ──────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str

class RefreshTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshRequest(BaseModel):
    refresh_token: str

class UserLogin(BaseModel):
    email: str
    password: str

class TokenData(BaseModel):
    email: Optional[str] = None


# ── OTP / Account Activation Schemas ─────────────────────────────────────────

class ActivateUser(BaseModel):
    email: Optional[EmailStr] = None
    otp: Optional[Annotated[str, Field(min_length=6, max_length=6, pattern=r"^\d+$")]] = None

class OPTResponse(BaseModel):
    email: EmailStr
    otp: Annotated[str, Field(min_length=6, max_length=6, pattern=r"^\d+$")]


# ── Password Reset Schemas ────────────────────────────────────────────────────

class PasswordReset(BaseModel):
    email: EmailStr

class PasswordResetOTP(BaseModel):
    email: EmailStr
    new_password: str
    confirm_password: str


# ── User Schemas ──────────────────────────────────────────────────────────────

class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str
    invite_code: Optional[str] = None

class UserUpdate(UserBase):
    password: Optional[str] = None

class UserOut(UserBase):
    id: str
    is_verified: bool
    role: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
