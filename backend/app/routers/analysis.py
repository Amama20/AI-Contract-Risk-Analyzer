"""
AI Document Analysis router. Orchestrates the full pipeline:
extraction -> summarization -> risk detection -> vector indexing.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user
from app.services import document_processor, summarizer, risk_detector, vector_store
from app.routers.documents import _get_owned_document

router = APIRouter(prefix="/api/analysis", tags=["Analysis"])


@router.post("/{document_id}/run", response_model=schemas.FullAnalysisResponse)
def run_analysis(document_id: str, current_user: models.User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    doc = _get_owned_document(document_id, current_user, db)

    doc.status = models.DocumentStatus.PROCESSING
    db.commit()

    try:
        # 1. Document processing: extract text if not already cached.
        if not doc.raw_text:
            text = document_processor.extract_text(doc.stored_path, f".{doc.file_type}")
            doc.raw_text = text
        else:
            text = doc.raw_text

        # 2. Information extraction (LLM w/ prompt engineering, else rule-based fallback).
        fields, extraction_provider = summarizer.extract_fields(text)

        # 3. Summarization.
        summary, summary_provider = summarizer.generate_summary(text)

        # 4. Risk detection (explainable AI outputs).
        findings, risk_score, risk_provider = risk_detector.run_risk_detection(text)

        # 5. Vector indexing for semantic search / RAG.
        vector_store.index_document(doc.id, doc.filename, text)

        # Persist analysis (replace if re-running).
        if doc.analysis:
            db.delete(doc.analysis)
            db.commit()

        analysis = models.Analysis(
            document_id=doc.id,
            contract_type=fields.get("contract_type"),
            parties=fields.get("parties") or [],
            effective_date=fields.get("effective_date"),
            expiry_date=fields.get("expiry_date"),
            payment_terms=fields.get("payment_terms"),
            renewal_clause=fields.get("renewal_clause"),
            confidentiality_clause=fields.get("confidentiality_clause"),
            termination_clause=fields.get("termination_clause"),
            responsibilities=fields.get("responsibilities"),
            executive_summary=summary.get("executive_summary"),
            key_obligations=summary.get("key_obligations") or [],
            important_dates=summary.get("important_dates") or [],
            important_clauses=summary.get("important_clauses") or [],
            recommended_actions=summary.get("recommended_actions") or [],
            overall_risk_score=risk_score,
            llm_provider_used=f"extraction={extraction_provider}|summary={summary_provider}|risk={risk_provider}",
        )
        db.add(analysis)

        # Replace risk findings.
        db.query(models.RiskFinding).filter(models.RiskFinding.document_id == doc.id).delete()
        for f in findings:
            db.add(models.RiskFinding(
                document_id=doc.id,
                category=f.category,
                title=f.title,
                description=f.description,
                severity=f.severity,
                confidence=f.confidence,
                evidence_text=f.evidence_text,
                explanation=f.explanation,
            ))

        doc.status = models.DocumentStatus.ANALYZED
        doc.processed_at = datetime.utcnow()
        db.add(models.AuditLog(user_id=current_user.id, action="document_analyzed", detail=doc.filename))
        db.commit()
        db.refresh(doc)

    except Exception as e:  # noqa: BLE001
        doc.status = models.DocumentStatus.FAILED
        db.commit()
        raise HTTPException(status_code=500, detail=f"Analysis failed: {e}")

    findings_out = db.query(models.RiskFinding).filter(models.RiskFinding.document_id == doc.id).all()
    return schemas.FullAnalysisResponse(document=doc, analysis=doc.analysis, risk_findings=findings_out)


@router.get("/{document_id}", response_model=schemas.FullAnalysisResponse)
def get_analysis(document_id: str, current_user: models.User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    doc = _get_owned_document(document_id, current_user, db)
    findings = db.query(models.RiskFinding).filter(models.RiskFinding.document_id == doc.id).all()
    return schemas.FullAnalysisResponse(document=doc, analysis=doc.analysis, risk_findings=findings)
