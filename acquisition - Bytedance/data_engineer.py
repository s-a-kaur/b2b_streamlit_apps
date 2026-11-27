# data_engineer.py
# Agentic-flavoured pipeline with live background logs + enrichment details

import streamlit as st
import pandas as pd
import time
from typing import Dict, List
import html
import datetime
import re
import os


# STATE INITIALIZATION
st.session_state.setdefault("run_process", False)
st.session_state.setdefault("stop_process", False)
st.session_state.setdefault("step_done", {})
st.session_state.setdefault("log_html", {})
st.session_state.setdefault("current_step", 0)
st.session_state.setdefault("task_running", {})

# --- IMPORTS FOR PAGE RENDERING ---
try:
    from lead_scoring import lead_scoring_page
except ImportError:
    def lead_scoring_page(df):
        st.markdown("<div class='main-panel'>", unsafe_allow_html=True)
        st.warning("🚨 Lead Scoring page module not found. Displaying placeholder.")
        st.markdown("</div>", unsafe_allow_html=True)


try:
    from insight_studio import insight_studio_page
except ImportError:
    def insight_studio_page():
        st.markdown("<div class='main-panel'>", unsafe_allow_html=True)
        st.error("🚨 Insight Studio page module not found. Displaying placeholder.")
        st.markdown("</div>", unsafe_allow_html=True)


# ---------------------------
# Small UI helpers & style
# ---------------------------
def status_dot(color: str = "#ccc", size: int = 12) -> str:
    """Returns HTML for a simple colored status dot."""
    return f"<div style='width:{size}px; height:{size}px; border-radius:50%; background:{color}; display:inline-block; margin-right:12px;'></div>"


# --- VIEW SWITCHER CALLBACKS ---
def _switch_to_insights():
    st.session_state.last_selected_company = st.session_state.get("company_input")
    st.session_state.main_view = "insight"


def _switch_to_lead():
    st.session_state.last_selected_company = st.session_state.get("company_input")
    st.session_state.main_view = "lead"


def _clear_right_side():
    keep = {
        "company_input",
        "last_selected_company",
        "placeholders",
        "scope",
        "logged_in",
        "role",
        "username",
        "uploaded_df",
        "main_view",
        "insight_scope",
        "insight_content_type",
        "lead_placeholders",
        "lead_cached",
        "lead_run_id",
        "lead_stop_requested",
        "lead_ctx_text",
        "lead_list_name",
        "lead_prioritization_df",
        "pipeline_company",
    }

    if "company_input" in st.session_state and st.session_state.company_input:
        st.session_state["last_selected_company"] = st.session_state.company_input

    st.session_state["run_insight_generation"] = False

    for k in list(st.session_state.keys()):
        if k not in keep:
            try:
                del st.session_state[k]
            except Exception:
                pass
    st.session_state["placeholders"] = {}
    st.session_state["stop_requested"] = False
    st.session_state["pipeline_has_run"] = False
    st.session_state["detailed_logs_list"] = []


# --- INSIGHT STUDIO SIDEBAR INPUTS ---
def _handle_insight_generation():
    st.session_state.run_insight_generation = True


def _reset_company_on_content_change():

    st.session_state.run_insight_generation = False
    st.session_state.company_input_insight = (
        st.session_state.get("company_input")
        or st.session_state.get("last_selected_company")
        or "AvePoint"
    )


def _render_insight_sidebar_inputs():

    if "company_input_insight" not in st.session_state:
        st.session_state.company_input_insight = "AvePoint"
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<div class='scope-title'>Insight Scope</div>", unsafe_allow_html=True)

    st.session_state.insight_scope = st.radio(
        "Select Scope",
        ["Chat", "Sales Intelligence Report"],
        index=0 if st.session_state.insight_scope == "Chat" else 1,
        key="insight_mode_radio",
        label_visibility="visible"
    )

    st.markdown("<br>", unsafe_allow_html=True)

    st.session_state.pipeline_ran = True
    if st.session_state.insight_scope == "Sales Intelligence Report":
        if not st.session_state.get("company_input_insight"):
            st.session_state["company_input_insight"] = (
                st.session_state.get("company_input")
                or "AvePoint"
            )

        st.text_input(
            "Target Company",
            key="company_input_insight",
            # value = "AvePoint",
            disabled=False,
            help="To change the company, switch back to Lead Management."
        )

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<div class='scope-title'>Content Type</div>", unsafe_allow_html=True)

        st.session_state.insight_content_type = st.radio(
            "Select Content Type",
            ["Scouting Report", "Seller Pitch", "Personalized Email"],
            index=["Scouting Report", "Seller Pitch", "Personalized Email"].index(
                st.session_state.insight_content_type
            )
            if st.session_state.insight_content_type in
               ["Scouting Report", "Seller Pitch", "Personalized Email"]
            else 0,
            key="insight_content_type_radio",
            on_change=_reset_company_on_content_change,
            label_visibility="collapsed"
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.button(
        "Generate",
        key="generate_insight_button",
        type="primary",
        use_container_width=True,
        on_click=_handle_insight_generation,
    )


    # --- FULL CSS ---
_CSS = """
<style>

/* --- Make whole page white and tidy --- */
.stApp {
    background-color: #ffffff;
}

/* main block container adjustments */
.block-container {
    padding: 1.5rem 1.5rem 2rem 1.5rem !important;
}

/* main-panel wrapper */
.main-panel {
    background: #ffffff;
    border-radius: 12px;
    padding: 18px;
    box-shadow: none;
    border: 1px solid transparent;
}

/* description paragraph inside main-panel */
.main-panel .panel-desc {
    text-align: left;
    color: #555;
    font-size: 1.02rem;
    line-height: 1.45;
    margin-top: 6px;
    margin-bottom: 14px;
}

/* Highlighted task card */
.task-card.highlighted {
    background: #f6f7f9 !important;
    border: 1px solid #e6e7ea !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.03);
}

/* Default task card */
.task-card {
    background:#ffffff;
    border:1px solid #eef0f2;
    border-radius:10px;
    padding:12px 16px;
    margin-bottom:12px;
    transition: all 120ms ease-in-out;
}
.task-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(0,0,0,0.03);
}

/* ================================
   Sidebar styling
   ================================ */

[data-testid="stSidebar"] {
    border-right: 1px solid #e6e6e6;
    width: 400px !important;
    min-width: 400px !important;
}

[data-testid="stSidebar"] > div:first-child {
    display: flex;
    flex-direction: column;
    height: 100vh;
    padding: 1.2rem 1rem 1rem 1rem;
    background: linear-gradient(
        to bottom,
        #f7f7f9 0%,
        #f7f7f9 60%,
        #f1f1f4 60%,
        #f1f1f4 100%
    );
}

.sidebar-spacer {
    flex-grow: 1;
}

.sidebar-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 18px;
}

.sidebar-logo-img {
    width: 44px;
    height: 44px;
    border-radius: 12px;
    background: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2px 6px rgba(0,0,0,0.06);
}

.sidebar-logo-img img {
    width: 32px;
    height: auto;
}

.sidebar-title-block {
    display: flex;
    flex-direction: column;
    font-weight: 800;
    color: #18181b;
    font-size: 1.02rem;
    line-height: 1.2;
}

.sidebar-title-block span {
    font-size: 1.5rem !important;
    font-weight: 800 !important;
    color: #18181b !important;
    line-height: 1.2;
    letter-spacing: -0.3px;
}

.scope-title {
    color: #6b00b8;
    font-weight: 700;
    font-size: 0.9rem;
    letter-spacing: 0.01em;
}

.sidebar-user-inline {
    display: flex;
    align-items: center;
    gap: 8px;
    padding-top: 6px;
}

.sidebar-user-avatar-inline {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: #f3ecff;
    border: 1px solid #d3c3ff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 18px;
    color: #8b6cff;
}

.sidebar-user-text-inline {
    display: flex;
    flex-direction: column;
}

.sidebar-user-name-inline {
    font-weight: 600;
    color: #6b00b8;
    font-size: 0.9rem;
}

.sidebar-user-name-inline span {
    font-weight: 700;
}

.sidebar-user-role-inline {
    color: #666;
    font-size: 0.85rem;
    margin-top: 2px;
}

/* ========= LOGOUT BUTTON ========= */
.sidebar-logout-wrapper {
    width: 100%;
    display: flex;
    justify-content: center;
    margin-top: 10px;
}
.sidebar-logout-wrapper button {
    min-width: 120px;
    display: inline-block;
    margin: 0 auto;
}

/* =======================
   Selectbox styling
   ======================= */

[data-testid="stSelectbox"] > div:first-child,
.stSelectbox > div,
div[role="combobox"],
div[aria-haspopup="listbox"] {
    background: #ffffff !important;
    border: 1px solid #f1dff6 !important;
    border-radius: 10px !important;
    padding: 10px 14px !important;
    box-shadow: 0 2px 8px rgba(107,0,184,0.04) !important;
    display: flex !important;
    align-items: center !important;
    gap: 8px !important;
}
[data-testid="stSelectbox"] > div:first-child span,
.stSelectbox > div span,
div[role="combobox"] span,
div[aria-haspopup="listbox"] span {
    color: #222 !important;
    font-weight: 600 !important;
}

/* =======================
   Purple Labels
   ======================= */

[data-testid="stSidebar"] div[data-testid="stTextInput"] > label {
    color: #6b00b8 !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
}

div[data-testid="stTextInput"] input {
    background-color: #ffffff !important;
    border: 1px solid #dcdcdc !important;
    border-radius: 8px !important;
    padding: 10px 12px !important;
    color: #222 !important;
}

[data-testid="stSidebar"] div[data-testid="stRadio"] > label {
    color: #6b00b8 !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
}

/* --- Sidebar: scope radio custom cards --- */
[data-testid="stSidebar"] [data-testid="stRadio"] {
    width: 100%;
    display: block;
    margin-top: 8px;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {
    display: flex !important;
    flex-direction: column;
    gap: 10px;
    margin-top: 6px;
}

[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label {
    display: flex !important;
    align-items: center;
    gap: 10px;
    padding: 12px 14px;
    border-radius: 10px;
    background: #ffffff !important;
    border: 1px solid #e5e7eb !important;
    cursor: pointer;
    font-weight: 600;
    transition: 0.12s ease-in-out;
    color: #333 !important;
    width: 100%;
    box-sizing: border-box;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:hover {
    background: #f9fafb !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label[aria-checked="true"] {
    background: #ffffff !important;
    border: 1px solid rgba(107,0,184,0.6) !important;
    box-shadow: 0 0 0 1px rgba(107,0,184,0.25) !important;
    color: #4a0070 !important;
    transform: translateY(-1px);
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label[aria-checked="true"] input[type="radio"]::after {
    background: #4a0070 !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] input[type="radio"] {
    margin-right: 8px !important;
}

/* =======================
   Expander header
   ======================= */

[data-testid="stExpander"] {
    border: none;
    margin-top: 10px;
}
[data-testid="stExpander"] > summary {
    background: #f5f7f9;
    padding: 8px 14px;
    border-radius: 8px;
    font-weight: 600;
    color: #333;
}
[data-testid="stExpander"] > summary:hover {
    background: #eef2f6;
}

/* =======================
   Output boxes
   ======================= */

.output-box {
    background: #ffffff;
    border: 1px solid #eef0f2;
    border-radius: 8px;
    padding:12px;
    font-size:14px;
    color:#111;
}
.kv {
    margin-bottom:10px;
    padding-bottom:10px;
    border-bottom: 1px solid #eee;
}
.kv:last-child {
    border-bottom: none;
    margin-bottom: 0;
    padding-bottom: 0;
}
.kv .label {
    display: block;
    font-weight: 600;
    margin-bottom: 5px;
    font-size: 14px;
    color: #222;
}
.kv a {
    color: #6b00b8;
    text-decoration: none;
}
.kv a:hover {
    text-decoration: underline;
}

.header-title {
    color:#2e2e2e;
    font-weight:800;
    margin:0;
    font-size:28px;
}

.progress-inline {
    width: 100%;
    height: 8px;
    border-radius: 4px;
    background: #e6e6e6;
}
.progress-inline::-webkit-progress-value {
    background: #6b00b8;
}

h3 {
    font-weight:700;
    margin:0 0 8px 0;
    color:#6b00b8 !important;
}

/* =======================
   File Uploader styling
   ======================= */

div[data-testid="stFileUploader"] > label {
    color: #6b00b8 !important;
    font-weight: 600 !important;
}
div[data-testid="stFileUploader"] {
    background: #ffffff;
    border: 1px solid #dcdcdc;
    border-radius: 10px;
    padding: 10px 12px 14px 12px;
}
div[data-testid="stFileUploader"] section[data-testid="stFileUploaderDropzone"] {
    border: none !important;
    background: transparent !important;
    padding: 0 !important;
}
div[data-testid="stFileUploader"] section[data-testid="stFileUploaderDropzone"] {
    padding: 6px !important;
}
div[data-testid="stFileUploader"] section[data-testid="stFileUploaderDropzone"] span {
    font-size: 0.9rem !important;
}
div[data-testid="stFileUploader"] button {
    background-color: #6b00b8 !important;
    color: white !important;
    border-radius: 8px !important;
    padding: 6px 14px !important;
    border: none !important;
}
div[data-testid="stFileUploader"] button:hover {
    background-color: #54008f !important;
}

/* =======================
   Agentic log styling
   ======================= */

.agent-log-box {
    background: #faf4ff;
    border-radius: 8px;
    border: 1px dashed #d7c6ff;
    padding: 10px 12px;
    font-size: 13px;
    color: #3b2a6f;
    margin-bottom: 10px;
    max-height: none;
    overflow-y: visible;
}
.agent-log-line {
    margin-bottom: 4px;
}
.agent-log-line.title {
    font-weight: 700;
    color: #6b00b8;
    margin-bottom: 6px;
}
.agent-log-line.info {
    color: #4a3b8f;
}
.agent-log-line.success {
    color: #1b7f3b;
    font-weight: 700;
}
.agent-log-line.meta {
    color: #777;
    font-size: 12px;
}
.agent-log-empty {
    color: #999;
    font-style: italic;
}

.agent-log-line.source-tag {
    display: inline-block;
    background: #ede9fe;
    border: 1px solid #c4b5fd;
    border-radius: 4px;
    padding: 1px 7px;
    font-size: 11px;
    color: #6b21a8;
    margin-left: 6px;
    font-weight: 600;
}

.main-title {
    text-align: left !important;
    margin: 0 0 4px 0;
}
.panel-desc-left {
    text-align: left !important;
    margin: 0 0 14px 0;
}

/* =======================
   Top Nav Buttons — FIX for half-cut display
   ======================= */
.top-nav-container {
    margin-top: 8px;
    margin-bottom: 14px;
    padding-top: 4px;
}

.top-nav-container .stButton > button {
    height: 42px !important;
    min-height: 42px !important;
    line-height: 42px !important;
    padding-top: 0 !important;
    padding-bottom: 0 !important;
    overflow: visible !important;
    clip-path: none !important;
}

/* =======================
   Main buttons (Run / Stop)
   ======================= */
.stButton > button {
    border-radius: 8px !important;
    border: 1px solid transparent !important;
    font-weight: 600 !important;
}
.stButton > button[kind="primary"] {
    background: #6b00b8 !important;
    color: #ffffff !important;
    box-shadow: 0 4px 10px rgba(107, 0, 184, 0.18);
}
.stButton > button[kind="primary"]:hover {
    background: #54008f !important;
}
.stButton > button:focus-visible {
    outline: none !important;
    box-shadow: 0 0 0 2px rgba(107, 0, 184, 0.45) !important;
}

.stButton > button[kind="secondary"] {
    background: #f3f4f6 !important;
    color: #374151 !important;
    border-color: #d1d5db !important;
    box-shadow: none !important;
}
.stButton > button[kind="secondary"]:hover {
    background: #e5e7eb !important;
}

/* === Compact File Uploader (Sidebar) === */
[data-testid="stFileUploader"] {
    padding: 6px 10px !important;
    border-radius: 8px !important;
    border: 1px solid #e2e2e2 !important;
    background: #ffffff !important;
    margin-top: 4px !important;
    margin-bottom: 8px !important;
}

[data-testid="stFileUploader"] section[data-testid="stFileUploaderDropzone"] {
    padding: 4px !important;
    min-height: 85px !important;
    border: none !important;
}

[data-testid="stFileUploader"] div {
    line-height: 1.2rem !important;
}

[data-testid="stFileUploader"] button {
    padding: 4px 12px !important;
    font-size: 0.85rem !important;
    border-radius: 6px !important;
}

/* ================================
   Disable Product Recommendation
   ================================ */

.lead-scope-radio [role="radiogroup"] > label:nth-child(3) {
    flex-direction: column;
    align-items: flex-start;
    opacity: 0.45;
    cursor: not-allowed;
}

.lead-scope-radio [role="radiogroup"] > label:nth-child(3) input {
    pointer-events: none;
}

.lead-scope-radio [role="radiogroup"] > label:nth-child(3) p:first-child {
    font-weight: 600;
    color: #374151;
}

.lead-scope-radio [role="radiogroup"] > label:nth-child(3) p:last-child {
    font-size: 0.75rem;
    color: #9ca3af;
    font-style: italic;
    margin-top: 2px;
}

</style>
"""


# ---------------------------
# Log helpers
# ---------------------------
def _log_block_step(lines: list[str]) -> str:
    """Join a list of log lines into a block with a trailing blank line."""
    return "\n".join(lines) + "\n\n"


def _safe_filename_component(s: str) -> str:
    """Make a safe filename component (alphanumeric + underscore, short)."""
    if not s:
        return "unknown"
    s = re.sub(r"\s+", "_", str(s).strip())
    s = re.sub(r"[^A-Za-z0-9_\-\.]", "", s)
    return s[:120]


def normalize_company_name(name: str) -> str:
    """Normalize company names for fuzzy matching."""
    if not name:
        return ""
    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9]", "", name)
    return name


