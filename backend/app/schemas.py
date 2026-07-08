"""
Pydantic request/response schemas.
"""
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------
class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str = Field(min_length=6)
    organization: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    organization: Optional[str] = None
    password: Optional[str] = Field(default=None, min_length=6)


class UserOut(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    role: str
    organization: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Documents ----------
class DocumentOut(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size: int
    status: str
    uploaded_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ---------- Risk findings ----------
class RiskFindingOut(BaseModel):
    id: str
    category: str
    title: str
    description: str
    severity: str
    confidence: float
    evidence_text: Optional[str] = None
    explanation: Optional[str] = None

    class Config:
        from_attributes = True


# ---------- Analysis ----------
class AnalysisOut(BaseModel):
    id: str
    contract_type: Optional[str]
    parties: Optional[List[str]]
    effective_date: Optional[str]
    expiry_date: Optional[str]
    payment_terms: Optional[str]
    renewal_clause: Optional[str]
    confidentiality_clause: Optional[str]
    termination_clause: Optional[str]
    responsibilities: Optional[str]
    executive_summary: Optional[str]
    key_obligations: Optional[List[str]]
    important_dates: Optional[List[str]]
    important_clauses: Optional[List[str]]
    recommended_actions: Optional[List[str]]
    overall_risk_score: float
    llm_provider_used: Optional[str]

    class Config:
        from_attributes = True


class FullAnalysisResponse(BaseModel):
    document: DocumentOut
    analysis: Optional[AnalysisOut]
    risk_findings: List[RiskFindingOut] = []


# ---------- Search ----------
class SearchQuery(BaseModel):
    query: str
    document_id: Optional[str] = None
    top_k: int = 5


class SearchResultItem(BaseModel):
    document_id: str
    filename: str
    snippet: str
    score: float


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResultItem]


# ---------- Dashboard ----------
class DashboardStats(BaseModel):
    total_documents: int
    average_risk_score: float
    high_risk_documents: int
    frequently_detected_risks: List[dict]
    processing_history: List[dict]


# ---------- Admin ----------
class AdminStats(BaseModel):
    total_users: int
    total_documents: int
    total_analyses: int
    active_users_last_7_days: int
    ai_calls_total: int


class SystemLogOut(BaseModel):
    id: str
    user_id: Optional[str]
    action: str
    detail: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
