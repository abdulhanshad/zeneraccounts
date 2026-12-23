"""Zener Finance — live, read-only dashboard for every published Google Sheets tab."""
import re
from datetime import datetime
from urllib.parse import urlencode

import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Zener Finance", page_icon="◈", layout="wide")
PUBLISHED_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRQBlA2HUH-HScQYqaBTv0nZ7XRFM5D-JnCi9ZT4HEtmh0PsUPqdVK0AOIpTJR_UA/pub"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--navy:#101b35;--cherry:#bd2346;--paper:#f5f6f9}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}.stApp{background:radial-gradient(ellipse at 78% 0%,#f8e8ed 0,transparent 34%),var(--paper);color:#1c2740}
[data-testid="stSidebar"]{background:linear-gradient(165deg,#101b35,#172748 62%,#26182d);border-right:1px solid #ffffff12}[data-testid="stSidebar"] *{color:#edf0f7}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2{font-size:1rem;letter-spacing:.12em;color:white;margin-bottom:.25rem}
[data-testid="stSidebar"] [role="radiogroup"]{gap:5px}[data-testid="stSidebar"] [role="radiogroup"] label{min-height:41px;padding:8px 11px;border-radius:11px;border:1px solid transparent;transition:.2s}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#ffffff0d;border-color:#ffffff12;transform:translateX(2px)}[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:linear-gradient(100deg,#bd23462b,#ffffff0a);border-color:#e55c7855;box-shadow:inset 3px 0 #d83c5d}
h1,h2,h3{font-family:Manrope,sans-serif;letter-spacing:-.04em;color:var(--navy)}.hero{position:relative;overflow:hidden;padding:32px 36px;border-radius:22px;background:linear-gradient(118deg,#101b35,#1d3159 62%,#84203e 145%);color:white;margin:4px 0 23px;box-shadow:0 18px 50px #101b3528;animation:rise .6s ease both}
.hero:after{content:'';position:absolute;width:250px;height:250px;border:1px solid #ffffff22;border-radius:50%;right:-40px;top:-145px;box-shadow:0 0 0 32px #ffffff08,0 0 0 68px #ffffff05}.hero h1{color:white!important;font-size:clamp(1.8rem,4vw,2.7rem);margin:0}.hero p{color:#d4daea;margin:8px 0 0}
[data-testid="stMetric"]{position:relative;overflow:hidden;min-height:116px;background:linear-gradient(145deg,#fff,#fbf7f8);border:1px solid #e6e6ec;padding:18px 20px;border-radius:16px;box-shadow:0 8px 26px #15213c0b;transition:transform .23s,box-shadow .23s;animation:rise .55s ease both}
[data-testid="stMetric"]:before{content:'';position:absolute;left:0;top:14px;bottom:14px;width:4px;border-radius:0 5px 5px 0;background:var(--cherry)}[data-testid="stMetric"]:hover{transform:translateY(-4px);box-shadow:0 15px 34px #15213c18}
[data-testid="stMetricLabel"]{color:#788197;font-weight:600}[data-testid="stMetricValue"]{color:var(--navy);font-family:Manrope,sans-serif;font-weight:800;letter-spacing:-.04em}
[data-testid="stDataFrame"],[data-testid="stTable"]{border-radius:14px;overflow:hidden;border:1px solid #e1e4eb;box-shadow:0 7px 24px #15213c0a;background:white;transition:box-shadow .2s}
[data-testid="stDataFrame"]:hover,[data-testid="stTable"]:hover{box-shadow:0 11px 30px #15213c12}[data-testid="stExpander"]{border:1px solid #e4e5eb;border-radius:14px;background:white;box-shadow:0 5px 18px #15213c08;overflow:hidden}
.stButton>button{border-radius:11px;border:1px solid #ffffff28;background:linear-gradient(130deg,#bd2346,#8f1938);color:white;box-shadow:0 5px 15px #bd234626;transition:.2s}.stButton>button:hover{transform:translateY(-2px);box-shadow:0 9px 20px #bd234642;color:white}
@keyframes rise{from{opacity:0;transform:translateY(9px)}to{opacity:1;transform:translateY(0)}}@media(max-width:760px){.block-container{padding:1rem 1rem 2rem!important}.hero{padding:24px 21px;border-radius:17px}[data-testid="stMetric"]{min-height:100px;padding:14px}[data-testid="stMetricValue"]{font-size:1.3rem!important}[data-testid="stDataFrame"]{max-width:calc(100vw - 2rem);overflow:auto}}@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important}}
</style>""", unsafe_allow_html=True)

@st.cache_data(ttl=300, show_spinner=False)
def discover_sheet_gids():
    """Read the public workbook page and discover every published worksheet gid."""
    candidates = [PUBLISHED_URL + "?output=html", PUBLISHED_URL + "?output=html&widget=true&headers=false"]
    found = {}
    for url in candidates:
        try:
            response = requests.get(url, timeout=20, headers={"User-Agent":"Mozilla/5.0"})
            response.raise_for_status()
            html = response.text
            # Published Google Sheets pages expose tab names adjacent to gid links.
            for match in re.finditer(r'<a[^>]+href=["\']([^"\']*(?:gid=)(\d+)[^"\']*)["\'][^>]*>(.*?)</a>', html, re.I|re.S):
                label = re.sub("<.*?>", "", match.group(3)).strip()
                if label: found[label] = match.group(2)
            for match in re.finditer(r'(?:sheetName|name)\s*[:=]\s*["\']([^"\']+)["\'][\s\S]{0,180}?gid\s*[:=]\s*["\']?(\d+)', html, re.I):
                found.setdefault(match.group(1).strip(), match.group(2))
            # Some published pages omit anchor text; keep those tabs discoverable by gid.
            for gid in re.findall(r'(?:[?&#]|\\u0026)gid(?:=|%3D)(\d+)', html, re.I):
                found.setdefault("Sheet "+gid,gid)
            if found: break
        except requests.RequestException:
            continue
    return found

@st.cache_data(ttl=300, show_spinner=False)
def fetch_sheet(gid):
    params={"single":"true","output":"csv"}
    if gid is not None: params["gid"]=gid
    url = PUBLISHED_URL + "?" + urlencode(params)
    response = requests.get(url, timeout=30, headers={"User-Agent":"Mozilla/5.0"})
    response.raise_for_status()
    from io import StringIO
    frame = pd.read_csv(StringIO(response.content.decode("utf-8-sig", errors="replace")), header=None, dtype=str)
    return frame.dropna(how="all").dropna(axis=1,how="all").fillna("")

def clean_cell(value):
    return str(value).strip().lower() if value is not None else ""

def find_header(frame, required):
    for idx, row in frame.iterrows():
        values={clean_cell(v) for v in row.tolist()}
        has_amount=any(v=="amount" or v.startswith("amount ") or v.startswith("amount(") for v in values)
        if set(required).issubset(values) and ("type" not in required or has_amount):
            names=[str(v).strip() or f"Column {i+1}" for i,v in enumerate(row.tolist())]
            data=frame.iloc[idx+1:].copy(); data.columns=names
            return data.dropna(how="all")
    return pd.DataFrame()

def numeric(series):
    return pd.to_numeric(series.astype(str).str.replace(",","",regex=False).str.replace(r"[^0-9.\-]","",regex=True),errors="coerce").fillna(0)

def live_bundle():
    gids=discover_sheet_gids()
    if not gids:
        # Single-tab published CSV fallback. For multiple tabs, publish the workbook to web.
        gids={"Published sheet":None}
    tables={}
    failures={}
    for name,gid in gids.items():
        try: tables[name]=fetch_sheet(gid)
        except Exception as exc: failures[name]=str(exc)
    return tables,failures

with st.spinner("Connecting to published Google Sheets…"):
    if "live_tables" not in st.session_state:
        try:
            st.session_state.live_tables, st.session_state.live_failures=live_bundle()
            st.session_state.refreshed=datetime.now().strftime("%d %b %Y · %H:%M")
        except Exception as exc:
            st.session_state.live_tables={}; st.session_state.live_failures={"Connection":str(exc)}

st.sidebar.markdown("## ◈ ZENER FINANCE")
st.sidebar.caption("PARTNER ADMINISTRATION")
if st.sidebar.button("↻  Refresh live sheets",use_container_width=True):
    live_bundle.clear(); discover_sheet_gids.clear(); fetch_sheet.clear()
    st.session_state.live_tables,st.session_state.live_failures=live_bundle()
    st.session_state.refreshed=datetime.now().strftime("%d %b %Y · %H:%M"); st.rerun()
tables=st.session_state.live_tables
st.sidebar.caption(f"●  {len(tables)} sheet tab(s) connected")
if st.session_state.get("refreshed"): st.sidebar.caption("Updated "+st.session_state.refreshed)
if st.session_state.live_failures:
    with st.sidebar.expander("Connection details"):
        for name,error in st.session_state.live_failures.items(): st.caption(f"{name}: {error}")
pages=["Overview"]+list(tables.keys())
page=st.sidebar.radio("WORKSPACE",pages,label_visibility="collapsed")
st.sidebar.divider(); st.sidebar.caption("BHD · Bahrain Dinar"); st.sidebar.caption("Read-only live view · edit records in Google Sheets")

def identify_transactions():
    for name,frame in tables.items():
        tx=find_header(frame,["type"])
        if not tx.empty:
            lookup={clean_cell(c):c for c in tx.columns}
            type_col=lookup.get("type"); amount_col=lookup.get("amount") or lookup.get("amount (bhd)")
            if amount_col is None: amount_col=next((c for c in tx.columns if clean_cell(c).startswith("amount")),None)
            if type_col and amount_col: return name,tx,type_col,amount_col
    return None,None,None,None

if page=="Overview":
    st.markdown('<div class="hero"><h1>Zener finance overview</h1><p>Live figures from your published Google Sheets tabs.</p></div>',unsafe_allow_html=True)
    source,tx,type_col,amount_col=identify_transactions()
    if tx is not None:
        kinds=tx[type_col].astype(str).str.strip().str.lower(); vals=numeric(tx[amount_col])
        inc=vals[kinds.eq("income")].sum(); exp=vals[kinds.eq("expense")].sum(); profit=inc-exp
        a,b,c,d=st.columns(4,gap="medium")
        a.metric("Total income",f"BHD {inc:,.2f}"); b.metric("Total expenses",f"BHD {exp:,.2f}"); c.metric("Net result",f"BHD {profit:,.2f}",delta=f"{profit/inc:.1%} margin" if inc else None); d.metric("Transactions",f"{len(tx):,}")
        st.subheader("Income and expenses")
        month_col=next((v for k,v in {clean_cell(c):c for c in tx.columns}.items() if k in ("month","period","date","transaction date")),None)
        if month_col:
            chart=tx.copy(); chart["Amount"]=numeric(chart[amount_col]); chart["Type"]=chart[type_col].astype(str).str.title(); chart["Period"]=chart[month_col].astype(str); chart=chart.groupby(["Period","Type"])["Amount"].sum().unstack(fill_value=0); st.bar_chart(chart,color=["#bd2346","#253b68"])
        st.subheader("Latest transactions"); st.dataframe(tx.tail(12).iloc[::-1],hide_index=True,use_container_width=True)
        st.caption("Transaction figures sourced from: "+source)
    else:
        st.info("The connected tabs are live below. To calculate income and expenses automatically, include a transaction table with **Type** and **Amount** column headers.")
    st.subheader("Connected sheets")
    if not tables: st.warning("No published tabs could be read. Confirm the Google Sheet is published to the web and publicly accessible.")
    cols=st.columns(min(3,max(1,len(tables))))
    for i,(name,frame) in enumerate(tables.items()):
        cols[i%len(cols)].metric(name,f"{len(frame):,} rows")
    for name,frame in tables.items():
        with st.expander(name,expanded=False): st.dataframe(frame,hide_index=True,use_container_width=True)
else:
    frame=tables.get(page,pd.DataFrame())
    st.markdown(f'<div class="hero"><h1>{page}</h1><p>Live worksheet view · {len(frame):,} rows</p></div>',unsafe_allow_html=True)
    if frame.empty: st.info("This sheet is empty or could not be loaded.")
    else:
        st.metric("Rows",f"{len(frame):,}")
        st.dataframe(frame,hide_index=True,use_container_width=True,height=min(680,max(300,44*(len(frame)+1))))
        csv=frame.to_csv(index=False,header=False).encode("utf-8-sig")
        st.download_button("Download this sheet as CSV",csv,f"{page.lower().replace(' ','-')}.csv","text/csv")