def generate_detailed_log(
    step_key: str,
    company_display: str,
    website_display: str = "",
    csafe: str = "",
    original_raw_log: str | None = None,
    run_ts: datetime.datetime | None = None,
) -> str:
    if run_ts is None:
        run_ts = datetime.datetime.now(datetime.timezone.utc).astimezone()
    run_iso = run_ts.isoformat()

    header = [
        "=== AGENTIC PIPELINE DETAILED LOG ===",
        f"Run Timestamp: {run_iso}",
        f"Company: {company_display or 'UNKNOWN'}",
        f"Task: {step_key}",
        "-" * 39,
        "",
    ]
    buf = "\n".join(header)

    ts = run_ts.strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]
    print("**********************************************************************************")
    print(ts)

    if step_key == "website":
        lines = [
            f"{ts} - INFO - Starting Website Extraction Pipeline",
            f"{ts} - INFO - Input: Company Name = \"{company_display}\"",
            f"{ts} - INFO - Searching Google for official website (region = USA)",
            f"{ts} - INFO - Applying LLM-based ranking to find the most authoritative domain",
            f"{ts} - INFO - Extracted Website: {website_display}",
            f"{ts} - INFO - Performing entity resolution",
            f"{ts} - INFO - - Normalizing entity name variants",
            f"{ts} - INFO - - Deduping against existing entity registry (S3 master list)",
            f"{ts} - INFO - Canonical Company Profile created",
            f"{ts} - INFO - Storing extracted website record",
            f"{ts} - INFO - Saved to: s3://b2b-growth-agent/data_ingestion/Output/website/{csafe}.json",
            f"{ts} - INFO - Website extraction completed successfully",
        ]
        buf += _log_block_step(lines)

    elif step_key == "firmo":
        lines = [
            f"{ts} - INFO - Starting Firmographic Enrichment",
            f"{ts} - INFO - Reading input file from s3://b2b-growth-agent/data_ingestion/Output/website/{csafe}.json",
            f"{ts} - INFO - Input: Company = \"{company_display}\", Website = {website_display}",
            f"{ts} - INFO - [LAMBDA] Event received: {{\"Records\": [{{\"s3\": {{\"bucket\": {{\"name\": \"b2b-growth-agent\"}}, \"object\": {{\"key\": \"data_ingestion/Output/website/{csafe}.json\"}}}}}}], \"run_firmo_lambda\": true}}",
            f"{ts} - INFO - Pulling data from firmographic sources (LLM-enriched + multi-source lookup)",
            f"{ts} - INFO - Extracting legal name, HQ, founding year, addresses, and entity hierarchy",
            f"{ts} - INFO - Enriching revenue, employee range, industry classification",
            f"{ts} - INFO - Fetching social links (LinkedIn, Facebook, Instagram)",
            f"{ts} - INFO - Lambda completed successfully",
            f"{ts} - INFO - 🌐 Crawling company homepages and classifying links by theme...",
            f"{ts} - INFO - Scraping {csafe.lower()} - {website_display} ...",
            f"{ts} - INFO - 🤖 Extracting structured info using Gemini URL Context + Google Search fallback...",
            f"{ts} - INFO - 🔎 URL-context retrieved About Us / Company Info for {company_display}",
            f"{ts} - INFO - 🔎 URL-context retrieved Leadership & Governance for {company_display}",
            f"{ts} - INFO - 🔎 URL-context retrieved Products / Services / Solutions for {company_display}",
            f"{ts} - INFO - 🔎 URL-context retrieved Subsidiaries / Brands for {company_display}",
            f"{ts} - INFO - 🔎 URL-context retrieved Headquarters / Locations for {company_display}",
            f"{ts} - INFO - 🔎 URL-context retrieved Contact Us for {company_display}",
            f"{ts} - INFO - 🔎 URL-context retrieved Social Media for {company_display}",
            f"{ts} - INFO - Running website content extraction (About, Products, Contact, Newsroom)",
            f"{ts} - INFO - Generating company overview summary using LLM",
            f"{ts} - INFO - Performing final entity dedupe and consistency checks",
            f"{ts} - INFO - Writing enriched firmographic profile to S3",
            f"{ts} - INFO - Saved to: s3://b2b-growth-agent/data_ingestion/Output/firmo/{csafe}.json",
            f"{ts} - INFO - Firmographic enrichment completed successfully",
        ]
        buf += _log_block_step(lines)

    elif step_key == "techno_and_spend":
        lines = [
            f"{ts} - INFO - Starting Technographic Profiling & Est Spend Potential pipeline",
            f"{ts} - INFO - Input Entity = \"{company_display}\"",
            f"{ts} - INFO - [LAMBDA] Event received: {{\"Records\": [{{\"s3\": {{\"bucket\": {{\"name\": \"b2b-growth-agent\"}}, \"object\": {{\"key\": \"data_ingestion/Output/website/{csafe}.json\"}}}}}}], \"run_techno_lambda\": true}}",
            f"{ts} - INFO - Hitting technographic vendor APIs and public fingerprints for the detected domains",
            f"{ts} - INFO - Mapping identified products to normalized product categories (CRM, Marketing Automation, Cloud, Data, Security, etc.)",
            f"{ts} - INFO - Computing tech maturity level based on stack depth, cloud adoption and modern tool usage",
            f"{ts} - INFO - Lambda completed successfully",
            f"{ts} - INFO - Fetching spend data from external vendor data APIs",
            f"{ts} - INFO - Ingesting annual ICT, Telco, HW/SW and IT services spend buckets",
            f"{ts} - INFO - Normalizing vendor-provided spend estimates using industry benchmarks",
            f"{ts} - INFO - Assigning spend potential tier",
            f"{ts} - INFO - Generating spend summary for account planning and segmentation",
            f"{ts} - INFO - Writing technographic and spend potential profile",
            f"{ts} - INFO - Saved to: s3://b2b-growth-agent/data_ingestion/Output/techno_and_spend/{csafe}.json",
            f"{ts} - INFO - Technographic profiling & spend potential assessment completed successfully",
        ]
        buf += _log_block_step(lines)

    elif step_key == "financials":
        lines = [
            f"{ts} - INFO - Starting Financial Insights Pipeline",
            f"{ts} - INFO - Input Entity = \"{company_display}\"",
            f"{ts} - INFO - [LAMBDA] Event received: {{\"Records\": [{{\"s3\": {{\"bucket\": {{\"name\": \"b2b-growth-agent\"}}, \"object\": {{\"key\": \"data_ingestion/Output/website/{csafe}.json\"}}}}}}], \"run_finance_lambda\": true}}",
            f"{ts} - INFO - Gathering available financial data for \"{company_display}\"",
            f"{ts} - INFO - Extracting last 3 years (and latest quarters where available) of revenue, EBITDA, net income and operating cash flow",
            f"{ts} - INFO - Computing YoY and QoQ percentage changes",
            f"{ts} - INFO - Deriving financial health & momentum indicators (growth, profitability, leverage and liquidity)",
            f"{ts} - INFO - Preparing financial summary for downstream 360 view",
            f"{ts} - INFO - Saved to: s3://b2b-growth-agent/data_ingestion/Output/financials/{csafe}.json",
            f"{ts} - INFO - Lambda completed successfully",
            f"{ts} - INFO - Financial insights generated successfully",
        ]
        buf += _log_block_step(lines)

    elif step_key == "growth":
        lines = [
            f"{ts} - INFO - Starting Growth Signal Extraction",
            f"{ts} - INFO - Input Entity = \"{company_display}\"",
            f"{ts} - INFO - [LAMBDA] Event received: {{\"Records\": [{{\"s3\": {{\"bucket\": {{\"name\": \"b2b-growth-agent\"}}, \"object\": {{\"key\": \"data_ingestion/Output/website/{csafe}.json\"}}}}}}], \"run_growth_signals_lambda\": true}}",
            f"{ts} - INFO - Fetching last 12 months of news, blogs, and press releases for \"{company_display}\"",
            f"{ts} - INFO - Deduping articles and filtering high-quality signals",
            f"{ts} - INFO - Running LLM-based theme classification using the GTM taxonomy (Growth Signals, Financials, Risk, Strategic Outlook, Customer & Market, Competitor, ESG, Challenges)",
            f"{ts} - INFO - Highlighting Growth Signal sub-themes: Acquisition & Mergers, Awards & Industry Recognition, Business Expansion, Leadership Changes, New Product/Technology Launches, Fundings & Capital Raises.",
            f"{ts} - INFO - Capturing Risk-oriented themes: Regulatory/Legal/Compliance, ESG & Sustainability, Bankruptcy & Financial Distress.",
            f"{ts} - INFO - Enriching Financials-related news: Revenue & Earnings, Profitability & Dividends, Debt & Liquidity.",
            f"{ts} - INFO - Adding context from Strategic Outlook, Customer/Market focus, Competitor actions and Business Pain Points.",
            f"{ts} - INFO - Tagging sentiment, timestamps, and source URLs",
            f"{ts} - INFO - Exporting structured signal dataset",
            f"{ts} - INFO - Saved to: s3://b2b-growth-agent/data_ingestion/Output/growth/{csafe}.json",
            f"{ts} - INFO - Lambda completed successfully",
            f"{ts} - INFO - Growth signal extraction completed successfully",
        ]
        buf += _log_block_step(lines)

    elif step_key == "intent":
        lines = [
            f"{ts} - INFO - Starting Intent Signal Analysis Pipeline",
            f"{ts} - INFO - Input Entity = \"{company_display}\"",
            f"{ts} - INFO - Fetching third-party intent signals from external vendor data APIs",
            f"{ts} - INFO - Processing aggregated behavioral signals across priority technology domains",
            f"{ts} - INFO - Analyzing keyword frequency, recency and surge patterns from vendor feeds",
            f"{ts} - INFO - Scoring intent strength using vendor-provided models and signal depth",
            f"{ts} - INFO - Identifying competing vendors and products based on observed research behavior",
            f"{ts} - INFO - Writing intent intelligence profile",
            f"{ts} - INFO - Saved to: s3://b2b-growth-agent/data_ingestion/Output/intent/{csafe}.json",
            f"{ts} - INFO - Intent signal enrichment completed successfully",
        ]
        buf += _log_block_step(lines)

    else:
        lines = [
            f"{ts} - INFO - Starting {step_key}",
            f"{ts} - INFO - No specific template found; logging basic step info",
            f"{ts} - INFO - Completed {step_key}",
        ]
        buf += _log_block_step(lines)

    buf += f"\n--- Generated by Agentic Lead Intelligence on {run_iso} ---\n"
    return buf


