import pandas as pd
import re, html, os, time
from typing import List, Dict
import streamlit as st
import streamlit.components.v1 as components
import datetime
from pathlib import Path
import textwrap


BASE_DIR = Path(__file__).resolve().parent
FILES_DIR = BASE_DIR / "Files"
ACCOUNT_SUMMARY_PATH   = FILES_DIR / "account_summary.xlsx"
RECOMMENDATIONS_PATH   = FILES_DIR / "recommendations.xlsx"

# --------------------------------------------------
# CSS (Combined from both files)
# --------------------------------------------------
st.markdown(
    """
<style>
/* ===== PAGE HEADER ===== */
.page-title {
    font-size: 1.8rem;
    font-weight: 700;
    margin-bottom: 4px;
}
.page-desc {
    color: #555;
    font-size: 0.95rem;
    margin-bottom: 20px;
}

/* ===== AGENT LOG BOX ===== */
.agent-log-box {
    background: #faf4ff;
    border-radius: 8px;
    border: 1px dashed #d7c6ff;
    padding: 12px 14px;
    font-size: 13px;
    color: #3b2a6f;
    margin-bottom: 16px;
}
.agent-log-line { margin-bottom: 4px; }

.agent-log-line.title {
    font-weight: 700;
    color: #6b00b8;
    margin-bottom: 6px;
}

.step-label { color: #6b00b8; font-weight: 700; }
.agent-log-line.info { color: #4a3b8f; }
.agent-log-line.success { color: #1b7f3b; }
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
.agent-log-empty { color: #999; font-style: italic; }

/* ===== TASK CARD ===== */
.task-card {
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    margin-bottom: 20px;
    background-color: #ffffff;
    box-shadow: 0 1px 3px 0 rgba(0,0,0,0.05);
    padding: 15px;
}
.task-card-header { display: flex; align-items: center; margin-bottom: 10px; }
.task-name {
    font-weight: 600;
    font-size: 1.05rem;
    color: #1f2937;
    display: flex;
    align-items: center;
    gap: 6px;
}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<style>
/* ===== SIDEBAR ===== */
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
    background: linear-gradient(to bottom, #f7f7f9 0%, #f7f7f9 60%, #f1f1f4 60%, #f1f1f4 100%);
}
.sidebar-header { display: flex; align-items: center; gap: 10px; margin-bottom: 18px; }
.sidebar-logo-img {
    width: 44px; height: 44px; border-radius: 12px; background: #fff;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 2px 6px rgba(0,0,0,0.06);
}
.sidebar-logo-img img { width: 32px; height: auto; }
.sidebar-title-block { display: flex; flex-direction: column; font-weight: 800; color: #18181b; }
.sidebar-title-block span { font-size: 1.5rem !important; font-weight: 800 !important; color: #18181b !important; line-height: 1.2; letter-spacing: -0.3px; }
.scope-title { color: #6b00b8; font-weight: 700; font-size: 0.9rem; }

.sidebar-user-inline { display: flex; align-items: center; gap: 8px; padding-top: 6px; }
.sidebar-user-avatar-inline {
    width: 32px; height: 32px; border-radius: 50%; background: #f3ecff;
    border: 1px solid #d3c3ff; display: flex; align-items: center; justify-content: center;
    font-size: 18px; color: #8b6cff;
}
.sidebar-user-name-inline { font-weight: 600; color: #6b00b8; font-size: 0.9rem; }
.sidebar-user-name-inline span { font-weight: 700; }
.sidebar-user-role-inline { color: #666; font-size: 0.85rem; margin-top: 2px; }

.sidebar-logout-wrapper { width: 100%; display: flex; justify-content: center; margin-top: 10px; }
.sidebar-logout-wrapper button { min-width: 120px; }
.stButton > button { white-space: nowrap !important; }

/* ===== FILE UPLOADER ===== */
div[data-testid="stFileUploader"] > label { color: #6b00b8 !important; font-weight: 600 !important; }
div[data-testid="stFileUploader"] { background: #fff; border: 1px solid #dcdcdc; border-radius: 10px; padding: 10px 12px 14px; }
div[data-testid="stFileUploader"] section[data-testid="stFileUploaderDropzone"] { border: none !important; background: transparent !important; padding: 6px !important; }
div[data-testid="stFileUploader"] section[data-testid="stFileUploaderDropzone"] span { font-size: 0.9rem !important; }
div[data-testid="stFileUploader"] button { background-color: #6b00b8 !important; color: white !important; border-radius: 8px !important; padding: 6px 14px !important; border: none !important; }
div[data-testid="stFileUploader"] button:hover { background-color: #54008f !important; }

/* Progress bar */
progress.progress-inline {
    width: 100%;
    height: 8px;
    border-radius: 4px;
    border: none;
    background: #f3f4f6;
}
progress.progress-inline::-webkit-progress-bar {
    background: #f3f4f6;
    border-radius: 4px;
}
progress.progress-inline::-webkit-progress-value {
    background: #6b00b8;
    border-radius: 4px;
}
progress.progress-inline::-moz-progress-bar {
    background: #6b00b8;
    border-radius: 4px;
}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<style>
/* Output Box Styling */
.output-box {
    background-color: #ffffff;
    border-radius: 8px;
    padding: 12px;
    margin-top: 10px;
    border: 1px solid #eef0f2;
}
.output-box ul {
    margin-top: 5px;
    margin-bottom: 0;
    padding-left: 20px;
}
.output-box li {
    margin-bottom: 4px;
    font-size: 13px;
    color: #4b5563;
}

.kv .label {
    font-weight: 700;
    font-size: 1.05rem;
    color: #1f2937;
    display: block;
    margin-bottom: 5px;
}
.small-muted {
    font-size: 12px;
    color: #6b7280;
    margin-bottom: 10px;
}

/* ===== PRIORITIZATION TABLE ===== */
.prioritization-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;
    line-height: 1.4;
    color: #374151;
    min-width: 1400px;
}

.prioritization-table thead th {
    background-color: #f9fafb;
    color: #4b5563;
    font-weight: 600;
    padding: 12px 16px;
    text-align: left;
    border-bottom: 2px solid #e5e7eb;
    position: sticky;
    top: 0;
    z-index: 10;
}

.prioritization-table tbody tr {
    border-bottom: 1px solid #f3f4f6;
    transition: background-color 0.15s ease;
}

.prioritization-table tbody tr:hover {
    background-color: #f9fafb;
}

.prioritization-table tbody td {
    padding: 12px 16px;
    vertical-align: top;
}

.prioritization-table .col-idx {
    width: 20px;
    font-size: 12px;
    color: #9ca3af;
    padding-right: 0;
}

.prioritization-table .col-priority {
    width: 80px;
}

.priority-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 4px 10px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    line-height: 1;
}

.priority-high {
    background-color: #d1fae5;
    color: #065f46;
    border: 1px solid #34d399;
}
.priority-medium {
    background-color: #fffbeb;
    color: #92400e;
    border: 1px solid #fcd34d;
}
.priority-low {
    background-color: #fee2e2;
    color: #991b1b;
    border: 1px solid #f87171;
}

.prioritization-table .col-rationale {
    min-width: 300px;
}

.scrollable-table-wrapper {
    overflow-x: auto;
    max-height: 500px;
    overflow-y: auto;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    margin-top: 10px;
}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<style>
/* ===== CAPABILITY CHIPS ===== */
.cap-chip {
    display: inline-block; padding: 4px 10px; border-radius: 999px;
    font-size: 11px; font-weight: 600;
    background: linear-gradient(135deg, #eef2ff, #e0e7ff);
    color: #4338ca; border: 1px solid #c7d2fe;
    margin: 3px 5px 3px 0; white-space: nowrap;
}

/* ===== PRODUCT CARDS ===== */
.product-card {
    border: 2px solid #e5e7eb; border-radius: 14px; padding: 16px;
    background: white; box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    height: 360px; min-height: 360px; max-height: 360px;
    display: flex; flex-direction: column;
    transition: all 0.3s ease; position: relative; overflow: hidden; margin-bottom: 18px;
}
.product-card::before {
    content:''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg, #667eea, #764ba2);
    transform: scaleX(0); transition: transform 0.3s ease;
}
.product-card:hover::before { transform: scaleX(1); }
.product-card:hover { transform: translateY(-3px); box-shadow: 0 8px 24px rgba(102,126,234,0.15); border-color: #667eea; }

.card-header { display: flex; align-items: flex-start; gap: 12px; margin-bottom: 12px; }

.card-icon {
    width: 40px; height: 40px; border-radius: 10px;
    background: #f0f0f5;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px; flex-shrink: 0;
}
.card-title-section { flex: 1; min-width: 0; }
.product-title { font-weight: 700; font-size: 0.92rem; color: #111827; line-height: 1.3; margin-bottom: 6px; }
.product-meta { display: flex; gap: 6px; flex-wrap: wrap; }
.meta-line-compact {
    font-size: 10.5px;
    color: #6b7280;
    margin-bottom: 3px;
    line-height: 1.5;
}

.meta-line-compact strong {
    font-weight: 600;
    color: #374151;
    margin-right: 4px;
}
.product-desc { font-size: 0.8rem; color: #6b7280; line-height: 1.4; margin-bottom: 10px; font-style: italic; }
.product-benefits { font-size: 0.8rem; color: #4b5563; line-height: 1.5; margin-bottom: 10px; flex: 1; overflow-y: auto; }
.product-benefits ul { margin: 0; padding-left: 16px; }
.product-benefits li { margin-bottom: 4px; }
.product-link { display: inline-flex; align-items: center; gap: 5px; font-size: 0.75rem; color: #667eea; text-decoration: none; font-weight: 600; margin-bottom: 10px; transition: all 0.2s ease; }
.product-link:hover { color: #764ba2; gap: 7px; }
.product-footer { margin-top: auto; padding-top: 10px; border-top: 1px dashed #e5e7eb; display: flex; flex-wrap: wrap; gap: 5px; }

</style>
""",
    unsafe_allow_html=True,
)

