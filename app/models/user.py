from sqlalchemy import Column, String, Boolean, DateTime, Enum
import uuid
import enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base

class UserRole(str, enum.Enum):
    USER = "user"
    SUPERADMIN = "superadmin"

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    owned_organizations = relationship("Organization", back_populates="owner")
    memberships = relationship("Membership", back_populates="user", cascade="all, delete-orphan")
    stats = relationship("UserStats", back_populates="user", uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(email={self.email})>"


class PasswordResetOTP(Base):
    __tablename__ = "password_reset_otps"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), index=True)
    otp = Column(String(10), index=True)
    expires_at = Column(DateTime)
    created_at = Column(DateTime)
