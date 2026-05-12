from sqlalchemy import Column, String, Enum, ForeignKey, DateTime, Integer, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum
from app.database.session import Base

class PlanType(str, enum.Enum):
    FLEXIBLE = "flexible"
    ROTATIONAL = "rotational"

class CycleStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"

class Plan(Base):
    __tablename__ = "plans"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    plan_type = Column(Enum(PlanType), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(String(500), nullable=True)
    contribution_frequency = Column(String(50), nullable=False) # daily, weekly, monthly
    fixed_amount = Column(Numeric(15, 2), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    organization = relationship("Organization", back_populates="plans")
    memberships = relationship("PlanMembership", back_populates="plan", cascade="all, delete-orphan")
    cycles = relationship("RotationCycle", back_populates="plan", cascade="all, delete-orphan")
    contributions = relationship("Contribution", back_populates="plan", cascade="all, delete-orphan")

class PlanMembership(Base):
    __tablename__ = "plan_memberships"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    plan_id = Column(String(36), ForeignKey("plans.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Saving Pattern for Flexible Plans
    target_amount = Column(Numeric(15, 2), nullable=True)
    target_frequency = Column(String(50), nullable=True) # daily, weekly, monthly
    
    joined_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    plan = relationship("Plan", back_populates="memberships")
    user = relationship("User")

class RotationCycle(Base):
    __tablename__ = "rotation_cycles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    plan_id = Column(String(36), ForeignKey("plans.id", ondelete="CASCADE"), nullable=False)
    payout_user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    ordinal = Column(Integer, nullable=False) # Position in rotation
    due_date = Column(DateTime(timezone=True), nullable=False)
    status = Column(Enum(CycleStatus), default=CycleStatus.PENDING, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    plan = relationship("Plan", back_populates="cycles")
    payout_user = relationship("User")