st.markdown("""
<style>
/* ===== UNIFIED TABLE SYSTEM ===== */
:root {
  --table-font: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  --table-bg: #ffffff;
  --table-border: #e2e8f0;
  --header-bg: #f9fafb;
  --header-text: #64748b;
  --row-alt: #f8fafc;
  --row-hover: #f5f3ff;
  --accent: #7c3aed;
  --text: #0f172a;
  --muted: #64748b;
}

/* Table Container */
.unified-table-card {
  background: var(--table-bg);
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.05);
  overflow: hidden;
  border: 1px solid var(--table-border);
  font-family: var(--table-font);
}

.unified-table-wrap {
  overflow-x: auto;
  overflow-y: auto;
  max-height: 600px;
}

/* Scrollbar Styling */
.unified-table-wrap::-webkit-scrollbar {
  width: 12px;
  height: 12px;
}
.unified-table-wrap::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 10px;
}
.unified-table-wrap::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 10px;
  border: 2px solid #f1f5f9;
}
.unified-table-wrap::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}

/* Base Table */
.unified-table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  background: white;
  min-width: 1200px;
}

/* Sticky Header */
.unified-table thead th {
  position: sticky;
  top: 0;
  background: var(--header-bg);
  padding: 16px;
  text-align: left;
  font-size: 11px;
  font-weight: 800;
  color: var(--header-text);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 2px solid #edf2f7;
  z-index: 10;
}

/* Table Rows */
.unified-table tbody tr {
  border-bottom: 1px solid #edf2f7;
  border-left: 4px solid transparent;
}
.unified-table tbody tr:nth-child(even) {
  background-color: var(--row-alt);
}
.unified-table tbody tr:hover {
  background-color: var(--row-hover) !important;
  border-left: 4px solid var(--accent);
}

/* Table Cells */
.unified-table td {
  padding: 18px 16px;
  vertical-align: middle;
  color: var(--text);
  font-size: 12px;
  line-height: 1.5;
}

/* Company Name - Consistent */
.company-name {
  font-weight: 600;
  font-size: 14px;
  color: var(--text);
  display: block;
  margin-bottom: 6px;
  line-height: 1.3;
}

/* Priority Pills */
.priority-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 6px 12px;
  border-radius: 999px;
  font-weight: 800;
  font-size: 11px;
  border: 1px solid;
  white-space: nowrap;
}
.p-high { background: #dcfce7; color: #15803d; border-color: #86efac; }
.p-medium { background: #fef3c7; color: #d97706; border-color: #fbbf24; }
.p-low { background: #fee2e2; color: #dc2626; border-color: #fca5a5; }

/* Tags & Pills */
.tag {
  display: inline-block;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 700;
  background: #dbeafe;
  color: #1e40af;
  white-space: nowrap;
  margin: 0 4px 4px 0;
}

.pill {
  display: inline-flex;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 800;
  border: 1px solid;
  white-space: nowrap;
  margin: 0 4px 4px 0;
}
.pill-amber { background: #fef3c7; color: #d97706; border-color: #fbbf24; }
.pill-green { background: #dcfce7; color: #15803d; border-color: #86efac; }

/* Text Styles */
.muted {
  font-size: 12px;
  color: var(--muted);
  line-height: 1.6;
}

.cell-score strong {
  font-weight: 700;
  color: #0f172a;
}

.cell-explain {
  margin-top: 4px;
  color: #475569;
  font-size: 12px;
}

/* Expandable Details */
.trigger-details {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: white;
  margin-top: 8px;
}
.trigger-summary {
  padding: 8px 12px;
  font-size: 12px;
  font-weight: 600;
  color: #475569;
  cursor: pointer;
  list-style: none;
  display: flex;
  align-items: center;
}
.trigger-summary::-webkit-details-marker { display: none; }
.trigger-summary::before {
  content: '→';
  margin-right: 8px;
  color: #a855f7;
  transition: 0.2s;
}
.trigger-details[open] .trigger-summary::before {
  transform: rotate(90deg);
}
.trigger-details[open] .trigger-summary {
  border-bottom: 1px solid #f1f5f9;
}
.trigger-content {
  padding: 12px;
  font-size: 12px;
  color: #334155;
  line-height: 1.5;
  background: #fafafa;
  border-radius: 0 0 8px 8px;
}
</style>
""", unsafe_allow_html=True)

GLOBAL_IFRAME_TABLE_CSS = """
<style>
/* ===== UNIFIED TABLE SYSTEM (iframe-safe) ===== */
:root {
  --table-font: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  --table-bg: #ffffff;
  --table-border: #e2e8f0;
  --header-bg: #f9fafb;
  --header-text: #64748b;
  --row-alt: #f8fafc;
  --row-hover: #f5f3ff;
  --accent: #7c3aed;
  --text: #0f172a;
  --muted: #64748b;
}

/* Container */
.unified-table-card {
  background: var(--table-bg);
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--table-border);
  font-family: var(--table-font);
}

/* Scroll wrapper */
.unified-table-wrap {
  overflow-x: auto;
  overflow-y: auto;
  max-height: 600px;
}

/* Base table */
.unified-table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  background: white;
  min-width: 1200px;
}

/* Sticky header */
.unified-table thead th {
  position: sticky;
  top: 0;
  background: var(--header-bg);
  padding: 16px;
  text-align: left;
  font-size: 11px;
  font-weight: 800;
  color: var(--header-text);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 2px solid #edf2f7;
  z-index: 10;
}

/* Rows */
.unified-table tbody tr {
  border-bottom: 1px solid #edf2f7;
  border-left: 4px solid transparent;
}
.unified-table tbody tr:nth-child(even) { background-color: var(--row-alt); }
.unified-table tbody tr:hover {
  background-color: var(--row-hover) !important;
  border-left: 4px solid var(--accent);
}

/* Cells */
.unified-table td {
  padding: 18px 16px;
  vertical-align: middle;
  color: var(--text);
  font-size: 12px;
  line-height: 1.5;
  white-space: normal;
  overflow-wrap: anywhere;
  word-break: break-word;
}

/* Text helpers */
.company-name {
  font-weight: 600;
  font-size: 14px;
  color: var(--text);
  display: block;
  margin-bottom: 6px;
  line-height: 1.3;
}
.muted {
  font-size: 12px;
  color: var(--muted);
  line-height: 1.6;
}

/* Pills/tags used in Account Summary */
.tag {
  display: inline-block;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 700;
  background: #dbeafe;
  color: #1e40af;
  white-space: nowrap;
  margin: 0 4px 4px 0;
}

.pill {
  display: inline-flex;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 800;
  border: 1px solid;
  white-space: nowrap;
  margin: 0 4px 4px 0;
}
.pill-amber { background: #fef3c7; color: #d97706; border-color: #fbbf24; }
.pill-green { background: #dcfce7; color: #15803d; border-color: #86efac; }
</style>
"""

