"""Zener Finance — elegant light dashboard.
Sidebar visible by default (260px), no top chrome, polished tables,
SVG charts, no external libraries beyond streamlit/pandas/requests.
"""
import re
from datetime import datetime
from io import StringIO
from urllib.parse import urlencode

import pandas as pd
import requests
import streamlit as st

st.set_page_config(
    page_title="Zener Finance",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

COMPANY_NAME = "Zener"
PUBLISHED_URL = (
    "https://docs.google.com/spreadsheets/d/e/"
    "2PACX-1vRQBlA2HUH-HScQYqaBTv0nZ7XRFM5D-JnCi9ZT4HEtmh0PsUPqdVK0AOIpTJR_UA"
    "/pub"
)
CANONICAL_ORDER = [
    "Dashboard", "Transactions", "Partner Ledger", "Budget Setup",
    "Recording & Tracking", "Quotations", "Invoices", "Purchases",
    "Supplier Payments", "Company Bank Account",
]
TAB_ICONS = {
    "Overview": "◈", "Dashboard": "▦", "Transactions": "⇄",
    "Partner Ledger": "⚖", "Budget Setup": "▤",
    "Recording & Tracking": "✎", "Quotations": "✉", "Invoices": "▧",
    "Purchases": "▨", "Supplier Payments": "▷", "Company Bank Account": "▣",
}
CACHE_TTL = 300

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

:root {
  --bg: #F4F6FB; --surface: #FFFFFF; --surface-2: #F8FAFC;
  --border: #E2E8F0; --border-2: #CBD5E1;
  --text: #0B1F3A; --text-2: #334155; --muted: #64748B;
  --navy: #0B1F3A; --navy-2: #16304F;
  --accent: #C4123A; --accent-bright: #E11D48;
  --success: #059669; --success-bg: #DCFCE7;
  --danger: #DC2626; --danger-bg: #FEE2E2;
  --warn: #D97706; --warn-bg: #FEF3C7;
  --gold: #D4A843;
}

/* === HIDE STREAMLIT TOP CHROME === */
[data-testid="stHeader"],
header[data-testid="stHeader"],
.stApp > header {
  display: none !important;
  height: 0 !important;
  visibility: hidden !important;
}
[data-testid="stDecoration"] { display: none !important; }
[data-testid="stStatusWidget"] { display: none !important; }

html, body, [class*="css"] {
  font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}
.stApp { background: var(--bg); color: var(--text); }

.block-container {
  padding: 1.25rem 2rem 3rem !important;
  max-width: 1500px !important;
  margin-top: 0 !important;
}

/* === SIDEBAR — 260px, elegant, expanded by default === */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0A1628 0%, #0B1F3A 45%, #16304F 100%) !important;
  border-right: 1px solid rgba(255,255,255,0.08) !important;
  width: 260px !important;
  min-width: 260px !important;
  max-width: 260px !important;
}
[data-testid="stSidebar"] > div:first-child {
  width: 100% !important;
  padding-top: 0 !important;
}
[data-testid="stSidebarContent"],
[data-testid="stSidebarUserContent"] {
  padding: 0 !important;
}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
  padding: 0 !important;
  gap: 0 !important;
}
[data-testid="stSidebar"] * { color: #E6EDF7 !important; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.08) !important; }

/* Nav items */
[data-testid="stSidebar"] [role="radiogroup"] {
  padding: 0 10px !important;
  gap: 2px !important;
  display: flex; flex-direction: column;
  margin-top: 4px;
}
[data-testid="stSidebar"] [role="radiogroup"] > label {
  padding: 10px 14px;
  border-radius: 9px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  color: #A8BCD4 !important;
  transition: all 0.18s cubic-bezier(0.2,0.8,0.2,1);
  border: 1px solid transparent;
  min-height: 40px;
  display: flex; align-items: center;
  margin: 0;
  position: relative;
}
[data-testid="stSidebar"] [role="radiogroup"] input[type="radio"] { display: none !important; }
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child { display: none !important; }
[data-testid="stSidebar"] [role="radiogroup"] > label:hover {
  background: rgba(255,255,255,0.06);
  color: #FFFFFF !important;
  transform: translateX(2px);
}
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
  background: linear-gradient(100deg, rgba(196,18,58,0.28), rgba(255,255,255,0.05));
  border-color: rgba(196,18,58,0.55);
  color: #FFFFFF !important;
  font-weight: 600;
  box-shadow: inset 3px 0 0 var(--accent-bright), 0 2px 8px rgba(196,18,58,0.18);
}

/* Refresh button */
[data-testid="stSidebar"] .stButton {
  padding: 0 10px !important;
  margin-top: 6px;
}
.stButton > button {
  border-radius: 9px !important;
  background: rgba(255,255,255,0.06) !important;
  border: 1px solid rgba(255,255,255,0.12) !important;
  color: #E6EDF7 !important;
  font-weight: 500;
  font-size: 12.5px;
  padding: 9px 14px !important;
  transition: all 0.2s ease;
  width: 100% !important;
  min-height: 40px !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
  background: var(--accent) !important;
  border-color: var(--accent) !important;
  color: #FFFFFF !important;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(196,18,58,0.35);
}

