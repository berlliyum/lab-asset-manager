# lifecycle.py
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import models

def run_account_lifecycle_check(db: Session):
    """
    Evaluates student accounts past 120 days post-graduation.
    If unreturned items exist, marks status as DUES_HOLD.
    If all items are returned, deactivates login access without deleting transaction records.
    """
    grace_cutoff = datetime.utcnow() - timedelta(days=120)
    
    # Target students past their 4-month post-graduation window
    candidates = db.query(models.User).filter(
        models.User.role == "student",
        models.User.account_status.in_(["ACTIVE", "GRACE_PERIOD"]),
        models.User.graduation_date <= grace_cutoff
    ).all()

    for student in candidates:
        # Query active/unreturned loans
        active_loans = db.query(models.Transaction).filter(
            models.Transaction.user_id == student.id,
            models.Transaction.status.in_(["PENDING", "APPROVED", "ISSUED"])
        ).count()

        if active_loans > 0:
            student.account_status = "DUES_HOLD"
        else:
            student.account_status = "DEACTIVATED"
            student.hashed_password = "ACCOUNT_DEACTIVATED"
            
    db.commit()