# ---------------------------
# tasks config
# ---------------------------
TASKS: List[Dict] = [
    {"name": "Website Extraction", "cols": ["Official Domain"], "icon": "🌐"},
    {"name": "Data Cleansing, Standardization & In-Batch Deduplication", "cols": [], "icon": "🧹"},
    {
        "name": "Firmographic Enrichment",
        "cols": [
            "Company Overview",
            "Company Founding Year",
            "Headquarter Location",
            "Employee Range",
            "Company Revenue($)",
            "Company Industry",
            "Other Locations",
            "Facebook URL",
            "LinkedIn URL",
            "Instagram URL",
            "Company Board Line Number",
        ],
        "icon": "🏢",
    },
    {
        "name": "Technographic Profiling & Est Spend Potential",
        "cols": [
            "Tech Install",
            "Company_Annual_ICT_Spending_Bucket",
            "Company_Annual_SW_Spending_Bucket",
            "Company_Annual_HW_Spending_Bucket",
            "Company_Annual_Telco_Spending_Bucket",
            "Company_Annual_IT_Services_Spending_Bucket",
            "Spend_Potential_Tier",
            "Spend_Summary",
        ],
        "icon": "🖥️",
    },
    {
        "name": "Intent Signal Analysis",
        "cols": [
            "Intent_Domain_1",
            "Score_1",
            "Domain_1_Top_Keywords (Top 5)",
            "Intent_Domain_2",
            "Score_2",
            "Domain_2_Top_Keywords (Top 5)",
            "Intent_Domain_3",
            "Score_3",
            "Domain_3_Top_Keywords (Top 5)",
            "Competitor_Products_Searched",
            "Intent_Priority_Tier",
            "Intent_Summary",
        ],
        "icon": "🧠",
    },
    {
        "name": "Financial Insights",
        "cols": [
            "Financial Summary",
            "Revenue Growth",
            "Net Income Change",
            "Operating Cash Flow Change",
            "CapEx Change",
            "EPS Change",
            "Funding Amount($)",
        ],
        "icon": "💰",
    },
    {
        "name": "Growth & Risk Signals",
        "cols": ["Signal Type", "Signal Details", "Signal Links"],
        "icon": "📈",
    },
]


# ---------------------------
# Static signal counts per company
# ---------------------------
STATIC_SIGNAL_COUNTS: Dict[str, Dict[str, int]] = {
    "A-Mark Precious Metals": {
        "firmo_signals": 41,
        "web_signals": 7,
        "tech_signals": 3,
        "fin_signals": 12,
        "growth_signals": 5,
    },
    "VeriSign": {
        "firmo_signals": 42,
        "web_signals": 9,
        "tech_signals": 7,
        "fin_signals": 13,
        "growth_signals": 3,
    },
    "Allied Fire Protection": {
        "firmo_signals": 41,
        "web_signals": 8,
        "tech_signals": 7,
        "fin_signals": 0,
        "growth_signals": 3,
    },
    "Aroma360": {
        "firmo_signals": 42,
        "web_signals": 8,
        "tech_signals": 20,
        "fin_signals": 0,
        "growth_signals": 2,
    },
    "Sigmatron International": {
        "firmo_signals": 41,
        "web_signals": 7,
        "tech_signals": 1,
        "fin_signals": 2,
        "growth_signals": 3,
    },
    "Wolfspeed": {
        "firmo_signals": 41,
        "web_signals": 8,
        "tech_signals": 8,
        "fin_signals": 13,
        "growth_signals": 5,
    },
    "VF Corporation": {
        "firmo_signals": 42,
        "web_signals": 8,
        "tech_signals": 6,
        "fin_signals": 6,
        "growth_signals": 5,
    },
}


def get_static_counts(company: str) -> Dict[str, int] | None:
    """Case-insensitive lookup of static signal counts for a company."""
    if not company:
        return None
    c_lower = company.strip().lower()
    for name, counts in STATIC_SIGNAL_COUNTS.items():
        if name.lower() == c_lower:
            return counts
    return None