/* === SIDEBAR BRAND === */
.sidebar-brand {
  display: flex; align-items: center; gap: 12px;
  padding: 20px 18px 18px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
  margin-bottom: 4px;
}
.brand-mark {
  width: 40px; height: 40px; border-radius: 11px;
  background: linear-gradient(135deg, #E11D48 0%, #C4123A 50%, #0B1F3A 100%);
  display: grid; place-items: center;
  font-weight: 800; color: white; font-size: 16px;
  box-shadow: 0 4px 14px rgba(196,18,58,0.45), inset 0 1px 0 rgba(255,255,255,0.2);
  flex-shrink: 0;
}
.brand-text { line-height: 1.2; }
.brand-title {
  font-size: 15px; font-weight: 700; color: #FFFFFF;
  letter-spacing: -0.02em;
}
.brand-sub {
  font-size: 9.5px; font-weight: 700; letter-spacing: 0.14em;
  text-transform: uppercase; color: #7B92B5; margin-top: 3px;
}

.nav-label {
  font-size: 9.5px; font-weight: 700; letter-spacing: 0.14em;
  text-transform: uppercase; color: #5A6E8E;
  padding: 12px 18px 4px;
}

.sidebar-footer {
  font-size: 11px; color: #7B92B5;
  padding: 14px 18px 16px;
  border-top: 1px solid rgba(255,255,255,0.08);
  margin-top: 12px;
  line-height: 1.7;
}
.footer-dot {
  display: inline-block; width: 6px; height: 6px; border-radius: 50%;
  background: #34D399; box-shadow: 0 0 6px #34D399;
  margin-right: 6px; vertical-align: middle;
}

/* === COLLAPSE BUTTON (for when user collapses) === */
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"] {
  position: fixed !important;
  top: 14px !important;
  left: 14px !important;
  z-index: 100 !important;
}
[data-testid="collapsedControl"] button,
[data-testid="stSidebarCollapsedControl"] button {
  background: white !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  box-shadow: 0 2px 8px rgba(15,23,42,0.1) !important;
  padding: 8px !important;
  width: 38px !important;
  height: 38px !important;
  color: var(--navy) !important;
}
[data-testid="collapsedControl"] button:hover,
[data-testid="stSidebarCollapsedControl"] button:hover {
  background: var(--navy) !important;
  color: white !important;
}

/* === PAGE HEADER === */
.page-header { margin-bottom: 18px; }
.eyebrow {
  font-size: 10.5px; font-weight: 700; letter-spacing: 0.14em;
  text-transform: uppercase; color: var(--accent-bright);
  display: inline-flex; align-items: center; gap: 6px; margin-bottom: 4px;
}
.eyebrow::before {
  content: ""; width: 14px; height: 1px; background: var(--accent-bright);
}
h1.page-title {
  margin: 0; font-family: 'Manrope', sans-serif;
  font-size: 26px; font-weight: 800; letter-spacing: -0.03em; color: var(--navy);
  line-height: 1.15;
}
.page-subtitle { margin: 4px 0 0; font-size: 13px; color: var(--muted); }

/* === KPI GRID === */
.kpi-grid {
  display: grid; grid-template-columns: repeat(4, 1fr);
  gap: 12px; margin: 0 0 20px;
}
.kpi {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 14px; padding: 16px 18px;
  box-shadow: 0 1px 3px rgba(15,23,42,0.04), 0 4px 12px rgba(15,23,42,0.03);
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
  position: relative; overflow: hidden;
}
.kpi:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(15,23,42,0.08), 0 10px 28px rgba(15,23,42,0.06);
  border-color: var(--border-2);
}
.kpi::before {
  content: ""; position: absolute; left: 0; top: 12px; bottom: 12px;
  width: 3px; border-radius: 0 3px 3px 0; background: var(--navy);
}
.kpi.profit::before { background: var(--success); }
.kpi.loss::before { background: var(--danger); }
.kpi.accent::before { background: var(--gold); }

.kpi-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.kpi-label {
  font-size: 10.5px; font-weight: 700; letter-spacing: 0.08em;
  text-transform: uppercase; color: var(--muted);
}
.kpi-icon {
  width: 24px; height: 24px; border-radius: 6px;
  display: grid; place-items: center; font-size: 11px;
  background: var(--surface-2); color: var(--muted);
}
.kpi.profit .kpi-icon { background: var(--success-bg); color: var(--success); }
.kpi.loss .kpi-icon { background: var(--danger-bg); color: var(--danger); }
.kpi.accent .kpi-icon { background: var(--warn-bg); color: var(--warn); }

.kpi-value {
  font-family: 'Manrope', sans-serif; font-size: 22px; font-weight: 800;
  letter-spacing: -0.03em; line-height: 1.1; color: var(--navy);
  font-variant-numeric: tabular-nums;
}
.kpi-value .cur {
  font-size: 10px; font-weight: 700; color: var(--muted);
  letter-spacing: 0.05em; margin-right: 3px;
}
.kpi.profit .kpi-value { color: var(--success); }
.kpi.loss .kpi-value { color: var(--danger); }
.kpi-hint {
  font-size: 11.5px; font-weight: 600; color: var(--muted); margin-top: 6px;
  display: inline-flex; align-items: center; gap: 4px;
}
.kpi-hint.profit { color: var(--success); }
.kpi-hint.loss { color: var(--danger); }

