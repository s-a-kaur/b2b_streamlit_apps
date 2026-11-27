# data_engineer.py
# Agentic-flavoured pipeline with live background logs + enrichment details

import streamlit as st
import pandas as pd
import time
from typing import Dict, List
import html
import datetime
from zoneinfo import ZoneInfo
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
    padding: 0.35rem 1.5rem 2rem 1.5rem !important;
}

header[data-testid="stHeader"] {height: 0 !important; background: transparent !important;}
[data-testid="stMainBlockContainer"], [data-testid="stMain"] .block-container {padding-top: 0.35rem !important;}
.st-key-hold_batch button, .st-key-trigger_batch button {height:46px !important; min-height:46px !important; width:100%; white-space:nowrap;}
.st-key-hold_batch button p, .st-key-trigger_batch button p {white-space:nowrap; font-size:14px;}
@keyframes batch-spin {to {transform:rotate(360deg);}}
@keyframes batch-pulse {50% {opacity:.35;}}
.batch-spin {animation:batch-spin 1.2s linear infinite;}
.batch-pulse {animation:batch-pulse 1s ease-in-out infinite;}
/* main-panel wrapper */
.main-panel {
    background: #ffffff;
    border-radius: 12px;
    padding: 0 18px 18px;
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


TASKS = [
    {"name": "Website Extraction", "icon": "🌐", "cols": ["Company Name", "Official Website"]},
    {"name": "Entity Resolution & Data Cleansing", "icon": "🧹", "cols": ["Junk Flag (Yes/No)", "Junk Reason", "Status"]},
    {"name": "Firmographic Enrichment", "icon": "🏢", "cols": ["Company Overview", "Industry / Segment", "Country / Market", "Headquarter Location", "Other Locations", "Employee Range", "Revenue Range (USD)", "Founding Year", "Company LinkedIn", "Company Board Line Number"]},
    {"name": "Technographic Profiling & Est Spend Potential", "icon": "🖥️", "cols": ["Tech Stack", "Annual Marketing Spend Range (USD)", "Annual Advertising Spend Range (USD)"]},
    {"name": "Intent Signal Analysis", "icon": "🧠", "cols": ["Advertising Intent Segment", "Intent Score (0-100)", "Intent Recency (Days)"]},
    {"name": "Contact Information Enrichment", "icon": "👥", "cols": [f"Contact {i} {field}" for i in (1,2) for field in ("Name", "Title", "Seniority", "Business Email", "Phone Number", "Email Status")]},
    {"name": "Growth & Risk Signals", "icon": "📈", "cols": ["Growth Signal Category", "Growth Source Headline", "Growth Signal Details", "Growth Signal Timing", "Growth Source Link"]},
]

STEP_LOGS = [['🎯 Initializing Website Extraction Utility Agent.', '🌐 Extracting company websites via Google Search Crawler and LLM ranking...', '🔗 Identifying official domain and key web properties (regional sites, subdomains, social handles).', '✅ Website extracted successfully.'], ['🧩 Performing entity resolution — UID generation, fuzzy matching variants, and deduplication across sources.', '🧹 Checking company names, websites and mandatory fields.', '🔤 Standardizing company names, domains and country values.', '🔎 Checking for duplicate records within the uploaded batch.', '📌 Locking canonical entity records for downstream enrichment.', '🚫 Flagging invalid, junk and duplicate records for exclusion.', '🧪 Reviewing data quality and integrity.', '✅ Cleansing completed — review excluded records in the results panel.'], ['🚀 Initializing Firmographic Enrichment Agent.....', '📞 Hitting vendor firmographic APIs with the canonical Company UID, Name and Domain.', '🏛️ Extracting legal name, founding year, HQ location, and global office footprint.', '👥 Reconciling employee range and revenue bands from multiple data providers.', '🏭 Classifying industry, sub-industry, and key segments', '📰 Crawling company website sections — About Us, Newsroom, Product & Services, Contact Us.', '🧠 Converting unstructured page content into structured company overview and positioning signals.', '🧪 Reviewing data quality and integrity.', '✅ Firmographic snapshot enriched successfully.'], ['🧪 Initializing Technographic + Spend Agent...', '🔌 Hitting technographic vendor APIs and public fingerprints for the detected domains.', '🌐 Running website crawlers to detect e-commerce platforms, advertising pixels, tags and digital channels.', '🗂️ Mapping raw product names into normalized categories (CRM, Marketing Automation, AdTech, E-commerce, Advertising Pixels).', '📊 Assessing digital maturity based on marketing stack depth and advertising technology adoption.', '🌐 Fetching third-party modeled spend ranges for marketing and advertising.', '📊 Normalizing spend buckets into consistent annual ranges for account planning.', '🧪 Reviewing data quality and integrity.', '✅ Technology stack and estimated spend profile prepared'], ['🧠 Initializing Intent Analysis Agent...', '🌐 Fetching intent signals from external vendor data APIs.', '🔍 Processing aggregated behavioral signals across paid social, video advertising, social commerce and customer acquisition.', '📊 Analyzing keyword frequency, recency, and surge patterns from vendor feeds.', '🧠 Leveraging LLM reasoning to contextualize keywords, infer buying themes, and map signals to standardized advertising domains.', '🏷️ Scoring intent strength using vendor-provided models and signal depth.', '🧩 Identifying competing advertising platforms based on observed research behavior.', '⏱️ Determining buying-stage and intent priority tier.', '🧪 Reviewing data quality and integrity.', '✅ Third-party intent signals identified'], ['👥 Initializing Contact Information Enrichment Agent...', '📞 Hitting vendor APIs to retrieve relevant contacts across marketing, advertising, media, growth and e-commerce functions.', '🎯 Prioritizing decision-makers by job function, title and seniority.', '📧 Retrieving business emails and phone numbers.', '🔎 Reviewing contact completeness and available verification status.', '🧩 Consolidating relevant contacts into the account profile.', '✅ Contact information prepared'], ['🛰️ Initializing Growth & Risk Signal Detection Agent for "{company}"...', '📰 Fetching last 12 months of news, press releases, blogs and regulatory disclosures mentioning "{company}".', '🧽 Deduplicating articles and filtering for high-relevance company events.', '🧠 Running LLM-based theme classification using the GTM taxonomy.', '📌 Identifying growth events and strategic initiatives relevant to marketing and advertising.', '📊 Adding context from strategic outlook, customer and market focus, and competitor actions.', '🔗 Attaching source URL, timestamp and theme/sub-theme label to each signal.', '🧪 Reviewing data quality and integrity.', '✅ Prioritized growth signal cards prepared for "{company}".']]

def get_agentic_steps(task_name, company, record=None, batch=None):
    """Describe workbook-backed data processing, not unexecuted vendor requests."""
    i = next(i for i, task in enumerate(TASKS) if task["name"] == task_name)
    total = len(batch) if isinstance(batch, pd.DataFrame) else 0
    accepted = int((~_excluded_mask(batch)).sum()) if total else 0
    excluded = total - accepted
    steps = [
        [
            "Initialize website identification and source-field validation.",
            "Inspect company names, inbound URLs and available domain attributes.",
            "Normalize URL structure and compare company-to-domain consistency.",
            "Review alternate domain evidence and resolve the preferred company website.",
            "Check missing or conflicting website identifiers for review.",
            "Prepare the canonical website reference for downstream enrichment.",
            "Website identification review completed.",
        ],
        [
            "Initialize entity resolution and lead-quality checks.",
            f"Validate {total} incoming company records against mandatory fields.",
            "Normalize company names and compare duplicate name/domain candidates.",
            "Apply the supplied junk flags and documented exclusion reasons.",
            f"Classify {accepted} accepted and {excluded} excluded records.",
            "Retain accepted canonical company IDs for Customer 360 preparation.",
            "Validate reconciliation between incoming, accepted and excluded counts.",
            "Entity resolution and cleansing review completed.",
        ],
        [
            "Initialize firmographic attribute review and mapping.",
            "Check company identity, industry classifications and headquarters evidence.",
            "Standardize location, market, company size and revenue-range formats.",
            "Reconcile company overview and geographical footprint attributes.",
            "Check completeness of founding-year and corporate contact fields.",
            "Apply consistency checks to structured firmographic information.",
            "Prepare the firmographic Customer 360 profile.",
            "Firmographic review completed.",
        ],
        [
            "Initialize technographic and advertising-spend profiling.",
            "Inspect supplied advertising, CRM, analytics and commerce technology fields.",
            "Map technology names to a consistent functional taxonomy.",
            "Review advertising pixels, measurement tags and channel coverage.",
            "Assess technology-stack completeness and platform consistency.",
            "Normalize estimated marketing-spend and advertising-spend ranges separately.",
            "Verify that modeled spend is presented as an estimate, not a confirmed budget.",
            "Prepare unified technographic and spend attributes for Customer 360.",
            "Technographic and spend profiling completed.",
        ],
        [
            "Initialize intent-signal normalization and classification.",
            "Inspect the available intent category and sub-intent columns.",
            "Map interest topics to a standardized advertising-intent taxonomy.",
            "Review relative intent strength where category scores are available.",
            "Associate each category with its supporting sub-intent themes.",
            "Validate the consistency of category scores and underlying topics.",
            "Keep intent strength separate from signal recency for downstream BANT analysis.",
            "Prepare the structured intent profile; omit unavailable score fields.",
            "Intent-signal review completed.",
        ],
        [
            "Initialize marketing contact coverage and role qualification.",
            "Inspect mapped decision-maker names, functions and titles.",
            "Standardize seniority and marketing-relevance classifications.",
            "Check availability and formatting of contact channels.",
            "Review record completeness without assuming email or phone verification.",
            "Associate contact coverage with canonical company identifiers.",
            "Prepare the contact profile for the account view.",
            "Contact enrichment review completed.",
        ],
        [
            "Initialize growth-event evidence review and classification.",
            "Inspect the available growth-event headlines and source references.",
            "Map observed events to growth, expansion and campaign-related themes.",
            "Review source descriptions for company and event relevance.",
            "Check the available timing context without inventing publication dates.",
            "Attach source URLs when supplied; do not infer external verification.",
            "Preserve growth-event context for account research and BANT timing.",
            "Prepare the evidence cards for the account preview.",
            "Growth-signal review completed.",
        ],
    ][i]
    return ([{"cls": "title", "text": f"STEP {i+1} — {task_name}"}]
            + [{"cls": "success" if j == len(steps)-1 else "info", "text": step}
               for j, step in enumerate(steps)]
            + [{"cls": "meta", "text": "Review based on supplied batch fields."}])


def generate_detailed_log(step_key, company_display, website_display="", csafe="", original_raw_log=None, run_ts=None):
    return f"WORKBOOK-BACKED ENRICHMENT ACTIVITY LOG\nTimestamp: {run_ts or datetime.datetime.now()}\nCompany: {company_display}\nTask: {step_key}\nWebsite: {website_display}\n\n{original_raw_log or ''}\n"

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


def _regional_locations(raw):
    parts = re.split(r"[•]", raw.replace("<br>", "\n"))
    if len(parts) < 2:
        return html.escape(raw).replace("\n", "<br>")
    groups = {}
    for part in parts[1:]:
        item = part.strip()
        if not item:
            continue
        low = item.lower()
        region = "US Sites" if re.search(r"\busa\b|united states", low) else "Other Americas" if any(x in low for x in ("canada", "brazil", "mexico")) else "EMEA" if any(x in low for x in ("united kingdom", "switzerland", "germany", "france")) else "APAC" if any(x in low for x in ("india", "singapore", "china", "australia")) else "Other Sites"
        groups.setdefault(region, []).append(item)
    return "".join(f"<div style='margin-top:8px'><b>{region}</b></div>" + "<br>".join("• " + html.escape(item) for item in items) for region, items in groups.items())

def _excluded_mask(batch):
    return batch["Junk Flag (Yes/No)"].fillna("").astype(str).str.strip().str.lower().eq("yes")

def _representative(batch):
    if batch is None or batch.empty or not {"Company Name", "Junk Flag (Yes/No)"}.issubset(batch.columns):
        return pd.DataFrame()
    accepted = batch.loc[~_excluded_mask(batch)]
    preferred = accepted[accepted["Company Name"].astype(str).str.strip().str.lower().eq("alt")]
    return preferred.head(1) if not preferred.empty else accepted.head(1)

def _cleansing_review_html(batch_df):
    """Show exclusions with an explicit status derived from the junk flag."""
    excluded = batch_df.loc[_excluded_mask(batch_df)]
    accepted = len(batch_df) - len(excluded)
    st.session_state["batch_counts"] = (accepted, len(excluded))
    rows = []
    for _, record in excluded.iterrows():
        reason = display_value(record.get("Junk Reason"))
        status = "Excluded"  # The supplied Status column is empty for accepted rows.
        cols = (record.get("Company ID"), record.get("Company Name"), reason, status)
        rows.append("<tr>" + "".join(f"<td>{html.escape(display_value(value))}</td>" for value in cols) + "</tr>")
    body = "".join(rows) or "<tr><td colspan='4'>No exclusions recorded.</td></tr>"
    return ("<div class='output-box'><b>Batch validation summary</b>"
            f"<p>Received: {len(batch_df)} | Accepted: {accepted} | Excluded: {len(excluded)}</p>"
            "<p style='font-size:12px;color:#64748b;'>Accepted records have status: Accepted. "
            "The table below shows cleansing exceptions only.</p>"
            "<div style='overflow-x:auto'><table style='width:100%'>"
            "<thead><tr><th>Company ID</th><th>Company</th><th>Exclusion Reason</th><th>Status</th></tr></thead>"
            f"<tbody>{body}</tbody></table></div></div>")


def _reset_enrichment_state(clear_upload=False, reset_widget=False):
    """Clear the in-session pipeline; the reference Excel file is never an upload."""
    keys = [
        "pipeline_triggered", "pipeline_has_run", "batch_status_override",
        "batch_held", "batch_counts", "stop_requested", "pipeline_company",
        "pipeline_csafe", "customer360_filtered", "consolidated_log_text",
        "batch_received_at", "last_pipeline_run_at", "detailed_logs_list",
        "c360_ingested_batch_key", "c360_session_table",
        "update_prompt_input",
    ]
    if clear_upload:
        keys.extend(["uploaded_df", "active_upload_key", "bundled_input_active"])
    for key in keys:
        st.session_state.pop(key, None)
    for i in range(len(TASKS)):
        for prefix in ("task_done_", "result_html_", "log_", "detailed_log_", "exp_"):
            st.session_state.pop(f"{prefix}{i}", None)
    st.session_state["placeholders"] = {}
    if reset_widget:
        # Changing the key recreates the file uploader with no selected file.
        st.session_state["intake_uploader_generation"] = (
            st.session_state.get("intake_uploader_generation", 0) + 1
        )


def _c360_grouped_preview_html(frame):
    """Single scrollable C360 table, with Excel-like grouped headers in enrichment order."""
    from collections import OrderedDict
    groups = OrderedDict([
        ("Lead Identity & Website", ("#61329a", "#f1e9ff", [
            "Company ID", "Company Name", "Status", "Official Website", "Resolved Official Website",
        ])),
        ("Firmographic Enrichment", ("#2563a6", "#eaf3ff", [
            "Company Overview", "Industry / Segment", "Country / Market", "Headquarter Location",
            "Company City", "Company State", "Other Locations", "Employee Range",
            "Revenue Range (USD)", "Founding Year", "Company LinkedIn", "Company Board Line Number",
        ])),
        ("Technographic & Spend", ("#0c766f", "#e4f8f4", [
            "Marketing / CRM Platforms", "AdTech Platforms", "E-commerce Technology",
            "Advertising Pixels / Tags", "Digital Presence / Channels", "Tech Stack",
            "Estimated Annual Marketing Spend (USD)", "Estimated Annual Marketing Spend Range (USD)",
            "Estimated Annual Advertising Spend (USD)", "Estimated Annual Advertising Spend Range (USD)",
            "Advertising Spend Tier",
        ])),
        ("Intent Signals", ("#a15d0a", "#fff4dc", [
            "Intent Category 1", "Intent Category 1 Score (0-100)",
            "Intent Category 1 Sub-Intent 1", "Intent Category 1 Sub-Intent 2", "Intent Category 1 Sub-Intent 3",
            "Intent Category 2", "Intent Category 2 Score (0-100)",
            "Intent Category 2 Sub-Intent 1", "Intent Category 2 Sub-Intent 2", "Intent Category 2 Sub-Intent 3",
            "Intent Category 3", "Intent Category 3 Score (0-100)",
            "Intent Category 3 Sub-Intent 1", "Intent Category 3 Sub-Intent 2", "Intent Category 3 Sub-Intent 3",
            "Advertising Intent Segment", "Intent Score (0-100)", "Intent Recency (Days)",
        ])),
        ("Contact Enrichment", ("#8b3a72", "#fdebf6", [
            "Contact 1 Name", "Contact 1 Title", "Contact 1 Seniority", "Contact 1 Business Email",
            "Contact 1 Phone Number", "Contact 1 Email Status", "Contact 2 Name", "Contact 2 Title",
            "Contact 2 Seniority", "Contact 2 Business Email", "Contact 2 Phone Number", "Contact 2 Email Status",
        ])),
        ("Growth & Risk Signals", ("#42742d", "#ecf8e7", [
            "Growth Signal Category", "Growth Source Headline", "Growth Signal Details",
            "Growth Signal Timing", "Growth Evidence Source Type", "Growth Source Link",
        ])),
    ])
    used = set()
    sections = []
    for label, (dark, light, names) in groups.items():
        columns = [name for name in names if name in frame.columns and name not in used]
        if columns:
            sections.append((label, dark, light, columns))
            used.update(columns)
    remainder = [name for name in frame.columns if name not in used and not name.startswith("_")]
    if remainder:
        sections.append(("Other Customer 360 Attributes", "#475569", "#f1f5f9", remainder))

    first = ''.join(
        f'<th class="group" colspan="{len(cols)}" style="background:{dark}">{html.escape(label)}</th>'
        for label, dark, light, cols in sections
    )
    second = ''.join(
        f'<th class="field" style="background:{light}">{html.escape(name)}</th>'
        for _, dark, light, cols in sections for name in cols
    )
    ordered = [name for _, _, _, cols in sections for name in cols]
    rows = []
    for _, record in frame.iterrows():
        cells = []
        for name in ordered:
            value = record.get(name)
            formatted = html.escape(display_value(value))
            if name in ("Official Website", "Resolved Official Website", "Growth Source Link", "Company LinkedIn"):
                url = str(value).strip() if pd.notna(value) else ""
                if url.startswith(("https://", "http://")):
                    formatted = f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(url)}</a>'
            cells.append(f'<td>{formatted}</td>')
        rows.append('<tr>' + ''.join(cells) + '</tr>')
    return f"""
    <style>
      .c360-preview-wrap {{max-width:100%;overflow:auto;max-height:460px;border:1px solid #dce3ed;border-radius:11px;background:white;margin:8px 0 16px;}}
      .c360-preview-table {{border-collapse:separate;border-spacing:0;width:max-content;min-width:100%;font-family:Inter,Arial,sans-serif;}}
      .c360-preview-table th,.c360-preview-table td {{border-right:1px solid #edf0f5;border-bottom:1px solid #e8ecf3;padding:10px 12px;text-align:left;vertical-align:top;min-width:165px;max-width:280px;overflow-wrap:anywhere;white-space:normal;font-size:11px;line-height:1.5;}}
      .c360-preview-table th.group {{color:white;font-size:12px;font-weight:750;letter-spacing:.2px;position:sticky;top:0;z-index:3;}}
      .c360-preview-table th.field {{color:#263142;font-size:11px;font-weight:700;position:sticky;top:36px;z-index:2;}}
      .c360-preview-table tr:nth-child(even) td {{background:#fafbff;}}
      .c360-preview-table tr:hover td {{background:#f5f0ff;}}
      .c360-preview-table a {{color:#7500c0;text-decoration:underline;}}
    </style>
    <div class="c360-preview-wrap"><table class="c360-preview-table">
      <thead><tr>{first}</tr><tr>{second}</tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>
    """


