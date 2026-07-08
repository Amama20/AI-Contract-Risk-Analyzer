"""
Semantic Search router.
Uses ChromaDB/sentence-transformers when available and falls back to a safe
keyword-overlap search over stored document text so the feature still works in
minimal/offline installs.
"""
import re
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user
from app.services import vector_store
from app.services.document_processor import chunk_text

router = APIRouter(prefix="/api/search", tags=["Semantic Search"])


def _owned_document_ids(db: Session, current_user: models.User) -> set[str]:
    query = db.query(models.Document.id)
    if current_user.role != models.UserRole.ADMIN:
        query = query.filter(models.Document.owner_id == current_user.id)
    return {row[0] for row in query.all()}


def _keyword_fallback(db: Session, query: str, doc_ids: set[str], document_id: str | None, top_k: int) -> List[dict]:
    terms = [t for t in re.findall(r"[a-zA-Z0-9]+", query.lower()) if len(t) > 2]
    if not terms:
        return []

    docs_query = db.query(models.Document).filter(models.Document.id.in_(doc_ids))
    if document_id:
        docs_query = docs_query.filter(models.Document.id == document_id)

    scored = []
    for doc in docs_query.all():
        text = doc.raw_text or ""
        for chunk in chunk_text(text, chunk_size=900, overlap=120):
            lower = chunk.lower()
            matches = sum(1 for term in terms if term in lower)
            phrase_bonus = 2 if query.lower() in lower else 0
            if matches or phrase_bonus:
                score = min(1.0, (matches + phrase_bonus) / max(len(terms), 1))
                scored.append({
                    "document_id": doc.id,
                    "filename": doc.filename,
                    "snippet": chunk[:500],
                    "score": round(score, 3),
                })
    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]


@router.post("", response_model=schemas.SearchResponse)
def semantic_search(payload: schemas.SearchQuery, current_user: models.User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    doc_ids = _owned_document_ids(db, current_user)
    if payload.document_id and payload.document_id not in doc_ids:
        return schemas.SearchResponse(query=payload.query, results=[])

    raw_results = vector_store.semantic_search(payload.query, payload.document_id, payload.top_k)
    raw_results = [r for r in raw_results if r.get("document_id") in doc_ids]

    if not raw_results:
        raw_results = _keyword_fallback(db, payload.query, doc_ids, payload.document_id, payload.top_k)

    db.add(models.SearchLog(
        user_id=current_user.id,
        document_id=payload.document_id,
        query=payload.query,
        results_count=len(raw_results),
    ))
    db.commit()

    return schemas.SearchResponse(
        query=payload.query,
        results=[schemas.SearchResultItem(**r) for r in raw_results],
    )