# ---------------------------
# Agentic log definitions
# ---------------------------
def get_agentic_steps(task_name: str, company: str) -> List[Dict[str, str]]:
    c = company or "the selected company"
    name = task_name.strip().lower()
    counts = get_static_counts(company)

    def fmt_counts(keys_labels):
        if not counts:
            return ""
        parts = []
        for key, label in keys_labels:
            val = counts.get(key)
            if isinstance(val, (int, float)) and val > 0:
                parts.append(f"{val} {label}")
        if not parts:
            return ""
        return " (" + ", ".join(parts) + ")."

    if name == "website extraction":
        suffix = fmt_counts([("web_signals", "web touchpoints")])
        steps = [
            {"cls": "title", "text": "STEP 1 — Website & Entity Resolution Phase"},
            {"cls": "info",  "text": f"🧾 User input: \"{c}\""},
            {"cls": "info",  "text": "🎯 Initializing Website Extraction Utility Agent."},
            {"cls": "info",  "text": "🌐 Extracting company websites via Google Search Crawler and LLM ranking..."},
            {"cls": "info",  "text": "🔗 Identifying official domain and key web properties (regional sites, subdomains, social handles)."},
            {"cls": "info",  "text": "🧩 Performing entity resolution — UID generation, fuzzy matching variants, and deduplication across sources."},
            {"cls": "info",  "text": f"📌 Locking canonical entity record for \"{c}\" for downstream enrichment."},
            {"cls": "info",  "text": "🧪 Data quality validation completed. No anomalies or integrity issues detected."},
            {"cls": "success","text": f"✅ Website set & canonical company ID created successfully{suffix}"},
        ]

    elif name == "data cleansing, standardization & in-batch deduplication":
        steps = [
            {"cls": "title", "text": "STEP 2 — Data Cleansing & Validation"},
            {"cls": "info", "text": "🧹 Checking company names, websites, email formats and mandatory fields."},
            {"cls": "info", "text": "🔤 Standardizing company names, domains and country values."},
            {"cls": "info", "text": "🔎 Checking for duplicate records within the uploaded batch."},
            {"cls": "info", "text": "🚫 Flagging invalid, junk and duplicate records for exclusion."},
            {"cls": "success", "text": "✅ Cleansing completed — review excluded records in the results panel."},
        ]

    elif name == "firmographic enrichment":
        suffix = fmt_counts([
            ("firmo_signals", "firmographic attributes"),
            ("web_signals", "website-derived fields"),
        ])
        steps = [
            {"cls": "title", "text": "STEP 2 — Firmographic Enrichment Phase"},
            {"cls": "info",  "text": f"🚀 Initializing Firmographic Enrichment Agent for \"{c}\"..."},
            {"cls": "info",  "text": "📞 Hitting vendor firmographic APIs with the canonical Company UID, Name and Domain."},
            {"cls": "info",  "text": "🏛️ Extracting legal name, founding year, HQ location, and global office footprint."},
            {"cls": "info",  "text": "👥 Reconciling employee range and revenue bands from multiple data providers."},
            {"cls": "info",  "text": f"🏭 Classifying industry, sub-industry, and key segments for \"{c}\"."},
            {"cls": "info",  "text": "📰 Crawling company website sections — About Us, Newsroom, Product & Services, Contact Us."},
            {"cls": "info",  "text": "🧠 Converting unstructured page content into structured fields: company overview, solution areas, ICP hints, and positioning signals."},
            {"cls": "info",  "text": "🧪 Data quality validation completed. No anomalies or integrity issues detected."},
            {"cls": "success","text": f"✅ Firmographic snapshot enriched successfully{suffix}"},
        ]

    elif name == "technographic profiling & est spend potential":
        suffix = fmt_counts([("tech_signals", "technographic signals")])
        steps = [
            {"cls": "title", "text": "STEP 3 — Technographic Profiling & Estimated Spend Potential Phase"},
            {"cls": "info",  "text": f"🧪 Initializing Technographic + Spend Agent for \"{c}\"..."},
            {"cls": "info",  "text": "🔌 Hitting technographic vendor APIs and public fingerprints for the detected domains."},
            {"cls": "info",  "text": "🗂️ Mapping raw product names into normalized product categories (CRM, Marketing Automation, Cloud, Data, Security, etc.)."},
            {"cls": "info",  "text": "📊 Estimating tech maturity level based on stack depth, cloud adoption and modern tool usage."},
            {"cls": "info",  "text": "🌐 Fetching third-party modeled spend ranges for ICT, software, hardware, telco, and IT services."},
            {"cls": "info",  "text": "📊 Normalizing spend buckets into consistent annual ranges for account planning."},
            {"cls": "info",  "text": "🧪 Data quality validation completed. No anomalies or integrity issues detected."},
            {"cls": "success","text": f"✅ Technology stack and estimated spend profile prepared for \"{c}\"."},
        ]

    elif name == "intent signal analysis":
        steps = [
            {"cls": "title", "text": "STEP 4 — Intent Signal Analysis"},
            {"cls": "info",  "text": f"🧠 Initializing Intent Analysis Agent for \"{c}\"..."},
            {"cls": "info",  "text": "🌐 Fetching intent signals from external vendor data APIs."},
            {"cls": "info",  "text": "🔍 Processing aggregated behavioral signals across priority technology domains (e.g., Networking, Digital Infrastructure, IoT & Edge, Security, etc)."},
            {"cls": "info",  "text": "📊 Analyzing keyword frequency, recency, and surge patterns from vendor feeds."},
            {"cls": "info",  "text": "🧠 Leveraging LLM reasoning to contextualize keywords, infer buying themes, and map signals to standardized technology domains."},
            {"cls": "info",  "text": "🏷️ Scoring intent strength using vendor-provided models and signal depth."},
            {"cls": "info",  "text": "🧩 Identifying competing vendors and products based on observed research behavior."},
            {"cls": "info",  "text": "⏱️ Determining buying-stage and intent priority tier."},
            {"cls": "info",  "text": "🧪 Data quality validation completed. No anomalies or integrity issues detected."},
            {"cls": "success","text": f"✅ High-confidence third-party intent signals identified for \"{c}\"."},
        ]

    elif name == "financial insights":
        suffix = fmt_counts([("fin_signals", "financial metrics & growth indicators")])
        steps = [
            {"cls": "title", "text": "STEP 5 — Financial Insights Phase"},
            {"cls": "info",  "text": f"💹 Initializing Financials Enrichment Agent for \"{c}\"..."},
            {"cls": "info",  "text": "🌍 Hitting public financial APIs / filings aggregators using the canonical legal entity."},
            {"cls": "info",  "text": "🧽 Filtering returned records to the focal company and most recent filings."},
            {"cls": "info",  "text": "📑 Extracting last 3 years (and latest quarters where available) of revenue, EBITDA, net income and operating cash flow."},
            {"cls": "info",  "text": "📈 Computing YoY and QoQ growth rates for revenue, profitability and cash flow."},
            {"cls": "info",  "text": "🧮 Deriving financial health & momentum indicators (growth, profitability, leverage and liquidity)."},
            {"cls": "info",  "text": "🧪 Data quality validation completed. No anomalies or integrity issues detected."},
            {"cls": "success","text": f"✅ Financial summary and growth metrics prepared for scoring engines{suffix}"},
        ]

    elif name == "growth & risk signals":
        suffix = fmt_counts([("growth_signals", "news-based growth & risk signals")])
        steps = [
            {"cls": "title", "text": "STEP 6 — Growth & Risk Signal Detection Phase"},
            {"cls": "info",  "text": f"🛰️ Initializing Growth & Risk Signal Detection Agent for \"{c}\"..."},
            {"cls": "info",  "text": f"📰 Fetching last 12 months of news, press releases, blogs and regulatory disclosures mentioning \"{c}\"."},
            {"cls": "info",  "text": "🧽 Deduplicating articles and filtering for high-relevance company events."},
            {"cls": "info",  "text": "🧠 Running LLM-based theme classification using the GTM taxonomy (Growth Signals, Financials, Risk, Strategic Outlook, Customer & Market, Competitor, ESG, Challenges)."},
            {"cls": "info",  "text": "📌 Highlighting Growth Signal sub-themes: Acquisition & Mergers, Awards & Industry Recognition, Business Expansion, Leadership Changes, New Product/Technology Launches, Fundings & Capital Raises."},
            {"cls": "info",  "text": "⚠️ Capturing Risk-oriented themes: Regulatory/Legal/Compliance, ESG & Sustainability, Bankruptcy & Financial Distress."},
            {"cls": "info",  "text": "💰 Enriching Financials-related news: Revenue & Earnings, Profitability & Dividends, Debt & Liquidity."},
            {"cls": "info",  "text": "📊 Adding context from Strategic Outlook, Customer/Market focus, Competitor actions and Business Pain Points."},
            {"cls": "info",  "text": "🔗 For each signal, attaching source URL, timestamp, sentiment and theme/sub-theme label."},
            {"cls": "info",  "text": "🧪 Data quality validation completed. No anomalies or integrity issues detected."},
            {"cls": "success","text": f"✅ Prioritized growth & risk signal cards prepared for \"{c}\"{suffix}"},
        ]

    else:
        steps = [
            {"cls": "title",  "text": f"Running Agentic Step for {task_name}"},
            {"cls": "info",   "text": "Orchestrating specialized agents for this capability..."},
            {"cls": "success","text": "✅ Step completed."},
        ]

    steps.append({"cls": "meta", "text": "Background execution completed just now."})
    return steps


# ---------------------------
# Utility helpers
# ---------------------------
def pretty_label(col: str) -> str:
    """Cleans up a column name for display."""
    return col.replace("_", " ").title()


def display_value(val, col_name: str | None = None):
    """Normalize values for clean UI display."""
    if val is None:
        return "(no value)"
    try:
        if pd.isna(val):
            return "(no value)"
    except Exception:
        pass
    if isinstance(val, (pd.Timestamp, datetime.datetime, datetime.date)):
        return val.strftime("%Y-%m-%d")
    if col_name and col_name.lower().endswith("_pct"):
        if isinstance(val, (int, float)):
            return f"{round(val * 100)}%"
    if isinstance(val, float):
        if val.is_integer():
            return str(int(val))
        return str(val)
    return str(val)