def data_engineer_page():
    try:
        st.set_page_config(
            page_title="B2B Growth Intelligence — Admin Console", layout="wide"
        )
    except Exception:
        pass

    st.markdown(_CSS, unsafe_allow_html=True)
    st.session_state.setdefault("intake_uploader_generation", 0)

    # ------------------------------------
    # Read Excel path from environment
    # ------------------------------------
    from pathlib import Path
    BASE_DIR = Path(__file__).resolve().parent
    # No bundled workbook is loaded as an active intake batch.

    customer360_df = pd.DataFrame()
    uploaded_batch_df = st.session_state.get("uploaded_df")

    simulate_time_per_step = 0.30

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
                        key=f"data_file_uploader_{st.session_state['intake_uploader_generation']}",
                    )

                    if uploaded_file is not None:
                        if st.button("Clear Uploaded Batch", key="clear_uploaded_batch", use_container_width=True):
                            _reset_enrichment_state(clear_upload=True, reset_widget=True)
                            st.rerun()
                        try:
                            upload_key = (
                                uploaded_file.name,
                                uploaded_file.size,
                                uploaded_file.getvalue()[:128],
                            )
                            if st.session_state.get("active_upload_key") != upload_key:
                                if uploaded_file.name.lower().endswith((".xlsx", ".xls")):
                                    workbook = pd.ExcelFile(uploaded_file)
                                    sheet = "Customer360" if "Customer360" in workbook.sheet_names else workbook.sheet_names[0]
                                    batch = pd.read_excel(workbook, sheet_name=sheet)
                                else:
                                    batch = pd.read_csv(uploaded_file)

                                required = {"Company Name", "Junk Flag (Yes/No)"}
                                missing = required - set(batch.columns)
                                if missing:
                                    st.error("Uploaded file is missing required columns: " + ", ".join(sorted(missing)))
                                    _reset_enrichment_state(clear_upload=True)
                                else:
                                    # Derive consistent review statuses from the supplied junk flag.
                                    # The original Excel has empty Status cells for accepted rows.
                                    junk = batch["Junk Flag (Yes/No)"].fillna("").astype(str).str.strip().str.lower()
                                    batch["Status"] = junk.map(lambda flag: "Excluded" if flag == "yes" else "Accepted")
                                    _reset_enrichment_state(clear_upload=True)
                                    st.session_state["uploaded_df"] = batch
                                    st.session_state["active_upload_key"] = upload_key
                                    st.session_state["batch_received_at"] = datetime.datetime.now()
                                    st.session_state["company_input"] = "ALT"
                        except Exception as exc:
                            _reset_enrichment_state(clear_upload=True)
                            st.error(f"Could not read uploaded file: {exc}")
                    else:
                        # No explicit upload: no active intake batch, even if the
                        # reference workbook is committed in Files/ for lead scoring.
                        if st.session_state.get("active_upload_key") is not None or st.session_state.get("pipeline_has_run"):
                            _reset_enrichment_state(clear_upload=True)

                st.markdown("<br>", unsafe_allow_html=True)

                if st.session_state.scope == "score":
                    # Daily lead list starts with today's date in India.
                    latest_batch_date = datetime.datetime.now(ZoneInfo("Asia/Kolkata")).date()
                    lead_list_options = [
                        (latest_batch_date - datetime.timedelta(days=i)).strftime("%d %b %Y")
                        + " — Daily Enriched Leads"
                        for i in range(5)
                    ]

                    current_lead_list = st.session_state.get(
                        "lead_list_name", lead_list_options[0]
                    )
                    if current_lead_list not in lead_list_options:
                        current_lead_list = lead_list_options[0]
                        st.session_state["lead_list_name"] = current_lead_list
                    if st.session_state.get("lead_list_select") not in lead_list_options:
                        st.session_state["lead_list_select"] = current_lead_list
                    default_idx = lead_list_options.index(current_lead_list)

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
                    st.session_state.setdefault("company_input", "ALT")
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

    # ---------------------------
    # --- MAIN PANEL ---
    # ---------------------------
    if st.session_state.main_view == "lead":

        if st.session_state.scope == "score":
            try:
                lead_scoring_page()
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
            "advertising intent, contact, and growth signal enrichment. Each step provides full transparency into agent execution, "
            "data validation, and explainability outputs — ensuring a trusted foundation before downstream lead scoring, "
            "prioritization, and product recommendation."
            "</p>",
            unsafe_allow_html=True,
        )

        # Portfolio overview is separate from the current uploaded lead batch.
        # Yesterday is the configured display cadence, not an audited run log.
        local_today = datetime.datetime.now(ZoneInfo("Asia/Kolkata")).date()
        previous_day = local_today - datetime.timedelta(days=1)
        overview_last_run_date = previous_day.strftime("%d %b %Y")
        st.markdown(
            f"""<div style="margin-bottom:16px;">
                <div style="font-size:23px;font-weight:700;color:#7500c0;margin-bottom:5px;">
                    Lead Intake &amp; Enrichment Overview
                </div>
                <div style="font-size:12px;color:#94a3b8;font-weight:400;">
                    Last scheduled pipeline run: Yesterday ({overview_last_run_date})
                </div>
            </div>""",
            unsafe_allow_html=True,
        )
        total_leads = 7000
        enriched_leads = 6500
        bant_leads = 5000
        high_priority_leads = 2500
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
        .sfdc-batch {max-width:1250px;margin:0 0 8px 0;}
        .sfdc-actions {max-width:1250px;margin:0;}
        @media(max-width:850px){.sfdc-kpis{grid-template-columns:repeat(2,minmax(0,1fr));}}
        </style>
        <div class="sfdc-dashboard">
          <div class="sfdc-kpis">
            <div class="sfdc-kpi"><div class="sfdc-kpi-top"><span class="sfdc-icon"><svg viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/></svg></span><span class="sfdc-pct">100%</span></div><div class="sfdc-number">__TOTAL__</div><div class="sfdc-label">Total Leads</div></div>
            <div class="sfdc-kpi"><div class="sfdc-kpi-top"><span class="sfdc-icon"><svg viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/></svg></span><span class="sfdc-pct">__ENRICHED_PCT__</span></div><div class="sfdc-number">__ENRICHED__</div><div class="sfdc-label">Clean &amp; Enriched Leads <span class="sfdc-help" title="Standardized, quality-checked and enriched records, excluding junk and unusable leads.">i</span></div></div>
            <div class="sfdc-kpi"><div class="sfdc-kpi-top"><span class="sfdc-icon"><svg viewBox="0 0 24 24"><path d="M4 6h16M4 12h10M4 18h7"/><path d="m17 16 2 2 3-4"/></svg></span><span class="sfdc-pct">__BANT_PCT__</span></div><div class="sfdc-number">__BANT__</div><div class="sfdc-label">BANT-Prioritized <span class="sfdc-help" title="Leads evaluated and ranked using Budget, Authority, Need and Timeline signals. Percentage of clean and enriched leads.">i</span></div></div>
            <div class="sfdc-kpi"><div class="sfdc-kpi-top"><span class="sfdc-icon"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/></svg></span><span class="sfdc-pct">__HIGH_PCT__</span></div><div class="sfdc-number">__HIGH__</div><div class="sfdc-label">High-Priority Leads <span class="sfdc-help" title="Highest-ranked leads selected for priority sales outreach based on BANT scores. Percentage of clean and enriched leads.">i</span></div></div>
          </div>
        </div>
        """
        dashboard_html = (dashboard_html
            .replace("__TOTAL__", f"{total_leads:,}")
            .replace("__ENRICHED__", f"{enriched_leads:,}")
            .replace("__BANT__", f"{bant_leads:,}")
            .replace("__HIGH__", f"{high_priority_leads:,}")
            .replace("__ENRICHED_PCT__", f"{enriched_leads / total_leads:.1%}")
            .replace("__BANT_PCT__", f"{bant_leads / enriched_leads:.1%}")
            .replace("__HIGH_PCT__", f"{high_priority_leads / enriched_leads:.1%}")
        )
        st.markdown(dashboard_html, unsafe_allow_html=True)

        launch_clicked = False
        uploaded_batch = st.session_state.get("uploaded_df")
        has_batch = (
            st.session_state.get("active_upload_key") is not None
            and isinstance(uploaded_batch, pd.DataFrame)
            and not uploaded_batch.empty
        )
        batch_card = st.empty()
        def render_batch_card(status):
            if not has_batch:
                return
            count = len(uploaded_batch)
            filename = html.escape(st.session_state["active_upload_key"][0])
            received = st.session_state.setdefault("batch_received_at", datetime.datetime.now()).strftime("%d %b %Y, %H:%M")
            states = {
                "waiting": ("Lead Batch Ready for Enrichment", "Ready", f"{count:,} leads received. Start the pipeline to review cleansing and enrichment.", "#7500c0", "#f0e7ff", "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"),
                "held": ("Lead Batch On Hold", "On hold", f"{count:,} leads on hold. No processing has started.", "#b45309", "#fff1dc", "M9 5H6v14h3zM18 5h-3v14h3z"),
                "processing": ("Processing Lead Batch", "Processing", f"{count:,} leads moving through cleansing and enrichment.", "#7500c0", "#f0e7ff", "M20 4v6h-6M20 10a8 8 0 1 0 0 5"),
                "complete": ("Lead Batch Processing Complete", "Completed", f"{count:,} leads reviewed through cleansing and enrichment.", "#15803d", "#e5f5eb", "M8 12l3 3 5-6M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0"),
                "stopped": ("Lead Batch Processing Stopped", "Stopped", "Processing did not complete. Run again to retry.", "#b45309", "#fff1dc", "M6 6h12v12H6z"),
            }
            title, badge, desc, color, tint, path = states[status]
            def tile(label, value, fg="#21152b"):
                return f'<div style="flex:1;min-width:110px;background:#fff;border:1px solid #eee6f5;border-radius:9px;padding:8px 12px;"><div style="font-size:13px;color:#64748b;">{label}</div><div style="font-size:16px;font-weight:750;color:{fg};overflow-wrap:anywhere;">{value}</div></div>'
            tiles = tile("Leads received", f"{count:,}", "#7500c0") + tile("Source file", filename) + tile("Received on", received)
            if status == "complete":
                accepted, excluded = st.session_state.get("batch_counts", (0, 0))
                tiles += '</div><div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:10px;">' + tile("Received", f"{count:,}") + tile("Accepted &amp; enriched", f"{accepted:,}", "#15803d") + tile("Excluded in cleansing", f"{excluded:,}", "#b91c1c")
            pulse = "batch-pulse" if status == "processing" else ""
            batch_card.markdown(f"""
