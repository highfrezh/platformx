from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.schemas.user import (
    UserCreate, UserOut,
    TokenResponse, RefreshTokenResponse, RefreshRequest,
    UserLogin, ActivateUser, OPTResponse,
    PasswordReset, PasswordResetOTP,
)
from app.services.user_service import UserService
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.user import UserUpdate


router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    """Register a new user account and send an activation OTP."""
    return await UserService.register_user(db, user_in)


# Activate user account via OTP
@router.post("/activate", status_code=status.HTTP_200_OK)
async def activate_user_route(
    request: ActivateUser,
    db: AsyncSession = Depends(get_db)
):
    """Activate a user account using the OTP sent during registration."""
    return await UserService.activate_user(db, request.email, request.otp)


# Resend OTP
@router.post("/resend-otp", status_code=status.HTTP_200_OK)
async def resend_otp_route(
    request: ActivateUser,
    db: AsyncSession = Depends(get_db)
):
    """Resend the activation OTP to the user's email."""
    return await UserService.resend_otp(db, request.email)


# Login
@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    """Authenticate user and return access and refresh tokens."""
    user = await UserService.authenticate_user(db, data.email, data.password)
    access_token, refresh_token = UserService.generate_user_tokens(user)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "role": user.role.value,
    }


# Refresh access token using refresh token
@router.post("/refresh", response_model=RefreshTokenResponse)
async def refresh_token(request: RefreshRequest):
    """Issue a new access token using a valid refresh token."""
    payload = decode_token(request.refresh_token, expected_type="refresh")
    new_access_token = create_access_token({
        "sub": payload["sub"],
        "type": "access",
    })
    return {
        "access_token": new_access_token,
        "refresh_token": request.refresh_token,
        "token_type": "bearer",
    }


# Password reset: request OTP
@router.post("/request-password-reset", status_code=status.HTTP_200_OK)
async def request_reset(
    request: PasswordReset,
    db: AsyncSession = Depends(get_db)
):
    """Request a password reset OTP."""
    return await UserService.request_password_reset(db, request.email)


# Verify OTP
@router.post("/verify-otp", status_code=status.HTTP_200_OK)
async def verify_otp(
    request: OPTResponse,
    db: AsyncSession = Depends(get_db)
):
    """Verify the password reset OTP."""
    return await UserService.verify_otp_service(db, request.otp, request.email)


# Reset password
@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    request: PasswordResetOTP,
    db: AsyncSession = Depends(get_db)
):
    """Reset the user password using a verified OTP."""
    if request.new_password != request.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match"
        )
    return await UserService.reset_password_service(db, request.email, request.new_password)


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get profile information for the currently logged-in user."""
    return current_user


@router.patch("/me", response_model=UserOut)
async def update_me(
    user_update: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update profile information or password for the current user."""
    if user_update.password:
        current_user.hashed_password = UserService.hash_password(user_update.password)
    if user_update.full_name:
        current_user.full_name = user_update.full_name
    
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.post("/logout")
async def logout():
    # In a stateless JWT system, logout is mostly handled client-side.
    # Optionally, we could blacklist tokens here if we had a blacklist store (e.g. Redis).
    return {"detail": "Successfully logged out"}