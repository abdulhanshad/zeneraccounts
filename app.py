"""Zener Finance — elegant live dashboard for the Zener partnership.
Reads published Google Sheets tabs up to Company Bank Account.
Navy + white theme, mobile responsive, animated tiles, profit/loss symbols.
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
    initial_sidebar_state="auto",
)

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
  --navy: #0b1f3a; --navy-mid: #16304f; --navy-light: #1e3a5f;
  --white: #ffffff; --paper: #f4f7fb; --text: #1a2942;
  --muted: #6b7c99; --line: #dde5f0;
  --profit: #15803d; --profit-bg: #dcfce7;
  --loss: #b91c1c; --loss-bg: #fee2e2;
  --accent: #d4a843; --blue: #2563eb;
}

html, body, [class*="css"] {
  font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}
.stApp { background: var(--paper); color: var(--text); }

[data-testid="stSidebar"] {
  background: linear-gradient(170deg, #0b1f3a 0%, #16304f 60%, #050d1a 100%);
  border-right: 1px solid rgba(255,255,255,0.08);
}
[data-testid="stSidebar"] * { color: #e6edf7 !important; }
[data-testid="stSidebar"] h2 {
  font-family: Manrope, sans-serif; font-size: 1rem;
  letter-spacing: 0.12em; color: white !important; font-weight: 800;
}
[data-testid="stSidebar"] [role="radiogroup"] { gap: 4px; }
[data-testid="stSidebar"] [role="radiogroup"] label {
  min-height: 38px; padding: 8px 12px; border-radius: 10px;
  border: 1px solid transparent; transition: all 0.2s ease; font-size: 13px;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
  background: rgba(255,255,255,0.06); border-color: rgba(255,255,255,0.1);
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background: linear-gradient(100deg, rgba(212,168,67,0.18), rgba(255,255,255,0.04));
  border-color: rgba(212,168,67,0.45); box-shadow: inset 3px 0 0 var(--accent);
}

.hero {
  position: relative; overflow: hidden;
  padding: 30px 34px; border-radius: 20px;
  background: linear-gradient(118deg, #0b1f3a 0%, #16304f 65%, #1e3a5f 145%);
  color: white; margin: 4px 0 22px;
  box-shadow: 0 16px 48px rgba(11,31,58,0.28);
  animation: rise 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
}
.hero::after {
  content: ''; position: absolute; width: 260px; height: 260px;
  border: 1px solid rgba(255,255,255,0.12); border-radius: 50%;
  right: -60px; top: -140px;
  box-shadow: 0 0 0 32px rgba(255,255,255,0.03), 0 0 0 68px rgba(255,255,255,0.02);
}
.hero h1 {
  color: white !important; font-family: Manrope, sans-serif;
  font-size: clamp(1.6rem, 3.5vw, 2.4rem); letter-spacing: -0.04em;
  margin: 0; font-weight: 800; position: relative; z-index: 1;
}
.hero p { color: #b8c5db; margin: 8px 0 0; font-size: 14px;
  position: relative; z-index: 1; }
.hero-badge {
  display: inline-block; padding: 4px 12px;
  background: rgba(212,168,67,0.2);
  border: 1px solid rgba(212,168,67,0.45);
  border-radius: 20px; color: var(--accent);
  font-size: 11px; font-weight: 700;
  letter-spacing: 0.5px; text-transform: uppercase;
  margin-bottom: 12px; position: relative; z-index: 1;
}

.kpi-tile {
  background: white; border: 1px solid var(--line);
  border-radius: 14px; padding: 18px 20px;
  position: relative; overflow: hidden;
  box-shadow: 0 4px 16px rgba(11,31,58,0.04);
  transition: transform 0.25s ease, box-shadow 0.25s ease;
  animation: rise 0.55s cubic-bezier(0.16, 1, 0.3, 1) both;
  min-height: 104px;
}
.kpi-tile:hover { transform: translateY(-3px);
  box-shadow: 0 10px 28px rgba(11,31,58,0.10); }
.kpi-tile::before {
  content: ''; position: absolute;
  left: 0; top: 14px; bottom: 14px; width: 4px;
  background: var(--navy); border-radius: 0 4px 4px 0;
}
.kpi-tile.profit::before { background: var(--profit); }
.kpi-tile.loss::before   { background: var(--loss); }
.kpi-tile.accent::before { background: var(--accent); }

.kpi-label { font-size: 11px; color: var(--muted);
  text-transform: uppercase; letter-spacing: 0.6px; font-weight: 700; }
.kpi-value { font-size: 22px; font-weight: 800; color: var(--navy);
  margin-top: 6px; font-family: Manrope, sans-serif;
  letter-spacing: -0.03em; line-height: 1.1; }
.kpi-value.profit { color: var(--profit); }
.kpi-value.loss   { color: var(--loss); }
.kpi-delta { font-size: 12px; font-weight: 600; margin-top: 5px;
  display: inline-flex; align-items: center; gap: 4px; }
.kpi-delta.profit { color: var(--profit); }
.kpi-delta.loss   { color: var(--loss); }
.kpi-delta.neutral { color: var(--muted); }

h1, h2, h3 { font-family: Manrope, sans-serif;
  letter-spacing: -0.03em; color: var(--navy); }
h2 { font-size: 1.5rem; font-weight: 700; }
h3 { font-size: 1.15rem; font-weight: 700; }

[data-testid="stDataFrame"], [data-testid="stTable"] {
  border: 1px solid var(--line); border-radius: 12px;
  overflow: hidden; background: white;
  box-shadow: 0 4px 18px rgba(11,31,58,0.05);
}

.stButton > button {
  border-radius: 10px; background: var(--navy); color: white;
  border: none; font-weight: 600; font-size: 13px;
  padding: 8px 16px; transition: all 0.2s ease;
  box-shadow: 0 3px 12px rgba(11,31,58,0.15);
}
.stButton > button:hover {
  background: var(--navy-light); transform: translateY(-2px);
  box-shadow: 0 6px 18px rgba(11,31,58,0.22); color: white;
}

[data-testid="stExpander"] {
  border: 1px solid var(--line); border-radius: 12px;
  background: white; box-shadow: 0 3px 12px rgba(11,31,58,0.04);
  overflow: hidden;
}

.info-card {
  background: white; border: 1px solid var(--line);
  border-left: 4px solid var(--accent);
  border-radius: 10px; padding: 14px 18px;
  margin: 12px 0; font-size: 13px; color: var(--muted);
  box-shadow: 0 2px 8px rgba(11,31,58,0.04);
}

@keyframes rise {
  from { opacity: 0; transform: translateY(10px); }
  to   { opacity: 1; transform: translateY(0); }
}

@media (max-width: 768px) {
  .block-container { padding: 0.8rem 0.8rem 2rem !important; }
  .hero { padding: 22px 20px; border-radius: 16px; margin-bottom: 16px; }
  .hero h1 { font-size: 1.4rem !important; }
  .hero p  { font-size: 0.8rem !important; }
  .kpi-tile { padding: 14px 16px; min-height: 92px; }
  .kpi-value { font-size: 1.15rem !important; }
  .kpi-label { font-size: 10px !important; }
  .kpi-delta { font-size: 11px !important; }
  h2 { font-size: 1.15rem !important; }
  h3 { font-size: 1rem !important; }
  [data-testid="stDataFrame"] { max-width: calc(100vw - 1.6rem); overflow: auto; }
  .info-card { padding: 11px 14px; font-size: 12px; }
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
            for gid in re.findall(r'(?:[?&#]|\\u0026)gid(?:=|%3D)(\d+)', html, re.I):
                found.setdefault(f"Sheet {gid}", gid)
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
    if not result:
        for name, gid in discovered.items():
            if not name.startswith("Sheet "):
                result[name] = gid
    ordered = {}
    for c in CANONICAL_ORDER:
        if c in result:
            ordered[c] = result[c]
    for name, gid in result.items():
        if name not in ordered:
            ordered[name] = gid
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


def fmt_money(v, prefix="BHD"):
    try:
        return f"{prefix} {float(v):,.2f}"
    except Exception:
        return str(v)


def kpi_tile(label, value, sub=None, kind="", prefix="BHD", delay=0):
    if isinstance(value, (int, float)):
        val_str = f"{prefix} {float(value):,.2f}"
    else:
        val_str = str(value)
    sub_html = f'<div class="kpi-delta {kind or "neutral"}">{sub}</div>' if sub else ""
    style = f"animation-delay:{delay}ms;"
    return (
        f'<div class="kpi-tile {kind}" style="{style}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value {kind}">{val_str}</div>'
        f'{sub_html}</div>'
    )


def pnl_tile(label, value, reference=None, prefix="BHD", delay=0):
    v = float(value)
    kind = "profit" if v > 0 else "loss" if v < 0 else ""
    arrow = "▲" if v > 0 else "▼" if v < 0 else "—"
    sign = "+" if v > 0 else ""
    if reference and reference != 0:
        pct = (v / reference) * 100
        sub = f'{arrow} {sign}BHD {abs(v):,.2f} ({pct:+.1f}%)'
    else:
        sub = f'{arrow} {sign}BHD {abs(v):,.2f}'
    style = f"animation-delay:{delay}ms;"
    return (
        f'<div class="kpi-tile {kind}" style="{style}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value {kind}">{prefix} {abs(v):,.2f}</div>'
        f'<div class="kpi-delta {kind}">{sub}</div>'
        f'</div>'
    )


def hero(title, subtitle, badge=None):
    b = f'<div class="hero-badge">{badge}</div>' if badge else ""
    st.markdown(f"""
    <div class="hero">
      {b}
      <h1>{title}</h1>
      <p>{subtitle}</p>
    </div>""", unsafe_allow_html=True)


def _fmt_money_cell(v):
    if pd.isna(v) or v == "":
        return ""
    if isinstance(v, (int, float)):
        return f"{float(v):,.2f}"
    s = str(v).replace(",", "").replace("BHD", "").strip()
    try:
        return f"{float(s):,.2f}"
    except Exception:
        return str(v)


def style_money_table(df, money_cols):
    if df.empty:
        return df
    valid = [c for c in money_cols if c in df.columns]
    if not valid:
        return df
    return df.style.format({c: _fmt_money_cell for c in valid})


def style_transactions_table(df):
    if df.empty:
        return df
    type_col = find_col(df, ["type"])
    amount_col = find_col(df, ["amount"])
    if not type_col or not amount_col:
        return df
    types = df[type_col].astype(str).str.lower()

    def color_amount(series):
        styles = []
        for t in types:
            if t == "income":
                styles.append("color: #15803d; font-weight: 700;")
            elif t == "expense":
                styles.append("color: #b91c1c; font-weight: 700;")
            else:
                styles.append("")
        return styles

    def fmt_amount(series):
        return [_fmt_money_cell(v) for v in series]

    return (
        df.style
        .format({amount_col: fmt_amount})
        .apply(color_amount, subset=[amount_col])
    )


def find_header(df, required_keywords=None):
    if df.empty:
        return df
    if required_keywords:
        for idx, row in df.iterrows():
            vals = [clean(v) for v in row.tolist()]
            val_set = set(vals)
            hits = sum(
                1 for req in required_keywords
                if any(req in v for v in val_set)
            )
            if hits == len(required_keywords):
                names = [
                    str(v).strip() or f"Col{i+1}"
                    for i, v in enumerate(row.tolist())
                ]
                data = df.iloc[idx + 1:].copy()
                data.columns = names
                return data.dropna(how="all").reset_index(drop=True)
    best_idx, best_score = 0, -1
    for idx in range(min(15, len(df))):
        row_vals = df.iloc[idx].tolist()
        non_empty = [str(v).strip() for v in row_vals if str(v).strip()]
        if len(non_empty) < 2:
            continue
        text_like = sum(
            1 for v in non_empty
            if not re.match(r"^[\d,.\-\s]+$", v)
        )
        score = len(non_empty) + text_like * 2
        if score > best_score:
            best_score, best_idx = score, idx
    names = [
        str(v).strip() or f"Col{i+1}"
        for i, v in enumerate(df.iloc[best_idx].tolist())
    ]
    data = df.iloc[best_idx + 1:].copy()
    data.columns = names
    return data.dropna(how="all").reset_index(drop=True)


if "tables" not in st.session_state:
    with st.spinner("Connecting to published Google Sheets…"):
        st.session_state.tables = load_all()
        st.session_state.refreshed = datetime.now().strftime("%d %b %Y · %H:%M")

tables = st.session_state.tables
tab_names = list(tables.keys())

with st.sidebar:
    st.markdown("## ◈ ZENER FINANCE")
    st.caption("PARTNER ADMINISTRATION")
    if st.button("↻ Refresh live data", use_container_width=True, type="primary"):
        discover_gids.clear()
        fetch_sheet.clear()
        st.session_state.tables = load_all()
        st.session_state.refreshed = datetime.now().strftime("%d %b %Y · %H:%M")
        st.rerun()
    st.caption(f"● {len(tables)} tab(s) connected")
    st.caption(f"Updated {st.session_state.refreshed}")
    st.divider()

    pages = ["Overview"] + tab_names
    display_pages = [f"{TAB_ICONS.get(p, '·')}  {p}" for p in pages]
    page_choice = st.radio(
        "WORKSPACE", display_pages, label_visibility="collapsed",
    )
    page = pages[display_pages.index(page_choice)]

    st.divider()
    st.caption("BHD · Bahrain Dinar")
    st.caption("Read-only live view")
    st.caption("Edit records in Google Sheets")

tx_df = tables.get("Transactions", pd.DataFrame())
ledger_df = tables.get("Partner Ledger", pd.DataFrame())
bank_df = tables.get("Company Bank Account", pd.DataFrame())
inv_df = tables.get("Invoices", pd.DataFrame())
pur_df = tables.get("Purchases", pd.DataFrame())
quo_df = tables.get("Quotations", pd.DataFrame())
sp_df = tables.get("Supplier Payments", pd.DataFrame())
budget_df = tables.get("Budget Setup", pd.DataFrame())
record_df = tables.get("Recording & Tracking", pd.DataFrame())
dash_df = tables.get("Dashboard", pd.DataFrame())

if page == "Overview":
    hero(
        "Zener Finance Overview",
        "Business performance, cash movement and partner position at a glance.",
        badge="Live Dashboard",
    )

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
            tcol = find_col(bank_df, ["type"])
            acol = find_col(bank_df, ["amount"])
            if tcol and acol:
                t = bank_df[tcol].astype(str).str.lower()
                a = numeric(bank_df[acol])
                bank_balance = float(
                    a[t.eq("payment in")].sum() - a[t.eq("payment out")].sum()
                )

    recv = sum_col(inv_df, find_col(inv_df, ["balance"]))
    payab = sum_col(pur_df, find_col(pur_df, ["balance"]))

    partner_capital = 0.0
    if not ledger_df.empty:
        lt = find_col(ledger_df, ["type"])
        la = find_col(ledger_df, ["amount"])
        if lt and la:
            t = ledger_df[lt].astype(str).str.lower()
            a = numeric(ledger_df[la])
            partner_capital = float(a[t.eq("capital contribution")].sum())

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_tile("Total Income", fmt_money(income),
                             sub="entries", kind="profit", delay=0),
                    unsafe_allow_html=True)
    with c2:
        st.markdown(kpi_tile("Total Expenses", fmt_money(expenses),
                             sub="entries", kind="loss", delay=60),
                    unsafe_allow_html=True)
    with c3:
        st.markdown(pnl_tile("Net Profit", profit, reference=income, delay=120),
                    unsafe_allow_html=True)
    with c4:
        st.markdown(kpi_tile("Bank Balance", fmt_money(bank_balance),
                             sub="current cash", kind="accent", delay=180),
                    unsafe_allow_html=True)

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        st.markdown(kpi_tile("Receivables", fmt_money(recv),
                             sub="from invoices"), unsafe_allow_html=True)
    with c6:
        st.markdown(kpi_tile("Payables", fmt_money(payab),
                             sub="to suppliers"), unsafe_allow_html=True)
    with c7:
        st.markdown(kpi_tile("Partner Capital", fmt_money(partner_capital),
                             sub="total invested", kind="accent"),
                    unsafe_allow_html=True)
    with c8:
        st.markdown(kpi_tile("Transactions", f"{len(tx_df):,}",
                             sub="all entries"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    if not tx_df.empty and tx_type_col and tx_amount_col:
        st.subheader("Income vs Expenses by Month")
        chart = tx_df.copy()
        chart["_amount"] = numeric(chart[tx_amount_col])
        chart["_type"] = chart[tx_type_col].astype(str).str.title()
        mcol = find_col(chart, ["month", "period", "date"])
        if mcol:
            chart["_month"] = chart[mcol].astype(str)
            try:
                pivot = (chart.groupby(["_month", "_type"])["_amount"]
                              .sum().unstack(fill_value=0))
                if "Income" in pivot.columns:
                    pivot = pivot[["Income"] + [c for c in pivot.columns if c != "Income"]]
                st.bar_chart(pivot, color=["#15803d", "#dc2626", "#1e3a5f"], height=340)
            except Exception:
                st.info("Chart unavailable.")

    if not ledger_df.empty:
        st.subheader("Partner Positions")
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
                    "Draws": draws, "Profit Share (1/3)": share, "Equity": equity,
                })
            if rows:
                pdf = pd.DataFrame(rows)
                st.dataframe(
                    style_money_table(
                        pdf,
                        ["Capital", "Reimbursed", "Draws",
                         "Profit Share (1/3)", "Equity"]
                    ),
                    hide_index=True, use_container_width=True,
                )

    if not tx_df.empty:
        st.subheader("Recent Transactions")
        recent = tx_df.tail(8).iloc[::-1] if len(tx_df) > 8 else tx_df.iloc[::-1]
        st.dataframe(style_transactions_table(recent),
                     hide_index=True, use_container_width=True)

    if all(df.empty for df in tables.values()):
        st.warning("No data loaded. Check the published sheet URL and tab visibility.")

else:
    df = tables.get(page, pd.DataFrame())
    icon = TAB_ICONS.get(page, "◈")

    if not df.empty:
        first_row = " ".join([clean(v) for v in df.iloc[0].tolist()[:6]])
        header_kw = ["date", "type", "category", "amount", "description",
                     "invoice", "partner", "supplier", "quote", "client",
                     "total", "status", "id", "reference"]
        if not any(k in first_row for k in header_kw):
            detected = find_header(df, ["date"] if "date" in first_row else ["amount"])
            if not detected.empty and len(detected.columns) > 1:
                df = detected

    subtitles = {
        "Dashboard":            "Raw view of the Dashboard tab from your Google Sheet.",
        "Transactions":         "Every income and expense entry, color-coded by type.",
        "Partner Ledger":       "Capital contributions, reimbursements and profit draws.",
        "Budget Setup":         "Monthly category budgets and partner configuration.",
        "Recording & Tracking": "Operations activity log.",
        "Quotations":           "Client quotations and sales pipeline.",
        "Invoices":             "Client invoices, collections and receivables.",
        "Purchases":            "Purchase orders and supplier payables.",
        "Supplier Payments":    "Disbursements to suppliers.",
        "Company Bank Account": "Bank inflows, outflows and running cash balance.",
    }

    hero(
        f"{icon} {page}",
        subtitles.get(page, f"Live view of the {page} tab."),
        badge=f"{len(df):,} rows",
    )

    if page == "Transactions" and not df.empty:
        tcol = find_col(df, ["type"])
        acol = find_col(df, ["amount"])
        if tcol and acol:
            t = df[tcol].astype(str).str.lower()
            a = numeric(df[acol])
            inc = float(a[t.eq("income")].sum())
            exp = float(a[t.eq("expense")].sum())
            net = inc - exp
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(kpi_tile("Income", fmt_money(inc), kind="profit"),
                            unsafe_allow_html=True)
            with c2:
                st.markdown(kpi_tile("Expenses", fmt_money(exp), kind="loss"),
                            unsafe_allow_html=True)
            with c3:
                st.markdown(pnl_tile("Net", net, reference=inc), unsafe_allow_html=True)
            with c4:
                st.markdown(kpi_tile("Entries", f"{len(df):,}"), unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

    elif page == "Partner Ledger" and not df.empty:
        tcol = find_col(df, ["type"])
        acol = find_col(df, ["amount"])
        if tcol and acol:
            t = df[tcol].astype(str).str.lower()
            a = numeric(df[acol])
            cap = float(a[t.eq("capital contribution")].sum())
            reimb = float(a[t.eq("reimbursement payout")].sum())
            draws = float(a[t.eq("profit draw")].sum())
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(kpi_tile("Capital", fmt_money(cap), kind="accent"),
                            unsafe_allow_html=True)
            with c2:
                st.markdown(kpi_tile("Reimbursed", fmt_money(reimb)),
                            unsafe_allow_html=True)
            with c3:
                st.markdown(kpi_tile("Draws", fmt_money(draws), kind="loss"),
                            unsafe_allow_html=True)
            with c4:
                st.markdown(kpi_tile("Entries", f"{len(df):,}"), unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

    elif page == "Invoices" and not df.empty:
        tot = find_col(df, ["total"])
        paid = find_col(df, ["paid"])
        bal = find_col(df, ["balance", "due"])
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(kpi_tile("Total Invoiced", fmt_money(sum_col(df, tot))),
                        unsafe_allow_html=True)
        with c2:
            st.markdown(kpi_tile("Collected", fmt_money(sum_col(df, paid)),
                                 kind="profit"), unsafe_allow_html=True)
        with c3:
            outstanding = sum_col(df, bal)
            st.markdown(kpi_tile("Outstanding", fmt_money(outstanding),
                                 kind="loss" if outstanding > 0 else ""),
                        unsafe_allow_html=True)
        with c4:
            st.markdown(kpi_tile("Invoices", f"{len(df):,}"), unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    elif page == "Purchases" and not df.empty:
        tot = find_col(df, ["total"])
        paid = find_col(df, ["paid"])
        bal = find_col(df, ["balance", "due"])
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(kpi_tile("Total Purchases", fmt_money(sum_col(df, tot))),
                        unsafe_allow_html=True)
        with c2:
            st.markdown(kpi_tile("Paid", fmt_money(sum_col(df, paid)),
                                 kind="profit"), unsafe_allow_html=True)
        with c3:
            pending = sum_col(df, bal)
            st.markdown(kpi_tile("Pending", fmt_money(pending),
                                 kind="loss" if pending > 0 else ""),
                        unsafe_allow_html=True)
        with c4:
            st.markdown(kpi_tile("Orders", f"{len(df):,}"), unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    elif page == "Company Bank Account" and not df.empty:
        tcol = find_col(df, ["type"])
        acol = find_col(df, ["amount"])
        if tcol and acol:
            t = df[tcol].astype(str).str.lower()
            a = numeric(df[acol])
            dep = float(a[t.eq("payment in")].sum())
            wd = float(a[t.eq("payment out")].sum())
            net = dep - wd
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(kpi_tile("Deposits", fmt_money(dep), kind="profit"),
                            unsafe_allow_html=True)
            with c2:
                st.markdown(kpi_tile("Withdrawals", fmt_money(wd), kind="loss"),
                            unsafe_allow_html=True)
            with c3:
                st.markdown(pnl_tile("Net Flow", net, reference=dep),
                            unsafe_allow_html=True)
            with c4:
                st.markdown(kpi_tile("Transactions", f"{len(df):,}"),
                            unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

    elif page == "Quotations" and not df.empty:
        tot = find_col(df, ["total"])
        stat = find_col(df, ["status"])
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(kpi_tile("Total Quoted", fmt_money(sum_col(df, tot))),
                        unsafe_allow_html=True)
        if stat:
            st_col = df[stat].astype(str).str.lower()
            acc = numeric(df.loc[st_col.eq("accepted"), tot]).sum() if tot else 0
            pend = numeric(df.loc[st_col.isin(["sent", "draft"]), tot]).sum() if tot else 0
            with c2:
                st.markdown(kpi_tile("Accepted", fmt_money(acc), kind="profit"),
                            unsafe_allow_html=True)
            with c3:
                st.markdown(kpi_tile("Pending", fmt_money(pend)),
                            unsafe_allow_html=True)
        with c4:
            st.markdown(kpi_tile("Quotes", f"{len(df):,}"), unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    elif page == "Supplier Payments" and not df.empty:
        acol = find_col(df, ["amount"])
        stat = find_col(df, ["status"])
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(kpi_tile("Total Paid", fmt_money(sum_col(df, acol))),
                        unsafe_allow_html=True)
        if stat:
            st_col = df[stat].astype(str).str.lower()
            comp = numeric(df.loc[st_col.eq("completed"), acol]).sum() if acol else 0
            pend = numeric(df.loc[st_col.isin(["pending", "scheduled"]), acol]).sum() if acol else 0
            with c2:
                st.markdown(kpi_tile("Completed", fmt_money(comp), kind="profit"),
                            unsafe_allow_html=True)
            with c3:
                st.markdown(kpi_tile("Pending / Scheduled", fmt_money(pend),
                                     kind="loss" if pend > 0 else ""),
                            unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    elif page == "Recording & Tracking" and not df.empty:
        stat = find_col(df, ["status"])
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(kpi_tile("Records", f"{len(df):,}"), unsafe_allow_html=True)
        if stat:
            st_col = df[stat].astype(str).str.lower()
            comp = int(st_col.eq("completed").sum())
            opn = int(st_col.isin(["open", "in progress"]).sum())
            with c2:
                st.markdown(kpi_tile("Completed", f"{comp}", kind="profit"),
                            unsafe_allow_html=True)
            with c3:
                st.markdown(kpi_tile("Open / In Progress", f"{opn}",
                                     kind="loss" if opn > 0 else ""),
                            unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    elif page == "Budget Setup" and not df.empty:
        bud = find_col(df, ["monthly budget", "budget"])
        cat = find_col(df, ["category"])
        if bud:
            total = sum_col(df, bud)
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(kpi_tile("Total Monthly Budget", fmt_money(total),
                                     kind="accent"), unsafe_allow_html=True)
            if cat:
                cats = df[cat].dropna()
                cats = cats[~cats.astype(str).str.lower().isin(
                    ["total", "total monthly budget", ""]
                )]
                with c2:
                    st.markdown(kpi_tile("Categories", f"{len(cats)}"),
                                unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

    elif page == "Dashboard" and not df.empty:
        st.markdown(
            '<div class="info-card">Raw Dashboard tab — every row from your summary sheet.</div>',
            unsafe_allow_html=True,
        )

    if df.empty:
        st.info(f"No data in the {page} tab.")
    else:
        if page == "Transactions":
            st.dataframe(
                style_transactions_table(df),
                hide_index=True, use_container_width=True,
                height=min(640, max(300, 40 * (len(df) + 1))),
            )
        else:
            money_cols = []
            for c in df.columns:
                cl = clean(c)
                if any(kw in cl for kw in [
                    "amount", "total", "paid", "balance", "budget",
                    "subtotal", "vat", "due", "value", "capital",
                ]):
                    money_cols.append(c)
            if money_cols:
                st.dataframe(
                    style_money_table(df, money_cols),
                    hide_index=True, use_container_width=True,
                    height=min(640, max(300, 40 * (len(df) + 1))),
                )
            else:
                st.dataframe(
                    df, hide_index=True, use_container_width=True,
                    height=min(640, max(300, 40 * (len(df) + 1))),
                )
        csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            f"⬇ Download {page} as CSV",
            csv_bytes,
            f"{page.lower().replace(' ', '-')}.csv",
            "text/csv",
            use_container_width=True,
        )

st.markdown(
    f"""
    <div style="margin-top:40px; padding-top:20px; border-top:1px solid #dde5f0;
                text-align:center; font-size:11px; color:#6b7c99;">
      <strong style="color:#0b1f3a;">ZENER FINANCE</strong> ·
      Live read-only view · BHD · {len(tables)} tabs connected · Refreshes every 5 min
    </div>
    """,
    unsafe_allow_html=True,
)