<div style="max-width:1250px;border:1px solid #e2d3f5;border-left:4px solid {color};border-radius:14px;background:linear-gradient(120deg,#faf5ff,#ffffff);padding:16px 20px;margin:4px 0;box-shadow:0 3px 12px #6b00b80a;">
<div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;">
<div style="width:46px;height:46px;border-radius:12px;background:{tint};color:{color};display:grid;place-items:center;flex-shrink:0;"><svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg></div>
<div style="flex:1;min-width:180px;"><div style="font-size:11px;font-weight:700;color:{color};letter-spacing:1px;">LEAD INTAKE</div><div style="font-size:20px;font-weight:750;color:#21152b;">{title}</div><div style="font-size:13px;color:#64748b;">{desc}</div></div>
<span style="background:{tint};color:{color};padding:6px 12px;border-radius:20px;font-size:12px;font-weight:650;"><span class="{pulse}">&#9679;</span> {badge}</span>
</div>
<div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:12px;">{tiles}</div>
</div>
""", unsafe_allow_html=True)
        if has_batch:
            # A new browser session starts in Ready status; only an actual pipeline
            # execution can set the completion state.
            is_complete = bool(st.session_state.get("pipeline_has_run", False))
            status = ("complete" if is_complete else
                      "stopped" if st.session_state.get("batch_status_override") == "stopped" else
                      "waiting")
            render_batch_card(status)

            # One clearly defined action at each phase, rather than overlapping
            # Hold/Trigger/Run Again/Stop buttons.
            action_col, reset_col, _ = st.columns([1.8, 1.5, 6.7])
            with action_col:
                action_label = "↻ Run Enrichment Again" if is_complete else "▶ Run Enrichment"
                if st.button(action_label, key="start_enrichment", type="primary", use_container_width=True):
                    _reset_enrichment_state(clear_upload=False)
                    st.session_state["pipeline_triggered"] = True
                    launch_clicked = True
            if is_complete:
                with reset_col:
                    if st.button("Reset Results", key="reset_enrichment", use_container_width=True):
                        _reset_enrichment_state(clear_upload=False)
                        st.rerun()

        if not has_batch:
            st.info("No lead batch uploaded.")
            st.markdown("</div>", unsafe_allow_html=True)
            return

        # Keep completed step outputs available during normal widget reruns.
        # Do not run the pipeline merely because a file has been loaded.
        representative = _representative(uploaded_batch_df)
        if representative.empty:
            st.session_state["batch_status_override"] = "stopped"
            render_batch_card("stopped")
            st.warning("Upload an enriched batch with Company Name and Junk Flag (Yes/No), including at least one accepted company.")
            return
        selected_company = str(representative.iloc[0]["Company Name"])
        st.session_state["company_input"] = selected_company
        st.info(f"Batch-level workflow: {len(uploaded_batch_df):,} uploaded records. Account enrichment preview: {selected_company}.")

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
                "Entity Resolution & Data Cleansing": "🧹 View Cleansing Exceptions & Review Table",
                "Website Extraction":                              "🌐 View Extracted Website",
                "Firmographic Enrichment":                         "🏢 View Firmographic Profile",
                "Technographic Profiling & Est Spend Potential":   "🖥️ View Tech Stack & Spend Potential",
                "Intent Signal Analysis":                          "🧠 View Intent Signals & Keywords",
                "Contact Information Enrichment": "👥 View Contact Information",
                "Growth & Risk Signals": "📈 View Growth Signals",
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
            st.session_state.pop("batch_status_override", None)
            st.session_state.pipeline_has_run = False
            render_batch_card("processing")
            st.session_state.stop_requested = False

            if not selected_company or not str(selected_company).strip():
                st.session_state["batch_status_override"] = "stopped"
                render_batch_card("stopped")
                st.warning("Please enter a company name before launching.")
            else:
                name_str = str(selected_company).strip()

                rows = representative.copy()
                if rows.empty:
                    st.session_state["batch_status_override"] = "stopped"
                    render_batch_card("stopped")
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

                        agent_steps = get_agentic_steps(task["name"], name_str, row, uploaded_batch_df)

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

                        if task is TASKS[1]:
                            result_html = _cleansing_review_html(uploaded_batch_df)
                            html_rows = None

                        elif task is TASKS[4]:
                            html_rows.append("<div class='kv'><div class='label'>Advertising Intent Categories &amp; Sub-Intents</div>")
                            for category_idx in (1, 2, 3):
                                category = row.get(f"Intent Category {category_idx}")
                                if pd.isna(category) or not str(category).strip():
                                    continue
                                intent_value = row.get(f"Intent Category {category_idx} Score (0-100)")
                                score_display = f" ({int(intent_value)}/100)" if pd.notna(intent_value) else ""
                                subtopics = [row.get(f"Intent Category {category_idx} Sub-Intent {j}") for j in (1, 2, 3)]
                                subtopics = [html.escape(str(t)) for t in subtopics if pd.notna(t) and str(t).strip()]
                                sub_html = "".join(f"<li>{t}</li>" for t in subtopics)
                                html_rows.append(f"<details style='padding:8px 0;border-bottom:1px solid #e5e7eb'><summary style='cursor:pointer;font-weight:650;color:#334155'>{html.escape(str(category))}{score_display}</summary><ul style='margin:8px 0'>{sub_html}</ul></details>")
                            recency = row.get("Intent Recency (Days)")
                            if pd.notna(recency):
                                html_rows.append(f"<div style='color:#64748b;font-size:12px;margin-top:6px'>Last intent activity: {html.escape(display_value(recency))} days ago</div>")
                            html_rows.append("</div>")
                        elif task is TASKS[5]:
                            fields = ("Name", "Phone Number", "Business Email", "Title", "Seniority")
                            contacts = [j for j in (1,2) if pd.notna(row.get(f"Contact {j} Name"))]
                            cells = "".join("<tr>" + "".join(f"<td>{html.escape(display_value(row.get(f'Contact {j} {field}')))}</td>" for field in fields) + "</tr>" for j in contacts)
                            html_rows.append(f"<b>{len(contacts)} contacts retrieved</b><div style='overflow-x:auto'><table style='width:100%;margin-top:10px'><thead><tr><th>Name</th><th>Phone Number</th><th>Email</th><th>Job Title</th><th>Seniority</th></tr></thead><tbody>{cells}</tbody></table></div>")

                        elif task is TASKS[6]:
                            # Render only source-supported article details. Some demo URLs
                            # use reserved .test domains and are not independently verified.
                            headline = row.get("Growth Source Headline")
                            detail = row.get("Growth Signal Details")
                            category = row.get("Growth Signal Category")
                            timing = row.get("Growth Signal Timing")
                            source_link = row.get("Growth Source Link")
                            html_rows.append("<div class='kv'><div class='label'>Growth News &amp; Source Evidence</div>")
                            if pd.notna(headline) and str(headline).strip():
                                html_rows.append(f"<div style='font-size:15px;font-weight:750;color:#1f2937;margin:8px 0'>{html.escape(str(headline))}</div>")
                            if pd.notna(category) and str(category).strip():
                                html_rows.append(f"<div style='color:#7500c0;font-size:12px;font-weight:650'>Theme: {html.escape(str(category))}</div>")
                            if pd.notna(detail) and str(detail).strip():
                                html_rows.append(f"<p style='line-height:1.55;color:#475569'>{html.escape(str(detail))}</p>")
                            if pd.notna(timing) and str(timing).strip():
                                html_rows.append(f"<div style='color:#64748b;font-size:12px'>Event timing: {html.escape(str(timing))}</div>")
                            if pd.notna(source_link) and str(source_link).strip().startswith(("https://", "http://")):
                                from urllib.parse import urlsplit
                                link = str(source_link).strip()
                                parsed = urlsplit(link)
                                if parsed.scheme in ("http", "https") and parsed.netloc:
                                    safe_link = html.escape(link, quote=True)
                                    html_rows.append(f"<div style='margin-top:12px'><b>Source:</b> <a href='{safe_link}' target='_blank' rel='noopener noreferrer'>View source article ↗</a></div>")
                                    if parsed.hostname and parsed.hostname.endswith(".test"):
                                        html_rows.append("<div style='font-size:11px;color:#94a3b8'>Source URL provided in the sample workbook; the link is not a verified public article.</div>")
                            html_rows.append("</div>")
                        else:
                            for col in task["cols"]:
                                raw = row.get(col)
                                val = html.escape(display_value(raw))
                                if col == "Tech Stack" and pd.notna(raw):
                                    val = format_tech_install(str(raw))
                                elif col == "Other Locations" and pd.notna(raw):
                                    val = _regional_locations(str(raw))
                                elif col.endswith("Spend (USD)") and pd.notna(raw):
                                    val = f"${float(raw):,.0f}"
                                html_rows.append(f"<div class='kv'><div class='label'>{html.escape(col)}</div>{val}</div>")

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
                            row.get("Official Website", ""),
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
                        st.session_state["batch_status_override"] = "stopped"
                        render_batch_card("stopped")
                        st.warning("Pipeline stopped by user.")
                        overall_progress.empty()
                    else:
                        st.success("Enrichment review complete. Accepted account profiles and cleansing exceptions are available for export.")
                        overall_progress.empty()

                        csafe = re.sub(r"[^a-z0-9]+", "_", name_str.lower()).strip("_") or "company"

                        customer360_filtered = uploaded_batch_df.loc[~_excluded_mask(uploaded_batch_df)].copy()
                        customer360_filtered.rename(
                            columns={"company_name": "Company Name"}, inplace=True
                        )
                        customer360_filtered.drop(
                            columns=["lead_priority_label"], errors="ignore", inplace=True
                        )
                        # Remove internal processing and junk-related columns from Customer 360
                        columns_to_remove = [
                            "Junk Flag (Yes/No)",
                            "Junk Reason",
                            "Lead Processing Status",
                            "Additional Growth Signal",
                            "Additional Growth Signal Timing",
                        ]

                        customer360_filtered.drop(
                            columns=columns_to_remove,
                            errors="ignore",
                            inplace=True
                        )

                        consolidated_log_text = "\n\n".join(
                            st.session_state.detailed_logs_list or []
                        )

                        st.session_state.pipeline_has_run    = True
                        st.session_state["last_pipeline_run_at"] = datetime.datetime.now()
                        render_batch_card("complete")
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
                            file_name="accepted_batch_customer360.csv",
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
                    # CUSTOMER 360: PREVIEW -> CONFIRM -> SESSION INGESTION
                    # ------------------------------------
                    c360_preview_df = customer360_filtered.drop(
                        columns=["_company_key"], errors="ignore"
                    ).rename(columns={"unique_id": "Unique ID"}).reset_index(drop=True)

                    st.markdown("---")
                    batch_key = st.session_state.get("active_upload_key")
                    already_ingested = st.session_state.get("c360_ingested_batch_key") == batch_key
                    if already_ingested:
                        st.success(
                            f"Successfully enriched and ingested {len(c360_preview_df):,} accepted leads "
                            "into the Customer 360 table."
                        )
                    else:
                        st.subheader("Customer 360 Ingestion Review")
                        st.markdown(
                            f"**Customer 360 Preview** · {len(c360_preview_df):,} accepted accounts. "
                            "Fields are grouped by enrichment stage; scroll horizontally to review."
                        )
                        # Only one table: full C360 data with grouped and color-coded headers.
                        # Render the full HTML document as HTML, not Markdown. The
                        # multiline, indented markup otherwise appears as raw code/text.
                        import streamlit.components.v1 as components
                        components.html(
                            _c360_grouped_preview_html(c360_preview_df),
                            height=545,
                            scrolling=True,
                        )
                        if st.button(
                            "Confirm & Add to Customer 360",
                            key="confirm_c360_ingestion",
                            type="primary",
                        ):
                            # The demo has no configured PostgreSQL connector; retain in session.
                            st.session_state["c360_session_table"] = c360_preview_df.copy()
                            st.session_state["c360_ingested_batch_key"] = batch_key
                            st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)  # close main-panel

    else:
        insight_studio_page()


if __name__ == "__main__":
    data_engineer_page()