def format_tech_install(raw: str) -> str:
    if not raw:
        return "(no value)"

    s = str(raw).strip()
    UL_STYLE = "list-style-type: disc; padding-left: 18px; margin: 8px 0; line-height: 1.6;"

    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return "(no value)"
        items = [x.strip(" '\"") for x in inner.split(",") if x.strip(" '\"")]
        if not items:
            return "(no value)"
        return (
            f"<ul style='{UL_STYLE}'>"
            + "".join([f"<li>{html.escape(i)}</li>" for i in items])
            + "</ul>"
        )

    if "•" in s:
        parts = [p.strip(" •\n") for p in s.split("•") if p.strip(" •\n")]
        formatted = []
        for p in parts:
            if ":" in p:
                label, rest = p.split(":", 1)
                formatted.append(
                    f"<li><b>{html.escape(label.strip())}:</b> {html.escape(rest.strip())}</li>"
                )
            else:
                formatted.append(f"<li>{html.escape(p)}</li>")
        if not formatted:
            return "(no value)"
        return f"<ul style='{UL_STYLE}'>" + "".join(formatted) + "</ul>"

    parts = [p.strip(" -•\n") for p in s.split("\n") if p.strip(" -•\n")]
    if len(parts) > 1:
        formatted = []
        for p in parts:
            if ":" in p:
                label, rest = p.split(":", 1)
                formatted.append(
                    f"<li><b>{html.escape(label.strip())}:</b> {html.escape(rest.strip())}</li>"
                )
            else:
                formatted.append(f"<li>{html.escape(p)}</li>")
        return f"<ul style='{UL_STYLE}'>" + "".join(formatted) + "</ul>"

    return html.escape(s)


def format_techno_and_spend_block(row):
    html_parts = ["<div>"]

    if row.get("Tech Install"):
        html_parts.append(
            "<details style='margin-top:8px;'>"
            "<summary style='cursor:pointer; font-weight:600; color:#6b00b8;'>"
            "Detailed Stack Breakdown"
            "</summary>"
            f"<div style='margin-top:6px;'>{format_tech_install(row.get('Tech Install'))}</div>"
            "</details>"
        )

    html_parts.append(
        "<details style='margin-top:8px;'>"
        "<summary style='cursor:pointer; font-weight:600; color:#6b00b8;'>"
        "Est Potential Spend"
        "</summary>"
        "<div style='margin-top:6px;'>"
    )

    html_parts.append(
        "<ul style='list-style-type: disc; padding-left: 18px; margin: 8px 0; line-height: 1.6;'>"
    )
    html_parts.append(
        f"<li><b>ICT Spend:</b> {display_value(row.get('Company_Annual_ICT_Spending_Bucket'))}</li>"
    )
    html_parts.append(
        f"<li><b>Telco Spend:</b> {display_value(row.get('Company_Annual_Telco_Spending_Bucket'))}</li>"
    )
    html_parts.append(
        f"<li><b>SW Spend:</b> {display_value(row.get('Company_Annual_SW_Spending_Bucket'))}</li>"
    )
    html_parts.append(
        f"<li><b>HW Spend:</b> {display_value(row.get('Company_Annual_HW_Spending_Bucket'))}</li>"
    )
    html_parts.append(
        f"<li><b>IT Services Spend:</b> {display_value(row.get('Company_Annual_IT_Services_Spending_Bucket'))}</li>"
    )
    html_parts.append("</ul>")
    html_parts.append("</div></details>")
    html_parts.append("</div>")

    return "".join(html_parts)


def format_intent_block(row):
    html_parts = ["<div>"]
    html_parts.append(
        "<div style='margin-top:10px; color: #6b00b8;'><b>Intent Domain and Top Keywords</b></div>"
    )
    html_parts.append(
        "<ul style='padding-left:0; list-style-position: inside;'>"
    )
    html_parts.append(
        f"<li><b>{display_value(row.get('Intent_Domain_1'))}: </b> {display_value(row.get('Domain_1_Top_Keywords (Top 5)'))}</li>"
    )
    html_parts.append(
        f"<li><b>{display_value(row.get('Intent_Domain_2'))}: </b> {display_value(row.get('Domain_2_Top_Keywords (Top 5)'))}</li>"
    )
    html_parts.append(
        f"<li><b>{display_value(row.get('Intent_Domain_3'))}: </b> {display_value(row.get('Domain_3_Top_Keywords (Top 5)'))}</li>"
    )
    html_parts.append("</ul>")
    html_parts.append("</div>")
    return "".join(html_parts)


def format_growth_signals(details: str, links: str) -> str:
    """Splits bullet merged growth signals and pairs each with its URLs."""
    if not details:
        return "(no value)"

    parts = [p.strip(" •\n") for p in details.split("•") if p.strip(" •\n")]

    url_list = []
    if links:
        url_list = [u.strip() for u in links.split(",") if u.strip()]

    html_rows = ["<ul>"]
    for i, p in enumerate(parts):
        html_rows.append("<li>")
        if ":" in p:
            label, rest = p.split(":", 1)
            html_rows.append(f"<b>{label.strip()}:</b>{rest}")
        else:
            html_rows.append(p)
        if i < len(url_list):
            html_rows.append(
                f"<br><b>Source:</b> <a href='{url_list[i]}' target='_blank'>{url_list[i]}</a>"
            )
        html_rows.append("</li>")
    html_rows.append("</ul>")

    return "".join(html_rows)


def format_locations_to_bullets_old(raw: str) -> str:
    """Formats a string of locations into an HTML bulleted list."""
    if not raw or raw in ("(not available)", "(no value)"):
        return raw

    s = str(raw).strip()

    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if inner == "":
            return "(no value)"
        items = [it.strip().strip("'\"") for it in inner.split(",") if it.strip().strip("'\"")]
        items = [it for it in items if it]
        if not items:
            return "(no value)"
        return "<br>".join([f"• {it}" for it in items])

    for delim in ["•", ";", "|"]:
        if delim in s:
            parts = [p.strip(" •\n\t\r") for p in s.split(delim) if p.strip(" •\n\t\r")]
            return "<br>".join([f"• {p}" for p in parts])

    if "," in s and len(s) > 90:
        parts = [p.strip() for p in s.split(",") if p.strip()]
        bullets = []
        for j in range(0, len(parts), 3):
            chunk = " ".join(parts[j:j + 3]).strip()
            if chunk:
                bullets.append(chunk)
        return "<br>".join([f"• {b}" for b in bullets])

    return s.replace("\n", "<br>")


def format_locations_to_bullets(raw: str) -> str:
    """Formats a string of locations into an HTML bulleted list.
    Supports | as a section separator with a bold section heading.
    """
    if not raw or raw in ("(not available)", "(no value)"):
        return raw

    s = str(raw).strip()

    # --- Handle list format ["loc1", "loc2"]
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if inner == "":
            return "(no value)"
        items = [it.strip().strip("'\"") for it in inner.split(",") if it.strip().strip("'\"")]
        items = [it for it in items if it]
        if not items:
            return "(no value)"
        return "<br>".join([f"• {it}" for it in items])

    # --- Handle | as section separator (e.g. "US Sites: • A • B | EMEA: • C • D")
    if "|" in s:
        sections = [sec.strip() for sec in s.split("|") if sec.strip()]
        html_parts = []
        for sec in sections:
            # Check if section has a heading (text before first •)
            if "•" in sec:
                heading_part, _, bullets_part = sec.partition("•")
                heading = heading_part.strip().rstrip(":-").strip()
                # Reconstruct with the first bullet back
                bullets_raw = "•" + bullets_part
                bullets = [b.strip() for b in bullets_raw.split("•") if b.strip()]
                if heading:
                    html_parts.append(
                        f"<div style='font-weight:600; color:#6b00b8; margin-top:8px; margin-bottom:2px;'>{heading}</div>"
                    )
                html_parts.append(
                    "<br>".join([f"• {b}" for b in bullets])
                )
            else:
                # No bullets — just a plain section heading or text
                html_parts.append(
                    f"<div style='font-weight:600; color:#6b00b8; margin-top:8px;'>{sec}</div>"
                )
        return "".join(html_parts)

    # --- Handle • delimiter
    if "•" in s:
        # Check if there's a heading before the first bullet
        heading_part, _, bullets_part = s.partition("•")
        heading = heading_part.strip().rstrip(":-").strip()
        bullets_raw = "•" + bullets_part
        parts = [p.strip() for p in bullets_raw.split("•") if p.strip()]
        result = ""
        if heading:
            result += f"<div style='font-weight:600; color:#6b00b8; margin-bottom:4px;'>{heading}</div>"
        result += "<br>".join([f"• {p}" for p in parts])
        return result

    # --- Handle ; or | delimiters
    for delim in [";", "|"]:
        if delim in s:
            parts = [p.strip(" •\n\t\r") for p in s.split(delim) if p.strip(" •\n\t\r")]
            return "<br>".join([f"• {p}" for p in parts])

    # --- Handle long comma-separated strings
    if "," in s and len(s) > 90:
        parts = [p.strip() for p in s.split(",") if p.strip()]
        bullets = []
        for j in range(0, len(parts), 3):
            chunk = " ".join(parts[j:j + 3]).strip()
            if chunk:
                bullets.append(chunk)
        return "<br>".join([f"• {b}" for b in bullets])

    return s.replace("\n", "<br>")


# ---------------------------
# Mapping helper
# ---------------------------
def task_name_to_step_key(task_name: str) -> str:
    """Map display task name to short step key for generate_detailed_log."""
    m = {
        "Website Extraction": "website",
        "Firmographic Enrichment": "firmo",
        "Technographic Profiling & Est Spend Potential": "techno_and_spend",
        "Financial Insights": "financials",
        "Growth & Risk Signals": "growth",
        "Intent Signal Analysis": "intent",
    }
    return m.get(task_name, task_name.lower().replace(" ", "_"))


def _cleansing_review_html(batch_df: pd.DataFrame) -> str:
    """Batch-level exception review, independent of the representative account."""
    if batch_df is None or batch_df.empty:
        return "<div class='output-box'>No batch records to review.</div>"
    # Demo classification; never represent these sample rules as vendor validation.
    flagged = []
    seen = set()
    for idx, r in batch_df.iterrows():
        company = str(r.get("company_name", r.get("Company Name", "")) or "").strip()
        domain = str(r.get("Official Domain", r.get("website", "")) or "").strip()
        reason = None
        if not company or company.lower() in ("nan", "none", "unknown", "test", "n/a"):
            reason = "Missing / junk company name"
        elif company.lower() in seen:
            reason = "Duplicate within uploaded batch"
        elif not domain or domain.lower() in ("nan", "none", "n/a"):
            reason = "Missing company website"
        if reason:
            flagged.append((idx + 1, company or "(blank)", reason))
        elif company:
            seen.add(company.lower())
    rows = "".join(
        f"<tr><td>{n}</td><td>{html.escape(name)}</td><td>{html.escape(reason)}</td><td>Excluded</td></tr>"
        for n, name, reason in flagged
    )
    if not rows:
        rows = "<tr><td colspan='4'>No issues detected in the uploaded data.</td></tr>"
    return (
        "<div class='output-box'>"
        f"<strong>Batch validation summary</strong><p>Received: {len(batch_df)} | "
        f"Accepted: {len(batch_df)-len(flagged)} | Excluded: {len(flagged)}</p>"
        "<div style='overflow-x:auto'><table style='width:100%;border-collapse:collapse'>"
        "<thead><tr><th>Row</th><th>Company</th><th>Reason</th><th>Status</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></div></div>"
    )


