from sqlalchemy import Column, String, Enum, ForeignKey, DateTime, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum
from app.database.session import Base

class ContributionStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class Contribution(Base):
    __tablename__ = "contributions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(String(36), ForeignKey("plans.id", ondelete="CASCADE"), nullable=False)
    cycle_id = Column(String(36), ForeignKey("rotation_cycles.id", ondelete="SET NULL"), nullable=True)
    amount = Column(Numeric(15, 2), nullable=False)
    status = Column(Enum(ContributionStatus), default=ContributionStatus.PENDING, nullable=False)
    receipt_url = Column(String(500), nullable=True)
    admin_notes = Column(String(500), nullable=True)
    
    # OCR Data
    extracted_amount = Column(Numeric(15, 2), nullable=True)
    extracted_date = Column(DateTime(timezone=True), nullable=True)
    
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User")
    plan = relationship("Plan", back_populates="contributions")
    cycle = relationship("RotationCycle")
