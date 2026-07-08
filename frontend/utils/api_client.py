"""
REST client used by the Streamlit frontend.
Supports in-memory Streamlit uploads and normal backend calls.
"""
import os
from typing import Optional
import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


class APIError(Exception):
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


def _headers(token: Optional[str] = None):
    return {"Authorization": f"Bearer {token}"} if token else {}


def _handle(resp):
    if resp.status_code >= 400:
        try:
            payload = resp.json()
            detail = payload.get("detail") or payload.get("message") or resp.text
        except Exception:
            detail = resp.text
        raise APIError(detail, resp.status_code)
    ctype = resp.headers.get("content-type", "")
    if resp.content and ctype.startswith("application/json"):
        return resp.json()
    return resp


def register(full_name, email, password, organization=None):
    resp = requests.post(f"{API_BASE_URL}/api/auth/register", json={
        "full_name": full_name,
        "email": email,
        "password": password,
        "organization": organization,
    }, timeout=30)
    return _handle(resp)


def login(email, password):
    resp = requests.post(f"{API_BASE_URL}/api/auth/login", json={
        "email": email,
        "password": password,
    }, timeout=30)
    return _handle(resp)


def get_me(token):
    return _handle(requests.get(f"{API_BASE_URL}/api/auth/me", headers=_headers(token), timeout=30))


def update_profile(token, **kwargs):
    return _handle(requests.put(f"{API_BASE_URL}/api/auth/me", headers=_headers(token), json=kwargs, timeout=30))


def upload_document(token, filename, content_bytes, content_type="application/octet-stream"):
    files = {"file": (filename, content_bytes, content_type)}
    resp = requests.post(f"{API_BASE_URL}/api/documents/upload", headers=_headers(token), files=files, timeout=120)
    return _handle(resp)


def upload_document_from_path(token, file_path):
    file_name = os.path.basename(file_path)
    content_type = "application/octet-stream"
    if file_name.lower().endswith(".pdf"):
        content_type = "application/pdf"
    elif file_name.lower().endswith(".docx"):
        content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif file_name.lower().endswith(".txt"):
        content_type = "text/plain"
    with open(file_path, "rb") as f:
        return upload_document(token, file_name, f.read(), content_type)


def list_documents(token):
    return _handle(requests.get(f"{API_BASE_URL}/api/documents", headers=_headers(token), timeout=30))


def delete_document(token, document_id):
    resp = requests.delete(f"{API_BASE_URL}/api/documents/{document_id}", headers=_headers(token), timeout=30)
    if resp.status_code >= 400:
        _handle(resp)
    return True


def run_analysis(token, document_id):
    resp = requests.post(f"{API_BASE_URL}/api/analysis/{document_id}/run", headers=_headers(token), timeout=240)
    return _handle(resp)


def get_analysis(token, document_id):
    return _handle(requests.get(f"{API_BASE_URL}/api/analysis/{document_id}", headers=_headers(token), timeout=30))


def semantic_search(token, query, document_id=None, top_k=5):
    resp = requests.post(f"{API_BASE_URL}/api/search", headers=_headers(token), json={
        "query": query,
        "document_id": document_id,
        "top_k": top_k,
    }, timeout=60)
    return _handle(resp)


def get_dashboard(token):
    return _handle(requests.get(f"{API_BASE_URL}/api/dashboard", headers=_headers(token), timeout=30))


def download_report(token, document_id, fmt):
    resp = requests.get(f"{API_BASE_URL}/api/reports/{document_id}/{fmt}", headers=_headers(token), timeout=120)
    if resp.status_code >= 400:
        _handle(resp)
    return resp.content


def admin_list_users(token):
    return _handle(requests.get(f"{API_BASE_URL}/api/admin/users", headers=_headers(token), timeout=30))


def admin_toggle_user(token, user_id):
    return _handle(requests.put(f"{API_BASE_URL}/api/admin/users/{user_id}/toggle-active", headers=_headers(token), timeout=30))


def admin_change_role(token, user_id, role):
    return _handle(requests.put(f"{API_BASE_URL}/api/admin/users/{user_id}/role", headers=_headers(token), params={"role": role}, timeout=30))


def admin_stats(token):
    return _handle(requests.get(f"{API_BASE_URL}/api/admin/stats", headers=_headers(token), timeout=30))


def admin_documents(token):
    return _handle(requests.get(f"{API_BASE_URL}/api/admin/documents", headers=_headers(token), timeout=30))


def admin_logs(token):
    return _handle(requests.get(f"{API_BASE_URL}/api/admin/logs", headers=_headers(token), timeout=30))