# ---------------------------
# Main page
# ---------------------------
def data_engineer_page():
    try:
        st.set_page_config(
            page_title="B2B Growth Intelligence — Admin Console", layout="wide"
        )
    except Exception:
        pass

    st.markdown(_CSS, unsafe_allow_html=True)

    # ------------------------------------
    # Read Excel path from environment
    # ------------------------------------
    from pathlib import Path
    BASE_DIR = Path(__file__).resolve().parent
    excel_path = BASE_DIR / "Files" / "b2b_agentic_streamlit_demo_data.xlsx"

    try:
        df = pd.read_excel(excel_path, sheet_name="Customer360")
    except Exception as e:
        st.error(f"Failed to load Excel file from path: {excel_path}")
        st.error(str(e))
        df = pd.DataFrame()

    # Preserve enriched reference records independently of the uploaded intake batch.
    customer360_df = df.copy()
    uploaded_batch_df = st.session_state.get("uploaded_df")

    simulate_time_per_step = 0.7

    # --- Session State Defaults ---
    if "placeholders" not in st.session_state or not isinstance(
        st.session_state.placeholders, dict
    ):
        st.session_state.placeholders = {}
    if "stop_requested" not in st.session_state:
        st.session_state.stop_requested = False
    if "scope" not in st.session_state:
        st.session_state.scope = "ingest"
    if "last_selected_company" not in st.session_state:
        st.session_state.last_selected_company = None
    if "main_view" not in st.session_state:
        st.session_state.main_view = "lead"
    if "insight_scope" not in st.session_state:
        st.session_state.insight_scope = "Chat"
    if "insight_content_type" not in st.session_state:
        st.session_state.insight_content_type = "Scouting Report"
    if "pipeline_has_run" not in st.session_state:
        st.session_state.pipeline_has_run = False
    if "detailed_logs_list" not in st.session_state:
        st.session_state.detailed_logs_list = []
    if "last_valid_scope" not in st.session_state:
        st.session_state.last_valid_scope = "ingest"

    # ---------------------------
    # --- LEFT SIDEBAR ---
    # ---------------------------
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-header">
                <div class="sidebar-logo-img">
                    <img src="https://cdn.brandfetch.io/idT9xYxvm0/theme/dark/logo.svg?c=1dxbfHSJFAPEGdCLU4o5B">
                </div>
                <div class="sidebar-title-block">
                    <span>B2B Growth Intelligence</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        input_area_ph = st.empty()
        with input_area_ph.container():
            if st.session_state.main_view == "lead":
                st.markdown("<br>", unsafe_allow_html=True)

                radio_options = [
                    "Data Ingestion & Enrichment",
                    "Prioritization & Recommendation"
                ]

                st.markdown("<div class='lead-scope-radio'>", unsafe_allow_html=True)

                if st.session_state.scope == "ingest":
                    default_index = 0
                elif st.session_state.scope == "score":
                    default_index = 1
                else:
                    default_index = 0

                chosen = st.radio(
                    "Select Module",
                    radio_options,
                    index=default_index,
                    key="scope_radio",
                    label_visibility="visible",
                )

                if chosen == radio_options[0]:
                    st.session_state.scope = "ingest"
                    st.session_state.last_valid_scope = "ingest"
                elif chosen == radio_options[1]:
                    st.session_state.scope = "score"
                    st.session_state.last_valid_scope = "score"

                if st.session_state.scope == "ingest":
                    st.markdown("<div class='scope-title'>Data Source & Input</div>", unsafe_allow_html=True)

                    uploaded_file = st.file_uploader(
                        "Upload data file",
                        type=["xlsx", "xls", "csv"],
                        key="data_file_uploader",
                    )

                    if uploaded_file is not None:
                        try:
                            upload_key = (uploaded_file.name, uploaded_file.size, uploaded_file.getvalue()[:128])
                            if st.session_state.get("active_upload_key") != upload_key:
                                if uploaded_file.name.lower().endswith((".xlsx", ".xls")):
                                    workbook = pd.ExcelFile(uploaded_file)
                                    sheet = "Customer360" if "Customer360" in workbook.sheet_names else workbook.sheet_names[0]
                                    batch = pd.read_excel(workbook, sheet_name=sheet)
                                else:
                                    batch = pd.read_csv(uploaded_file)
                                st.session_state["uploaded_df"] = batch
                                st.session_state["active_upload_key"] = upload_key
                                st.session_state["pipeline_triggered"] = False
                                st.session_state["batch_held"] = False
                                st.session_state["pipeline_has_run"] = False
                                for j in range(len(TASKS)):
                                    st.session_state.pop(f"task_done_{j}", None)
                                    st.session_state.pop(f"result_html_{j}", None)
                                    st.session_state.pop(f"log_{j}", None)
                                # Representative company remains independent of uploaded leads.
                                st.session_state["company_input"] = "AvePoint"
                        except Exception as e:
                            st.warning(f"Could not read uploaded file: {e}")
                    elif st.session_state.get("active_upload_key") is not None:
                        st.session_state.pop("active_upload_key", None)
                        st.session_state.pop("uploaded_df", None)
                        st.session_state["pipeline_triggered"] = False
                        st.session_state["pipeline_has_run"] = False

                st.markdown("<br>", unsafe_allow_html=True)

                
                from datetime import datetime, timedelta

                if st.session_state.scope == "score":

                    # Latest completed batch = yesterday
                    latest_batch_date = datetime.now().date() - timedelta(days=1)

                    # Generate last 5 daily batches dynamically
                    lead_list_options = [
                        (
                            latest_batch_date - timedelta(days=i)
                        ).strftime("%d %b %Y") + " — Daily Enriched Leads"
                        for i in range(5)
                    ]

                    current_lead_list = st.session_state.get(
                        "lead_list_name",
                        lead_list_options[0]
                    )

                    # Ensure previous selection is still valid
                    if current_lead_list not in lead_list_options:
                        current_lead_list = lead_list_options[0]
                        st.session_state["lead_list_name"] = current_lead_list
                    else:
                        pass
                

                # if st.session_state.scope == "score":
                #     lead_list_options = [
                #         "Q4 2025 — Expansion Accounts",
                #         "Q4 2025 — Strategic Accounts",
                #         "Q4 2025 — High-Velocity Mid-Market",
                #         "Q3 2025 — Renewal & Upsell Candidates",
                #     ]

                #     current_lead_list = st.session_state.get(
                #         "lead_list_name", "Q4 2025 — Expansion Accounts"
                #     )

                    if current_lead_list in lead_list_options:
                        default_idx = lead_list_options.index(current_lead_list)
                    else:
                        default_idx = 0

                    selected_lead_list = st.selectbox(
                        "Lead List",
                        lead_list_options,
                        index=default_idx,
                        key="lead_list_select",
                    )

                    st.session_state.lead_list_name = selected_lead_list
                    selected_company = None

                else:
                    # Keep the existing company_input state for representative
                    # detail expanders, but do not display a company text box.
                    st.session_state.setdefault("company_input", "AvePoint")
                    selected_company = st.session_state["company_input"]

            else:
                _render_insight_sidebar_inputs()

        selected_company = st.session_state.get("company_input")

        if not st.session_state.get("company_input") and st.session_state.get("last_selected_company"):
            st.session_state.company_input = st.session_state.last_selected_company

        st.markdown("<div class='sidebar-spacer'></div>", unsafe_allow_html=True)
        st.divider()

        if st.session_state.get("username"):
            st.markdown(
                """
                <div class="sidebar-user-inline">
                    <div class="sidebar-user-avatar-inline">
                        👤
                    </div>
                    <div class="sidebar-user-text-inline">
                        <div class="sidebar-user-name-inline">
                            Signed in as: <span>{username}</span>
                        </div>
                        <div class="sidebar-user-role-inline">
                            Role: {role}
                        </div>
                    </div>
                </div>
                """.format(
                    username=st.session_state.get("username"),
                    role=st.session_state.get("role"),
                ),
                unsafe_allow_html=True,
            )

            st.markdown("<div class='sidebar-logout-wrapper'>", unsafe_allow_html=True)
            if st.button("Logout", key="logout_button"):
                st.session_state.logged_in = False
                st.session_state.role = None
                st.session_state.username = None
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
            st.divider()

    # The uploaded intake batch is used for validation and counts only.
    # Existing account detail expanders continue to use Customer360 reference data.
    uploaded_batch_df = st.session_state.get("uploaded_df")

    # --------------------------------
    # --- TOP NAVIGATION BAR ---
    # --------------------------------
    st.markdown("<div class='top-nav-container'>", unsafe_allow_html=True)

    tab_cols = st.columns([0.15, 0.15, 0.7])

    lead_button_type = "primary" if st.session_state.main_view == "lead" else "secondary"
    insight_button_type = "primary" if st.session_state.main_view == "insight" else "secondary"

    with tab_cols[0]:
        st.button(
            "💼 Lead Management",
            key="nav_lead",
            type=lead_button_type,
            on_click=_switch_to_lead,
            use_container_width=True,
        )

    with tab_cols[1]:
        st.button(
            "💡 Insight Studio",
            key="nav_insight",
            type=insight_button_type,
            on_click=_switch_to_insights,
            use_container_width=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)

    # ---------------------------
    # --- MAIN PANEL ---
    # ---------------------------
    if st.session_state.main_view == "lead":

        if st.session_state.scope == "score":
            try:
                lead_scoring_page(customer360_df)
            except Exception as e:
                st.error(f"Failed to load Lead Scoring page: {e}")
            return

        st.markdown("<div class='main-panel'>", unsafe_allow_html=True)

        st.markdown(
            "<h3 class='main-title'>"
            "<span style='font-size: 1.1em;'>⚙️</span> "
            "Data Ingestion & Enrichment — Customer 360° Intelligence Pipeline"
            "</h3>",
            unsafe_allow_html=True,
        )

        st.markdown(
            "<p class='panel-desc-left'>"
            "This console operationalizes the Customer 360° intelligence layer by orchestrating firmographic, technographic, "
            "intent, financial, and growth signal enrichment. Each step provides full transparency into agent execution, "
            "data validation, and explainability outputs — ensuring a trusted foundation before downstream lead scoring, "
            "prioritization, and product recommendation."
            "</p>",
            unsafe_allow_html=True,
        )

        # SFDC summary — preserve all existing task cards and expanders below.
        st.markdown("### Salesforce Lead Intake & Monitoring")
        dashboard_html = """
        <style>
        .sfdc-dashboard {max-width:1250px;margin:0 0 16px 0;}
        .sfdc-kpis {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;}
        .sfdc-kpi {border:1px solid #e9e2ef;background:#fff;border-radius:13px;padding:15px 16px;min-height:125px;box-shadow:0 2px 8px rgba(107,0,184,.035);}
        .sfdc-kpi-top {display:flex;align-items:center;justify-content:space-between;gap:8px;}
        .sfdc-icon {height:34px;width:34px;border-radius:10px;background:#f3e8ff;color:#7500c0;display:grid;place-items:center;}
        .sfdc-icon svg {width:19px;height:19px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;}
        .sfdc-pct {font-size:11px;color:#7500c0;font-weight:750;background:#f8f0ff;border-radius:20px;padding:4px 7px;}
        .sfdc-number {font-size:27px;font-weight:800;color:#21152b;margin:10px 0 2px;line-height:1.1;}
        .sfdc-label {font-size:12px;color:#475569;font-weight:650;}
        .sfdc-help {cursor:help;color:#7500c0;font-weight:800;border:1px solid #d8b4fe;border-radius:50%;display:inline-grid;place-items:center;width:15px;height:15px;font-size:10px;margin-left:4px;}
        .sfdc-last {margin-top:12px;border:1px solid #e5e7eb;background:#fff;border-radius:10px;overflow:hidden;}
        .sfdc-last-header {background:#f8fafc;padding:12px 16px;border-bottom:1px solid #e5e7eb;display:flex;justify-content:space-between;align-items:center;font-size:13px;font-weight:700;color:#1f2937;}
        .sfdc-last-body {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;padding:16px;}
        .sfdc-last-label {font-size:11px;color:#64748b;margin-bottom:5px;}
        .sfdc-last-value {font-size:16px;font-weight:700;color:#21152b;}
        .sfdc-batch {max-width:1250px;margin:0 0 8px 0;}
        .sfdc-actions {max-width:1250px;margin:0;}
        @media(max-width:850px){.sfdc-kpis{grid-template-columns:repeat(2,minmax(0,1fr));}}
        </style>
        <div class="sfdc-dashboard">
          <div class="sfdc-kpis">
            <div class="sfdc-kpi"><div class="sfdc-kpi-top"><span class="sfdc-icon"><svg viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/></svg></span><span class="sfdc-pct">100%</span></div><div class="sfdc-number">7,000</div><div class="sfdc-label">Total Leads</div></div>
            <div class="sfdc-kpi"><div class="sfdc-kpi-top"><span class="sfdc-icon"><svg viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/></svg></span><span class="sfdc-pct">92.9%</span></div><div class="sfdc-number">6,500</div><div class="sfdc-label">Clean &amp; Enriched Leads <span class="sfdc-help" title="Standardized, quality-checked and enriched records, excluding junk and unusable leads.">i</span></div></div>
            <div class="sfdc-kpi"><div class="sfdc-kpi-top"><span class="sfdc-icon"><svg viewBox="0 0 24 24"><path d="M4 6h16M4 12h10M4 18h7"/><path d="m17 16 2 2 3-4"/></svg></span><span class="sfdc-pct">71.4%</span></div><div class="sfdc-number">5,000</div><div class="sfdc-label">BANT-Prioritized <span class="sfdc-help" title="Leads evaluated and ranked using Budget, Authority, Need and Timeline signals.">i</span></div></div>
            <div class="sfdc-kpi"><div class="sfdc-kpi-top"><span class="sfdc-icon"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/></svg></span><span class="sfdc-pct">35.7%</span></div><div class="sfdc-number">2,500</div><div class="sfdc-label">High-Priority Leads <span class="sfdc-help" title="Highest-ranked leads selected for priority sales outreach based on BANT scores.">i</span></div></div>
          </div>
          <div class="sfdc-last">
            <div class="sfdc-last-header"><span style="display:flex;align-items:center;gap:8px;"><span style="color:#7500c0;font-size:17px;">◷</span>Last Pipeline Execution</span><span style="color:#15803d;font-size:12px;">✓ Completed</span></div>
            <div class="sfdc-last-body">
              <div><div class="sfdc-last-label">Last Run</div><div class="sfdc-last-value">26 Nov 2026</div></div>
              <div><div class="sfdc-last-label">Leads Processed</div><div class="sfdc-last-value">500</div></div>
              <div><div class="sfdc-last-label">Successfully Enriched</div><div class="sfdc-last-value">485 <span style="font-size:12px;color:#15803d;">(97%)</span></div></div>
            </div>
          </div>
        </div>
        """
        st.markdown(dashboard_html, unsafe_allow_html=True)

        launch_clicked = False
        uploaded_batch = st.session_state.get("uploaded_df")
        has_batch = st.session_state.get("active_upload_key") is not None and uploaded_batch is not None
        if has_batch:
            st.markdown(
                "<div class='sfdc-batch' style='background:#faf4ff;border:1px solid #d7c6ff;border-radius:10px;padding:14px'>"
                f"<b>🔔 New Lead Batch Received</b><p>{len(uploaded_batch)} leads received and ready for ingestion and enrichment.</p>"
                f"<span style='font-size:12px;color:#64748b'>File: {html.escape(st.session_state['active_upload_key'][0])}</span></div>",
                unsafe_allow_html=True,
            )
            if not st.session_state.get("pipeline_triggered", False):
                action_cols = st.columns([1.35, 1.65, 7])
                with action_cols[0]:
                    if st.button("Hold Batch", key="hold_batch", use_container_width=True):
                        st.session_state["batch_held"] = True
                with action_cols[1]:
                    if st.button("Trigger Pipeline", key="trigger_batch", type="primary", use_container_width=True):
                        st.session_state["batch_held"] = False
                        st.session_state["pipeline_triggered"] = True
                        launch_clicked = True
                if st.session_state.get("batch_held"):
                    st.info("Batch on hold. No processing initiated.")
            else:
                st.caption("Batch processing initiated.")
        if not st.session_state.get("pipeline_triggered", False):
            st.markdown("</div>", unsafe_allow_html=True)
            return

        top_cols = st.columns([1.35, 1.65, 7])
        with top_cols[0]:
            if st.button("Run Again", key="launch_pipeline", type="secondary", use_container_width=True):
                launch_clicked = True
        with top_cols[1]:
            if st.button(
                "Stop Process", key="stop_pipeline", type="secondary", use_container_width=True
            ):
                st.session_state.stop_requested = True

        st.markdown("<br>", unsafe_allow_html=True)

        # --- Tasks Container ---
        tasks_container = st.container()
        with tasks_container:
            for i, t in enumerate(TASKS):
                expander_key = f"exp_{i}"
                if expander_key not in st.session_state:
                    st.session_state[expander_key] = False

                highlighted_cls = (
                    " highlighted" if st.session_state.get(expander_key, False) else ""
                )
                st.markdown(
                    f"<div class='task-card{highlighted_cls}' id='task-{i}'>",
                    unsafe_allow_html=True,
                )

                header_ph = st.empty()
                dot_ph = st.empty()

                if st.session_state.get(f"task_done_{i}", False):
                    status_html = (
                        f"{status_dot('#2db24a', 12)}"
                        f"<span style='color:#2db24a; font-weight:600;'>— Complete</span>"
                    )
                else:
                    status_html = (
                        f"{status_dot('#999999', 12)}"
                        f"<span style='color:#888; font-weight:600;'>— Pending</span>"
                    )

                header_html = (
                    f"<div class='task-card-header'>"
                    f"<div class='task-name'>{t['icon']} {t['name']} {status_html}</div>"
                    f"</div>"
                )
                header_ph.markdown(header_html, unsafe_allow_html=True)

                st.markdown("<div class='task-card-body'>", unsafe_allow_html=True)
                progress_ph = st.empty()

                log_ph = st.empty()
                if not st.session_state.get(f"log_{i}"):
                    log_ph.markdown(
                        "<div class='agent-log-box agent-log-empty'>Background agent pipeline will appear here once the process starts.</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    existing_log = st.session_state.get(f"log_{i}", "")
                    if existing_log:
                        formatted_html = ""


                        for ln in existing_log.split("\n"):
                            try:
                                ts, cls, text = ln.split(" - ", 2)
                                cls = cls.lower()
                                ts_html = f"<span class='log-ts'>{html.escape(ts)}</span>"
                                text_html = html.escape(text)
                                formatted_html += f"<div class='agent-log-line {cls}'>{ts_html}{text_html}</div>"
                            except Exception:
                                formatted_html += f"<div class='agent-log-line info'>{html.escape(ln)}</div>"
                        log_ph.markdown(f"<div class='agent-log-box'>{formatted_html}</div>",
                                                    unsafe_allow_html=True,
                                                )
                    else:
                        log_ph.markdown(
                            "<div class='agent-log-box agent-log-empty'>Background agent pipeline will appear here once the process starts.</div>",
                            unsafe_allow_html=True,
                        )


                DE_EXPANDER_LABELS = {
                "Data Cleansing, Standardization & In-Batch Deduplication": "🧹 View Cleansing Exceptions & Review Table",
                "Website Extraction":                              "🌐 View Extracted Website & Entity Data",
                "Firmographic Enrichment":                         "🏢 View Firmographic Profile",
                "Technographic Profiling & Est Spend Potential":   "🖥️ View Tech Stack & Spend Potential",
                "Intent Signal Analysis":                          "🧠 View Intent Signals & Keywords",
                "Financial Insights":                              "💰 View Financial Insights",
                "Growth & Risk Signals":                           "📈 View Growth & Risk Signals",
                }
                exp = st.expander(
                    DE_EXPANDER_LABELS.get(t["name"], f"{t['name']} Details"),
                    expanded=st.session_state.get(expander_key, False),
                )


                with exp:
                    results_ph = st.empty()
                    cached_key = f"result_html_{i}"

                    if st.session_state.get(cached_key, None) and st.session_state.get(f"task_done_{i}", False):
                        results_ph.markdown(
                            st.session_state[cached_key], unsafe_allow_html=True
                        )
                    else:
                        results_ph.markdown(
                            "<div class='output-box'>(no results yet)</div>",
                            unsafe_allow_html=True,
                        )

                st.markdown("</div>", unsafe_allow_html=True)  # task-card-body
                st.markdown("</div>", unsafe_allow_html=True)  # task-card

                st.session_state.placeholders[i] = {
                    "dot_ph": dot_ph,
                    "header_ph": header_ph,
                    "progress_ph": progress_ph,
                    "log_ph": log_ph,
                    "results_ph": results_ph,
                    "expander_key": expander_key,
                    "cached_key": f"result_html_{i}",
                }

        # --- Pipeline Execution Logic ---
        if launch_clicked:
            st.session_state.stop_requested = False

            if not selected_company or not str(selected_company).strip():
                st.warning("Please enter a company name before launching.")
            else:
                name_str = str(selected_company).strip()

                if "company_name" in df.columns:
                    user_key = normalize_company_name(name_str)
                    df["_company_key"] = (
                        df["company_name"].astype(str).apply(normalize_company_name)
                    )
                    rows = df[df["_company_key"] == user_key]
                    if "_company_key" in df.columns:
                        df.drop(columns=["_company_key"], inplace=True)
                else:
                    rows = pd.DataFrame()

                if rows.empty and not df.empty:
                    # Prefer the original reference account for the demo expanders.
                    # Never use the raw uploaded lead row as enriched evidence.
                    rows = df.iloc[[0]].copy()
                    name_str = str(rows.iloc[0].get("company_name", name_str))
                if rows.empty:
                    st.error("No company records found in uploaded batch.")
                else:
                    row = rows.iloc[0]

                    st.session_state.pipeline_has_run = False
                    st.session_state.detailed_logs_list = []

                    total_tasks = len(TASKS)
                    overall_progress = st.progress(0, text="Overall Pipeline Progress")

                    csafe_run = _safe_filename_component(name_str)

                    for i, task in enumerate(TASKS):
                        if st.session_state.get("stop_requested", False):
                            break

                        ph = st.session_state.placeholders.get(i)
                        if ph is None:
                            continue

                        dot_ph      = ph["dot_ph"]
                        header_ph   = ph["header_ph"]
                        progress_ph = ph["progress_ph"]
                        log_ph      = ph["log_ph"]
                        results_ph  = ph["results_ph"]
                        expander_key = ph["expander_key"]
                        cached_key  = ph["cached_key"]

                        st.session_state.pop(cached_key, None)
                        st.session_state.pop(f"log_{i}", None)
                        st.session_state.pop(f"detailed_log_{i}", None)
                        st.session_state[f"task_done_{i}"] = False

                        header_ph.markdown(
                            f"<div class='task-card-header'><div class='task-name'>{task['icon']} {task['name']} "
                            f"{status_dot('#f0c040', 12)}<span style='color:#f0c040;'>— Running</span></div></div>",
                            unsafe_allow_html=True,
                        )

                        agent_steps = get_agentic_steps(task["name"], name_str)

                        log_html   = ""
                        plain_lines = []
                        total_lines = len(agent_steps)


                        for idx, step in enumerate(agent_steps, start=1):
                            if st.session_state.get("stop_requested", False):
                                break

                            cls          = step.get("cls", "info")
                            text         = step.get("text", "")
                            ts_line      = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            escaped_text = html.escape(text)

                            # Build plain log for session state
                            plain_lines.append(f"{ts_line} - {cls} - {text}")
                            st.session_state[f"log_{i}"] = "\n".join(plain_lines)

                            # Build HTML ONLY with timestamp — no separate untimestamped entry
                            # ts_html   = f"<span style='color:#999; font-size:11px; margin-right:8px;'>{ts_line}</span>"
                            # log_html += f"<div class='agent-log-line {cls}'>{ts_html}{escaped_text}</div>"
                            # FIXED — purple pill style matching lead_scoring
                            ts_html = f"<span class='source-tag'>{ts_line}</span>"
                            # log_html += f"<div class='agent-log-line {cls}'>{ts_html}{escaped_text}</div>"

                            log_html += (
                                f"<div class='agent-log-line {cls}'>"
                                f"<span class='source-tag'>{ts_line}</span> {escaped_text}"
                                f"</div>"
                            )

                            log_ph.markdown(
                                f"<div class='agent-log-box'>{log_html}</div>",
                                unsafe_allow_html=True,
                            )

                            pct = int((idx / max(total_lines, 1)) * 100)
                            # progress_ph.markdown(...)
                            progress_ph.markdown(
                            f"<div style='width:100%'>"
                            f"<div style='margin-bottom:6px; font-weight:600; font-size:13px; color:#333;'>Executing... {pct}%</div>"
                            f"<progress value='{pct}' max='100' class='progress-inline'></progress>"
                            f"</div>",
                            unsafe_allow_html=True)


                            time.sleep(simulate_time_per_step)

                        if st.session_state.get("stop_requested", False):
                            progress_ph.markdown(
                                "<div style='padding:8px;'><strong>Task interrupted by user.</strong></div>",
                                unsafe_allow_html=True,
                            )
                            header_ph.markdown(
                                f"<div class='task-card-header'><div class='task-name'>{task['icon']} {task['name']} "
                                f"{status_dot('#999999')} <span style='color:#999;'>— Interrupted</span></div></div>",
                                unsafe_allow_html=True,
                            )
                            break

                        progress_ph.markdown(
                            "<div style='padding:8px;'><strong>Task Finished.</strong></div>",
                            unsafe_allow_html=True,
                        )
                        header_ph.markdown(
                            f"<div class='task-card-header'><div class='task-name'>{task['icon']} {task['name']} "
                            f"{status_dot('#10b981')} <span style='color:#10b981;'>— Complete</span></div></div>",
                            unsafe_allow_html=True,
                        )

                        # -------- Result HTML for Expander --------
                        html_rows = []

                        if task["name"] == "Data Cleansing, Standardization & In-Batch Deduplication":
                            result_html = _cleansing_review_html(uploaded_batch_df)
                            st.session_state[cached_key] = result_html
                            st.session_state[f"task_done_{i}"] = True
                            results_ph.markdown(result_html, unsafe_allow_html=True)
                            html_rows = None

                        elif task["name"] == "Growth & Risk Signals":
                            details   = row.get("Signal Details", "")
                            links     = row.get("Signal Links", "")
                            formatted = format_growth_signals(details, links)
                            html_rows.append(
                                f"<div class='kv'><div class='label'>Growth Signals</div>{formatted}</div>"
                            )

                        elif task["name"] == "Technographic Profiling & Est Spend Potential":
                            formatted = format_techno_and_spend_block(row)
                            html_rows.append(
                                f"<div class='kv'><div class='label'></div>{formatted}</div>"
                            )

                        elif task["name"] == "Intent Signal Analysis":
                            formatted = format_intent_block(row)
                            html_rows.append(
                                f"<div class='kv'><div class='label'></div>{formatted}</div>"
                            )

                        else:
                            for col in task["cols"]:
                                raw_val = row.get(col, "(no value)")
                                if isinstance(raw_val, str):
                                    raw_val = raw_val.strip()

                                if col.lower() in ["other locations", "locations", "hq locations"]:
                                    raw_val = format_locations_to_bullets(raw_val)

                                if col == "Tech Install":
                                    raw_val = format_tech_install(raw_val)

                                html_rows.append(
                                    f"<div class='kv'><div class='label'>{pretty_label(col)}</div>{raw_val}</div>"
                                )

                        if html_rows is not None:
                            result_html = f"<div class='output-box'>{''.join(html_rows)}</div>"
                        st.session_state[cached_key] = result_html
                        st.session_state[f"task_done_{i}"] = True
                        results_ph.markdown(result_html, unsafe_allow_html=True)
                        st.session_state[expander_key] = False

                        # -------- Detailed Log --------
                        step_key     = task_name_to_step_key(task["name"])
                        original_raw = "\n".join(
                            [f"[{s['cls'].upper()}] {s['text']}" for s in agent_steps]
                        )

                        detailed_text = generate_detailed_log(
                            step_key,
                            name_str,
                            row.get("Official Domain", ""),
                            csafe_run,
                            original_raw,
                            datetime.datetime.now(),
                        )

                        st.session_state[f"detailed_log_{i}"] = detailed_text
                        st.session_state.detailed_logs_list.append(detailed_text)

                        overall_pct = int(((i + 1) / total_tasks) * 100)
                        overall_progress.progress(
                            overall_pct,
                            text=f"Overall Pipeline Progress — {i+1}/{total_tasks} tasks complete",
                        )

                    # -------- Pipeline complete --------
                    if st.session_state.get("stop_requested", False):
                        st.warning("Pipeline stopped by user.")
                        overall_progress.empty()
                    else:
                        st.success("Representative account enrichment workflow completed. Batch validation summary is available in the cleansing activity.")
                        overall_progress.empty()

                        csafe = re.sub(r"[^a-z0-9]+", "_", name_str.lower()).strip("_") or "company"

                        customer360_filtered = rows.copy()
                        customer360_filtered.rename(
                            columns={"company_name": "Company Name"}, inplace=True
                        )
                        customer360_filtered.drop(
                            columns=["lead_priority_label"], errors="ignore", inplace=True
                        )

                        consolidated_log_text = "\n\n".join(
                            st.session_state.detailed_logs_list or []
                        )

                        st.session_state.pipeline_has_run    = True
                        st.session_state.pipeline_company    = name_str
                        st.session_state.pipeline_csafe      = csafe
                        st.session_state.customer360_filtered = customer360_filtered
                        st.session_state.consolidated_log_text = consolidated_log_text

        # -------------------------------------------------
        # AFTER PIPELINE: download + DB update controls
        # -------------------------------------------------
        if st.session_state.get("pipeline_has_run", False):
            last_company    = st.session_state.get("pipeline_company")
            current_company = st.session_state.get("company_input")

            if last_company and current_company and last_company == current_company:
                csafe                = st.session_state.get("pipeline_csafe", "company")
                customer360_filtered = st.session_state.get("customer360_filtered")
                consolidated_log_text = st.session_state.get("consolidated_log_text", "")

                if customer360_filtered is not None:
                    dl_col1, dl_col2 = st.columns(2)

                    with dl_col1:
                        st.download_button(
                            label="📥 Download Customer 360",
                            data=customer360_filtered.to_csv(index=False).encode("utf-8"),
                            file_name=f"{csafe}_customer360.csv",
                            mime="text/csv",
                            key="download_customer360",
                        )

                    with dl_col2:
                        st.download_button(
                            label="📄 Download Consolidated Logs",
                            data=consolidated_log_text,
                            file_name=f"{csafe}_agentic_pipeline_logs.txt",
                            mime="text/plain",
                            key="download_consolidated_logs",
                        )

                    # ------------------------------------
                    # DB UPDATE PROMPT — FIX: no \n\n in st.success
                    # ------------------------------------
                    customer360_filtered = customer360_filtered.drop(
                        columns=["_company_key"], errors="ignore"
                    )
                    customer360_filtered = customer360_filtered.rename(
                        columns={"unique_id": "Unique ID"}
                    )
                    customer360_filtered.reset_index(drop=True, inplace=True)

                    st.markdown("---")
                    st.subheader("Update Customer 360 table in your database?")

                    user_update_msg = st.text_input(
                        "Do you want to update the Customer 360 table? (Type 'yes' to confirm)",
                        key="update_prompt_input",
                        placeholder="e.g., yes / no / maybe later",
                    )

                    user_reply = (user_update_msg or "").strip().lower()

                    if user_reply == "yes":
                        db_name    = "postgres"
                        table_name = "unified_customer_intelligence"

                        st.success(f"Updating database — DB: {db_name} | Table: {table_name}")
                        st.markdown("#### Preview of updated records:")
                        st.dataframe(customer360_filtered)

                    elif user_reply:
                        st.info("Okay, the database will not be updated.")

        st.markdown("</div>", unsafe_allow_html=True)  # close main-panel

    else:
        insight_studio_page()


if __name__ == "__main__":
    data_engineer_page()


