"""Professional Streamlit frontend for the AI Contract Risk Analyzer."""
import os
import sys
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.append(os.path.dirname(__file__))
from utils import api_client as api  # noqa: E402

st.set_page_config(page_title="Contract Risk Analyzer", page_icon="⚖️", layout="wide")

CSS_PATH = os.path.join(os.path.dirname(__file__), "style.css")
if os.path.exists(CSS_PATH):
    with open(CSS_PATH, encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def _init_state():
    defaults = {"token": None, "user": None, "page": "Login", "selected_document_id": None}
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


_init_state()


def header():
    st.markdown(
        """
        <div class="brand-header">
            <div class="mark">§</div>
            <div class="titles">
                <h1>AI-Powered Contract & Legal Document Risk Analyzer</h1>
                <p>Upload contracts, detect risks, search clauses, and export legal intelligence reports.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def card_open():
    st.markdown('<div class="card">', unsafe_allow_html=True)


def card_close():
    st.markdown('</div>', unsafe_allow_html=True)


def severity_badge(sev: str) -> str:
    return f'<span class="badge badge-{(sev or "medium").lower()}">{(sev or "medium").upper()}</span>'


def logout():
    for key in list(st.session_state.keys()):
        del st.session_state[key]

    st.rerun()
    
def require_doc_selection():
    docs = api.list_documents(st.session_state.token)

    analyzed_docs = [
        d for d in docs
        if d.get("status") == "analyzed"
    ]

    if not analyzed_docs:
        st.info("Upload and analyze a document first.")
        return None, []

    options = {
        f"{d['filename']} · {d['status']}": d["id"]
        for d in analyzed_docs
    }

    document_ids = list(options.values())

    # Fix stale session document id
    if (
        st.session_state.selected_document_id
        and st.session_state.selected_document_id in document_ids
    ):
        current = st.session_state.selected_document_id
    else:
        current = document_ids[0]
        st.session_state.selected_document_id = current

    labels = list(options.keys())

    default_index = document_ids.index(current)

    selected_label = st.selectbox(
        "Select analyzed document",
        labels,
        index=default_index
    )

    st.session_state.selected_document_id = options[selected_label]

    return st.session_state.selected_document_id, analyzed_docs

def page_login():
    header()
    left, right = st.columns([1, 1])
    with left:
        card_open()
        st.subheader("Sign in")
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Sign in", use_container_width=True):
            try:
                data = api.login(email, password)
                st.session_state.token = data["access_token"]
                st.session_state.user = data["user"]
                st.session_state.page = "Dashboard"
                st.rerun()
            except Exception as exc:
                st.error(f"Login failed: {exc}")
        card_close()

    with right:
        card_open()
        st.subheader("Create an account")
        full_name = st.text_input("Full name", key="reg_name")
        reg_email = st.text_input("Email", key="reg_email")
        organization = st.text_input("Organization (optional)", key="reg_org")
        reg_password = st.text_input("Password", type="password", key="reg_password")
        st.caption("The first registered account automatically becomes Admin.")
        if st.button("Create account", use_container_width=True):
            try:
                data = api.register(full_name, reg_email, reg_password, organization or None)
                st.session_state.token = data["access_token"]
                st.session_state.user = data["user"]
                st.session_state.page = "Dashboard"
                st.rerun()
            except Exception as exc:
                st.error(f"Registration failed: {exc}")
        card_close()


def page_dashboard():
    header()
    try:
        stats = api.get_dashboard(st.session_state.token)
    except Exception as exc:
        st.error(f"Unable to load dashboard: {exc}")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Documents", stats.get("total_documents", 0))
    c2.metric("Average Risk Score", stats.get("average_risk_score", 0))
    c3.metric("High-Risk Documents", stats.get("high_risk_documents", 0))
    c4.metric("AI Workflow", "Ready")

    left, right = st.columns([1, 1])
    with left:
        card_open()
        st.subheader("Frequently Detected Risks")
        risks = stats.get("frequently_detected_risks", [])
        if risks:
            risk_df = pd.DataFrame(risks)
            st.dataframe(risk_df, use_container_width=True, hide_index=True)
            if "severity" in risk_df.columns:
                fig = px.pie(risk_df, names="severity", title="Risk Severity Distribution")
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No risk findings yet. Upload and analyze a document to see insights.")
        card_close()
    with right:
        card_open()
        st.subheader("Processing History")
        history = stats.get("processing_history", [])
        if history:
            st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
        else:
            st.info("No processing history available yet.")
        card_close()


def page_upload():
    header()
    card_open()
    st.subheader("📤 Upload a legal document")
    st.write("Supported formats: PDF, DOCX, and TXT. The backend validates file type and size before processing.")
    uploaded = st.file_uploader("Choose a document", type=["pdf", "docx", "txt"])
    if uploaded is not None:
        st.caption(f"Selected: {uploaded.name} · {round(len(uploaded.getvalue()) / 1024, 1)} KB")
    if uploaded is not None and st.button("Upload & Run AI Analysis", use_container_width=True):
        try:
            with st.spinner("Uploading document..."):
                doc = api.upload_document(st.session_state.token, uploaded.name, uploaded.getvalue(), uploaded.type or "application/octet-stream")
            with st.spinner("Extracting clauses, detecting risks, and indexing semantic search..."):
                api.run_analysis(st.session_state.token, doc["id"])
            st.session_state.selected_document_id = doc["id"]
            st.session_state.page = "Analysis"
            st.success("Document analyzed successfully.")
            st.rerun()
        except Exception as exc:
            st.error(f"Upload or analysis failed: {exc}")
    card_close()


def page_documents():
    header()
    card_open()
    st.subheader("📁 Document History")
    try:
        docs = api.list_documents(st.session_state.token)
    except Exception as exc:
        st.error(f"Could not load documents: {exc}")
        card_close(); return
    if not docs:
        st.info("No documents uploaded yet.")
        card_close(); return
    st.dataframe(pd.DataFrame(docs), use_container_width=True, hide_index=True)
    selected = st.selectbox("Choose document action", [f"{d['filename']} · {d['id']}" for d in docs])
    doc_id = selected.rsplit(" · ", 1)[-1]
    col1, col2, col3 = st.columns(3)
    if col1.button("View Analysis", use_container_width=True):
        st.session_state.selected_document_id = doc_id
        st.session_state.page = "Analysis"
        st.rerun()
    if col2.button("Re-run Analysis", use_container_width=True):
        try:
            with st.spinner("Running AI analysis again..."):
                api.run_analysis(st.session_state.token, doc_id)
            st.success("Analysis updated.")
            st.rerun()
        except Exception as exc:
            st.error(f"Analysis failed: {exc}")
    if col3.button("Delete Document", use_container_width=True):
        try:
            api.delete_document(st.session_state.token, doc_id)
            st.success("Document deleted.")
            st.rerun()
        except Exception as exc:
            st.error(f"Delete failed: {exc}")
    card_close()


def render_list(title, values):
    st.markdown(f"**{title}**")
    if values:
        for item in values:
            st.write(f"• {item}")
    else:
        st.caption("Not detected")

def page_analysis():
    header()

    doc_id, _ = require_doc_selection()

    if not doc_id:
        return

    try:
        data = api.get_analysis(
            st.session_state.token,
            doc_id
        )

    except Exception as exc:
        st.error(f"Unable to load analysis: {exc}")
        return


    # Debug (remove later if not needed)
    with st.expander("Debug API Response"):
        st.json(data)


    doc = data.get("document") or {}
    analysis = data.get("analysis")

    findings = data.get("risk_findings") or []


    if not analysis:
        st.warning(
            "No analysis found for this document. Please run AI analysis again."
        )
        return


    st.subheader(
        f"📄 {doc.get('filename', 'Document Analysis')}"
    )


    score = analysis.get(
        "overall_risk_score",
        0
    )


    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Overall Risk Score",
        score
    )

    c2.metric(
        "Contract Type",
        analysis.get(
            "contract_type"
        ) or "Unknown"
    )

    c3.metric(
        "Risk Findings",
        len(findings)
    )


    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "📌 Summary",
            "📑 Clause Analysis",
            "⚠️ Risk Findings",
            "📄 Reports"
        ]
    )


    # ---------------- SUMMARY ----------------

    with tab1:

        card_open()

        st.subheader(
            "Executive Summary"
        )


        summary = analysis.get(
            "executive_summary"
        )


        if summary:
            st.write(summary)

        else:
            st.info(
                "No summary generated."
            )


        col_a, col_b = st.columns(2)


        with col_a:

            render_list(
                "Key Obligations",
                analysis.get(
                    "key_obligations"
                ) or []
            )


            render_list(
                "Important Dates",
                analysis.get(
                    "important_dates"
                ) or []
            )


        with col_b:

            render_list(
                "Important Clauses",
                analysis.get(
                    "important_clauses"
                ) or []
            )


            render_list(
                "Recommended Actions",
                analysis.get(
                    "recommended_actions"
                ) or []
            )


        card_close()



    # ---------------- CLAUSES ----------------

    with tab2:

        rows = [

            (
                "Parties",
                ", ".join(
                    analysis.get("parties") or []
                ) or "Not detected"
            ),

            (
                "Effective Date",
                analysis.get(
                    "effective_date"
                ) or "Not detected"
            ),

            (
                "Expiry Date",
                analysis.get(
                    "expiry_date"
                ) or "Not detected"
            ),

            (
                "Payment Terms",
                analysis.get(
                    "payment_terms"
                ) or "Not detected"
            ),

            (
                "Renewal Clause",
                analysis.get(
                    "renewal_clause"
                ) or "Not detected"
            ),

            (
                "Confidentiality Clause",
                analysis.get(
                    "confidentiality_clause"
                ) or "Not detected"
            ),

            (
                "Termination Clause",
                analysis.get(
                    "termination_clause"
                ) or "Not detected"
            ),

            (
                "Responsibilities",
                analysis.get(
                    "responsibilities"
                ) or "Not detected"
            ),

        ]


        st.dataframe(
            pd.DataFrame(
                rows,
                columns=[
                    "Field",
                    "Extracted Value"
                ]
            ),
            use_container_width=True,
            hide_index=True
        )



    # ---------------- RISKS ----------------

    with tab3:

        if not findings:

            st.success(
                "No major risks detected."
            )


        for f in findings:

            severity = (
                f.get("severity")
                or "medium"
            ).lower()


            st.markdown(

                f"""
                <div class="finding-card sev-{severity}">

                {severity_badge(severity)}

                <strong>
                {f.get('title','Risk')}
                </strong>

                <br>

                <span class="muted">
                {f.get('category','')}
                |
                Confidence:
                {round((f.get('confidence') or 0)*100)}%
                </span>


                <p>
                <b>Description:</b><br>
                {f.get('description','')}
                </p>


                <p>
                <b>Explanation:</b><br>
                {f.get('explanation') or ''}
                </p>


                <p>
                <b>Evidence:</b><br>
                {f.get('evidence_text') or 'Not available'}
                </p>


                </div>
                """,

                unsafe_allow_html=True
            )



    # ---------------- REPORTS ----------------

    with tab4:

        st.write(
            "Export complete AI risk assessment report."
        )


        col1, col2 = st.columns(2)


        with col1:

            if st.button(
                "Generate PDF Report",
                use_container_width=True
            ):

                try:

                    content = api.download_report(
                        st.session_state.token,
                        doc_id,
                        "pdf"
                    )


                    st.download_button(
                        "Download PDF",
                        content,
                        file_name=f"{doc.get('filename','document')}_risk_report.pdf",
                        mime="application/pdf"
                    )


                except Exception as exc:

                    st.error(
                        f"PDF report failed: {exc}"
                    )



        with col2:

            if st.button(
                "Generate DOCX Report",
                use_container_width=True
            ):

                try:

                    content = api.download_report(
                        st.session_state.token,
                        doc_id,
                        "docx"
                    )


                    st.download_button(
                        "Download DOCX",
                        content,
                        file_name=f"{doc.get('filename','document')}_risk_report.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    )


                except Exception as exc:

                    st.error(
                        f"DOCX report failed: {exc}"
                    )


def page_search():
    header()
    card_open()
    st.subheader("🔎 Semantic Search")
    doc_id, _ = require_doc_selection()
    if not doc_id:
        card_close(); return
    query = st.text_input("Ask a natural-language question", placeholder="Show payment terms / What are the termination conditions?")
    top_k = st.slider("Number of results", 1, 10, 5)
    if st.button("Search", use_container_width=True) and query.strip():
        try:
            results = api.semantic_search(st.session_state.token, query.strip(), doc_id, top_k)
            items = results.get("results", [])
            if not items:
                st.warning("No matching clauses found.")
            for item in items:
                st.markdown(f"**{item.get('filename')}** · relevance {item.get('score')}")
                st.write(item.get("snippet"))
                st.divider()
        except Exception as exc:
            st.error(f"Search failed: {exc}")
    card_close()


def page_profile():
    header()
    user = st.session_state.user or {}
    card_open()
    st.subheader("👤 Profile Management")
    full_name = st.text_input("Full name", value=user.get("full_name", ""))
    org = st.text_input("Organization", value=user.get("organization") or "")
    password = st.text_input("New password (optional)", type="password")
    if st.button("Update Profile", use_container_width=True):
        try:
            payload = {"full_name": full_name, "organization": org or None}
            if password:
                payload["password"] = password
            updated = api.update_profile(st.session_state.token, **payload)
            st.session_state.user = updated
            st.success("Profile updated.")
        except Exception as exc:
            st.error(f"Profile update failed: {exc}")
    card_close()


def page_admin():
    header()
    st.subheader("🛡️ Admin Panel")
    tab1, tab2, tab3, tab4 = st.tabs(["Stats", "Users", "Documents", "System Logs"])
    with tab1:
        try:
            st.json(api.admin_stats(st.session_state.token))
        except Exception as exc:
            st.error(exc)
    with tab2:
        try:
            users = api.admin_list_users(st.session_state.token)
            st.dataframe(pd.DataFrame(users), use_container_width=True, hide_index=True)
            target = st.selectbox("Select user", [f"{u['email']} · {u['id']}" for u in users]) if users else None
            if target:
                uid = target.rsplit(" · ", 1)[-1]
                c1, c2, c3 = st.columns(3)
                if c1.button("Toggle Active", use_container_width=True):
                    api.admin_toggle_user(st.session_state.token, uid); st.rerun()
                if c2.button("Make Admin", use_container_width=True):
                    api.admin_change_role(st.session_state.token, uid, "admin"); st.rerun()
                if c3.button("Make User", use_container_width=True):
                    api.admin_change_role(st.session_state.token, uid, "user"); st.rerun()
        except Exception as exc:
            st.error(exc)
    with tab3:
        try:
            st.dataframe(pd.DataFrame(api.admin_documents(st.session_state.token)), use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(exc)
    with tab4:
        try:
            st.dataframe(pd.DataFrame(api.admin_logs(st.session_state.token)), use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(exc)


if not st.session_state.token:
    page_login()
else:
    with st.sidebar:
        user = st.session_state.user
        st.markdown(f"### ⚖️ {user['full_name']}")
        st.caption(f"{user['email']} · role: {user['role']}")
        st.divider()
        pages = ["Dashboard", "Upload Document", "My Documents", "Analysis", "Semantic Search", "Profile"]
        if user.get("role") == "admin":
            pages.append("Admin Panel")
        current = st.session_state.page if st.session_state.page in pages else "Dashboard"
        st.session_state.page = st.radio("Navigate", pages, index=pages.index(current), label_visibility="collapsed")
        st.divider()
        if st.button("Log out", use_container_width=True):
            logout(); st.rerun()

    {
        "Dashboard": page_dashboard,
        "Upload Document": page_upload,
        "My Documents": page_documents,
        "Analysis": page_analysis,
        "Semantic Search": page_search,
        "Profile": page_profile,
        "Admin Panel": page_admin,
    }.get(st.session_state.page, page_dashboard)()
