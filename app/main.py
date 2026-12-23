from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import timedelta

from .database import engine, get_db
from . import models, schemas, auth

# Tells SQLAlchemy to create the tables in PostgreSQL if they don't exist yet
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Lab Asset Manager API", version="1.0.0")

@app.get("/")
def read_root():
    return {"message": "Welcome to the Lab Asset Manager API! Database and security layers are live."}


# ================= AUTHENTICATION ROUTES =================

# Register a new user
@app.post("/auth/register", response_model=schemas.UserResponse)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(models.User).filter(models.User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(
        email=user.email,
        hashed_password=hashed_password,
        role=user.role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# Login to get JWT token
@app.post("/auth/token", response_model=schemas.Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = auth.create_access_token(
        data={"sub": user.email, "role": user.role},
        expires_delta=timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}


# ================= SECURED EQUIPMENT ROUTES (RBAC) =================

# CREATE an equipment item -> Admin and Lab Assistant only
@app.post("/equipment/", response_model=schemas.EquipmentResponse)
def create_equipment(
    item: schemas.EquipmentCreate, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(["admin", "lab_assistant"]))
):
    db_item = models.Equipment(**item.model_dump())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

# READ all equipment items -> Any authenticated user
@app.get("/equipment/", response_model=List[schemas.EquipmentResponse])
def list_equipment(
    skip: int = Query(0, ge=0, description="Number of records to skip for pagination"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of records to return"),
    category: Optional[str] = Query(None, description="Filter equipment by category"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)  # Ensures users are logged in to view inventory
):
    query = db.query(models.Equipment)

    # Apply category filter if provided
    if category:
        query = query.filter(models.Equipment.category.ilike(f"%{category}%"))
    
    # Apply pagination
    equipment_list = query.offset(skip).limit(limit).all()
    return equipment_list

# READ a single equipment item by ID -> Any authenticated user
@app.get("/equipment/{equipment_id}", response_model=schemas.EquipmentResponse)
def get_single_equipment(
    equipment_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    item = db.query(models.Equipment).filter(models.Equipment.id == equipment_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Equipment not found")
    return item

# UPDATE equipment quantity (Issuing or Restocking) -> Students, Lab Assistants, and Admins
@app.patch("/equipment/{equipment_id}/quantity", response_model=schemas.EquipmentResponse)
def update_equipment_quantity(
    equipment_id: int, 
    quantity_change: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(["student", "lab_assistant", "admin"]))
):
    db_item = db.query(models.Equipment).filter(models.Equipment.id == equipment_id).first()
    if db_item is None:
        raise HTTPException(status_code=404, detail="Equipment not found")
    
    new_available = db_item.available_quantity + quantity_change
    
    if new_available < 0 or new_available > db_item.total_quantity:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid quantity change. Available quantity must be between 0 and {db_item.total_quantity}."
        )
    
    db_item.available_quantity = new_available
    db.commit()
    db.refresh(db_item)
    return db_item

# DELETE an equipment item -> ADMIN ONLY
@app.delete("/equipment/{equipment_id}", status_code=204)
def delete_equipment(
    equipment_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(["admin"]))
):
    db_item = db.query(models.Equipment).filter(models.Equipment.id == equipment_id).first()
    if db_item is None:
        raise HTTPException(status_code=404, detail="Equipment not found")
    
    db.delete(db_item)
    db.commit()
    return None

# ================= ASSET TRANSACTIONS & QUEUE ROUTES =================

# 1. Admin views all pending requests (both incoming issues and incoming returns)
@app.get("/transactions/pending/", response_model=list[schemas.TransactionResponse])
def get_pending_transactions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(["admin", "lab_assistant"]))
):
    return db.query(models.AssetTransaction).filter(
        models.AssetTransaction.status.in_(["pending_issue", "pending_return"])
    ).all()


# 2. Admin 1-Click Action Endpoint (Approve Issue, Approve Return, or Flag Damage)
@app.patch("/transactions/{transaction_id}/process")
def process_transaction(
    transaction_id: int,
    action: str,  # "approve_issue", "approve_return", "flag_damaged", "flag_lost"
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(["admin", "lab_assistant"]))
):
    tx = db.query(models.AssetTransaction).filter(models.AssetTransaction.id == transaction_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    equipment = db.query(models.Equipment).filter(models.Equipment.id == tx.equipment_id).first()

    if action == "approve_issue" and tx.status == "pending_issue":
        if equipment.available_quantity < tx.quantity:
            raise HTTPException(status_code=400, detail="Not enough items available in stock")
        equipment.available_quantity -= tx.quantity
        tx.status = "active"

    elif action == "approve_return" and tx.status == "pending_return":
        equipment.available_quantity += tx.quantity
        tx.status = "completed"

    elif action == "flag_damaged" and tx.status == "pending_return":
        equipment.total_quantity -= tx.quantity
        tx.status = "flagged_damaged"

    elif action == "flag_lost" and tx.status == "pending_return":
        equipment.total_quantity -= tx.quantity
        tx.status = "flagged_lost"
        
    else:
        raise HTTPException(status_code=400, detail="Invalid action for current transaction state")

    db.commit()
    return {"message": f"Transaction successfully updated to {tx.status}"}

from sqlalchemy import func

@app.get("/equipment/analytics/summary")
def get_inventory_summary(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(["admin", "lab_assistant"]))
):
    total_unique_items = db.query(models.Equipment).count()
    
    # Calculate sum of total quantities and available quantities across all rows
    quantities = db.query(
        func.sum(models.Equipment.total_quantity),
        func.sum(models.Equipment.available_quantity)
    ).first()
    
    total_units = quantities[0] or 0
    total_available = quantities[1] or 0
    total_issued = total_units - total_available

    # Count active transactions
    active_loans = db.query(models.AssetTransaction).filter(models.AssetTransaction.status == "active").count()

    return {
        "total_unique_equipment_types": total_unique_items,
        "total_physical_units": total_units,
        "total_available_units": total_available,
        "total_issued_units": total_issued,
        "active_loan_transactions": active_loans
    }

@app.get("/equipment/analytics/categories")
def get_category_analytics(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role(["admin", "lab_assistant"]))
):
    # Group by category and aggregate counts and quantities
    results = db.query(
        models.Equipment.category,
        func.count(models.Equipment.id).label("unique_items_count"),
        func.sum(models.Equipment.total_quantity).label("total_units"),
        func.sum(models.Equipment.available_quantity).label("available_units")
    ).group_by(models.Equipment.category).all()

    category_breakdown = []
    for row in results:
        category_breakdown.append({
            "category": row.category,
            "unique_items_count": row.unique_items_count,
            "total_units": row.total_units or 0,
            "available_units": row.available_units or 0,
            "issued_units": (row.total_units or 0) - (row.available_units or 0)
        })

    return {"categories": category_breakdown}

# Student views their own transaction history
@app.get("/my-transactions/", response_model=list[schemas.TransactionResponse])
def get_my_transactions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return db.query(models.AssetTransaction).filter(
        models.AssetTransaction.user_id == current_user.id
    ).all()

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# main.py
from fastapi import FastAPI
from database import engine, SessionLocal
import models
from lifecycle import run_account_lifecycle_check

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Laboratory Asset Management API")

@app.on_event("startup")
def startup_event():
    db = SessionLocal()
    try:
        run_account_lifecycle_check(db)
    finally:
        db.close()