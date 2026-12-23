"""Zener Finance — elegant single-file dashboard.
Top-bar navigation, light/dark theme, animated tiles, beautiful tables.
"""

import re
from datetime import datetime
from io import StringIO
from urllib.parse import urlencode

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(
    page_title="Zener Finance",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ═══════════════ CONFIG ═══════════════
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

# ═══════════════ THEMES ═══════════════
DARK = {
    "--canvas": "#060D1F", "--surface": "#0B1730", "--surface-2": "#122142",
    "--surface-3": "#1A2C54", "--ink": "#E4ECF7", "--muted": "#7B92B5",
    "--dim": "#4A5E7F", "--border": "#1A2B4D",
    "--primary": "#C4123A", "--primary-bright": "#F43F5E",
    "--primary-soft": "#2A0E1A", "--primary-ink": "#FFFFFF",
    "--success": "#34D399", "--success-soft": "#0A2E22",
    "--danger": "#F87171", "--danger-soft": "#2E1414",
    "--warn": "#FBBF24", "--warn-soft": "#2E2510",
    "--glow": "0 0 24px rgba(244,63,94,.35)",
}
LIGHT = {
    "--canvas": "#F4F6FB", "--surface": "#FFFFFF", "--surface-2": "#EEF1F8",
    "--surface-3": "#E4E9F4", "--ink": "#0C1220", "--muted": "#5A6480",
    "--dim": "#8A94AA", "--border": "#DCE3EF",
    "--primary": "#B3122F", "--primary-bright": "#E11D48",
    "--primary-soft": "#FEE2E2", "--primary-ink": "#FFFFFF",
    "--success": "#059669", "--success-soft": "#DCFCE7",
    "--danger": "#DC2626", "--danger-soft": "#FEE2E2",
    "--warn": "#D97706", "--warn-soft": "#FEF3C7",
    "--glow": "0 0 24px rgba(225,29,72,.25)",
}

if "theme" not in st.session_state:
    st.session_state.theme = "dark"

theme = st.session_state.theme
t = DARK if theme == "dark" else LIGHT
css_vars = "\n".join(f"  {k}: {v};" for k, v in t.items())

# ═══════════════ CSS ═══════════════
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

:root {{
{css_vars}
}}

html, body, [class*="css"] {{
  font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}}
.stApp {{ background: var(--canvas); color: var(--ink); }}

/* Hide sidebar */
[data-testid="stSidebar"],
[data-testid="collapsedControl"] {{ display: none !important; }}

/* Container */
.block-container {{
  padding: 0 !important;
  max-width: 100% !important;
}}

/* Top bar wrapper */
.topbar {{
  display: flex; justify-content: space-between; align-items: center;
  padding: 14px 28px 12px;
  background: color-mix(in srgb, var(--canvas) 85%, transparent);
  backdrop-filter: blur(16px) saturate(140%);
  border-bottom: 1px solid var(--border);
  position: sticky; top: 0; z-index: 100;
}}
.brand {{
  display: flex; align-items: center; gap: 10px;
  font-weight: 700; font-size: 16px; letter-spacing: -.3px;
}}
.brand-mark {{
  display: inline-grid; place-items: center;
  width: 32px; height: 32px; border-radius: 9px;
  background: linear-gradient(135deg, var(--primary-bright), var(--primary));
  color: var(--primary-ink); font-weight: 800; font-size: 14px;
  box-shadow: var(--glow);
}}
.live-pill {{
  display: inline-flex; align-items: center; gap: 7px;
  padding: 6px 11px; border-radius: 999px;
  background: var(--surface); border: 1px solid var(--border);
  font-size: 12px; color: var(--muted);
}}
.live-dot {{
  width: 7px; height: 7px; border-radius: 50%;
  background: var(--success); box-shadow: 0 0 8px var(--success);
  animation: pulse 2s infinite; display: inline-block;
}}
@keyframes pulse {{
  0%, 100% {{ opacity: 1; box-shadow: 0 0 0 0 var(--success); }}
  50% {{ opacity: .6; box-shadow: 0 0 0 4px transparent; }}
}}

/* Nav pills */
[data-testid="stRadio"] > div[role="radiogroup"] {{
  display: flex; flex-direction: row; flex-wrap: nowrap;
  gap: 4px; padding: 6px;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; overflow-x: auto;
}}
[data-testid="stRadio"] > div[role="radiogroup"] > label {{
  padding: 8px 14px; border-radius: 8px; cursor: pointer;
  font-size: 13px; font-weight: 500; color: var(--muted);
  white-space: nowrap; transition: all .2s ease; margin: 0;
}}
[data-testid="stRadio"] > div[role="radiogroup"] > label > div:first-child {{
  display: none;
}}
[data-testid="stRadio"] > div[role="radiogroup"] > label:hover {{
  background: var(--surface-2); color: var(--ink);
}}
[data-testid="stRadio"] > div[role="radiogroup"] > label:has(input:checked) {{
  background: linear-gradient(135deg, var(--primary-bright), var(--primary));
  color: white; box-shadow: var(--glow);
}}

/* Buttons */
.stButton > button {{
  border-radius: 10px !important;
  background: var(--surface) !important;
  border: 1px solid var(--border) !important;
  color: var(--ink) !important;
  font-weight: 500; font-size: 13px; padding: 8px 14px;
  transition: all .2s ease; min-height: 36px;
}}
.stButton > button:hover {{
  border-color: var(--primary-bright) !important;
  color: var(--primary-bright) !important;
  transform: translateY(-1px);
}}

/* Page content */
.page-header {{
  padding: 24px 28px 6px;
  max-width: 1320px; margin: 0 auto;
}}
.eyebrow {{
  font-size: 11px; font-weight: 600; letter-spacing: .14em;
  text-transform: uppercase; color: var(--primary-bright);
  margin-bottom: 6px; display: inline-flex; align-items: center; gap: 6px;
}}
.eyebrow::before {{
  content: ""; width: 16px; height: 1px; background: var(--primary-bright);
}}
h1.page-title {{
  margin: 0; font-size: 28px; font-weight: 700;
  letter-spacing: -.6px; font-family: 'Manrope', sans-serif;
  color: var(--ink);
}}
.sub {{ margin: 6px 0 0; color: var(--muted); font-size: 13.5px; }}

.content {{
  padding: 0 28px 60px;
  max-width: 1320px; margin: 0 auto;
}}

/* KPI grid */
.kpi-row {{
  display: grid; grid-template-columns: repeat(4, 1fr);
  gap: 14px; margin: 22px 0 18px;
}}
.kpi {{
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 16px; padding: 18px;
  box-shadow: 0 1px 2px rgba(2,8,24,.4);
  transition: all .25s cubic-bezier(.2,.8,.2,1);
  animation: fadeUp .5s ease both;
  position: relative; overflow: hidden;
}}
.kpi:hover {{
  transform: translateY(-3px);
  box-shadow: 0 16px 48px rgba(2,8,24,.5);
  border-color: color-mix(in srgb, var(--primary-bright) 35%, var(--border));
}}
.kpi .head {{
  display: flex; justify-content: space-between;
  align-items: center; margin-bottom: 12px;
}}
.kpi .label {{
  font-size: 11px; font-weight: 600;
  letter-spacing: .08em; text-transform: uppercase; color: var(--muted);
}}
.kpi .ic {{
  width: 28px; height: 28px; border-radius: 8px;
  display: grid; place-items: center; font-size: 13px;
  background: var(--surface-2); color: var(--muted);
}}
.kpi .value {{
  font-size: 26px; font-weight: 700; letter-spacing: -.7px;
  line-height: 1.1; font-variant-numeric: tabular-nums;
  display: flex; align-items: baseline; gap: 5px; color: var(--ink);
}}
.kpi .value .cur {{
  font-size: 12px; font-weight: 600; color: var(--muted);
  letter-spacing: .04em;
}}
.kpi .hint {{ font-size: 12px; color: var(--muted); margin-top: 8px; }}
.kpi .hint.profit {{ color: var(--success); }}
.kpi .hint.loss {{ color: var(--danger); }}

.kpi.primary {{
  background: radial-gradient(ellipse at top right, rgba(244,63,94,.4), transparent 65%),
              linear-gradient(135deg, #0A1528 0%, #2A0E1A 100%);
  border-color: rgba(244,63,94,.55); box-shadow: var(--glow);
}}
.kpi.primary .label {{ color: rgba(244,63,94,.85); }}
.kpi.primary .value {{ color: #fff; }}
.kpi.primary .value .cur {{ color: rgba(244,63,94,.8); }}
.kpi.primary .ic {{ background: rgba(244,63,94,.25); color: var(--primary-bright); }}
.kpi.primary .hint {{ color: rgba(228,236,247,.7); }}

.kpi.profit .value {{ color: var(--success); }}
.kpi.profit .ic {{ background: var(--success-soft); color: var(--success); }}
.kpi.loss .value {{ color: var(--danger); }}
.kpi.loss .ic {{ background: var(--danger-soft); color: var(--danger); }}
.kpi.warn .value {{ color: var(--warn); }}
.kpi.warn .ic {{ background: var(--warn-soft); color: var(--warn); }}

/* Data table */
.data-table-wrapper {{
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 16px; overflow: hidden;
  box-shadow: 0 4px 16px rgba(2,8,24,.4);
  max-height: 560px; overflow-y: auto;
}}
.data-table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
.data-table thead {{ position: sticky; top: 0; z-index: 2; background: var(--surface-2); }}
.data-table th {{
  padding: 12px 14px; text-align: left;
  font-size: 11px; font-weight: 700; text-transform: uppercase;
  letter-spacing: .08em; color: var(--muted);
  border-bottom: 1px solid var(--border); white-space: nowrap;
}}
.data-table td {{
  padding: 11px 14px; border-bottom: 1px solid var(--border); color: var(--ink);
}}
.data-table tr:last-child td {{ border-bottom: none; }}
.data-table tbody tr {{ transition: background .15s ease; }}
.data-table tbody tr:hover {{ background: var(--surface-2); }}
.data-table th.right, .data-table td.right {{ text-align: right; }}
.data-table td.money {{ font-variant-numeric: tabular-nums; font-weight: 600; }}
.data-table td.money.income {{ color: var(--success); }}
.data-table td.money.expense {{ color: var(--danger); }}
.data-table tr.income-row {{ background: linear-gradient(90deg, rgba(52,211,153,0.06), transparent 30%); }}
.data-table tr.expense-row {{ background: linear-gradient(90deg, rgba(248,113,113,0.06), transparent 30%); }}
.table-footer {{
  padding: 10px 14px; background: var(--surface-2);
  font-size: 11.5px; color: var(--muted); text-align: center;
  border-top: 1px solid var(--border);
}}

/* Chart card */
.card {{
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 16px; padding: 20px; margin-bottom: 16px;
  box-shadow: 0 4px 16px rgba(2,8,24,.4);
}}
.card h3 {{
  margin: 0 0 4px; font-size: 15px; font-weight: 650; color: var(--ink);
}}
.card .sub {{ margin-bottom: 16px; font-size: 12.5px; color: var(--muted); }}

/* Info card */
.info-card {{
  background: var(--surface); border: 1px solid var(--border);
  border-left: 4px solid var(--primary-bright);
  border-radius: 12px; padding: 14px 18px;
  margin: 12px 0; font-size: 13px; color: var(--muted);
}}

.empty {{ padding: 40px; text-align: center; color: var(--muted); font-size: 13px; }}

/* Animation */
@keyframes fadeUp {{
  from {{ opacity: 0; transform: translateY(12px); }}
  to {{ opacity: 1; transform: translateY(0); }}
}}

/* Mobile */
@media (max-width: 960px) {{
  .kpi-row {{ grid-template-columns: repeat(2, 1fr); }}
  .content {{ padding: 0 20px 40px; }}
  .page-header {{ padding: 20px 20px 6px; }}
  .topbar {{ padding: 12px 16px; }}
}}
@media (max-width: 520px) {{
  .kpi-row {{ grid-template-columns: 1fr; }}
  .content {{ padding: 0 16px 40px; }}
  .page-header {{ padding: 16px 16px 6px; }}
  .topbar {{ padding: 10px 14px; }}
  h1.page-title {{ font-size: 22px; }}
  .kpi .value {{ font-size: 20px; }}
  .data-table-wrapper {{ max-height: 400px; }}
}}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation: none !important; transition: none !important; }}
}}
</style>""", unsafe_allow_html=True)


# ═══════════════ DATA LOADING ═══════════════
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
                html, re.I | re.S
            ):
                label = re.sub("<.*?>", "", m.group(3)).strip()
                if label:
                    found[label] = m.group(2)
            for m in re.finditer(
                r'(?:sheetName|name)\s*[:=]\s*["\']([^"\']+)["\'][\s\S]{0,180}?gid\s*[:=]\s*["\']?(\d+)',
                html, re.I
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


# ═══════════════ HELPERS ═══════════════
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


def html_escape(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def detect_money_cols(df):
    kws = ["amount", "total", "paid", "balance", "budget",
           "subtotal", "vat", "due", "value", "capital"]
    return [c for c in df.columns if any(kw in clean(c) for kw in kws)]


def find_header(df, required_keywords=None):
    if df.empty:
        return df
    if required_keywords:
        for idx, row in df.iterrows():
            vals = [clean(v) for v in row.tolist()]
            val_set = set(vals)
            hits = sum(1 for req in required_keywords
                       if any(req in v for v in val_set))
            if hits == len(required_keywords):
                names = [str(v).strip() or f"Col{i+1}"
                         for i, v in enumerate(row.tolist())]
                data = df.iloc[idx + 1:].copy()
                data.columns = names
                return data.dropna(how="all").reset_index(drop=True)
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


# ═══════════════ HTML BUILDERS ═══════════════
def kpi_html(label, value, hint=None, icon="", kind="", currency="BHD", delay=0):
    if isinstance(value, (int, float)):
        val_str = f'<span class="cur">{currency}</span>{float(value):,.2f}'
    else:
        val_str = str(value)
    hint_cls = "profit" if kind == "profit" else "loss" if kind == "loss" else ""
    hint_html = f'<div class="hint {hint_cls}">{hint}</div>' if hint else ""
    return f'''
    <div class="kpi {kind}" style="animation-delay:{delay}ms">
        <div class="head">
            <div class="label">{html_escape(label)}</div>
            <div class="ic">{icon}</div>
        </div>
        <div class="value">{val_str}</div>
        {hint_html}
    </div>'''


def pnl_kpi_html(label, value, reference=None, currency="BHD", delay=0):
    v = float(value)
    if v > 0:
        kind, arrow, sign = "profit", "▲", "+"
    elif v < 0:
        kind, arrow, sign = "loss", "▼", ""
    else:
        kind, arrow, sign = "", "—", ""
    pct = ""
    if reference and reference != 0:
        pct_num = (v / abs(reference)) * 100
        pct = f" ({pct_num:+.1f}%)"
    hint = f"{arrow} {sign}{currency} {abs(v):,.2f}{pct}"
    return kpi_html(label, abs(v), hint=hint, icon=arrow,
                    kind=kind, currency=currency, delay=delay)


def table_html(df, money_cols=None, type_col=None, max_rows=50):
    if df.empty:
        return '<div class="empty">No data available</div>'
    money_cols = money_cols or []
    show_all = len(df) <= max_rows
    display_df = df if show_all else df.head(max_rows)

    html = '<div class="data-table-wrapper"><table class="data-table"><thead><tr>'
    for col in df.columns:
        cls = "right" if col in money_cols else ""
        html += f'<th class="{cls}">{html_escape(col)}</th>'
    html += '</tr></thead><tbody>'

    for _, row in display_df.iterrows():
        row_class = ""
        if type_col and type_col in df.columns:
            tc = str(row[type_col]).lower()
            if tc == "income":
                row_class = "income-row"
            elif tc == "expense":
                row_class = "expense-row"
        html += f'<tr class="{row_class}">'
        for col in df.columns:
            val = row[col]
            cls = ""
            if col in money_cols:
                cls = "right money"
                try:
                    num = float(str(val).replace(",", "").replace("BHD", "").strip())
                    if num > 0:
                        cls += " income"
                    elif num < 0:
                        cls += " expense"
                    val = f"{num:,.2f}"
                except (ValueError, TypeError):
                    pass
            html += f'<td class="{cls}">{html_escape(val)}</td>'
        html += '</tr>'
    html += '</tbody></table>'
    if not show_all:
        html += f'<div class="table-footer">Showing {len(display_df)} of {len(df)} rows</div>'
    html += '</div>'
    return html


def page_header(eyebrow, title, subtitle=None):
    sub = f'<p class="sub">{subtitle}</p>' if subtitle else ""
    st.markdown(f'''
    <div class="page-header">
        <div class="eyebrow">{eyebrow}</div>
        <h1 class="page-title">{title}</h1>
        {sub}
    </div>''', unsafe_allow_html=True)


def kpi_row(html_cards):
    st.markdown(f'<div class="kpi-row">{"".join(html_cards)}</div>',
                unsafe_allow_html=True)


# ═══════════════ CHART ═══════════════
def trend_chart(months, income, expenses):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=months, y=income, name="Income",
        mode="lines+markers",
        line=dict(color=t["--success"], width=3, shape="spline"),
        fill="tozeroy", fillcolor="rgba(52,211,153,0.12)",
        marker=dict(size=6),
    ))
    fig.add_trace(go.Scatter(
        x=months, y=expenses, name="Expenses",
        mode="lines+markers",
        line=dict(color=t["--danger"], width=3, shape="spline"),
        fill="tozeroy", fillcolor="rgba(248,113,113,0.12)",
        marker=dict(size=6),
    ))
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, sans-serif", color=t["--ink"], size=12),
        xaxis=dict(gridcolor=t["--border"], linecolor=t["--border"], showgrid=False),
        yaxis=dict(gridcolor=t["--border"], linecolor=t["--border"], showgrid=True),
        legend=dict(orientation="h", y=1.08, x=1, xanchor="right", font=dict(size=12)),
        margin=dict(l=40, r=20, t=30, b=40),
        height=320, hovermode="x unified",
    )
    return fig


# ═══════════════ TOP BAR ═══════════════
st.markdown(f'''
<div class="topbar">
    <div class="brand">
        <span class="brand-mark">◈</span>
        <span>Zener Finance</span>
    </div>
    <div class="live-pill">
        <span class="live-dot"></span>
        Live · {datetime.now().strftime("%b %Y")}
    </div>
</div>
''', unsafe_allow_html=True)

# Nav + action buttons row
nav_cols = st.columns([8, 1, 1])
with nav_cols[0]:
    PAGES = ["Overview"] + list(tables.keys())
    page = st.radio("Nav", PAGES, horizontal=True, label_visibility="collapsed")

with nav_cols[1]:
    theme_icon = "◐" if theme == "dark" else "◑"
    if st.button(theme_icon, key="theme_btn", help="Toggle light/dark theme"):
        st.session_state.theme = "light" if theme == "dark" else "dark"
        st.rerun()

with nav_cols[2]:
    if st.button("↻", key="refresh_btn", help="Refresh data"):
        discover_gids.clear()
        fetch_sheet.clear()
        st.session_state.tables = load_all()
        st.session_state.refreshed = datetime.now().strftime("%d %b %Y · %H:%M")
        st.rerun()


# ═══════════════ PAGE: OVERVIEW ═══════════════
if page == "Overview":
    tx_df = tables.get("Transactions", pd.DataFrame())
    ledger_df = tables.get("Partner Ledger", pd.DataFrame())
    bank_df = tables.get("Company Bank Account", pd.DataFrame())
    inv_df = tables.get("Invoices", pd.DataFrame())
    pur_df = tables.get("Purchases", pd.DataFrame())

    income = expenses = profit = 0.0
    tx_type_col = find_col(tx_df, ["type"])
    tx_amount_col = find_col(tx_df, ["amount"])
    if not tx_df.empty and tx_type_col and tx_amount_col:
        types = tx_df[tx_type_col].astype(str).str.lower()
        amounts = numeric(tx_df[tx_amount_col])
        income = float(amounts[types.eq("income")].sum())
        expenses = float(amounts[types.eq("expense")].sum())
        profit = income - expenses

    bank_balance = 0.0
    if not bank_df.empty:
        rb = find_col(bank_df, ["running", "balance"])
        if rb:
            vals = numeric(bank_df[rb])
            vals = vals[vals != 0]
            if len(vals) > 0:
                bank_balance = float(vals.iloc[-1])
        if bank_balance == 0.0:
            tc = find_col(bank_df, ["type"])
            ac = find_col(bank_df, ["amount"])
            if tc and ac:
                tt = bank_df[tc].astype(str).str.lower()
                aa = numeric(bank_df[ac])
                bank_balance = float(
                    aa[tt.eq("payment in")].sum() - aa[tt.eq("payment out")].sum()
                )

    recv = sum_col(inv_df, find_col(inv_df, ["balance"]))
    payab = sum_col(pur_df, find_col(pur_df, ["balance"]))

    partner_capital = 0.0
    if not ledger_df.empty:
        lt = find_col(ledger_df, ["type"])
        la = find_col(ledger_df, ["amount"])
        if lt and la:
            tt = ledger_df[lt].astype(str).str.lower()
            aa = numeric(ledger_df[la])
            partner_capital = float(aa[tt.eq("capital contribution")].sum())

    page_header(
        f"Group Finance · {datetime.now().strftime('%B %Y')}",
        "Dashboard",
        "Business performance, cash movement and partner position at a glance.",
    )

    st.markdown('<div class="content">', unsafe_allow_html=True)

    kpi_row([
        kpi_html("Total Income", income, hint=f"{len(tx_df)} transactions",
                 icon="✦", kind="primary", delay=0),
        kpi_html("Total Expenses", expenses, hint="all entries",
                 icon="−", kind="loss", delay=60),
        pnl_kpi_html("Net Profit", profit, reference=income, delay=120),
        kpi_html("Bank Balance", bank_balance, hint="current cash",
                 icon="▣", kind="", delay=180),
    ])

    kpi_row([
        kpi_html("Receivables", recv, hint="from invoices", icon="←", delay=0),
        kpi_html("Payables", payab, hint="to suppliers", icon="→", delay=60),
        kpi_html("Partner Capital", partner_capital, hint="total invested",
                 icon="⚖", delay=120),
        kpi_html("Transactions", len(tx_df), hint="all entries",
                 icon="⇄", delay=180, currency=""),
    ])

    # Trend chart
    if not tx_df.empty and tx_type_col and tx_amount_col:
        st.markdown('<div class="card"><h3>Income vs Expenses by Month</h3>'
                    '<div class="sub">Monthly contributions</div></div>',
                    unsafe_allow_html=True)
        chart = tx_df.copy()
        chart["_amount"] = numeric(chart[tx_amount_col])
        chart["_type"] = chart[tx_type_col].astype(str).str.lower()
        mcol = find_col(chart, ["month", "period", "date"])
        if mcol:
            chart["_month"] = chart[mcol].astype(str)
            inc_m = (chart[chart["_type"].eq("income")]
                     .groupby("_month")["_amount"].sum())
            exp_m = (chart[chart["_type"].eq("expense")]
                     .groupby("_month")["_amount"].sum())
            months = sorted(set(inc_m.index) | set(exp_m.index))
            if months:
                fig = trend_chart(
                    months,
                    [float(inc_m.get(m, 0)) for m in months],
                    [float(exp_m.get(m, 0)) for m in months],
                )
                st.plotly_chart(fig, use_container_width=True,
                                config={"displayModeBar": False})

    # Partner positions
    if not ledger_df.empty:
        st.markdown('<div class="card"><h3>Partner Positions</h3>'
                    '<div class="sub">Equal 1/3 split · capital and equity</div></div>',
                    unsafe_allow_html=True)
        pcol = find_col(ledger_df, ["partner"])
        tcol = find_col(ledger_df, ["type"])
        acol = find_col(ledger_df, ["amount"])
        if pcol and tcol and acol:
            partners = sorted(set(ledger_df[pcol].dropna().astype(str)) - {""})
            rows = []
            for p in partners:
                mask = ledger_df[pcol].astype(str).eq(p)
                tt = ledger_df[tcol].astype(str).str.lower()
                aa = numeric(ledger_df[acol])
                cap = float(aa[mask & tt.eq("capital contribution")].sum())
                reimb = float(aa[mask & tt.eq("reimbursement payout")].sum())
                draws = float(aa[mask & tt.eq("profit draw")].sum())
                share = profit / 3 if profit else 0.0
                equity = cap + share - draws
                rows.append({
                    "Partner": p, "Capital": cap, "Reimbursed": reimb,
                    "Draws": draws, "Profit Share": share, "Equity": equity,
                })
            if rows:
                pdf = pd.DataFrame(rows)
                money_cols = ["Capital", "Reimbursed", "Draws",
                              "Profit Share", "Equity"]
                st.markdown(table_html(pdf, money_cols=money_cols),
                            unsafe_allow_html=True)

    # Recent transactions
    if not tx_df.empty:
        st.markdown('<div class="card"><h3>Recent Transactions</h3>'
                    '<div class="sub">Latest 8 entries</div></div>',
                    unsafe_allow_html=True)
        recent = tx_df.tail(8).iloc[::-1]
        st.markdown(
            table_html(recent,
                       money_cols=detect_money_cols(recent),
                       type_col=find_col(recent, ["type"]),
                       max_rows=8),
            unsafe_allow_html=True,
        )

    if all(df.empty for df in tables.values()):
        st.markdown(
            '<div class="info-card">No data loaded. Check the published sheet '
            'URL and tab visibility.</div>',
            unsafe_allow_html=True,
        )

    st.markdown('</div>', unsafe_allow_html=True)


# ═══════════════ PAGE: INDIVIDUAL TABS ═══════════════
else:
    df = tables.get(page, pd.DataFrame())
    icon = TAB_ICONS.get(page, "◈")

    if not df.empty:
        first_row = " ".join([clean(v) for v in df.iloc[0].tolist()[:6]])
        header_kw = ["date", "type", "category", "amount", "description",
                     "invoice", "partner", "supplier", "quote", "client",
                     "total", "status", "id", "reference"]
        if not any(k in first_row for k in header_kw):
            detected = find_header(
                df, ["date"] if "date" in first_row else ["amount"]
            )
            if not detected.empty and len(detected.columns) > 1:
                df = detected

    subtitles = {
        "Dashboard": "Raw Dashboard tab from your Google Sheet.",
        "Transactions": "Every income and expense entry, color-coded by type.",
        "Partner Ledger": "Capital contributions, reimbursements and profit draws.",
        "Budget Setup": "Monthly category budgets and partner configuration.",
        "Recording & Tracking": "Operations activity log.",
        "Quotations": "Client quotations and sales pipeline.",
        "Invoices": "Client invoices, collections and receivables.",
        "Purchases": "Purchase orders and supplier payables.",
        "Supplier Payments": "Disbursements to suppliers.",
        "Company Bank Account": "Bank inflows, outflows and running cash balance.",
    }

    page_header(
        f"{icon} {page}",
        page,
        f"{subtitles.get(page, '')} · {len(df):,} rows",
    )

    st.markdown('<div class="content">', unsafe_allow_html=True)

    # Smart KPI cards per tab
    if page == "Transactions" and not df.empty:
        tc = find_col(df, ["type"])
        ac = find_col(df, ["amount"])
        if tc and ac:
            tt = df[tc].astype(str).str.lower()
            aa = numeric(df[ac])
            inc = float(aa[tt.eq("income")].sum())
            exp = float(aa[tt.eq("expense")].sum())
            net = inc - exp
            kpi_row([
                kpi_html("Income", inc, kind="primary", icon="✦", delay=0),
                kpi_html("Expenses", exp, kind="loss", icon="−", delay=60),
                pnl_kpi_html("Net", net, reference=inc, delay=120),
                kpi_html("Entries", len(df), icon="⇄", delay=180, currency=""),
            ])

    elif page == "Partner Ledger" and not df.empty:
        tc = find_col(df, ["type"])
        ac = find_col(df, ["amount"])
        if tc and ac:
            tt = df[tc].astype(str).str.lower()
            aa = numeric(df[ac])
            cap = float(aa[tt.eq("capital contribution")].sum())
            reimb = float(aa[tt.eq("reimbursement payout")].sum())
            draws = float(aa[tt.eq("profit draw")].sum())
            kpi_row([
                kpi_html("Capital", cap, icon="⚖", kind="primary", delay=0),
                kpi_html("Reimbursed", reimb, icon="←", delay=60),
                kpi_html("Draws", draws, kind="loss", icon="→", delay=120),
                kpi_html("Entries", len(df), icon="⇄", delay=180, currency=""),
            ])

    elif page == "Invoices" and not df.empty:
        tot = find_col(df, ["total"])
        paid = find_col(df, ["paid"])
        bal = find_col(df, ["balance", "due"])
        kpi_row([
            kpi_html("Total Invoiced", sum_col(df, tot),
                     icon="▧", kind="primary", delay=0),
            kpi_html("Collected", sum_col(df, paid),
                     kind="profit", icon="✓", delay=60),
            kpi_html("Outstanding", sum_col(df, bal),
                     kind="loss" if sum_col(df, bal) > 0 else "",
                     icon="!", delay=120),
            kpi_html("Invoices", len(df), icon="▧", delay=180, currency=""),
        ])

    elif page == "Purchases" and not df.empty:
        tot = find_col(df, ["total"])
        paid = find_col(df, ["paid"])
        bal = find_col(df, ["balance", "due"])
        kpi_row([
            kpi_html("Total Purchases", sum_col(df, tot),
                     icon="▨", kind="primary", delay=0),
            kpi_html("Paid", sum_col(df, paid),
                     kind="profit", icon="✓", delay=60),
            kpi_html("Pending", sum_col(df, bal),
                     kind="loss" if sum_col(df, bal) > 0 else "",
                     icon="!", delay=120),
            kpi_html("Orders", len(df), icon="▨", delay=180, currency=""),
        ])

    elif page == "Company Bank Account" and not df.empty:
        tc = find_col(df, ["type"])
        ac = find_col(df, ["amount"])
        if tc and ac:
            tt = df[tc].astype(str).str.lower()
            aa = numeric(df[ac])
            dep = float(aa[tt.eq("payment in")].sum())
            wd = float(aa[tt.eq("payment out")].sum())
            net = dep - wd
            kpi_row([
                kpi_html("Deposits", dep, kind="profit",
                         icon="↓", delay=0),
                kpi_html("Withdrawals", wd, kind="loss",
                         icon="↑", delay=60),
                pnl_kpi_html("Net Flow", net, reference=dep, delay=120),
                kpi_html("Transactions", len(df), icon="▣",
                         delay=180, currency=""),
            ])

    elif page == "Quotations" and not df.empty:
        tot = find_col(df, ["total"])
        stat = find_col(df, ["status"])
        accepted = pending = 0.0
        if stat and tot:
            sc = df[stat].astype(str).str.lower()
            accepted = float(numeric(df.loc[sc.eq("accepted"), tot]).sum())
            pending = float(numeric(df.loc[sc.isin(["sent", "draft"]), tot]).sum())
        kpi_row([
            kpi_html("Total Quoted", sum_col(df, tot),
                     kind="primary", icon="✉", delay=0),
            kpi_html("Accepted", accepted, kind="profit",
                     icon="✓", delay=60),
            kpi_html("Pending", pending, icon="◷", delay=120),
            kpi_html("Quotes", len(df), icon="✉", delay=180, currency=""),
        ])

    elif page == "Supplier Payments" and not df.empty:
        ac = find_col(df, ["amount"])
        stat = find_col(df, ["status"])
        comp = pend = 0.0
        if stat and ac:
            sc = df[stat].astype(str).str.lower()
            comp = float(numeric(df.loc[sc.eq("completed"), ac]).sum())
            pend = float(numeric(df.loc[sc.isin(["pending", "scheduled"]), ac]).sum())
        kpi_row([
            kpi_html("Total Paid", sum_col(df, ac),
                     kind="primary", icon="▷", delay=0),
            kpi_html("Completed", comp, kind="profit",
                     icon="✓", delay=60),
            kpi_html("Pending", pend,
                     kind="loss" if pend > 0 else "",
                     icon="◷", delay=120),
        ])

    elif page == "Recording & Tracking" and not df.empty:
        stat = find_col(df, ["status"])
        comp = opn = 0
        if stat:
            sc = df[stat].astype(str).str.lower()
            comp = int(sc.eq("completed").sum())
            opn = int(sc.isin(["open", "in progress"]).sum())
        kpi_row([
            kpi_html("Records", len(df), icon="✎", kind="primary",
                     delay=0, currency=""),
            kpi_html("Completed", comp, icon="✓", kind="profit",
                     delay=60, currency=""),
            kpi_html("Open / In Progress", opn,
                     kind="loss" if opn > 0 else "",
                     icon="◷", delay=120, currency=""),
        ])

    elif page == "Budget Setup" and not df.empty:
        bud = find_col(df, ["monthly budget", "budget"])
        cat = find_col(df, ["category"])
        if bud:
            total_bud = sum_col(df, bud)
            n_cats = 0
            if cat:
                cats = df[cat].dropna()
                cats = cats[~cats.astype(str).str.lower().isin(
                    ["total", "total monthly budget", ""])]
                n_cats = len(cats)
            kpi_row([
                kpi_html("Total Monthly Budget", total_bud,
                         kind="primary", icon="▤", delay=0),
                kpi_html("Categories", n_cats, icon="▤",
                         delay=60, currency=""),
            ])

    elif page == "Dashboard" and not df.empty:
        st.markdown(
            '<div class="info-card">Raw Dashboard tab — every row from your '
            'summary sheet.</div>',
            unsafe_allow_html=True,
        )

    # Table
    if df.empty:
        st.markdown('<div class="empty">No data in this tab.</div>',
                    unsafe_allow_html=True)
    else:
        money_cols = detect_money_cols(df)
        type_col = find_col(df, ["type"]) if page == "Transactions" else None
        st.markdown(
            table_html(df, money_cols=money_cols, type_col=type_col,
                       max_rows=50),
            unsafe_allow_html=True,
        )

        # Download button
        csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            f"⬇ Download {page} as CSV",
            csv_bytes,
            f"{page.lower().replace(' ', '-')}.csv",
            "text/csv",
            use_container_width=True,
            key=f"dl_{page}",
        )

    st.markdown('</div>', unsafe_allow_html=True)


# ═══════════════ FOOTER ═══════════════
st.markdown(f'''
<div style="padding:24px 28px; text-align:center; font-size:11px;
            color:{t['--muted']}; border-top:1px solid {t['--border']};
            margin-top:20px;">
    <strong style="color:{t['--ink']};">ZENER FINANCE</strong> ·
    {len(tables)} tabs connected ·
    BHD · Refreshes every 5 min
</div>
''', unsafe_allow_html=True)