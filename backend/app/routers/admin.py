"""
Admin Panel router: user management, processing statistics, AI usage monitoring,
document management, and system logs. All endpoints require the ADMIN role.
"""
from datetime import datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import require_admin

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/users", response_model=List[schemas.UserOut])
def list_users(admin: models.User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(models.User).order_by(models.User.created_at.desc()).all()


@router.put("/users/{user_id}/toggle-active", response_model=schemas.UserOut)
def toggle_user_active(user_id: str, admin: models.User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    return user


@router.put("/users/{user_id}/role", response_model=schemas.UserOut)
def change_user_role(user_id: str, role: str, admin: models.User = Depends(require_admin),
                      db: Session = Depends(get_db)):
    if role not in (models.UserRole.ADMIN.value, models.UserRole.USER.value):
        raise HTTPException(status_code=400, detail="Invalid role.")
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.role = models.UserRole(role)
    db.commit()
    db.refresh(user)
    return user


@router.get("/stats", response_model=schemas.AdminStats)
def admin_stats(admin: models.User = Depends(require_admin), db: Session = Depends(get_db)):
    total_users = db.query(models.User).count()
    total_documents = db.query(models.Document).count()
    total_analyses = db.query(models.Analysis).count()
    week_ago = datetime.utcnow() - timedelta(days=7)
    active_users = db.query(models.AuditLog.user_id).filter(
        models.AuditLog.created_at >= week_ago).distinct().count()
    ai_calls_total = total_analyses * 2  # extraction + summary calls (approx.)

    return schemas.AdminStats(
        total_users=total_users,
        total_documents=total_documents,
        total_analyses=total_analyses,
        active_users_last_7_days=active_users,
        ai_calls_total=ai_calls_total,
    )


@router.get("/documents", response_model=List[schemas.DocumentOut])
def all_documents(admin: models.User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(models.Document).order_by(models.Document.uploaded_at.desc()).all()


@router.get("/logs", response_model=List[schemas.SystemLogOut])
def system_logs(admin: models.User = Depends(require_admin), db: Session = Depends(get_db), limit: int = 100):
    return db.query(models.AuditLog).order_by(models.AuditLog.created_at.desc()).limit(limit).all()