st.markdown("""
<style>
/* ===== ENHANCED TABS - REDUCED TOP SPACING ===== */
.stTabs {
    margin-top: -20px;  /* Pull tabs up closer to sidebar */
}

.stTabs [data-baseweb="tab-list"] {
    gap: 16px;
    padding: 0;
    margin-bottom: 16px;
    border-bottom: 2px solid #e5e7eb;
}

.stTabs [data-baseweb="tab"] {
    height: 42px;
    padding: 0 20px;
    background-color: transparent;
    border-radius: 6px 6px 0 0;
    font-size: 14.5px;
    font-weight: 600;
    color: #6b7280;
    border: none;
    border-bottom: 3px solid transparent;
    transition: all 0.2s ease;
}

.stTabs [data-baseweb="tab"]:hover {
    color: #374151;
    background-color: #f9fafb;
    border-bottom: 3px solid #d1d5db;
}

.stTabs [aria-selected="true"] {
    color: #1f2937 !important;
    background-color: #fafafa !important;
    border-bottom: 3px solid #6b00b8 !important;
    font-weight: 700;
}

/* ===== PAGE HEADER - TIGHTER SPACING ===== */
.page-title {
    font-size: 1.5rem;
    font-weight: 700;
    margin-bottom: 8px;
    margin-top: 8px;  /* Reduced even more */
    color: #1f2937;
}
.page-desc {
    color: #6b7280;
    font-size: 0.9rem;
    margin-bottom: 14px;
    line-height: 1.6;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
/* ===== REMOVE TOP WHITESPACE ABOVE TABS ===== */

/* Main app container */
.block-container {
    padding-top: 0.5rem !important;
}

/* Tabs wrapper */
.stTabs {
    margin-top: -30px !important;
}

/* Extra spacer div Streamlit injects */
.stTabs > div:first-child {
    margin-top: 0 !important;
    padding-top: 0 !important;
}

/* Tab list itself */
.stTabs [data-baseweb="tab-list"] {
    margin-top: 0 !important;
    padding-top: 0 !important;
}
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------------
# Global CSS Injection (aligned with data_engineer style)
# -------------------------------------------------------------------
def _get_global_css() -> str:
    """Returns the custom CSS for lead prioritization + logs."""
    return """
<style>

/* Progress bar for tasks (same visual as data_engineer) */
progress.progress-inline {
    width: 100%;
    height: 8px;
    border-radius: 4px;
    border: none;
    background: #f3f4f6;
}
progress.progress-inline::-webkit-progress-bar {
    background: #f3f4f6;
    border-radius: 4px;
}
progress.progress-inline::-webkit-progress-value {
    background: #6b00b8;
    border-radius: 4px;
}
progress.progress-inline::-moz-progress-bar {
    background: #6b00b8;
    border-radius: 4px;
}

/* =======================
    Agentic log styling
    ======================= */
.agent-log-box {
    background: #faf4ff;  /* soft lavender */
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
}
.agent-log-line.meta {
    color: #777;
    font-size: 12px;
}
.agent-log-empty {
    color: #999;
    font-style: italic;
}

/* Task Card Styling */
.task-card {
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    margin-bottom: 20px;
    background-color: #ffffff;
    box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05), 0 1px 2px 0 rgba(0, 0, 0, 0.02);
    padding: 15px;
}
.task-card-header {
    display: flex;
    align-items: center;
    margin-bottom: 10px;
}
.task-name {
    font-weight: 600;
    font-size: 1.05rem;
    color: #1f2937;
    display: flex;
    align-items: center;
    gap: 6px;
}

/* Output Box Styling */
.output-box {
    background-color: #ffffff;
    border-radius: 8px;
    padding: 12px;
    margin-top: 10px;
    border: 1px solid #eef0f2;
}
.output-box ul {
    margin-top: 5px;
    margin-bottom: 0;
    padding-left: 20px;
}
.output-box li {
    margin-bottom: 4px;
    font-size: 13px;
    color: #4b5563;
}

/* Prioritization summary header */
.kv .label {
    font-weight: 700;
    font-size: 1.05rem;
    color: #1f2937;
    display: block;
    margin-bottom: 5px;
}
.small-muted {
    font-size: 12px;
    color: #6b7280;
    margin-bottom: 10px;
}

/* Reuse same title + description classes as data_engineer */
.main-title {
    text-align: left !important;
    margin: 0 0 4px 0;
}
.panel-desc-left {
    text-align: left !important;
    margin: 0 0 14px 0;
    color: #555;
    font-size: 0.98rem;
    line-height: 1.45;
}


/* =======================
    Custom Table Styling for Lead Prioritization (NEW STYLES)
    ======================= */
.prioritization-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;
    line-height: 1.4;
    color: #374151; /* Dark text */
}

.prioritization-table thead th {
    background-color: #f9fafb; /* Light header background */
    color: #4b5563; /* Header text color */
    font-weight: 600;
    padding: 12px 16px;
    text-align: left;
    border-bottom: 2px solid #e5e7eb;
    position: sticky;
    top: 0;
    z-index: 10;
}

.prioritization-table tbody tr {
    border-bottom: 1px solid #f3f4f6; /* Subtle row separator */
    transition: background-color 0.15s ease;
}

.prioritization-table tbody tr:hover {
    background-color: #f9fafb; /* Light hover effect */
}

.prioritization-table tbody td {
    padding: 12px 16px;
    vertical-align: top;
}

/* Index Column */
.prioritization-table .col-idx {
    width: 20px;
    font-size: 12px;
    color: #9ca3af;
    padding-right: 0;
}

/* Priority Column */
.prioritization-table .col-priority {
    width: 80px;
}

/* The actual badge styling */
.priority-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 4px 10px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    line-height: 1;
}

/* Priority Color Mapping */
.priority-high {
    background-color: #d1fae5; /* Light Green */
    color: #065f46; /* Dark Green */
    border: 1px solid #34d399;
}
.priority-medium {
    background-color: #fffbeb; /* Light Yellow */
    color: #92400e; /* Dark Yellow */
    border: 1px solid #fcd34d;
}
.priority-low {
    background-color: #fee2e2; /* Light Red/Pink */
    color: #991b1b; /* Dark Red */
    border: 1px solid #f87171;
}

/* Explicit minimum width for the Rationale column to ensure it is visible */
.prioritization-table .col-rationale {
    min-width: 300px; 
}


/* Add this class to your global CSS or ensure the table is wrapped */
.scrollable-table-wrapper {
    overflow-x: auto; /* Enables horizontal scrolling if content exceeds width */
    max-height: 500px; /* Optional: Adds vertical scrolling after 500px */
    overflow-y: auto;
    border: 1px solid #e5e7eb; /* Optional: Gives the wrapper a subtle border */
    border-radius: 8px;
    margin-top: 10px;
}

/* Ensure the prioritization-table uses its full width to enable scrolling */
.prioritization-table {
    /* Set a minimum width greater than the container to force scrolling */
    min-width: 1400px; 
    border-collapse: collapse;
    font-size: 14px;
    line-height: 1.4;
    color: #374151;
}

/* Remove the header styling for the 'Ix' column (it was removed in Python too, this is a guardrail) */
.prioritization-table thead th:last-child {
    /* display: none; */ 
    /* Removing this line because the last 'th' is now 'Priority Rationale' */
    /* The index 'th' is correctly the first child, so no need for this style */
}
</style>
"""

# -------------------------------------------------------------------
# Small helpers
# -------------------------------------------------------------------
def status_dot(color: str = "#ccc", size: int = 12) -> str:
    """Colored dot HTML used in headers."""
    return (
        f"<div style='width:{size}px; height:{size}px; border-radius:50%; "
        f"background:{color}; display:inline-block;'></div>"
    )

def _get_global_css() -> str:
    """Returns the custom CSS for lead prioritization + logs."""
    return """
<style>

/* Progress bar for tasks (same visual as data_engineer) */
progress.progress-inline {
    width: 100%;
    height: 8px;
    border-radius: 4px;
    border: none;
    background: #f3f4f6;
}
progress.progress-inline::-webkit-progress-bar {
    background: #f3f4f6;
    border-radius: 4px;
}
progress.progress-inline::-webkit-progress-value {
    background: #6b00b8;
    border-radius: 4px;
}
progress.progress-inline::-moz-progress-bar {
    background: #6b00b8;
    border-radius: 4px;
}

/* =======================
    Agentic log styling
    ======================= */
.agent-log-box {
    background: #faf4ff;  /* soft lavender */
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
}
.agent-log-line.meta {
    color: #777;
    font-size: 12px;
}
.agent-log-empty {
    color: #999;
    font-style: italic;
}

/* Task Card Styling */
.task-card {
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    margin-bottom: 20px;
    background-color: #ffffff;
    box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05), 0 1px 2px 0 rgba(0, 0, 0, 0.02);
    padding: 15px;
}
.task-card-header {
    display: flex;
    align-items: center;
    margin-bottom: 10px;
}
.task-name {
    font-weight: 600;
    font-size: 1.05rem;
    color: #1f2937;
    display: flex;
    align-items: center;
    gap: 6px;
}

/* Output Box Styling */
.output-box {
    background-color: #ffffff;
    border-radius: 8px;
    padding: 12px;
    margin-top: 10px;
    border: 1px solid #eef0f2;
}
.output-box ul {
    margin-top: 5px;
    margin-bottom: 0;
    padding-left: 20px;
}
.output-box li {
    margin-bottom: 4px;
    font-size: 13px;
    color: #4b5563;
}

/* Prioritization summary header */
.kv .label {
    font-weight: 700;
    font-size: 1.05rem;
    color: #1f2937;
    display: block;
    margin-bottom: 5px;
}
.small-muted {
    font-size: 12px;
    color: #6b7280;
    margin-bottom: 10px;
}

/* Reuse same title + description classes as data_engineer */
.main-title {
    text-align: left !important;
    margin: 0 0 4px 0;
}
.panel-desc-left {
    text-align: left !important;
    margin: 0 0 14px 0;
    color: #555;
    font-size: 0.98rem;
    line-height: 1.45;
}


/* =======================
    Custom Table Styling for Lead Prioritization (NEW STYLES)
    ======================= */
.prioritization-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;
    line-height: 1.4;
    color: #374151; /* Dark text */
}