/* === CARDS === */
.card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 14px; padding: 18px 20px; margin-bottom: 16px;
  box-shadow: 0 1px 3px rgba(15,23,42,0.04);
}
.card-title {
  margin: 0 0 3px; font-family: 'Manrope', sans-serif;
  font-size: 14.5px; font-weight: 700; color: var(--navy);
  letter-spacing: -0.02em;
}
.card-sub { margin: 0 0 14px; font-size: 12px; color: var(--muted); }

/* === TABLES === */
.table-wrap {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  overflow: hidden;
  box-shadow: 0 1px 3px rgba(15,23,42,0.04), 0 6px 20px rgba(15,23,42,0.05);
  max-height: 620px;
  overflow-y: auto;
  margin-bottom: 14px;
}
.z-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.z-table thead th {
  background: linear-gradient(180deg, #FAFBFD, #F1F5F9);
  padding: 14px 18px;
  font-size: 10px; font-weight: 700;
  letter-spacing: 0.1em; text-transform: uppercase;
  color: #64748B;
  border-bottom: 1px solid var(--border);
  position: sticky; top: 0; z-index: 2;
  white-space: nowrap; text-align: left;
  font-family: 'DM Sans', sans-serif;
}
.z-table thead th.right { text-align: right; }
.z-table thead th:first-child { padding-left: 22px; }
.z-table thead th:last-child { padding-right: 22px; }

.z-table tbody tr {
  border-bottom: 1px solid #EEF2F7;
  transition: background 0.12s ease;
}
.z-table tbody tr:last-child { border-bottom: none; }
.z-table tbody tr:nth-child(even) { background: #FCFDFF; }
.z-table tbody tr:hover { background: #F3F7FD !important; }

.z-table td {
  padding: 14px 18px;
  color: #1E293B;
  vertical-align: middle;
  font-size: 13px;
  line-height: 1.45;
}
.z-table td:first-child { padding-left: 22px; }
.z-table td:last-child { padding-right: 22px; }
.z-table td.right { text-align: right; }

.z-table td.money {
  font-family: 'Manrope', sans-serif;
  font-feature-settings: "tnum";
  font-variant-numeric: tabular-nums;
  font-weight: 700; font-size: 13.5px;
  letter-spacing: -0.01em; color: var(--navy);
}
.z-table td.money.income { color: var(--success); }
.z-table td.money.expense { color: var(--danger); }

.z-table tr.row-income { box-shadow: inset 3px 0 0 var(--success); }
.z-table tr.row-expense { box-shadow: inset 3px 0 0 var(--danger); }

/* === BADGES === */
.badge {
  display: inline-block; padding: 3px 10px; border-radius: 999px;
  font-size: 10.5px; font-weight: 700; letter-spacing: 0.02em;
  background: var(--surface-2); color: var(--muted);
  border: 1px solid var(--border); white-space: nowrap;
}
.badge-success { background: var(--success-bg); color: var(--success); border-color: transparent; }
.badge-danger { background: var(--danger-bg); color: var(--danger); border-color: transparent; }
.badge-warn { background: var(--warn-bg); color: var(--warn); border-color: transparent; }

/* === EMPTY / INFO === */
.empty-state {
  padding: 44px 20px; text-align: center; color: var(--muted);
  font-size: 13px; background: var(--surface);
  border: 1px dashed var(--border); border-radius: 14px;
}
.info-card {
  background: var(--surface); border: 1px solid var(--border);
  border-left: 3px solid var(--accent-bright);
  border-radius: 10px; padding: 11px 15px; margin: 10px 0;
  font-size: 12.5px; color: var(--text-2);
}

/* === CHART LEGEND === */
.chart-legend {
  display: flex; gap: 18px; margin-top: 10px;
  font-size: 12px; color: var(--muted);
}
.legend-item { display: inline-flex; align-items: center; gap: 6px; }
.legend-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }

/* === RESPONSIVE === */
@media (max-width: 1100px) {
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
  .block-container { padding: 1rem 1.5rem 2.5rem !important; }
}
@media (max-width: 720px) {
  .block-container { padding: 0.75rem 0.75rem 2rem !important; }
  h1.page-title { font-size: 20px; }
  .page-header { margin-bottom: 14px; }
  .kpi-grid { gap: 8px; margin-bottom: 16px; }
  .kpi { padding: 12px 14px; }
  .kpi-value { font-size: 17px; }
  .kpi-label { font-size: 9.5px; }
  .card { padding: 14px; border-radius: 12px; }
  .z-table { font-size: 12px; }
  .z-table th { padding: 11px 12px; font-size: 9px; }
  .z-table td { padding: 11px 12px; }
  .z-table thead th:first-child, .z-table td:first-child { padding-left: 14px; }
  .z-table thead th:last-child, .z-table td:last-child { padding-right: 14px; }
}
@media (max-width: 420px) {
  .kpi-grid { grid-template-columns: 1fr; }
  .z-table { font-size: 11px; }
  .z-table th { padding: 9px 10px; }
  .z-table td { padding: 10px 10px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>""", unsafe_allow_html=True)


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def discover_gids():
    candidates = [
        PUBLISHED_URL + "?output=html",
        PUBLISHED_URL + "?output=html&widget=true&headers=false",
    ]
    found = {}
    for url in candidates:
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            html = r.text
            for m in re.finditer(
                r'<a[^>]+href=["\']([^"\']*gid=(\d+)[^"\']*)["\'][^>]*>(.*?)</a>',
                html, re.I | re.S,
            ):
                label = re.sub("<.*?>", "", m.group(3)).strip()
                if label:
                    found[label] = m.group(2)
            for m in re.finditer(
                r'(?:sheetName|name)\s*[:=]\s*["\']([^"\']+)["\'][\s\S]{0,180}?gid\s*[:=]\s*["\']?(\d+)',
                html, re.I,
            ):
                found.setdefault(m.group(1).strip(), m.group(2))
            if found:
                break
        except requests.RequestException:
            continue
    return found


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_sheet(gid):
    params = {"single": "true", "output": "csv"}
    if gid is not None:
        params["gid"] = gid
    url = PUBLISHED_URL + "?" + urlencode(params)
    r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    df = pd.read_csv(
        StringIO(r.content.decode("utf-8-sig", errors="replace")),
        header=None, dtype=str,
    )
    return df.dropna(how="all").dropna(axis=1, how="all").fillna("")


def _norm(s):
    return re.sub(r"[^a-z0-9]+", "", str(s).lower())


def filter_tabs(discovered):
    canon = {_norm(n): n for n in CANONICAL_ORDER}
    result = {}
    for name, gid in discovered.items():
        k = _norm(name)
        if k in canon:
            result[canon[k]] = gid
    ordered = {}
    for c in CANONICAL_ORDER:
        if c in result:
            ordered[c] = result[c]
    return ordered


def load_all():
    gids = filter_tabs(discover_gids())
    tables = {}
    for name, gid in gids.items():
        try:
            tables[name] = fetch_sheet(gid)
        except Exception:
            tables[name] = pd.DataFrame()
    return tables


if "tables" not in st.session_state:
    with st.spinner("Connecting to published Google Sheets…"):
        st.session_state.tables = load_all()
        st.session_state.refreshed = datetime.now().strftime("%d %b %Y · %H:%M")

tables = st.session_state.tables


def esc(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    s = str(v)
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def clean(v):
    return str(v).strip().lower() if v is not None else ""


def find_col(df, patterns):
    for c in df.columns:
        cl = clean(c)
        for p in patterns:
            if p in cl:
                return c
    return None


def numeric(series):
    return pd.to_numeric(
        series.astype(str).str.replace(",", "", regex=False)
        .str.replace(r"[^0-9.\-]", "", regex=True),
        errors="coerce",
    ).fillna(0)


def sum_col(df, col):
    if df.empty or col is None or col not in df.columns:
        return 0.0
    return float(numeric(df[col]).sum())


def to_float(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    s = str(v).replace(",", "").replace("BHD", "").strip()
    if s in ("", "-", "—", "nan"):
        return None
    try:
        return float(s)
    except Exception:
        return None


def detect_money_cols(df):
    kws = ["amount", "total", "paid", "balance", "budget", "subtotal",
           "vat", "due", "value", "capital", "variance"]
    return [c for c in df.columns if any(kw in clean(c) for kw in kws)]


def find_header(df):
    if df.empty:
        return df
    best_idx, best_score = 0, -1
    for idx in range(min(15, len(df))):
        row_vals = df.iloc[idx].tolist()
        non_empty = [str(v).strip() for v in row_vals if str(v).strip()]
        if len(non_empty) < 2:
            continue
        text_like = sum(1 for v in non_empty if not re.match(r"^[\d,.\-\s]+$", v))
        score = len(non_empty) + text_like * 2
        if score > best_score:
            best_score, best_idx = score, idx
    names = [str(v).strip() or f"Col{i+1}"
             for i, v in enumerate(df.iloc[best_idx].tolist())]
    data = df.iloc[best_idx + 1:].copy()
    data.columns = names
    return data.dropna(how="all").reset_index(drop=True)


def kpi(label, value, hint=None, icon="", kind="", currency="BHD"):
    if isinstance(value, (int, float)):
        val_str = f'<span class="cur">{currency}</span>{float(value):,.2f}'
    else:
        val_str = esc(value)
    hint_cls = "profit" if kind == "profit" else "loss" if kind == "loss" else ""
    hint_html = f'<div class="kpi-hint {hint_cls}">{hint}</div>' if hint else ""
    return (
        f'<div class="kpi {kind}">'
        f'<div class="kpi-head"><div class="kpi-label">{esc(label)}</div>'
        f'<div class="kpi-icon">{icon}</div></div>'
        f'<div class="kpi-value">{val_str}</div>{hint_html}</div>'
    )


def pnl_kpi(label, value, reference=None, currency="BHD"):
    v = float(value)
    if v > 0:
        kind, arrow, sign = "profit", "▲", "+"
    elif v < 0:
        kind, arrow, sign = "loss", "▼", ""
    else:
        kind, arrow, sign = "", "—", ""
    pct = ""
    if reference and reference != 0:
        pct = f" ({(v / abs(reference)) * 100:+.1f}%)"
    hint = f"{arrow} {sign}{currency} {abs(v):,.2f}{pct}"
    return kpi(label, abs(v), hint=hint, icon=arrow, kind=kind, currency=currency)


def status_badge(val):
    sv = str(val).lower().strip()
    if sv in ("paid", "completed", "accepted", "cleared", "reimbursed", "under budget"):
        return f'<span class="badge badge-success">{esc(val)}</span>'
    if sv in ("pending", "in progress", "sent", "partially paid", "scheduled", "draft", "over budget"):
        return f'<span class="badge badge-warn">{esc(val)}</span>'
    if sv in ("overdue", "declined", "expired", "open"):
        return f'<span class="badge badge-danger">{esc(val)}</span>'
    return f'<span class="badge">{esc(val)}</span>'


def build_table(df, type_col=None, status_col=None, max_rows=None):
    if df.empty:
        return '<div class="empty-state">No data available</div>'
    money_cols = set(detect_money_cols(df))

    if max_rows and len(df) > max_rows:
        display = df.head(max_rows)
        footer = f'<div class="info-card">Showing {max_rows} of {len(df)} rows — download CSV for full data</div>'
    else:
        display = df
        footer = ""

    parts = ['<div class="table-wrap"><table class="z-table"><thead><tr>']
    for col in df.columns:
        cls = ' class="right"' if col in money_cols else ""
        parts.append(f'<th{cls}>{esc(col)}</th>')
    parts.append('</tr></thead><tbody>')

    for _, row in display.iterrows():
        row_cls = ""
        if type_col and type_col in df.columns:
            tv = str(row[type_col]).lower()
            if tv == "income":
                row_cls = "row-income"
            elif tv == "expense":
                row_cls = "row-expense"
        parts.append(f'<tr class="{row_cls}">')

        for col in df.columns:
            val = row[col]
            if col in money_cols:
                num = to_float(val)
                if num is None:
                    parts.append(f'<td class="right money">{esc(val)}</td>')
                else:
                    cls = "right money"
                    if type_col and type_col in df.columns:
                        tv = str(row[type_col]).lower()
                        if tv == "income":
                            cls += " income"
                        elif tv == "expense":
                            cls += " expense"
                    parts.append(f'<td class="{cls}">{num:,.2f}</td>')
            elif status_col and col == status_col:
                parts.append(f'<td>{status_badge(val)}</td>')
            else:
                parts.append(f'<td>{esc(val)}</td>')
        parts.append('</tr>')
    parts.append('</tbody></table></div>')
    parts.append(footer)
    return "".join(parts)


def svg_chart(months, income, expenses):
    if not months or len(months) < 2:
        return '<div class="empty-state">Not enough data to render chart</div>'
    w, h = 900, 280
    pl, pr, pt, pb = 55, 20, 30, 45
    pw, ph = w - pl - pr, h - pt - pb
    all_vals = list(income) + list(expenses) + [1]
    max_val = max(all_vals)
    nice_max = max_val * 1.15 if max_val > 0 else 1

    def y_of(v):
        return pt + ph - (v / nice_max) * ph

    n = len(months)
    step = pw / max(n - 1, 1)
    inc_pts = [(pl + i * step, y_of(v)) for i, v in enumerate(income)]
    exp_pts = [(pl + i * step, y_of(v)) for i, v in enumerate(expenses)]

    def smooth(pts):
        if len(pts) < 2:
            return ""
        d = f"M {pts[0][0]:.1f},{pts[0][1]:.1f}"
        for i in range(len(pts) - 1):
            p0 = pts[i - 1] if i > 0 else pts[i]
            p1 = pts[i]
            p2 = pts[i + 1]
            p3 = pts[i + 2] if i + 2 < len(pts) else pts[i + 1]
            c1x = p1[0] + (p2[0] - p0[0]) / 6
            c1y = p1[1] + (p2[1] - p0[1]) / 6
            c2x = p2[0] - (p3[0] - p1[0]) / 6
            c2y = p2[1] - (p3[1] - p1[1]) / 6
            d += f" C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}"
        return d

    def area(pts):
        if not pts:
            return ""
        return f"{smooth(pts)} L {pts[-1][0]:.1f},{pt+ph:.1f} L {pts[0][0]:.1f},{pt+ph:.1f} Z"

    grid = []
    for i in range(5):
        y = pt + (ph / 4) * i
        grid.append(f'<line x1="{pl}" y1="{y:.1f}" x2="{w-pr}" y2="{y:.1f}" stroke="#E2E8F0" stroke-width="1" stroke-dasharray="3 3"/>')
        v = nice_max * (1 - i / 4)
        grid.append(f'<text x="{pl-8}" y="{y+4:.1f}" text-anchor="end" font-size="10" fill="#94A3B8">{v:,.0f}</text>')

    x_labels = []
    for i, m in enumerate(months):
        x = pl + i * step
        label = str(m)
        if len(label) > 10:
            label = label[:10] + "…"
        x_labels.append(f'<text x="{x:.1f}" y="{h-pb+22}" text-anchor="middle" font-size="10.5" fill="#64748B">{esc(label)}</text>')

    return f'''<svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet" style="width:100%;height:auto;display:block;">
        <defs>
            <linearGradient id="ig" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#059669" stop-opacity="0.28"/>
                <stop offset="100%" stop-color="#059669" stop-opacity="0"/>
            </linearGradient>
            <linearGradient id="eg" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#DC2626" stop-opacity="0.22"/>
                <stop offset="100%" stop-color="#DC2626" stop-opacity="0"/>
            </linearGradient>
        </defs>
        {"".join(grid)}
        <path d="{area(inc_pts)}" fill="url(#ig)"/>
        <path d="{area(exp_pts)}" fill="url(#eg)"/>
        <path d="{smooth(inc_pts)}" fill="none" stroke="#059669" stroke-width="2.5" stroke-linecap="round"/>
        <path d="{smooth(exp_pts)}" fill="none" stroke="#DC2626" stroke-width="2.5" stroke-linecap="round"/>
        {"".join(x_labels)}
    </svg>'''


def page_header(eyebrow, title, subtitle=None):
    sub = f'<p class="page-subtitle">{esc(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f'<div class="page-header"><div class="eyebrow">{esc(eyebrow)}</div>'
        f'<h1 class="page-title">{esc(title)}</h1>{sub}</div>',
        unsafe_allow_html=True,
    )


# ═══════════════ SIDEBAR ═══════════════
with st.sidebar:
    st.markdown(
        f'<div class="sidebar-brand">'
        f'<div class="brand-mark">◈</div>'
        f'<div class="brand-text">'
        f'<div class="brand-title">{COMPANY_NAME} Finance</div>'
        f'<div class="brand-sub">Partner Admin</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="nav-label">Workspace</div>', unsafe_allow_html=True)

    PAGES = ["Overview"] + list(tables.keys())
    NAV_LABELS = [f"{TAB_ICONS.get(p, '·')}  {p}" for p in PAGES]
    choice = st.radio("Navigation", NAV_LABELS, label_visibility="collapsed")
    page = PAGES[NAV_LABELS.index(choice)]

    if st.button("↻  Refresh live data"):
        discover_gids.clear()
        fetch_sheet.clear()
        st.session_state.tables = load_all()
        st.session_state.refreshed = datetime.now().strftime("%d %b %Y · %H:%M")
        st.rerun()

    st.markdown(
        f'<div class="sidebar-footer">'
        f'<div><span class="footer-dot"></span>{len(tables)} tabs connected</div>'
        f'<div style="margin-top:3px;">Updated {st.session_state.refreshed}</div>'
        f'<div style="margin-top:4px; color:#5A6E8E;">BHD · Bahrain Dinar</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


# ═══════════════ OVERVIEW ═══════════════
if page == "Overview":
    tx = tables.get("Transactions", pd.DataFrame())
    ledger = tables.get("Partner Ledger", pd.DataFrame())
    bank = tables.get("Company Bank Account", pd.DataFrame())
    inv = tables.get("Invoices", pd.DataFrame())
    pur = tables.get("Purchases", pd.DataFrame())

    tcol = find_col(tx, ["type"])
    acol = find_col(tx, ["amount"])
    income = expenses = profit = 0.0
    if not tx.empty and tcol and acol:
        tt = tx[tcol].astype(str).str.lower()
        aa = numeric(tx[acol])
        income = float(aa[tt.eq("income")].sum())
        expenses = float(aa[tt.eq("expense")].sum())
        profit = income - expenses

    bank_bal = 0.0
    if not bank.empty:
        rb = find_col(bank, ["running", "balance"])
        if rb:
            vals = numeric(bank[rb])
            vals = vals[vals != 0]
            if len(vals) > 0:
                bank_bal = float(vals.iloc[-1])
        if bank_bal == 0.0:
            bt = find_col(bank, ["type"])
            ba = find_col(bank, ["amount"])
            if bt and ba:
                tt = bank[bt].astype(str).str.lower()
                aa = numeric(bank[ba])
                bank_bal = float(aa[tt.eq("payment in")].sum() - aa[tt.eq("payment out")].sum())

    recv = sum_col(inv, find_col(inv, ["balance"]))
    payab = sum_col(pur, find_col(pur, ["balance"]))

    capital = 0.0
    if not ledger.empty:
        lt = find_col(ledger, ["type"])
        la = find_col(ledger, ["amount"])
        if lt and la:
            tt = ledger[lt].astype(str).str.lower()
            aa = numeric(ledger[la])
            capital = float(aa[tt.eq("capital contribution")].sum())

    page_header(
        f"{COMPANY_NAME} · {datetime.now().strftime('%B %Y')}",
        f"{COMPANY_NAME} Dashboard",
        "Business performance, cash movement and partner position at a glance.",
    )

    tiles = [
        kpi("Total Income", income, f"{len(tx)} entries", "✦", "", "BHD"),
        kpi("Total Expenses", expenses, "all entries", "−", "loss", "BHD"),
        pnl_kpi("Net Profit", profit, income, "BHD"),
        kpi("Bank Balance", bank_bal, "current cash", "▣", "accent", "BHD"),
        kpi("Receivables", recv, "from invoices", "←", "", "BHD"),
        kpi("Payables", payab, "to suppliers", "→", "", "BHD"),
        kpi("Partner Capital", capital, "total invested", "⚖", "accent", "BHD"),
        kpi("Transactions", len(tx), "all entries", "⇄", "", ""),
    ]
    st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    if not tx.empty and tcol and acol:
        chart = tx.copy()
        chart["_a"] = numeric(chart[acol])
        chart["_t"] = chart[tcol].astype(str).str.lower()
        mcol = find_col(chart, ["month", "period", "date"])
        if mcol:
            chart["_m"] = chart[mcol].astype(str)
            inc_m = chart[chart["_t"].eq("income")].groupby("_m")["_a"].sum()
            exp_m = chart[chart["_t"].eq("expense")].groupby("_m")["_a"].sum()
            months = sorted(set(inc_m.index) | set(exp_m.index))
            if len(months) >= 2:
                svg = svg_chart(
                    months,
                    [float(inc_m.get(m, 0)) for m in months],
                    [float(exp_m.get(m, 0)) for m in months],
                )
                legend = (
                    '<div class="chart-legend">'
                    '<span class="legend-item"><span class="legend-dot" style="background:#059669"></span>Income</span>'
                    '<span class="legend-item"><span class="legend-dot" style="background:#DC2626"></span>Expenses</span>'
                    '</div>'
                )
                st.markdown(
                    f'<div class="card"><h3 class="card-title">Income vs Expenses</h3>'
                    f'<p class="card-sub">Monthly breakdown</p>{svg}{legend}</div>',
                    unsafe_allow_html=True,
                )

    if not ledger.empty:
        pcol = find_col(ledger, ["partner"])
        lt = find_col(ledger, ["type"])
        la = find_col(ledger, ["amount"])
        if pcol and lt and la:
            partners = sorted(set(ledger[pcol].dropna().astype(str)) - {""})
            rows = []
            for p in partners:
                mask = ledger[pcol].astype(str).eq(p)
                tt = ledger[lt].astype(str).str.lower()
                aa = numeric(ledger[la])
                cap = float(aa[mask & tt.eq("capital contribution")].sum())
                reimb = float(aa[mask & tt.eq("reimbursement payout")].sum())
                draws = float(aa[mask & tt.eq("profit draw")].sum())
                share = profit / 3 if profit else 0.0
                rows.append({
                    "Partner": p, "Capital": cap, "Reimbursed": reimb,
                    "Draws": draws, "Profit Share": share,
                    "Equity": cap + share - draws,
                })
            if rows:
                pdf = pd.DataFrame(rows)
                st.markdown(
                    f'<div class="card"><h3 class="card-title">Partner Positions</h3>'
                    f'<p class="card-sub">Equal 1/3 split · capital and equity</p>'
                    f'{build_table(pdf)}</div>',
                    unsafe_allow_html=True,
                )

    if not tx.empty:
        recent = tx.tail(8).iloc[::-1]
        st.markdown(
            f'<div class="card"><h3 class="card-title">Recent Transactions</h3>'
            f'<p class="card-sub">Latest 8 entries</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            build_table(recent, type_col=tcol, max_rows=8),
            unsafe_allow_html=True,
        )

    if all(df.empty for df in tables.values()):
        st.markdown(
            '<div class="info-card">No data loaded. Check the published sheet URL and sharing settings.</div>',
            unsafe_allow_html=True,
        )


# ═══════════════ INDIVIDUAL TABS ═══════════════
else:
    df = tables.get(page, pd.DataFrame())
    icon = TAB_ICONS.get(page, "◈")

    if not df.empty:
        first = " ".join([clean(v) for v in df.iloc[0].tolist()[:6]])
        kws = ["date", "type", "category", "amount", "description",
               "invoice", "partner", "supplier", "quote", "client",
               "total", "status", "reference"]
        if not any(k in first for k in kws):
            detected = find_header(df)
            if not detected.empty and len(detected.columns) > 1:
                df = detected

    subtitles = {
        "Dashboard": "Raw Dashboard tab from your Google Sheet.",
        "Transactions": "Every income and expense entry.",
        "Partner Ledger": "Capital contributions, reimbursements and draws.",
        "Budget Setup": "Monthly category budgets and configuration.",
        "Recording & Tracking": "Operations activity log.",
        "Quotations": "Client quotations and sales pipeline.",
        "Invoices": "Client invoices, collections and receivables.",
        "Purchases": "Purchase orders and supplier payables.",
        "Supplier Payments": "Disbursements to suppliers.",
        "Company Bank Account": "Bank inflows, outflows and running balance.",
    }
    page_header(f"{icon} {page}", page,
                f"{subtitles.get(page, '')} · {len(df):,} rows")

    if page == "Transactions" and not df.empty:
        tcol = find_col(df, ["type"])
        acol = find_col(df, ["amount"])
        if tcol and acol:
            tt = df[tcol].astype(str).str.lower()
            aa = numeric(df[acol])
            inc = float(aa[tt.eq("income")].sum())
            exp = float(aa[tt.eq("expense")].sum())
            tiles = [
                kpi("Income", inc, "", "✦", "", "BHD"),
                kpi("Expenses", exp, "", "−", "loss", "BHD"),
                pnl_kpi("Net", inc - exp, inc, "BHD"),
                kpi("Entries", len(df), "", "⇄", "", ""),
            ]
            st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    elif page == "Partner Ledger" and not df.empty:
        tcol = find_col(df, ["type"])
        acol = find_col(df, ["amount"])
        if tcol and acol:
            tt = df[tcol].astype(str).str.lower()
            aa = numeric(df[acol])
            tiles = [
                kpi("Capital", float(aa[tt.eq("capital contribution")].sum()), "", "⚖", "accent", "BHD"),
                kpi("Reimbursed", float(aa[tt.eq("reimbursement payout")].sum()), "", "←", "", "BHD"),
                kpi("Draws", float(aa[tt.eq("profit draw")].sum()), "", "→", "loss", "BHD"),
                kpi("Entries", len(df), "", "⇄", "", ""),
            ]
            st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    elif page == "Invoices" and not df.empty:
        tot = find_col(df, ["total"])
        paid = find_col(df, ["paid"])
        bal = find_col(df, ["balance", "due"])
        ob = sum_col(df, bal)
        tiles = [
            kpi("Total Invoiced", sum_col(df, tot), "", "▧", "", "BHD"),
            kpi("Collected", sum_col(df, paid), "", "✓", "profit", "BHD"),
            kpi("Outstanding", ob, "", "!", "loss" if ob > 0 else "", "BHD"),
            kpi("Invoices", len(df), "", "▧", "", ""),
        ]
        st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    elif page == "Purchases" and not df.empty:
        tot = find_col(df, ["total"])
        paid = find_col(df, ["paid"])
        bal = find_col(df, ["balance", "due"])
        pend = sum_col(df, bal)
        tiles = [
            kpi("Total Purchases", sum_col(df, tot), "", "▨", "", "BHD"),
            kpi("Paid", sum_col(df, paid), "", "✓", "profit", "BHD"),
            kpi("Pending", pend, "", "!", "loss" if pend > 0 else "", "BHD"),
            kpi("Orders", len(df), "", "▨", "", ""),
        ]
        st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    elif page == "Company Bank Account" and not df.empty:
        tcol = find_col(df, ["type"])
        acol = find_col(df, ["amount"])
        if tcol and acol:
            tt = df[tcol].astype(str).str.lower()
            aa = numeric(df[acol])
            dep = float(aa[tt.eq("payment in")].sum())
            wd = float(aa[tt.eq("payment out")].sum())
            tiles = [
                kpi("Deposits", dep, "", "↓", "profit", "BHD"),
                kpi("Withdrawals", wd, "", "↑", "loss", "BHD"),
                pnl_kpi("Net Flow", dep - wd, dep, "BHD"),
                kpi("Transactions", len(df), "", "▣", "", ""),
            ]
            st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    elif page == "Quotations" and not df.empty:
        tot = find_col(df, ["total"])
        stat = find_col(df, ["status"])
        acc = pend = 0.0
        if stat and tot:
            sc = df[stat].astype(str).str.lower()
            acc = float(numeric(df.loc[sc.eq("accepted"), tot]).sum())
            pend = float(numeric(df.loc[sc.isin(["sent", "draft"]), tot]).sum())
        tiles = [
            kpi("Total Quoted", sum_col(df, tot), "", "✉", "", "BHD"),
            kpi("Accepted", acc, "", "✓", "profit", "BHD"),
            kpi("Pending", pend, "", "◷", "", "BHD"),
            kpi("Quotes", len(df), "", "✉", "", ""),
        ]
        st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    elif page == "Supplier Payments" and not df.empty:
        acol = find_col(df, ["amount"])
        stat = find_col(df, ["status"])
        comp = pend = 0.0
        if stat and acol:
            sc = df[stat].astype(str).str.lower()
            comp = float(numeric(df.loc[sc.eq("completed"), acol]).sum())
            pend = float(numeric(df.loc[sc.isin(["pending", "scheduled"]), acol]).sum())
        tiles = [
            kpi("Total Paid", sum_col(df, acol), "", "▷", "", "BHD"),
            kpi("Completed", comp, "", "✓", "profit", "BHD"),
            kpi("Pending", pend, "", "◷", "loss" if pend > 0 else "", "BHD"),
        ]
        st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    elif page == "Recording & Tracking" and not df.empty:
        stat = find_col(df, ["status"])
        comp = opn = 0
        if stat:
            sc = df[stat].astype(str).str.lower()
            comp = int(sc.eq("completed").sum())
            opn = int(sc.isin(["open", "in progress"]).sum())
        tiles = [
            kpi("Records", len(df), "", "✎", "", ""),
            kpi("Completed", comp, "", "✓", "profit", ""),
            kpi("Open", opn, "", "◷", "loss" if opn > 0 else "", ""),
        ]
        st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    elif page == "Budget Setup" and not df.empty:
        bud = find_col(df, ["monthly budget", "budget"])
        if bud:
            total_bud = sum_col(df, bud)
            cat = find_col(df, ["category"])
            n_cats = 0
            if cat:
                cats = df[cat].dropna()
                cats = cats[~cats.astype(str).str.lower().isin(
                    ["total", "total monthly budget", ""])]
                n_cats = len(cats)
            tiles = [
                kpi("Total Monthly Budget", total_bud, "", "▤", "accent", "BHD"),
                kpi("Categories", n_cats, "", "▤", "", ""),
            ]
            st.markdown(f'<div class="kpi-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

    elif page == "Dashboard" and not df.empty:
        st.markdown(
            '<div class="info-card">Raw Dashboard tab — every row from your summary sheet.</div>',
            unsafe_allow_html=True,
        )

    if df.empty:
        st.markdown('<div class="empty-state">No data in this tab.</div>', unsafe_allow_html=True)
    else:
        tcol = find_col(df, ["type"]) if page == "Transactions" else None
        scol = find_col(df, ["status"]) if page != "Transactions" else None
        st.markdown(build_table(df, type_col=tcol, status_col=scol), unsafe_allow_html=True)

        csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            f"⬇ Download {page} as CSV",
            csv_bytes,
            f"{page.lower().replace(' ', '-')}.csv",
            "text/csv",
            use_container_width=True,
            key=f"dl_{page}",
        )