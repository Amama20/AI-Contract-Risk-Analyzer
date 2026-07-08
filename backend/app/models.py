"""
Database models: User, Document, Analysis, RiskFinding, SearchLog, AuditLog.
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Integer, Float, Text, DateTime, ForeignKey, Enum, Boolean, JSON
)
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    is_active = Column(Boolean, default=True)
    organization = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    documents = relationship("Document", back_populates="owner", cascade="all, delete-orphan")


class DocumentStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    ANALYZED = "analyzed"
    FAILED = "failed"


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=gen_uuid)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    stored_path = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    file_size = Column(Integer, default=0)
    status = Column(Enum(DocumentStatus), default=DocumentStatus.UPLOADED)
    raw_text = Column(Text, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)

    owner = relationship("User", back_populates="documents")
    analysis = relationship("Analysis", back_populates="document", uselist=False,
                             cascade="all, delete-orphan")
    risk_findings = relationship("RiskFinding", back_populates="document",
                                  cascade="all, delete-orphan")


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(String, primary_key=True, default=gen_uuid)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)

    contract_type = Column(String, nullable=True)
    parties = Column(JSON, nullable=True)          # list[str]
    effective_date = Column(String, nullable=True)
    expiry_date = Column(String, nullable=True)
    payment_terms = Column(Text, nullable=True)
    renewal_clause = Column(Text, nullable=True)
    confidentiality_clause = Column(Text, nullable=True)
    termination_clause = Column(Text, nullable=True)
    responsibilities = Column(Text, nullable=True)

    executive_summary = Column(Text, nullable=True)
    key_obligations = Column(JSON, nullable=True)   # list[str]
    important_dates = Column(JSON, nullable=True)   # list[str]
    important_clauses = Column(JSON, nullable=True) # list[str]
    recommended_actions = Column(JSON, nullable=True)  # list[str]

    overall_risk_score = Column(Float, default=0.0)   # 0-100
    llm_provider_used = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="analysis")


class RiskSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskFinding(Base):
    __tablename__ = "risk_findings"

    id = Column(String, primary_key=True, default=gen_uuid)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)

    category = Column(String, nullable=False)        # e.g. "Missing Clause"
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(Enum(RiskSeverity), default=RiskSeverity.MEDIUM)
    confidence = Column(Float, default=0.5)           # 0-1
    evidence_text = Column(Text, nullable=True)
    explanation = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="risk_findings")


class SearchLog(Base):
    __tablename__ = "search_logs"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    document_id = Column(String, ForeignKey("documents.id"), nullable=True)
    query = Column(String, nullable=False)
    results_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True)
    action = Column(String, nullable=False)
    detail = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
