import streamlit as st
import pandas as pd
import time
import random
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# ======================================================
# PAGE CONFIG (ONLY ONCE)
# ======================================================
st.set_page_config(
    page_title="Bit Secure – Intent Scanner",
    layout="wide"
)

# ======================================================
# APPLE-LEVEL SPLASH SCREEN (3s)
# ======================================================
if "booted" not in st.session_state:
    st.session_state.booted = False

if not st.session_state.booted:
    st.markdown("""
        <style>
        body { background-color:#0e1117; }
        .splash {
            display:flex;
            flex-direction:column;
            align-items:center;
            justify-content:center;
            height:100vh;
            animation: fadeIn 1.2s ease-in-out;
        }
        @keyframes fadeIn {
            from {opacity:0;}
            to {opacity:1;}
        }
        .logo {
            width:140px;
            animation: glow 3s ease-in-out infinite;
        }
        @keyframes glow {
            0% {transform:scale(0.95); filter:drop-shadow(0 0 0px #00ffd5);}
            50% {transform:scale(1.05); filter:drop-shadow(0 0 20px #00ffd5);}
            100% {transform:scale(0.95); filter:drop-shadow(0 0 0px #00ffd5);}
        }
        .brand { font-size:42px; font-weight:600; margin-top:18px; }
        .tagline { color:#9aa0a6; font-size:15px; margin-top:6px; }
        </style>
    """, unsafe_allow_html=True)

    st.markdown("""
        <div class="splash">
            <img class="logo" src="assets/bitsecure_logo.png">
            <div class="brand">Bit Secure</div>
            <div class="tagline">Intent-Driven Market Intelligence</div>
        </div>
    """, unsafe_allow_html=True)

    time.sleep(3)
    st.session_state.booted = True
    st.rerun()

# ======================================================
# AUTO REFRESH
# ======================================================
st_autorefresh(interval=30 * 1000, key="refresh")

# ======================================================
# HEADER
# ======================================================
col_logo, col_title = st.columns([1.2, 6])
with col_logo:
    st.image("assets/bitsecure_logo.png", width=110)

with col_title:
    st.markdown("""
        <h1 style='margin-bottom:0px;'>Bit Secure – Intent Scanner</h1>
        <p style='margin-top:4px; color:gray; font-size:16px;'>
        Intraday | Cash | No Indicators | Data Driven
        </p>
    """, unsafe_allow_html=True)

st.caption(f"🔄 Refresh: {time.strftime('%H:%M:%S')}")

# ======================================================
# LOAD DATA
# ======================================================
df = pd.read_csv("data.csv")

# ======================================================
# STOCK UNIVERSES (🔥 ADDED)
# ======================================================
NIFTY_50 = [
    "RELIANCE","TCS","INFY","HDFCBANK","ICICIBANK","SBIN","LT","ITC",
    "HINDUNILVR","AXISBANK","BAJFINANCE","BAJAJFINSV","KOTAKBANK",
    "BHARTIARTL","ASIANPAINT","MARUTI","TITAN","SUNPHARMA","ONGC",
    "NTPC","POWERGRID","M&M","ULTRACEMCO","ADANIENT","ADANIPORTS",
    "JSWSTEEL","TATASTEEL","COALINDIA","HCLTECH","WIPRO","TECHM",
    "DIVISLAB","GRASIM","NESTLEIND","BPCL","IOC","EICHERMOT",
    "HEROMOTOCO","CIPLA","DRREDDY","TATAMOTORS","BAJAJ-AUTO",
    "UPL","HDFCLIFE","SBILIFE","BRITANNIA","INDUSINDBK","APOLLOHOSP"
]

BANK_NIFTY = [
    "HDFCBANK","ICICIBANK","SBIN","AXISBANK","KOTAKBANK",
    "INDUSINDBK","BANDHANBNK","FEDERALBNK",
    "IDFCFIRSTB","AUBANK","PNB","BANKBARODA"
]

NIFTY_IT = [
    "TCS","INFY","HCLTECH","WIPRO","TECHM","LTIM","MPHASIS",
    "COFORGE","PERSISTENT","OFSS","LTTS","TATAELXSI",
    "CYIENT","ZENSARTECH","SONATSOFTW","HAPPSTMNDS",
    "NIITTECH","INTELLECT","BSOFT","KPITTECH"
]

# ======================================================
# CORE CALCULATIONS (UNCHANGED)
# ======================================================
df["gap_percent"] = (df["premarket_price"] - df["prev_close"]) / df["prev_close"] * 100

