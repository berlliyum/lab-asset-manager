from sqlalchemy import Column, Integer, String, ForeignKey, Float, DateTime, Boolean, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from .database import Base

class Equipment(Base):
    __tablename__ = "equipment"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    category = Column(String, nullable=False) # e.g., Glassware, Electronics, Chemicals
    total_quantity = Column(Integer, default=1)
    available_quantity = Column(Integer, default=1)
    location = Column(String, nullable=True) # e.g., Shelf A-4, Lab 302
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class UserRole(str, enum.Enum):
    admin = "admin"
    lab_assistant = "lab_assistant"
    faculty = "faculty"
    student = "student"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default=UserRole.student, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# (Keep your existing User and Equipment models above this...)

class AssetTransaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    equipment_id = Column(Integer, ForeignKey("equipment.id"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)
    status = Column(String, default="pending_issue", nullable=False) # "pending_issue", "active", "pending_return", "completed", "flagged_damaged", "flagged_lost"
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Optional relationships if you want to back-reference users/equipment easily
    user = relationship("User")
    equipment = relationship("Equipment")

# models.py (or database.py)
from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
# from your base setup import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="student") # "student" or "admin"
    account_status = Column(String, default="ACTIVE") # ACTIVE, GRACE_PERIOD, DUES_HOLD, DEACTIVATED
    graduation_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)