.prioritization-table thead th {
    background-color: #f9fafb; /* Light header background */
    color: #4b5563; /* Header text color */
    font-weight: 600;
    padding: 12px 16px;
    text-align: left;
    border-bottom: 2px solid #e5e7eb;
    position: sticky;
    top: 0;
    z-index: 10;
}

.prioritization-table tbody tr {
    border-bottom: 1px solid #f3f4f6; /* Subtle row separator */
    transition: background-color 0.15s ease;
}

.prioritization-table tbody tr:hover {
    background-color: #f9fafb; /* Light hover effect */
}

.prioritization-table tbody td {
    padding: 12px 16px;
    vertical-align: top;
}

/* Index Column */
.prioritization-table .col-idx {
    width: 20px;
    font-size: 12px;
    color: #9ca3af;
    padding-right: 0;
}

/* Priority Column */
.prioritization-table .col-priority {
    width: 80px;
}

/* The actual badge styling */
.priority-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 4px 10px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    line-height: 1;
}

/* Priority Color Mapping */
.priority-high {
    background-color: #d1fae5; /* Light Green */
    color: #065f46; /* Dark Green */
    border: 1px solid #34d399;
}
.priority-medium {
    background-color: #fffbeb; /* Light Yellow */
    color: #92400e; /* Dark Yellow */
    border: 1px solid #fcd34d;
}
.priority-low {
    background-color: #fee2e2; /* Light Red/Pink */
    color: #991b1b; /* Dark Red */
    border: 1px solid #f87171;
}

/* Explicit minimum width for the Rationale column to ensure it is visible */
.prioritization-table .col-rationale {
    min-width: 300px; 
}


/* Add this class to your global CSS or ensure the table is wrapped */
.scrollable-table-wrapper {
    overflow-x: auto; /* Enables horizontal scrolling if content exceeds width */
    max-height: 500px; /* Optional: Adds vertical scrolling after 500px */
    overflow-y: auto;
    border: 1px solid #e5e7eb; /* Optional: Gives the wrapper a subtle border */
    border-radius: 8px;
    margin-top: 10px;
}

/* Ensure the prioritization-table uses its full width to enable scrolling */
.prioritization-table {
    /* Set a minimum width greater than the container to force scrolling */
    min-width: 1400px; 
    border-collapse: collapse;
    font-size: 14px;
    line-height: 1.4;
    color: #374151;
}

