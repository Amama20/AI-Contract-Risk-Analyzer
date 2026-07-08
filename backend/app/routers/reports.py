"""
Report Generation router: exports AI Risk Assessment reports as PDF or DOCX.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.security import get_current_user
from app.services import report_generator
from app.routers.documents import _get_owned_document

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/{document_id}/pdf")
def download_pdf_report(document_id: str, current_user: models.User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    doc = _get_owned_document(document_id, current_user, db)
    if not doc.analysis:
        raise HTTPException(status_code=400, detail="Document has not been analyzed yet.")
    findings = db.query(models.RiskFinding).filter(models.RiskFinding.document_id == doc.id).all()
    path = report_generator.generate_pdf_report(doc, doc.analysis, findings)
    return FileResponse(path, media_type="application/pdf",
                         filename=f"{doc.filename.rsplit('.', 1)[0]}_risk_report.pdf")


@router.get("/{document_id}/docx")
def download_docx_report(document_id: str, current_user: models.User = Depends(get_current_user),
                          db: Session = Depends(get_db)):
    doc = _get_owned_document(document_id, current_user, db)
    if not doc.analysis:
        raise HTTPException(status_code=400, detail="Document has not been analyzed yet.")
    findings = db.query(models.RiskFinding).filter(models.RiskFinding.document_id == doc.id).all()
    path = report_generator.generate_docx_report(doc, doc.analysis, findings)
    return FileResponse(
        path, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=f"{doc.filename.rsplit('.', 1)[0]}_risk_report.docx",
    )
