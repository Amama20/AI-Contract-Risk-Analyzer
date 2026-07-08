"""
AI Insights Dashboard router.
"""
from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("", response_model=schemas.DashboardStats)
def get_dashboard(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc_query = db.query(models.Document)
    if current_user.role != models.UserRole.ADMIN:
        doc_query = doc_query.filter(models.Document.owner_id == current_user.id)
    documents = doc_query.all()
    doc_ids = [d.id for d in documents]

    analyses = db.query(models.Analysis).filter(models.Analysis.document_id.in_(doc_ids)).all() if doc_ids else []
    avg_score = round(sum(a.overall_risk_score for a in analyses) / len(analyses), 1) if analyses else 0.0
    high_risk_count = sum(1 for a in analyses if a.overall_risk_score >= 60)

    findings = db.query(models.RiskFinding).filter(
        models.RiskFinding.document_id.in_(doc_ids)).all() if doc_ids else []
    category_counts = Counter(f.category for f in findings)
    frequent = [{"category": c, "count": n} for c, n in category_counts.most_common(8)]

    history = [
        {
            "filename": d.filename,
            "status": d.status.value if hasattr(d.status, "value") else d.status,
            "uploaded_at": d.uploaded_at.isoformat() if d.uploaded_at else None,
            "processed_at": d.processed_at.isoformat() if d.processed_at else None,
        }
        for d in sorted(documents, key=lambda x: x.uploaded_at, reverse=True)[:15]
    ]

    return schemas.DashboardStats(
        total_documents=len(documents),
        average_risk_score=avg_score,
        high_risk_documents=high_risk_count,
        frequently_detected_risks=frequent,
        processing_history=history,
    )
