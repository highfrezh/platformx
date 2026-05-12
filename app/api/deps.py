from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import UserRole
from app.core.security import decode_token
from app.database.session import get_db
from app.models.user import User
from sqlalchemy import select

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

async def get_current_login(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    payload = decode_token(token, expected_type="access")  # Only access tokens allowed
    email = payload.get("sub")
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token")
    email = email.lower()  # Normalize email to lowercase
    result = await db.execute(select(User).filter(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

def get_current_user(user: User = Depends(get_current_login)):
    # Any active user (regular or superadmin) can access standard routes
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Inactive user")
    return user

def get_superadmin(user: User = Depends(get_current_login)):
    if user.role != UserRole.SUPERADMIN:
        raise HTTPException(status_code=403, detail="Superadmin access required")
    return user
