from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class EquipmentCreate(BaseModel):
    name: str
    category: str
    total_quantity: int = 1
    available_quantity: int = 1
    location: Optional[str] = None

class EquipmentResponse(EquipmentCreate):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: str = "student"  # Default to student if not specified

class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

# (Keep your existing User and Equipment schemas above this...)

class TransactionResponse(BaseModel):
    id: int
    user_id: int
    equipment_id: int
    quantity: int
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True