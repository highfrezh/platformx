import string
import random
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from app.models.user import User, PasswordResetOTP
from app.models.organization import Organization, Membership, MemberRole
from app.schemas.user import UserCreate
from app.core.security import get_password_hash, verify_password, create_access_token, create_refresh_token
from app.services.email_service import email_service


def _normalize_email(email: str) -> str:
    return email.strip().lower()

def generate_otp(length: int = 6) -> str:
    return ''.join(random.choices(string.digits, k=length))

class UserService:
    @staticmethod
    async def register_user(db: AsyncSession, user_in: UserCreate):
        # Validate invite code if provided
        org = None
        if user_in.invite_code:
            org_result = await db.execute(select(Organization).where(Organization.invite_code == user_in.invite_code))
            org = org_result.scalar_one_or_none()
            if not org:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Invalid invite code."
                )

        result = await db.execute(select(User).where(User.email == user_in.email))
        user = result.scalar_one_or_none()
        if user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists."
            )
        
        new_user = User(
            email=user_in.email,
            hashed_password=get_password_hash(user_in.password),
            full_name=user_in.full_name
        )
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)

        # Automatically join organization if invite code was valid
        if org:
            new_membership = Membership(
                user_id=new_user.id,
                organization_id=org.id,
                role=MemberRole.MEMBER
            )
            db.add(new_membership)
            await db.commit()

        # Generate and store activation OTP
        otp = generate_otp()
        expires_at = datetime.now() + timedelta(minutes=15)
        db_otp = PasswordResetOTP(
            email=new_user.email,
            otp=otp,
            expires_at=expires_at,
            created_at=datetime.now()
        )
        db.add(db_otp)
        await db.commit()

        # Send welcome email with OTP
        first_name = (new_user.full_name or new_user.email).split()[0]
        subject = "Welcome to PlatformX — Verify Your Account"
        body = (
            f"Hi {first_name},\n\n"
            f"Welcome to PlatformX! We're excited to have you on board.\n\n"
            f"To activate your account, please use the OTP below:\n\n"
            f"    {otp}\n\n"
            f"This code expires in 15 minutes. If you did not create an account, "
            f"please ignore this email.\n\n"
            f"— The PlatformX Team"
        )
        email_service.send_email(new_user.email, subject, body)

        return new_user

    @staticmethod
    # Activate User Service
    async def activate_user(db: AsyncSession, email: str, otp: str):
        email = _normalize_email(email)
        now = datetime.now()  # Use timezone-naive datetime

        # Optional: cleanup expired OTPs (silent)
        expired_q = await db.execute(select(PasswordResetOTP).filter(PasswordResetOTP.expires_at < now))
        for old in expired_q.scalars():
            await db.delete(old)

        result = await db.execute(
            select(PasswordResetOTP).filter(
                PasswordResetOTP.email == email,
                PasswordResetOTP.otp == otp,
                PasswordResetOTP.expires_at >= now
            )
        )

        db_otp = result.scalar_one_or_none()
        if not db_otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP"
            )
        
        # Update user status
        user = await db.execute(select(User).filter(User.email == email))
        user = user.scalar_one_or_none()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        user.is_verified = True
        await db.commit()

        return {"message": "User activated successfully"}

    @staticmethod
    async def authenticate_user(db: AsyncSession, email: str, password: str):
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user or not verify_password(password, user.hashed_password):
            return None
        
        if not user.is_active:
            raise HTTPException(status_code=400, detail="Inactive user")
            
        return user

    @staticmethod
    async def get_or_create_stats(db: AsyncSession, user_id: str):
        from app.models.user_stats import UserStats
        result = await db.execute(select(UserStats).where(UserStats.user_id == user_id))
        stats = result.scalar_one_or_none()
        if not stats:
            stats = UserStats(user_id=user_id)
            db.add(stats)
            await db.commit()
            await db.refresh(stats)
        return stats

    @staticmethod
    async def update_stats_on_contribution(db: AsyncSession, user_id: str, is_on_time: bool = True):
        stats = await UserService.get_or_create_stats(db, user_id)
        stats.total_contributions += 1
        if is_on_time:
            stats.on_time_count += 1
            stats.current_streak += 1
        else:
            stats.late_count += 1
            stats.current_streak = 0
            
        await db.commit()
        await db.refresh(stats)
        return stats

    @staticmethod
    #resend otp
    async def resend_otp(db: AsyncSession, email: str):
        email = _normalize_email(email)
        now = datetime.now()  # Use timezone-naive datetime

        # Optional: cleanup expired OTPs (silent)
        expired_q = await db.execute(select(PasswordResetOTP).filter(PasswordResetOTP.expires_at < now))
        for old in expired_q.scalars():
            await db.delete(old)

        result = await db.execute(
            select(User).filter(
                User.email == email
            )
        )

        user = result.scalar_one_or_none()

        print("I just found this user", user)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You have not registered yet"
            )

        # Create new OTP
        otp = generate_otp()
        expires_at = datetime.now() + timedelta(minutes=15)  # Use timezone-naive datetime

        db_otp = PasswordResetOTP(email=email, otp=otp, expires_at=expires_at)
        db.add(db_otp)
        await db.commit()

        # Email the OTP (async mailer assumed)
        subject = "Your new OTP from TrustPadi"
        body = f"{otp}\n is your new OTP from TrustPadi Please note that this OTP expires in 15 minutes."
        email_service.send_email(email, subject, body)

        return {"message": "OTP sent successfully"}

    @staticmethod
    async def verify_otp_service(db: AsyncSession, otp: str, email: str):
        email = _normalize_email(email)
        now = datetime.now()  # Use timezone-naive datetime

        # Optional: cleanup expired OTPs (silent)
        expired_q = await db.execute(select(PasswordResetOTP).filter(PasswordResetOTP.expires_at < now))
        for old in expired_q.scalars():
            await db.delete(old)

        result = await db.execute(
            select(PasswordResetOTP).filter(
                PasswordResetOTP.email == email,
                PasswordResetOTP.otp == otp,
                PasswordResetOTP.expires_at >= now
            )
        )

        db_otp = result.scalar_one_or_none()
        if not db_otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP"
            )

        return {"message": "OTP verified successfully"}


    @staticmethod
    async def authenticate_user(db: AsyncSession, email: str, password: str):
        email = _normalize_email(email)
        result = await db.execute(select(User).filter(User.email == email))
        user = result.scalar_one_or_none()

        if not user or not verify_password(password, user.hashed_password):
            # Do not reveal which part failed
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )

        print("User is verified", user.is_verified)

        if user.is_verified == False:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User is not verified"
            )

        return user


    @staticmethod
    def generate_user_tokens(user):
        token_data = {
            "sub": user.email,
            "role": user.role.value
        }
        access_token = create_access_token(token_data)    # should embed {"type": "access"}
        refresh_token = create_refresh_token(token_data)  # should embed {"type": "refresh"}
        return access_token, refresh_token


    @staticmethod
    async def request_password_reset(db: AsyncSession, email: str):
        email = _normalize_email(email)
        result = await db.execute(select(User).filter(User.email == email))
        user = result.scalar_one_or_none()

        # Always return a generic message (don't leak account existence)
        generic_msg = {"message": "If that email is registered, an OTP has been sent."}

        if not user:
            return generic_msg

        # Delete existing OTPs for this email
        existing_otps = await db.execute(select(PasswordResetOTP).filter(PasswordResetOTP.email == email))
        for otp_record in existing_otps.scalars():
            await db.delete(otp_record)

        # Create new OTP
        otp = generate_otp()
        expires_at = datetime.now() + timedelta(minutes=15)  # Use timezone-naive datetime

        db_otp = PasswordResetOTP(email=email, otp=otp, expires_at=expires_at)
        db.add(db_otp)
        await db.commit()

        # Email the OTP (async mailer assumed)
        subject = "Password Reset OTP"
        body = f"Your OTP for password reset is: {otp}\nThis OTP expires in 15 minutes."
        email_service.send_email(email, subject, body)

        return generic_msg



    @staticmethod
    async def reset_password_service(db: AsyncSession, email: str, new_password: str):
        email = _normalize_email(email)
        result = await db.execute(select(User).filter(User.email == email))
        user = result.scalar_one_or_none()
        if not user:
            # Keep message neutral — but in a reset flow it's reasonable to be explicit
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found"
            )

        # Ensure an OTP exists for this email (enforces flow)
        otp_result = await db.execute(select(PasswordResetOTP).filter(PasswordResetOTP.email == email))
        db_otp = otp_result.scalar_one_or_none()
        if not db_otp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="OTP not found"
            )

        # Update password
        user.hashed_password = get_password_hash(new_password)

        # Delete the used OTP and commit both changes
        await db.delete(db_otp)
        await db.commit()

        return {"message": "Password updated successfully"}