scores, biases = [], []

for _, row in df.iterrows():
    score = 0
    bias = "Neutral"

    if abs(row["gap_percent"]) > 0.7: score += 25
    if row["yesterday_volume"] > 1.5 * row["avg_volume_20d"]: score += 20
    if row["delivery_percent"] > 1.3 * row["avg_delivery"]: score += 15
    if abs(row["sector_change"]) > 0.3: score += 15

    if row["price_0918"] > row["vwap"]:
        score += 25; bias = "Bullish"
    elif row["price_0918"] < row["vwap"]:
        score += 25; bias = "Bearish"

    scores.append(score)
    biases.append(bias)

df["Score"] = scores
df["Bias"] = biases

# ======================================================
# SCORE BAR
# ======================================================
df["Score Bar"] = df["Score"].apply(
    lambda x: "🟩" * (x // 10) + "⬜" * (10 - x // 10)
)

# ======================================================
# LIVE PRICE (SIMULATION)
# ======================================================
df["live_price"] = df["price_0918"] * (
    1 + df["Bias"].apply(
        lambda x: random.uniform(-0.003, 0.003)
        if x != "Neutral" else random.uniform(-0.001, 0.001)
    )
)

# ======================================================
# ORB LOGIC
# ======================================================
df["ORB High"] = df["price_0918"] * 1.002
df["ORB Low"]  = df["price_0918"] * 0.998

df["ORB Signal"] = df.apply(
    lambda x:
        "ORB LONG" if x["Score"] >= 70 and x["live_price"] > x["ORB High"]
        else "ORB SHORT" if x["Score"] >= 70 and x["live_price"] < x["ORB Low"]
        else "NO BREAK",
    axis=1
)

df["Trade Signal"] = df.apply(
    lambda x:
        "LONG" if x["ORB Signal"] == "ORB LONG" and x["Bias"] == "Bullish"
        else "SHORT" if x["ORB Signal"] == "ORB SHORT" and x["Bias"] == "Bearish"
        else "-",
    axis=1
)

# ======================================================
# CONFIDENCE ENGINE
# ======================================================
def confidence(score):
    if score >= 85: return "A+"
    elif score >= 75: return "A"
    elif score >= 65: return "B"
    else: return "C"

df["Confidence"] = df["Score"].apply(confidence)

def badge(conf):
    colors = {
        "A+": "#00ffd5",
        "A": "#2ecc71",
        "B": "#f1c40f",
        "C": "#7f8c8d"
    }
    return f"<span style='padding:4px 10px;border-radius:12px;font-weight:600;background:{colors[conf]};color:#0e1117;'>{conf}</span>"

df["Confidence Badge"] = df["Confidence"].apply(badge)

# ======================================================
# SIDEBAR
# ======================================================
st.sidebar.header("📊 Stock Universe")
universe = st.sidebar.radio(
    "Select Market Segment",
    ["NIFTY 50", "BANK NIFTY", "NIFTY IT", "LARGE & MID (TRENDING)"]
)

filter_mode = st.sidebar.toggle("🔍 Filter Mode (ON = Only Strong Stocks)", value=True)
min_score = st.sidebar.slider("Minimum Score", 0, 100, 70, 5)

# ======================================================
# APPLY UNIVERSE (🔥 FIXED)
# ======================================================
if universe == "NIFTY 50":
    df_universe = df[df["stock"].isin(NIFTY_50)]
elif universe == "BANK NIFTY":
    df_universe = df[df["stock"].isin(BANK_NIFTY)]
elif universe == "NIFTY IT":
    df_universe = df[df["stock"].isin(NIFTY_IT)]
else:
    df_universe = df.sort_values("Score", ascending=False).head(25)

filtered_df = (
    df_universe[df_universe["Score"] >= min_score]
    if filter_mode else df_universe
)

# ======================================================
# A+ GLOW TABLE
# ======================================================
def glow(row):
    if row["Confidence"] == "A+" and row["Trade Signal"] != "-":
        return ["background-color:#003333"] * len(row)
    return [""] * len(row)

display_df = filtered_df[
    ["stock","Score","Score Bar","Confidence","Confidence Badge",
     "Bias","sector","live_price","ORB Signal","Trade Signal"]
].sort_values("Score", ascending=False)

st.write(
    display_df.style.apply(glow, axis=1).to_html(escape=False, index=False),
    unsafe_allow_html=True
)

st.caption("⚠️ Bit Secure | Apple Splash + Confidence Badges + A+ Glow (FINAL STABLE BUILD)")