/* Remove the header styling for the 'Ix' column (it was removed in Python too, this is a guardrail) */
.prioritization-table thead th:last-child {
    /* display: none; */ 
    /* Removing this line because the last 'th' is now 'Priority Rationale' */
    /* The index 'th' is correctly the first child, so no need for this style */
}
</style>
"""

# --------------------------------------------------
# LEAD QUALIFICATION & PRIORITIZATION
# Workbook-backed Customer 360 and BANT prioritization
# --------------------------------------------------

from copy import deepcopy
import json

SOURCE_FILE = "Spotify_Inbound_15_Leads_Enriched_v8.xlsx"

BANT_CATEGORIES = [
    {
        "title": "Budget", "icon": "💰", "weight": 25,
        "desc": "Measures estimated marketing and advertising investment capacity, supported by company scale.",
        "chips": ["Marketing spend", "Advertising spend", "Revenue & size"],
        "breakdown": [
            ["Estimated Marketing Spend", 35],
            ["Estimated Advertising Spend", 45],
            ["Company Revenue & Employee Scale", 20],
        ],
        "why": [
            "Annual marketing spend indicates overall investment in demand generation, brand and customer acquisition.",
            "Annual advertising spend measures the capacity to fund paid media campaigns specifically.",
            "Revenue and employee scale provide an affordability cross-check; they are not treated as confirmed spend.",
        ],
    },
    {
        "title": "Authority", "icon": "👥", "weight": 20,
        "desc": "Assesses the relevance, seniority and contactability of marketing stakeholders.",
        "chips": ["Contact seniority", "Role relevance", "Reachability"],
        "breakdown": [
            ["Decision-Maker Seniority", 50],
            ["Marketing Role Relevance", 30],
            ["Contact Availability", 20],
        ],
        "why": [
            "Chief, VP and Director-level marketing contacts are stronger potential advertising buying stakeholders.",
            "Brand, performance marketing, paid media and growth functions align with the proposed advertising solution.",
            "Availability considers named contacts and the presence of contact channels; it does not imply verified deliverability.",
        ],
    },
    {
        "title": "Need", "icon": "🎯", "weight": 35,
        "desc": "Evaluates what advertising capabilities the account needs, independently of when it may buy.",
        "chips": ["Intent topics", "AdTech adoption", "Audience / commerce fit"],
        "breakdown": [
            ["Advertising Intent Strength & Topics", 45],
            ["AdTech, Marketing & Commerce Stack", 35],
            ["Digital Audience & Channel Fit", 20],
        ],
        "why": [
            "Intent score, primary topic and the three sub-intents indicate the type and strength of advertising demand, not its recency.",
            "Existing ad platforms, pixels and commerce tools show how advertising capabilities could integrate with the account's stack.",
            "Audience-facing channels and digital presence indicate whether video, social and commerce advertising can add value.",
        ],
    },
    {
        "title": "Timeline", "icon": "🗓️", "weight": 20,
        "desc": "Determines outreach urgency using freshness and timing only, not the strength of advertising demand.",
        "chips": ["Intent recency", "Growth event timing"],
        "breakdown": [
            ["Intent Signal Recency", 60],
            ["Growth Event Timing / Urgency", 40],
        ],
        "why": [
            "Days since the last intent signal indicate freshness; intent strength and topic remain under Need.",
            "Timing of product launches, new business or market expansion determines outreach urgency; these events are not counted under Budget or Need.",
        ],
    },
]

ALL_TASKS = [
    {"name": "Loading Customer 360° Data", "key": "load_data", "step_num": 1},
    {"name": "BANT Category & Signal Weights", "key": "category_weights", "step_num": 2},
    {"name": "BANT Lead Prioritization", "key": "prioritization_table", "step_num": 3},
]

STEP_LOGS = {
    "load_data": [
        "📥 Retrieving the inbound lead inventory and enriched Customer 360° records.",
        "🧹 Validating the junk flag and excluding records that did not pass data quality checks.",
        "🏢 Checking firmographics: industry, US market, employee range, revenue and official domain.",
        "👥 Checking named marketing contacts, titles, business emails and phone numbers.",
        "💻 Loading advertising platforms, e-commerce technology and installed tracking pixels.",
        "💰 Loading annual marketing spend and advertising spend estimates with ranges.",
        "🎯 Loading intent segments, top sub-intents, recency and marketing growth signals.",
        "✅ Customer 360° accounts prepared for BANT scoring.",
    ],
    "category_weights": [
        "⚖️ Reviewing Budget, Authority, Need and Timeline categories.",
        "💰 Budget: estimated marketing spend, estimated advertising spend and company scale.",
        "👥 Authority: marketing contact seniority, role fit and reachability.",
        "🎯 Need: advertising intent topics, technology stack and digital audience fit.",
        "🗓️ Timeline: intent recency and upcoming campaign / growth-event timing.",
        "🔍 Displaying category and subcategory percentages alongside the evidence rationale.",
        "✅ BANT category framework loaded.",
    ],
    "prioritization_table": [
        "🧮 Reading account-level Budget, Authority, Need and Timeline component scores.",
        "📊 Consolidating supplied BANT scores and ranking the accepted prospects.",
        "🎯 Evaluating marketing and advertising spend separately from advertising intent topics.",
        "👥 Assessing seniority and relevance of marketing decision-maker contacts.",
        "⏱️ Evaluating recency and event timing under Timeline without double counting Need.",
        "📝 Creating company-specific priority rationales with supporting signal evidence.",
        "✅ Ranked lead list prepared for CRM export.",
    ],
}
SIMULATE_TIME_PER_STEP = 0.12


def _read_lead_data(passed_df=None):
    """Read the shared source workbook; use a compatible provided DataFrame as fallback."""
    candidates = [
        FILES_DIR / SOURCE_FILE,
        BASE_DIR / SOURCE_FILE,
        BASE_DIR.parent / SOURCE_FILE,
    ]
    for path in candidates:
        if path.is_file():
            frame = pd.read_excel(path, sheet_name=0)
            if "Junk Flag (Yes/No)" in frame.columns:
                return frame, str(path)
    if isinstance(passed_df, pd.DataFrame) and "Junk Flag (Yes/No)" in passed_df.columns:
        return passed_df.copy(), "Session data"
    batch = st.session_state.get("uploaded_df")
    if isinstance(batch, pd.DataFrame) and "Junk Flag (Yes/No)" in batch.columns:
        return batch.copy(), "Uploaded lead data"
    raise FileNotFoundError(
        "Lead workbook not found. Copy " + SOURCE_FILE +
        " into the application folder or its Files/ subfolder."
    )


def _valid_records(raw_df):
    flag = raw_df["Junk Flag (Yes/No)"].astype(str).str.strip().str.lower()
    return raw_df.loc[flag.isin(["no", "n", "false", "0"])].copy(), raw_df.loc[~flag.isin(["no", "n", "false", "0"])].copy()


def _v(rec, key, default="—"):
    x = rec.get(key)
    if x is None:
        return default
    try:
        if pd.isna(x):
            return default
    except (TypeError, ValueError):
        pass
    s = str(x).strip()
    return s if s and s.lower() not in ("nan", "none", "null") else default


def _h(rec, key, default="—"):
    return html.escape(_v(rec, key, default))


def _money(value):
    try:
        return "${:,.0f}".format(float(value))
    except (ValueError, TypeError):
        return "—"


def _safe_score(rec, key):
    return float(pd.to_numeric(rec.get(key), errors="coerce")) if pd.notna(pd.to_numeric(rec.get(key), errors="coerce")) else 0.0


def _contactability(rec):
    """Summarize mapped contact coverage and role seniority; do not imply emails were verified."""
    named = [i for i in (1, 2) if _v(rec, f"Contact {i} Name", "")]
    reachable = [i for i in named if _v(rec, f"Contact {i} Business Email", "") or _v(rec, f"Contact {i} Phone Number", "")]
    titles = [_v(rec, f"Contact {i} Title", "") for i in reachable]
    full = ' '.join(titles).lower()
    c_suite = any(k in full for k in ('chief ', 'cmo', 'ceo', 'cgo', 'c-suite'))
    vp = any(k in full for k in ('vp ', 'vice president'))
    director = any(k in full for k in ('director', 'head of', 'head '))
    manager = 'manager' in full
    if c_suite and vp:
        mix = 'C-suite + VP-level contacts'
    elif c_suite and director:
        mix = 'C-suite + senior function lead'
    elif c_suite:
        mix = 'C-suite decision-maker mapped'
    elif vp and director:
        mix = 'VP + director / function head'
    elif vp:
        mix = 'VP-level marketing contact'
    elif director and manager:
        mix = 'Director / head + manager'
    elif director:
        mix = 'Director / function head mapped'
    elif manager:
        mix = 'Manager-level marketing contacts'
    elif reachable:
        mix = 'Operational marketing contacts'
    else:
        mix = 'Contact mapping required'
    # Count alone is not enough to rate lead access: lower-seniority mapped
    # contacts should not automatically be reported as High.
    if len(reachable) >= 2 and (c_suite or vp):
        availability = 'High'
    elif reachable and (director or manager):
        availability = 'Medium'
    else:
        availability = 'Low'
    return availability, len(reachable), mix


def _format_account_summary_table_html(frame=None) -> str:
    """Account C360 with contact-role mix, spend ranges and category-to-sub-intent pairs."""
    if frame is None:
        raw, _ = _read_lead_data()
        frame, _ = _valid_records(raw)
    trs = []
    for _, row in frame.iterrows():
        rec = row.to_dict()
        availability, contact_count, role_mix = _contactability(rec)
        score = int(round(_safe_score(rec, 'Intent Score (0-100)')))
        # Category score and up to three nested sub-intents, with no empty categories.
        intent_groups = []
        for i in (1, 2, 3):
            category = _v(rec, f'Intent Category {i}', '')
            subtopics = [_v(rec, f'Intent Category {i} Sub-Intent {j}', '') for j in (1, 2, 3)]
            subtopics = [v for v in subtopics if v]
            if category and subtopics:
                cat_score = _safe_score(rec, f'Intent Category {i} Score (0-100)')
                intent_groups.append((category, int(round(cat_score)), subtopics))
        if intent_groups:
            sections = []
            for category, cat_score, subtopics in intent_groups:
                subs = ''.join('<li>' + html.escape(t) + '</li>' for t in subtopics)
                sections.append('<details class="intent-category"><summary><span class="intent-category-name">' + html.escape(category) + '</span><span class="intent-score">' + str(cat_score) + '/100</span></summary><ul class="intent-subtopics">' + subs + '</ul></details>')
            intent_html = ''.join(sections)
        else:
            intent_html = '<span class="muted">No intent signals</span>'
        growth_events = []
        for field, timing_field in (
            ('Growth Signal Category', 'Growth Signal Timing'),
            ('Additional Growth Signal', 'Additional Growth Signal Timing'),
        ):
            category = _v(rec, field, '')
            if category and not category.lower().startswith('no recent'):
                timing = _v(rec, timing_field, '')
                growth_events.append(
                    '<div class="growth-event"><span class="pill purple">' + html.escape(category) + '</span>'
                    + ('<div class="muted growth-timing">' + html.escape(timing) + '</div>' if timing and timing.lower() != 'not confirmed' else '')
                    + '</div>'
                )
        growth_html = ''.join(growth_events) if growth_events else '<span class="muted">No recent growth events identified</span>' 
        trs.append(f'''<tr>
          <td>{_h(rec, 'Company ID')}</td>
          <td><span class="company-name">{_h(rec, 'Company Name')}</span>
            <div class="muted">📍 {_h(rec, 'Headquarter Location')}</div>
            <div class="muted">🏢 {_h(rec, 'Industry / Segment')}</div>
            <div class="muted">👥 {_h(rec, 'Employee Range')} · Revenue {_h(rec, 'Revenue Range (USD)')}</div>
            <div class="muted">🌐 {_h(rec, 'Resolved Official Website')}</div></td>
          <td><span class="avail {availability.lower()}">{availability} contact coverage</span>
            <div class="field">{contact_count} mapped contact(s) · Contact channels mapped</div>
            <div class="muted">{html.escape(role_mix)}</div></td>
          <td><div class="spend-group"><span class="spend-label">Marketing spend · annual</span>
                <strong>{_h(rec, 'Estimated Annual Marketing Spend Range (USD)')}</strong></div>
              <div class="spend-group"><span class="spend-label">Advertising spend · annual</span>
                <strong>{_h(rec, 'Estimated Annual Advertising Spend Range (USD)')}</strong></div></td>
          <td><div class="field"><b>Marketing:</b> {_h(rec, 'Marketing / CRM Platforms')}</div>
            <div class="field"><b>Ad platforms:</b> {_h(rec, 'AdTech Platforms')}</div>
            <div class="field"><b>Commerce:</b> {_h(rec, 'E-commerce Technology')}</div>
            <div class="field"><b>Pixels / Tags:</b> {_h(rec, 'Advertising Pixels / Tags')}</div></td>
          <td><div class="intent-item">{intent_html}
            <div class="muted">Last signal: {_h(rec, 'Intent Recency (Days)')} days ago</div></div></td>
          <td>{growth_html}</td>
        </tr>''')
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
    *{{box-sizing:border-box}}body{{font-family:Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f6f7fb;margin:0;padding:10px;color:#0f172a}}
    .table-card{{border:1px solid #e2e8f0;border-radius:10px;background:#fff;overflow:hidden}}
    .table-wrap{{max-height:600px;overflow:auto}}table{{border-collapse:collapse;min-width:1590px;width:100%;table-layout:fixed}}th{{position:sticky;top:0;z-index:1;background:#f8fafc;padding:13px 12px;text-align:left;font-size:10px;color:#475569;text-transform:uppercase;border-bottom:1px solid #e2e8f0}}
    td{{padding:14px 12px;vertical-align:top;font-size:11px;line-height:1.55;border-bottom:1px solid #e2e8f0;overflow-wrap:anywhere}}tr:nth-child(even){{background:#fafbfe}}
    .company-name{{display:block;color:#0f172a;font-weight:800;font-size:13px;margin-bottom:9px}}.muted{{color:#64748b;font-size:10px;margin-top:5px}}.field{{margin:0 0 8px}}.field b{{color:#0f172a}}.avail{{display:inline-block;padding:4px 9px;border-radius:99px;font-size:10px;font-weight:700;margin-bottom:7px}}
    .avail.high{{background:#dcfce7;color:#166534}}.avail.medium{{background:#fef3c7;color:#92400e}}.avail.low{{background:#fee2e2;color:#991b1b}}
    .spend-group{{border-bottom:1px solid #e2e8f0;margin-bottom:12px;padding-bottom:11px}}.spend-group:last-child{{border-bottom:0}}.spend-label{{display:block;color:#64748b;font-size:10px;text-transform:uppercase;font-weight:700}}.spend-group strong{{display:block;font-size:13px;margin-top:4px}}
    .intent-item{{border-left:1px solid #e2e8f0;padding-left:9px}}.intent-score{{color:#7500c0;font-weight:800;margin-left:6px}}.intent-pair{{margin-bottom:9px;border-bottom:1px solid #f1f5f9;padding-bottom:5px}}.intent-pair b{{font-size:11px}}.sub-intent{{color:#475569;margin-top:3px;font-size:11px}}
    .intent-category{{margin:0;border-bottom:1px solid #e2e8f0;padding:9px 0}}.intent-category:last-child{{border-bottom:0}}.intent-category summary{{display:flex;align-items:center;gap:6px;cursor:pointer;list-style:none;font-size:11px;line-height:1.45}}.intent-category summary::-webkit-details-marker{{display:none}}.intent-category summary::before{{content:"▸";color:#7500c0;font-size:12px;transition:transform .15s ease}}.intent-category[open] summary::before{{transform:rotate(90deg)}}.intent-category-name{{color:#1e293b;font-weight:700;flex:1}}.intent-subtopics{{padding-left:22px;margin:7px 0 2px;color:#475569;font-size:10px;line-height:1.65}}.intent-subtopics li{{margin:2px 0}}.growth-event{{margin-bottom:13px}}.growth-event:last-child{{margin-bottom:0}}.growth-timing{{color:#94a3b8;font-size:10px;margin-top:5px}}.pill{{display:inline-block;padding:4px 7px;background:#f3e8ff;color:#6b21a8;border-radius:99px;font-weight:700;font-size:10px}}
    .growth-note{{margin-top:7px;font-size:11px;color:#475569}}a{{font-weight:700;text-decoration:none;color:#7500c0}}
    </style></head><body><div class="table-card"><div class="table-wrap"><table><colgroup><col style="width:120px"><col style="width:240px"><col style="width:185px"><col style="width:195px"><col style="width:255px"><col style="width:260px"><col style="width:260px"></colgroup>
    <thead><tr><th>Lead ID</th><th>Account & Firmographics</th><th>Contact Availability</th><th>Estimated Potential Spend</th><th>Technographics & Pixels</th><th>Advertising Intent</th><th>Growth Signals</th></tr></thead>
    <tbody>{''.join(trs)}</tbody></table></div></div></body></html>'''



def _dimension_band(score):
    return 'High' if score >= 80 else 'Medium' if score >= 50 else 'Low'


def _brief_bant_reason(rec):
    """Sales-facing BANT commentary: interpret evidence rather than repeat numeric scores."""
    marketing = _v(rec, 'Estimated Annual Marketing Spend Range (USD)')
    advertising = _v(rec, 'Estimated Annual Advertising Spend Range (USD)')
    _, count, roles = _contactability(rec)
    priority = _v(rec, 'Priority (High/Medium/Low)')
    intent_topic = _v(rec, 'Advertising Intent Segment', '')
    intent_score = _safe_score(rec, 'Intent Score (0-100)')
    tech = _v(rec, 'AdTech Platforms', '')
    recency = _safe_score(rec, 'Intent Recency (Days)')
    timing = _v(rec, 'Growth Signal Timing', '')
    growth = _v(rec, 'Growth Signal Category', '')
    budget_score = _safe_score(rec, 'BANT Budget Score')
    authority_score = _safe_score(rec, 'BANT Authority Score')
    need_score = _safe_score(rec, 'BANT Need Score')
    timeline_score = _safe_score(rec, 'BANT Timeline Score')

    if budget_score >= 80:
        budget = f'Established marketing investment ({marketing}) and advertising allocation ({advertising}) suggest capacity for a new paid-media campaign.'
    elif budget_score >= 50:
        budget = f'Marketing and advertising budgets are present, but the available spend ranges suggest confirming how much can be allocated to a new channel.'
    else:
        budget = 'Limited marketing and advertising investment suggests a smaller starting opportunity; confirm budget before proposing a campaign.'

    if authority_score >= 80:
        authority = f'{roles} are identified, giving sales a strong starting point for a decision-making conversation.'
    elif authority_score >= 50:
        authority = f'{roles} are mapped, but the person who owns advertising budget and final approval should be confirmed.'
    else:
        authority = 'Relevant marketing decision-maker access is limited; identify the budget owner before advancing the lead.'
    if count == 0:
        authority = 'No usable marketing contact is mapped; identify a decision-maker and reliable contact channel before outreach.'

    if need_score >= 80:
        need = f'Active interest in {intent_topic.lower()} and an existing advertising stack indicate a strong fit for paid social and short-form video solutions.'
    elif need_score >= 50:
        need = f'Some interest in {intent_topic.lower()} is visible; discovery should establish whether the company is ready to expand beyond its current channels.'
    else:
        need = 'Current advertising signals show limited demand for an additional channel; explore audience-fit and campaign objectives before pitching.'

    if timeline_score >= 80:
        timeline = f'Recent buying signals and a near-term {growth.lower()} create a timely reason to contact the account now.' if growth not in ('','—') else 'Recent buying signals suggest that outreach should happen soon.'
    elif timeline_score >= 50:
        timeline = 'Interest is present, but the campaign decision window is not immediate; confirm launch dates and review timing with the prospect.'
    else:
        timeline = 'No clear near-term decision window is evident; monitor new launches or renewed advertising interest before prioritizing outreach.'
    return {'Budget':budget, 'Authority':authority, 'Need':need, 'Timeline':timeline}


def _priority_explanation(rec):
    """One concise, actionable recommendation a salesperson can immediately understand."""
    priority = _v(rec, 'Priority (High/Medium/Low)')
    category = _v(rec, 'Growth Signal Category', '')
    window = _v(rec, 'Growth Signal Timing', '')
    intent = _v(rec, 'Advertising Intent Segment', '')
    _, count, roles = _contactability(rec)
    if priority == 'High':
        if category not in ('', '—') and window not in ('', '—'):
            return f'Prioritize outreach: strong advertising fit and accessible decision-makers align with the upcoming {category.lower()}.'
        return 'Prioritize outreach: advertising investment, buyer access and active demand point to a strong sales opportunity.'
    if priority == 'Medium':
        return 'Schedule discovery to confirm campaign budget, the right decision-maker and when the next advertising initiative will begin.'
    return 'Keep on a lower-touch nurture track; revisit when stronger advertising interest or a defined campaign requirement emerges.'



def _build_prioritization_frame(valid):
    """Use the workbook's BANT dimension and composite scores and account classifications."""
    records=[]
    for _, row in valid.iterrows():
        rec=row.to_dict()
        reasons=_brief_bant_reason(rec)
        record={
            'Lead ID':_v(rec,'Company ID'),
            'Account Name':_v(rec,'Company Name'),
            'Industry':_v(rec,'Industry / Segment'),
            'Priority':_v(rec,'Priority (High/Medium/Low)'),
            'BANT Score':_safe_score(rec,'BANT Composite Score'),
            'Priority Rationale':_priority_explanation(rec),
        }
        for dim in ('Budget','Authority','Need','Timeline'):
            record[dim]=_safe_score(rec,'BANT '+dim+' Score')
            record[dim+' Band']=_dimension_band(record[dim])
            record[dim+' Reason']=reasons[dim]
        records.append(record)
    return pd.DataFrame(records).sort_values('BANT Score',ascending=False).reset_index(drop=True)



