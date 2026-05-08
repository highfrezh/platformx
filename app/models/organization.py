from sqlalchemy import Column, String, Enum, ForeignKey, DateTime, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum
from app.database.session import Base

class OrganizationType(str, enum.Enum):
    COLLECTOR = "collector"
    COOPERATIVE = "cooperative"

class MemberRole(str, enum.Enum):
    ADMIN = "admin"
    MEMBER = "member"

class Membership(Base):
    __tablename__ = "memberships"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    role = Column(Enum(MemberRole), default=MemberRole.MEMBER, nullable=False)
    joined_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="memberships")
    organization = relationship("Organization", back_populates="members")

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    name = Column(String(255), nullable=False)
    type = Column(Enum(OrganizationType), nullable=False)
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    invite_code = Column(String(10), unique=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    owner = relationship("User", back_populates="owned_organizations")
    members = relationship("Membership", back_populates="organization", cascade="all, delete-orphan")
    plans = relationship("Plan", back_populates="organization", cascade="all, delete-orphan")
