"""
Document Upload & Management router.
"""
import os
from typing import List

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user
from app.services import document_processor, vector_store

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", response_model=schemas.DocumentOut, status_code=201)
def upload_document(
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = file.file.read()
    ext = document_processor.validate_upload(file, content)
    stored_path = document_processor.save_upload(file, content, ext)

    doc = models.Document(
        owner_id=current_user.id,
        filename=file.filename,
        stored_path=stored_path,
        file_type=ext.replace(".", ""),
        file_size=len(content),
        status=models.DocumentStatus.UPLOADED,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    log = models.AuditLog(user_id=current_user.id, action="document_upload", detail=file.filename)
    db.add(log)
    db.commit()

    return doc


@router.get("", response_model=List[schemas.DocumentOut])
def list_documents(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(models.Document)
    if current_user.role != models.UserRole.ADMIN:
        query = query.filter(models.Document.owner_id == current_user.id)
    return query.order_by(models.Document.uploaded_at.desc()).all()


def _get_owned_document(document_id: str, current_user: models.User, db: Session) -> models.Document:
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if current_user.role != models.UserRole.ADMIN and doc.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="You do not have access to this document.")
    return doc


@router.get("/{document_id}", response_model=schemas.DocumentOut)
def get_document(document_id: str, current_user: models.User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    return _get_owned_document(document_id, current_user, db)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str, current_user: models.User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    doc = _get_owned_document(document_id, current_user, db)
    try:
        if os.path.exists(doc.stored_path):
            os.remove(doc.stored_path)
    except OSError:
        pass
    vector_store.delete_document(doc.id)
    db.delete(doc)
    db.commit()
    return None