def _format_prioritization_table_html(frame):
    if frame is None or frame.empty:
        return '<p>No prioritized leads available.</p>'
    colors={'High':('#dcfce7','#15803d'),'Medium':('#fef3c7','#92400e'),'Low':('#fee2e2','#991b1b')}
    trs=[]
    for _,rec in frame.iterrows():
        esc=lambda value:html.escape(str(value))
        bg,fg=colors.get(rec['Priority'],('#f1f5f9','#475569'))
        cells=[]
        for dim in ('Budget','Authority','Need','Timeline'):
            band=rec[dim+' Band'];bb,bf=colors[band]
            cells.append(f'<td class="bant"><span class="band" style="background:{bb};color:{bf}">{band}</span><div class="dimreason">{esc(rec[dim+" Reason"])}</div></td>')
        trs.append(f'''<tr><td class="id">{esc(rec['Lead ID'])}</td>
           <td><strong class="account">{esc(rec['Account Name'])}</strong><span class="sub">{esc(rec['Industry'])}</span></td>
           <td><span class="prio" style="background:{bg};color:{fg}">{esc(rec['Priority'])}</span><div class="score">{float(rec['BANT Score']):.2f} / 100</div></td>
           {''.join(cells)}<td class="rationale">{esc(rec['Priority Rationale'])}</td></tr>''')
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
    *{{box-sizing:border-box}}body{{font-family:Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f6f7fb;margin:0;padding:13px;color:#0f172a}}
    .wrap{{background:white;border:1px solid #e2e8f0;border-radius:12px;overflow:hidden}}.scroll{{overflow:auto;max-height:555px}}
    table{{border-collapse:collapse;table-layout:fixed;width:100%;min-width:1510px}}th{{position:sticky;top:0;z-index:2;background:#f8fafc;color:#64748b;text-align:left;font-size:10px;letter-spacing:.3px;text-transform:uppercase;padding:13px;border-bottom:2px solid #ede9fe}}
    td{{vertical-align:top;padding:12px;border-bottom:1px solid #edf2f7;font-size:11px;line-height:1.45;overflow-wrap:anywhere}}tr:nth-child(even){{background:#fafbfe}}tr:hover{{background:#f5f3ff}}
    .id{{width:120px;color:#64748b;font-size:10px}}.account{{font-size:13px;display:block}}.sub{{display:block;font-size:10px;color:#64748b;margin-top:6px}}
    .prio,.band{{display:inline-block;border-radius:99px;padding:4px 9px;font-weight:800;font-size:10px}}.score{{font-size:10px;color:#94a3b8;margin-top:7px;font-weight:600}}
    .dimreason{{color:#475569;font-size:10px;margin-top:9px}}.rationale{{font-size:11px;color:#334155;font-weight:600}}
    </style></head><body><div class="wrap"><div class="scroll"><table><colgroup><col style="width:125px"><col style="width:160px"><col style="width:110px"><col style="width:220px"><col style="width:220px"><col style="width:220px"><col style="width:220px"><col style="width:270px"></colgroup>
    <thead><tr><th>Lead ID</th><th>Account</th><th>Priority</th><th>Budget</th><th>Authority</th><th>Need</th><th>Timeline</th><th>Priority Rationale</th></tr></thead>
    <tbody>{''.join(trs)}</tbody></table></div></div></body></html>'''



def _format_weights_to_html() -> str:
    """Expandable BANT cards, inline editable weight numbers, and fixed explanations."""
    data=json.dumps(BANT_CATEGORIES,ensure_ascii=False).replace('<','\\u003c')
    html_ui=r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
*{box-sizing:border-box}body{font-family:Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f6f7fb;color:#0f172a;margin:0;padding:18px}.wrap{max-width:1100px;margin:auto;display:flex;flex-direction:column;gap:14px}
h2{font-size:21px;margin:0 0 6px}.intro p{font-size:12px;color:#64748b;margin:0}.card{background:white;border:1px solid #e5e7eb;border-radius:15px;overflow:hidden;box-shadow:0 4px 18px rgba(15,23,42,.04)}
summary{list-style:none;cursor:pointer;padding:17px;display:flex;gap:16px;align-items:center}summary::-webkit-details-marker{display:none}.hdr{flex:1;min-width:0}.heading{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.icon{width:34px;height:34px;border-radius:9px;background:#f3e8ff;display:grid;place-items:center;font-size:18px}.title{font-weight:800;font-size:15px}.pill{background:#f3e8ff;color:#6b21a8;border:1px solid #ddd6fe;padding:4px 8px;border-radius:999px;font-size:10px;font-weight:700}
.desc{font-size:12px;color:#64748b;margin:9px 0}.chips{display:flex;gap:6px;flex-wrap:wrap}.chip{border:1px solid #e2e8f0;background:#f8fafc;font-size:10px;color:#475569;border-radius:999px;padding:5px 8px}.circle{width:65px;height:65px;border-radius:50%;background:conic-gradient(#7500c0 calc(var(--pct)*1%),#e5e7eb 0);display:grid;place-items:center;flex-shrink:0}.circle span{width:49px;height:49px;border-radius:50%;background:white;display:grid;place-items:center;font-weight:900;font-size:13px}
.content{display:grid;grid-template-columns:1fr 1fr;gap:15px;padding:15px 17px;border-top:1px solid #f1f5f9}.panel{border:1px solid #e2e8f0;border-radius:12px;padding:13px;background:#f8fafc}.panel-head{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}.panel h4{font-size:10px;color:#64748b;text-transform:uppercase;letter-spacing:.4px;margin:0}.row{display:flex;align-items:center;justify-content:space-between;gap:9px;background:white;border:1px solid #e2e8f0;padding:10px;border-radius:9px;margin:7px 0;font-size:12px}.row strong{color:#7500c0}.panel ul{margin:0;padding-left:17px;font-size:12px;line-height:1.8;color:#475569}.panel li{margin-bottom:6px}button{cursor:pointer;font-family:inherit}.edit{background:white;color:#7500c0;border:1px solid #ddd6fe;border-radius:7px;font-weight:700;font-size:11px;padding:6px 10px}.inp{width:69px;text-align:right;border:1px solid #c4b5fd;border-radius:6px;padding:6px;color:#7500c0;font-weight:700}.actions{display:flex;gap:7px;margin-top:10px}.actions button{border-radius:7px;font-size:11px;padding:8px 10px;font-weight:700}.apply{background:#7500c0;color:white;border:0}.cancel{border:1px solid #cbd5e1;background:white;color:#475569}.error{font-size:11px;color:#b91c1c}.fine{font-size:11px;color:#15803d}.note{font-size:11px;color:#64748b}.category{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;font-size:12px}
@media(max-width:680px){.content{grid-template-columns:1fr}}
</style></head><body><div class="wrap"><div class="intro"><h2>BANT Qualification | Category & Signal Weights</h2><p>Expand a category to review signal contributions and adjust weights within the signals panel.</p></div><div id="cards"></div><div id="notice" class="note"></div></div>
<script>
const categories=__DATA__; const root=document.getElementById('cards'); const notice=document.getElementById('notice');
const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function render(){root.innerHTML='';categories.forEach((c,index)=>{const card=document.createElement('details');card.className='card';card.open=index===0;
card.innerHTML=`<summary><div class="hdr"><div class="heading"><span class="icon">${esc(c.icon)}</span><span class="title">${esc(c.title)}</span><span class="pill">${c.title==='Need'?'High':'Core'} Impact</span></div><div class="desc">${esc(c.desc)}</div><div class="chips">${c.chips.map(x=>`<span class="chip">${esc(x)}</span>`).join('')}</div></div><div class="circle" style="--pct:${c.weight}"><span>${c.weight}%</span></div></summary><div class="content"><div class="panel"><div class="panel-head"><h4>Signals Used · Subcategory Weights</h4><button class="edit">✎ Edit</button></div><div class="weight-rows"></div><div class="error"></div><div class="actions" hidden><button class="apply">Apply Changes</button><button class="cancel">Cancel</button></div></div><div class="panel"><div class="panel-head"><h4>How This Informs BANT</h4></div><ul>${c.why.map(s=>`<li>${esc(s)}</li>`).join('')}</ul></div></div>`;
root.appendChild(card);const rows=card.querySelector('.weight-rows'),edit=card.querySelector('.edit'),actions=card.querySelector('.actions'),err=card.querySelector('.error');
function show(editing){rows.innerHTML='';if(editing){rows.innerHTML=`<div class="category"><strong>Category Weight (%)</strong><input class="inp cat-input" type="number" min="0" max="100" value="${c.weight}"></div>`;}c.breakdown.forEach(([n,w])=>{const r=document.createElement('div');r.className='row';r.innerHTML=editing?`<span>${esc(n)}</span><input class="inp sub-input" type="number" min="0" max="100" value="${w}">`:`<span>${esc(n)}</span><strong>${w}%</strong>`;rows.appendChild(r);});}
show(false);edit.onclick=e=>{e.preventDefault();show(true);actions.hidden=false;edit.hidden=true;err.textContent='';};card.querySelector('.cancel').onclick=()=>{show(false);actions.hidden=true;edit.hidden=false;err.textContent='';};
card.querySelector('.apply').onclick=()=>{const w=Number(card.querySelector('.cat-input').value),subs=Array.from(card.querySelectorAll('.sub-input')).map(x=>Number(x.value));const check=n=>Number.isInteger(n)&&n>=0&&n<=100;if(!check(w)||!subs.every(check)){err.textContent='Weights must be integers from 0–100.';return;}if(subs.reduce((a,b)=>a+b,0)!==100){err.textContent='Subcategory weights must total 100%.';return;}c.weight=w;c.breakdown=c.breakdown.map(([n],i)=>[n,subs[i]]);card.querySelector('.circle').style.setProperty('--pct',w);card.querySelector('.circle span').textContent=w+'%';show(false);actions.hidden=true;edit.hidden=false;const total=categories.reduce((a,x)=>a+x.weight,0);notice.className=total===100?'fine':'error';notice.textContent=total===100?'Weights updated. Category allocation totals 100%.':`Weights updated for ${c.title}. Category allocation now totals ${total}%; adjust another category to restore 100%.`;};
});}render();
</script></body></html>'''
    return html_ui.replace('__DATA__',data)


def lead_scoring_page(df=None):
    """Customer360 -> BANT weights -> account prioritization, using the shared workbook."""
    st.markdown(_get_global_css(),unsafe_allow_html=True)
    try:
        raw, source=_read_lead_data(df)
        valid, excluded=_valid_records(raw)
        if valid.empty:
            st.error("No valid account records found after cleansing.")
            return
        needed=["Company Name","Company ID","BANT Composite Score","Priority (High/Medium/Low)"]
        absent=[k for k in needed if k not in valid.columns]
        if absent:
            st.error("Required data fields missing: "+", ".join(absent))
            return
    except Exception as ex:
        st.error(str(ex))
        return

    result_df=_build_prioritization_frame(valid)
    st.session_state['lead_prioritization_df']=result_df
    st.markdown("<h3 class='main-title'>🎯 Lead Qualification &amp; Prioritization — BANT Intelligence Engine</h3>",unsafe_allow_html=True)
    st.markdown("<p class='panel-desc-left'>Review enriched customer intelligence across firmographics, marketing contacts, advertising technologies, estimated marketing and advertising spend, intent and growth. The BANT framework organizes account-level evidence into priority rankings and explainable sales outreach rationales.</p>",unsafe_allow_html=True)

    a,b,c=st.columns([1.2,1.2,6.6])
    with a:
        run=st.button('Run Prioritization',key='lead_run',type='primary',use_container_width=True)
    with b:
        stop=st.button('Stop Process',key='lead_stop',use_container_width=True)
    if stop:
        st.session_state['lead_stop_requested']=True
    st.session_state.setdefault('lead_cached',{})
    st.session_state.setdefault('lead_run_id',0)
    st.session_state.setdefault('lead_step_logs',{})
    st.session_state.setdefault('lead_completed_steps',set())

    if run:
        st.session_state['lead_cached']={}
        st.session_state['lead_step_logs']={}
        st.session_state['lead_completed_steps']=set()
        st.session_state['lead_stop_requested']=False
        st.session_state['lead_run_id']+=1

    exp_labels={
        'load_data':'📊 View Customer 360° Data',
        'category_weights':'⚖️ View BANT Category & Signal Weights',
        'prioritization_table':'🏆 View Lead Prioritization Results',
    }
    shells={}
    st.markdown('<hr>',unsafe_allow_html=True)
    for task in ALL_TASKS:
        key=task['key']; complete=key in st.session_state['lead_completed_steps']
        st.markdown("<div class='task-card'>",unsafe_allow_html=True)
        title_ph=st.empty()
        title_ph.markdown(f"<div class='task-card-header'><div class='task-name'><span class='step-label'>STEP {task['step_num']} — </span>{html.escape(task['name'])} {status_dot('#2db24a' if complete else '#999999',12)}<span style='color:{'#15803d' if complete else '#64748b'}'>— {'Complete' if complete else 'Pending'}</span></div></div>",unsafe_allow_html=True)
        progress_ph=st.empty(); log_ph=st.empty()
        log_html=st.session_state['lead_step_logs'].get(key)
        log_ph.markdown(log_html if log_html else "<div class='agent-log-box agent-log-empty'>Background pipeline activity will appear after the run starts.</div>",unsafe_allow_html=True)
        with st.expander(exp_labels[key],expanded=False):
            result_ph=st.empty()
            if complete:
                with result_ph.container():
                    if key=='load_data':
                        components.html(_format_account_summary_table_html(valid),height=680,scrolling=True)
                    elif key=='category_weights':
                        components.html(_format_weights_to_html(),height=910,scrolling=True)
                    else:
                        components.html(_format_prioritization_table_html(result_df),height=700,scrolling=True)
            else:
                result_ph.markdown("<div class='output-box'>(no results yet)</div>",unsafe_allow_html=True)
        shells[key]=(title_ph,progress_ph,log_ph,result_ph)
        st.markdown('</div>',unsafe_allow_html=True)

    overall=st.empty()
    if run:
        overall.progress(0,text='Overall Pipeline Progress')
        for idx,task in enumerate(ALL_TASKS):
            if st.session_state.get('lead_stop_requested'):
                st.warning('Pipeline stopped.')
                break
            key=task['key'];title_ph,progress_ph,log_ph,result_ph=shells[key]
            title_ph.markdown(f"<div class='task-card-header'><div class='task-name'><span class='step-label'>STEP {idx+1} — </span>{html.escape(task['name'])} {status_dot('#f0c040',12)}<span style='color:#b45309'>— Running</span></div></div>",unsafe_allow_html=True)
            lines=STEP_LOGS[key];msg=''
            for j,line in enumerate(lines,1):
                ts=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                msg+=f"<div class='agent-log-line info'><span class='source-tag'>{ts}</span> {line}</div>"
                shown=f"<div class='agent-log-box'>{msg}</div>"
                log_ph.markdown(shown,unsafe_allow_html=True)
                pct=int(j/len(lines)*100)
                progress_ph.markdown(f"<div style='font-size:12px;font-weight:600'>Executing... {pct}%</div><progress value='{pct}' max='100' class='progress-inline'></progress>",unsafe_allow_html=True)
                time.sleep(SIMULATE_TIME_PER_STEP)
            st.session_state['lead_step_logs'][key]=shown
            st.session_state['lead_completed_steps'].add(key)
            progress_ph.empty()
            title_ph.markdown(f"<div class='task-card-header'><div class='task-name'><span class='step-label'>STEP {idx+1} — </span>{html.escape(task['name'])} {status_dot('#2db24a',12)}<span style='color:#15803d'>— Complete</span></div></div>",unsafe_allow_html=True)
            with result_ph.container():
                if key=='load_data':
                    components.html(_format_account_summary_table_html(valid),height=680,scrolling=True)
                elif key=='category_weights':
                    components.html(_format_weights_to_html(),height=910,scrolling=True)
                else:
                    components.html(_format_prioritization_table_html(result_df),height=700,scrolling=True)
            overall.progress(int((idx+1)/len(ALL_TASKS)*100),text=f'Overall Pipeline Progress — {idx+1}/{len(ALL_TASKS)} complete')
        overall.empty()


    # CRM readiness section persists after Streamlit reruns.
    pipeline_complete = (
        not st.session_state.get('lead_stop_requested', False)
        and all(task['key'] in st.session_state['lead_completed_steps'] for task in ALL_TASKS)
    )

    if pipeline_complete:
        counts = result_df["Priority"].value_counts()
        total = len(result_df)

        high = int(counts.get("High", 0))
        medium = int(counts.get("Medium", 0))
        low = int(counts.get("Low", 0))

        def percentage(n):
            return f"{n / total:.0%}" if total else "0%"

        summary = [
            ("High Priority", high, percentage(high), "Immediate outreach", "#15803d"),
            ("Medium Priority", medium, percentage(medium), "Targeted follow-up", "#b45309"),
            ("Low Priority", low, percentage(low), "Nurture / monitor", "#b91c1c"),
        ]

        # Keep the entire completion section left-aligned and compact.
        main_col, _ = st.columns([4, 1])

        with main_col:
            with st.container(border=True):

                # Completion heading
                st.markdown(
                    f"""
                    <div style="display:flex;align-items:flex-start;
                                gap:10px;margin-bottom:18px;">
                        <div style="font-size:22px;color:#16a34a;
                                    line-height:1.2;">&#10003;</div>
                        <div>
                            <div style="font-size:17px;font-weight:750;
                                        color:#1f2937;">
                                Lead Prioritization Complete — Ready for CRM Integration
                            </div>
                            <div style="font-size:13px;color:#64748b;
                                        line-height:1.6;margin-top:6px;">
                                {total} enriched and qualified leads prepared
                                with priority tiers, BANT assessments,
                                and actionable sales insights for CRM ingestion.
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Prioritization summary heading
                st.markdown(
                    """
                    <div style="font-size:14px;font-weight:750;
                                color:#334155;margin:4px 0 12px;">
                        Prioritization Summary
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # KPI cards
                # cards = "".join(
                #     f"""
                #     <div style="
                #         flex:1 1 0;
                #         min-width:0;
                #         border:1px solid #e2e8f0;
                #         border-radius:10px;
                #         padding:16px 18px;
                #         background:#f8fafc;
                #         box-sizing:border-box;
                #     ">
                #         <div style="
                #             font-size:13px;
                #             font-weight:700;
                #             color:#334155;
                #         ">
                #             <span style="color:{color};
                #                          font-size:13px;">&#9679;</span>
                #             {label}
                #         </div>

                #         <div style="
                #             font-size:30px;
                #             font-weight:800;
                #             color:#0f172a;
                #             margin:8px 0 4px;
                #             line-height:1.2;
                #         ">
                #             {count}
                #             <span style="
                #                 font-size:13px;
                #                 color:#64748b;
                #                 font-weight:500;
                #             ">({share})</span>
                #         </div>

                #         <div style="
                #             font-size:12px;
                #             color:#64748b;
                #         ">
                #             {action}
                #         </div>
                #     </div>
                #     """
                #     for label, count, share, action, color in summary
                # )
                cards = "".join(
                    f"""
                    <div style="flex:1;min-width:0;border:1px solid #e2e8f0;
                                border-radius:10px;padding:16px 18px;
                                background:#f8fafc;box-sizing:border-box;">
                        <div style="font-size:13px;font-weight:700;color:#334155;">
                            <span style="color:{color};">&#9679;</span> {label}
                        </div>
                        <div style="font-size:30px;font-weight:800;
                                    color:#0f172a;margin:8px 0 4px;">
                            {count}
                            <span style="font-size:13px;color:#64748b;
                                        font-weight:500;">({share})</span>
                        </div>
                        <div style="font-size:12px;color:#64748b;">
                            {action}
                        </div>
                    </div>
                    """
                    for label, count, share, action, color in summary
                )

                cards_html = (
                    '<div style="display:flex;gap:12px;width:100%;margin-bottom:12px;">'
                    + cards
                    + '</div>'
                )

                st.markdown(
                    textwrap.dedent(cards_html).replace("\n", ""),
                    unsafe_allow_html=True,
                )


                # Download button
                download_col, _ = st.columns([1.8, 3.2])

                with download_col:
                    st.download_button(
                        label="⬇ Download Prioritized Leads",
                        data=result_df.to_csv(index=False).encode("utf-8"),
                        file_name="bant_prioritized_leads.csv",
                        mime="text/csv",
                        key="lead_final_crm_download",
                        use_container_width=True,
                        type="primary",
                    )
