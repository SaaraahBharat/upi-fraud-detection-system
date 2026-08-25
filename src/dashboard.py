
# ============================================================
# UPI FRAUD WAR ROOM — NATIONAL CYBER COMMAND CENTER
# Final advanced Streamlit dashboard
#
# Run:
#   streamlit run upi_fraud_war_room_final.py
#
# Compatible with your current PostgreSQL table even if fraud_alerts
# only contains:
#   timestamp, region_name, amount, fraud_probability, verdict
#
# Also auto-uses real columns if you later add:
#   transaction_id, sender_id/nameOrig, receiver_id/nameDest,
#   device_id, latitude, longitude, fraud_type, top_reasons,
#   case_status, assigned_team, chain_id, hop_number, etc.
# ============================================================

import os
import time
import random
import math
import io
import textwrap
from datetime import datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

try:
    import folium
    from folium.plugins import MarkerCluster
    from streamlit_folium import st_folium
except Exception:
    folium = None
    MarkerCluster = None
    st_folium = None

try:
    import psycopg2
except Exception:
    psycopg2 = None


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="UPI Fraud War Room | National Command Center",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CSS — NASA / ISRO / CYBER WAR ROOM STYLE
# ============================================================

st.markdown(
    """
    <style>
    :root {
        --bg: #030711;
        --panel: rgba(8, 16, 30, 0.88);
        --panel2: rgba(13, 26, 46, 0.78);
        --line: rgba(52, 213, 255, 0.24);
        --cyan: #34d5ff;
        --green: #20ff9e;
        --yellow: #ffd166;
        --orange: #ff9f1c;
        --red: #ff304f;
        --purple: #b66dff;
        --text: #eaf6ff;
        --muted: #8ba3b8;
        --frozen: #7a8794;
    }

    .stApp {
        background:
            radial-gradient(circle at 10% 4%, rgba(52,213,255,0.15), transparent 26%),
            radial-gradient(circle at 84% 4%, rgba(182,109,255,0.16), transparent 28%),
            radial-gradient(circle at 82% 62%, rgba(255,48,79,0.11), transparent 32%),
            linear-gradient(180deg, #030711 0%, #07111f 48%, #030711 100%);
        color: var(--text);
    }

    .block-container {
        padding-top: 0.75rem;
        padding-bottom: 2rem;
        max-width: 1760px;
    }

    [data-testid="stSidebar"] {
        background: rgba(3, 7, 14, 0.97);
        border-right: 1px solid rgba(52, 213, 255, 0.18);
    }

    h1, h2, h3 {
        color: #eaf6ff !important;
        letter-spacing: 0.04em;
    }

    .war-header {
        padding: 18px 22px;
        border: 1px solid rgba(52, 213, 255, 0.24);
        background:
            linear-gradient(135deg, rgba(52,213,255,0.13), rgba(255,48,79,0.055)),
            rgba(8,16,30,0.82);
        border-radius: 18px;
        box-shadow: 0 0 42px rgba(52, 213, 255, 0.09);
        margin-bottom: 14px;
    }

    .title-main {
        font-size: 36px;
        font-weight: 950;
        color: #eaf6ff;
        line-height: 1.1;
        letter-spacing: 0.09em;
    }

    .wall-title {
        font-size: 48px;
    }

    .title-sub {
        color: #8ba3b8;
        font-size: 13px;
        margin-top: 8px;
        letter-spacing: 0.16em;
        text-transform: uppercase;
    }

    .status-pill {
        display: inline-block;
        padding: 7px 11px;
        border-radius: 999px;
        border: 1px solid rgba(32,255,158,0.35);
        background: rgba(32,255,158,0.08);
        color: #20ff9e;
        font-size: 12px;
        font-weight: 850;
        margin-left: 6px;
        margin-bottom: 6px;
        white-space: nowrap;
    }

    .pill-red {
        border-color: rgba(255,48,79,0.45);
        background: rgba(255,48,79,0.12);
        color: #ff6b7f;
    }

    .pill-purple {
        border-color: rgba(182,109,255,0.45);
        background: rgba(182,109,255,0.12);
        color: #d9b8ff;
    }

    .threat-banner {
        border: 1px solid rgba(255,48,79,0.35);
        background: linear-gradient(90deg, rgba(255,48,79,0.22), rgba(182,109,255,0.10), rgba(52,213,255,0.06));
        padding: 12px 16px;
        border-radius: 16px;
        margin-bottom: 14px;
        color: #fff;
        font-size: 18px;
        font-weight: 900;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }

    .ticker {
        border: 1px solid rgba(52,213,255,0.18);
        background: rgba(8,16,30,0.72);
        padding: 10px 14px;
        border-radius: 14px;
        margin-bottom: 14px;
        color: #cbefff;
        font-size: 13px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    .kpi-card {
        border: 1px solid rgba(52,213,255,0.18);
        background:
            linear-gradient(160deg, rgba(52,213,255,0.10), rgba(255,255,255,0.015)),
            rgba(8,16,30,0.82);
        border-radius: 18px;
        padding: 15px 16px;
        min-height: 116px;
        box-shadow: inset 0 0 30px rgba(52,213,255,0.035), 0 8px 28px rgba(0,0,0,0.28);
    }

    .kpi-label {
        color: #8ba3b8;
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        font-weight: 900;
    }

    .kpi-value {
        font-size: 28px;
        color: #eaf6ff;
        font-weight: 950;
        margin-top: 6px;
    }

    .wall-kpi {
        font-size: 38px;
    }

    .kpi-foot {
        font-size: 12px;
        color: #34d5ff;
        margin-top: 8px;
    }

    .critical { color: #ff304f !important; text-shadow: 0 0 18px rgba(255,48,79,0.35); }
    .good { color: #20ff9e !important; text-shadow: 0 0 18px rgba(32,255,158,0.20); }
    .warning { color: #ffd166 !important; }
    .purple { color: #b66dff !important; }

    .panel {
        border: 1px solid rgba(52,213,255,0.18);
        background: rgba(8,16,30,0.78);
        border-radius: 18px;
        padding: 16px;
        box-shadow: 0 14px 36px rgba(0,0,0,0.28);
    }

    .panel-title {
        font-size: 13px;
        color: #8ba3b8;
        font-weight: 900;
        text-transform: uppercase;
        letter-spacing: 0.14em;
        margin-bottom: 9px;
    }

    .case-box {
        border-left: 4px solid #ff304f;
        background: rgba(255,48,79,0.08);
        padding: 12px 14px;
        border-radius: 12px;
        margin-bottom: 10px;
        color: #eaf6ff;
    }

    .case-box-green { border-left-color: #20ff9e; background: rgba(32,255,158,0.08); }
    .case-box-yellow { border-left-color: #ffd166; background: rgba(255,209,102,0.08); }
    .case-box-purple { border-left-color: #b66dff; background: rgba(182,109,255,0.09); }
    .case-box-cyan { border-left-color: #34d5ff; background: rgba(52,213,255,0.08); }

    .badge, .reason-chip, .rule-chip-red, .rule-chip-yellow, .rule-chip-purple, .rule-chip-grey {
        display: inline-block;
        padding: 6px 9px;
        border-radius: 999px;
        font-size: 12px;
        margin: 3px;
        font-weight: 800;
    }

    .reason-chip {
        background: rgba(52,213,255,0.08);
        border: 1px solid rgba(52,213,255,0.18);
        color: #cbefff;
    }

    .rule-chip-red {
        background: rgba(255,48,79,0.11);
        border: 1px solid rgba(255,48,79,0.26);
        color: #ff9aac;
    }

    .rule-chip-yellow {
        background: rgba(255,209,102,0.10);
        border: 1px solid rgba(255,209,102,0.24);
        color: #ffe2a1;
    }

    .rule-chip-purple {
        background: rgba(182,109,255,0.12);
        border: 1px solid rgba(182,109,255,0.25);
        color: #dbc0ff;
    }

    .rule-chip-grey {
        background: rgba(122,135,148,0.12);
        border: 1px solid rgba(122,135,148,0.25);
        color: #c9d2dc;
    }

    .stDataFrame {
        border: 1px solid rgba(52,213,255,0.12);
        border-radius: 14px;
        overflow: hidden;
    }

    div[data-testid="stMetric"] {
        background: rgba(8,16,30,0.78);
        border: 1px solid rgba(52,213,255,0.16);
        border-radius: 16px;
        padding: 12px;
    }

    div[data-testid="stMetricValue"] {
        color: #eaf6ff;
        font-weight: 900;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid rgba(52,213,255,0.15);
    }

    .stTabs [data-baseweb="tab"] {
        background: rgba(8,16,30,0.76);
        border-radius: 12px 12px 0 0;
        border: 1px solid rgba(52,213,255,0.13);
        padding: 10px 14px;
        color: #eaf6ff;
    }

    .stTabs [aria-selected="true"] {
        background: rgba(52,213,255,0.14);
        border: 1px solid rgba(52,213,255,0.42);
    }

    .small-muted { color: #8ba3b8; font-size: 12px; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# CONFIG
# ============================================================

DB_CONFIG = {
    "dbname": os.getenv("FRAUD_DB_NAME", "fraud_db"),
    "user": os.getenv("FRAUD_DB_USER", "postgres"),
    "password": os.getenv("FRAUD_DB_PASSWORD"),
    "host": os.getenv("FRAUD_DB_HOST", "localhost"),
    "port": os.getenv("FRAUD_DB_PORT", "5432"),
}

REGION_MAP = {
    "Jammu & Kashmir": [32.7330, 74.8570],
    "Ladakh": [34.1526, 77.5770],
    "Punjab": [31.1471, 75.3412],
    "Delhi": [28.6139, 77.2090],
    "Uttar Pradesh": [26.8467, 80.9462],
    "UP": [26.8467, 80.9462],
    "Haryana": [29.0588, 76.0856],
    "Himachal Pradesh": [31.1048, 77.1734],
    "Maharashtra": [18.5204, 73.8567],
    "Gujarat": [23.0225, 72.5714],
    "Rajasthan": [26.9124, 75.7873],
    "Goa": [15.2993, 74.1240],
    "Kerala": [9.9312, 76.2673],
    "Karnataka": [12.9716, 77.5946],
    "Tamil Nadu": [13.0827, 80.2707],
    "Telangana": [17.3850, 78.4867],
    "Andhra Pradesh": [16.5062, 80.6480],
    "West Bengal": [22.5726, 88.3639],
    "Assam": [26.1445, 91.7362],
    "Bihar": [25.5941, 85.1376],
    "Odisha": [20.2961, 85.8245],
    "Sikkim": [27.3314, 88.6138],
    "Madhya Pradesh": [23.2599, 77.4126],
    "Chhattisgarh": [21.2787, 81.6669],
}


# ============================================================
# UTILS
# ============================================================

def safe_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default


def fmt_money(value):
    try:
        value = float(value)
    except Exception:
        return "₹0"

    if value >= 10_000_000:
        return f"₹{value / 10_000_000:.2f}Cr"
    if value >= 100_000:
        return f"₹{value / 100_000:.2f}L"
    if value >= 1_000:
        return f"₹{value / 1_000:.1f}K"
    return f"₹{value:,.0f}"


def risk_band(prob):
    try:
        prob = float(prob)
    except Exception:
        prob = 0.0

    if prob >= 0.85:
        return "CRITICAL"
    if prob >= 0.65:
        return "HIGH"
    if prob >= 0.35:
        return "SUSPICIOUS"
    return "NORMAL"


def threat_level(df):
    if df.empty:
        return "NORMAL", "green"

    critical = int((df["risk_band"] == "CRITICAL").sum())
    rings = int(df["ring_id"].nunique())
    amount = float(df[df["risk_band"].isin(["CRITICAL", "HIGH"])]["amount"].sum())
    avg_fusion = float(df["fusion_score"].mean())

    if critical >= 20 or rings >= 4 or amount >= 800000 or avg_fusion >= 0.72:
        return "RING ACTIVITY", "purple"
    if critical >= 10 or amount >= 400000 or avg_fusion >= 0.55:
        return "SEVERE", "red"
    if critical >= 4 or amount >= 150000 or avg_fusion >= 0.42:
        return "HIGH", "orange"
    if avg_fusion >= 0.25:
        return "SUSPICIOUS", "yellow"
    return "NORMAL", "green"


def html_kpi(label, value, foot="", accent="", wall=False):
    color_class = ""
    if accent == "red":
        color_class = "critical"
    elif accent == "green":
        color_class = "good"
    elif accent == "yellow":
        color_class = "warning"
    elif accent == "purple":
        color_class = "purple"

    wall_class = "wall-kpi" if wall else ""

    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value {color_class} {wall_class}">{value}</div>
            <div class="kpi-foot">{foot}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def fraud_type(row):
    prob = float(row.get("fraud_probability", 0) or 0)
    amount = float(row.get("amount", 0) or 0)
    region = str(row.get("region_name", "Unknown"))
    depth = safe_int(row.get("chain_depth", 1), 1)

    if prob >= 0.90 and depth >= 4:
        return "Multi-Hop Laundering"
    if amount >= 90000 and prob >= 0.65:
        return "Balance Drain"
    if prob >= 0.80:
        return "Mule Collection"
    if region in ["Delhi", "Maharashtra", "Karnataka", "Telangana"] and prob >= 0.55:
        return "Geo-Velocity Risk"
    if prob >= 0.35:
        return "Suspicious Velocity"
    return "Normal UPI Flow"


def pattern_badges(row):
    badges = []
    p = float(row.get("fraud_probability", 0) or 0)
    amt = float(row.get("amount", 0) or 0)
    depth = safe_int(row.get("chain_depth", 1), 1)
    drain = float(row.get("drain_ratio", 0) or 0)
    age = safe_int(row.get("account_age_days", 365), 365)

    if p >= 0.65:
        badges.append("MULE-HUB")
    if depth >= 3:
        badges.append("MULTI-HOP")
    if drain >= 0.70:
        badges.append("BALANCE-DRAIN")
    if amt >= 80000:
        badges.append("HIGH-AMOUNT")
    if age <= 45:
        badges.append("NEW-ACCOUNT")
    if p >= 0.80:
        badges.append("FAST-FORWARD")
    if str(row.get("ip_risk", "")).upper().find("VPN") >= 0:
        badges.append("VPN-RISK")
    if str(row.get("device_posture", "")).upper().find("ROOT") >= 0:
        badges.append("ROOTED-DEVICE")
    return badges if badges else ["LOW-NOISE"]


def reason_text(row):
    prob = float(row.get("fraud_probability", 0) or 0)
    amount = float(row.get("amount", 0) or 0)
    region = str(row.get("region_name", "Unknown"))
    reasons = []

    if prob >= 0.85:
        reasons.append("ML risk score crossed critical threshold")
    elif prob >= 0.65:
        reasons.append("High ML risk score")
    elif prob >= 0.35:
        reasons.append("Medium anomaly score")

    if amount >= 80000:
        reasons.append("Large-value transfer pattern")
    elif amount >= 25000:
        reasons.append("Amount above normal retail UPI range")

    if region in ["Delhi", "Maharashtra", "Karnataka", "Telangana"]:
        reasons.append(f"Active fraud hotspot: {region}")

    if safe_int(row.get("chain_depth", 1), 1) >= 3:
        reasons.append("Multi-hop chain depth detected")

    if float(row.get("drain_ratio", 0) or 0) >= 0.7:
        reasons.append("Balance drain behaviour suspected")

    if "BLOCK" in str(row.get("verdict", "")).upper():
        reasons.append("Consumer verdict recommended blocking")

    return reasons[:5] if reasons else ["Normal behavioral profile"]


def chip_html(label, level="reason"):
    cls = {
        "red": "rule-chip-red",
        "yellow": "rule-chip-yellow",
        "purple": "rule-chip-purple",
        "grey": "rule-chip-grey",
        "reason": "reason-chip",
    }.get(level, "reason-chip")
    return f'<span class="{cls}">{label}</span>'


def split_chip_values(value):
    """Convert DB badge/reason strings into a clean list of chips."""
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    text_value = str(value).strip()
    if not text_value or text_value.lower() in ["nan", "none"]:
        return []
    # Consumer stores badges/reasons as "A | B | C"; keep comma/newline support too.
    for sep in ["|", "\n", ","]:
        if sep in text_value:
            return [part.strip(" -•\t") for part in text_value.split(sep) if part.strip(" -•\t")]
    return [text_value]


def fallback_fusion_formula(df):
    """Dashboard-only fallback fusion formula used only when DB fusion_score is missing."""
    max_amount = max(float(df["amount"].max()), 1.0)
    amount_signal = (df["amount"] / max_amount).clip(0, 1)
    network_signal = (df["chain_depth"] / 5).clip(0, 1)
    device_signal = (1 - df["device_trust"] / 100).clip(0, 1)
    geo_signal = df["region_name"].isin(["Delhi", "Maharashtra", "Karnataka", "Telangana", "Uttar Pradesh", "UP"]).astype(float) * 0.7
    return (
        0.43 * df["fraud_probability"]
        + 0.16 * amount_signal
        + 0.17 * network_signal
        + 0.12 * df["drain_ratio"]
        + 0.07 * device_signal
        + 0.05 * geo_signal
    ).clip(0, 1), amount_signal, network_signal, device_signal, geo_signal


# ============================================================
# GPS / OPENSTREETMAP HELPERS
# ============================================================

def haversine_km(lat1, lon1, lat2, lon2):
    """Distance between two GPS points in kilometers."""
    try:
        lat1 = math.radians(float(lat1))
        lon1 = math.radians(float(lon1))
        lat2 = math.radians(float(lat2))
        lon2 = math.radians(float(lon2))
    except Exception:
        return 0.0

    radius_km = 6371.0
    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    # Clamp avoids rare floating-point overflow like 1.0000000002.
    a = min(1.0, max(0.0, a))
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius_km * c


def detect_impossible_travel(df, speed_limit_kmh=500, min_distance_km=100):
    """
    Detects impossible travel:
    same device_id appears in two distant locations within an impossible time gap.
    """
    required_cols = ["device_id", "lat", "lon", "timestamp", "region_name"]
    if df is None or df.empty or any(col not in df.columns for col in required_cols):
        return pd.DataFrame()

    temp = df.copy()
    temp["timestamp"] = pd.to_datetime(temp["timestamp"], errors="coerce")
    temp["lat"] = pd.to_numeric(temp["lat"], errors="coerce")
    temp["lon"] = pd.to_numeric(temp["lon"], errors="coerce")
    temp = temp.dropna(subset=["device_id", "lat", "lon", "timestamp"])

    alerts = []

    for device_id, group in temp.groupby("device_id"):
        group = group.sort_values("timestamp")
        previous = None

        for _, current in group.iterrows():
            if previous is not None:
                distance_km = haversine_km(
                    previous["lat"],
                    previous["lon"],
                    current["lat"],
                    current["lon"],
                )

                time_gap_seconds = (
                    current["timestamp"] - previous["timestamp"]
                ).total_seconds()

                if time_gap_seconds > 0:
                    speed_kmh = distance_km / (time_gap_seconds / 3600)

                    if distance_km >= min_distance_km and speed_kmh > speed_limit_kmh:
                        alerts.append(
                            {
                                "device_id": device_id,
                                "from_transaction": previous.get("transaction_id", ""),
                                "to_transaction": current.get("transaction_id", ""),
                                "from_region": previous.get("region_name", ""),
                                "to_region": current.get("region_name", ""),
                                "from_lat": float(previous["lat"]),
                                "from_lon": float(previous["lon"]),
                                "to_lat": float(current["lat"]),
                                "to_lon": float(current["lon"]),
                                "from_time": previous["timestamp"],
                                "to_time": current["timestamp"],
                                "distance_km": round(distance_km, 2),
                                "time_gap_seconds": round(time_gap_seconds, 2),
                                "speed_kmh": round(speed_kmh, 2),
                                "risk_flag": "IMPOSSIBLE TRAVEL",
                            }
                        )

            previous = current

    return pd.DataFrame(alerts)


def render_free_fraud_map(df, impossible_df=None, height=650, max_points=120, route_limit=12):
    """Render a formal dark OpenStreetMap/Folium fraud map with clean markers and neon GPS routes."""
    if folium is None or st_folium is None:
        st.error("Missing packages. Run: pip install folium streamlit-folium")
        return

    map_df = df.copy()
    map_df = map_df.dropna(subset=["lat", "lon"])

    if map_df.empty:
        st.warning("No latitude/longitude data available for map.")
        return

    max_points = int(max(25, min(max_points, 300)))
    route_limit = int(max(1, min(route_limit, 30)))

    # Keep high-risk/recent markers only, so map remains readable.
    if "timestamp" in map_df.columns:
        map_df["timestamp"] = pd.to_datetime(map_df["timestamp"], errors="coerce")
    map_df = map_df.sort_values(["fusion_score", "timestamp"], ascending=[False, False]).head(max_points)

    center_lat = float(map_df["lat"].mean())
    center_lon = float(map_df["lon"].mean())

    fraud_map = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=5,
        tiles="CartoDB dark_matter",
        control_scale=True,
    )

    txn_layer = folium.FeatureGroup(name="Transaction Markers", show=True)
    route_layer = folium.FeatureGroup(name="Impossible Travel Routes", show=True)

    cluster = MarkerCluster(name="Clustered Transactions") if MarkerCluster is not None else txn_layer

    def marker_style(action):
        action = str(action)
        if "Freeze" in action:
            return "#ff355e", 8, "Freeze"
        if "Escalate" in action:
            return "#ff9f1c", 7, "Escalate"
        if "Monitor" in action:
            return "#35c2ff", 6, "Monitor"
        return "#37ff8b", 5, "Allow"

    for _, row in map_df.iterrows():
        action = str(row.get("recommended_action", "Allow"))
        fusion_score = float(row.get("fusion_score", 0) or 0)
        color, radius, label = marker_style(action)

        popup_html = f"""
        <div style="font-family:Arial; font-size:13px; line-height:1.45; min-width:260px;">
            <div style="font-size:15px; font-weight:bold; color:#0f172a;">{row.get('transaction_id', '')}</div>
            <hr style="margin:6px 0;">
            <b>Sender:</b> {row.get('sender_id', '')}<br>
            <b>Receiver:</b> {row.get('receiver_id', '')}<br>
            <b>Device:</b> {row.get('device_id', '')}<br>
            <b>Region:</b> {row.get('region_name', '')}<br>
            <b>Amount:</b> {fmt_money(row.get('amount', 0))}<br>
            <b>ML Risk:</b> {float(row.get('fraud_probability', 0) or 0):.2%}<br>
            <b>Fusion Risk:</b> {fusion_score:.2%}<br>
            <b>Fraud Type:</b> {row.get('fraud_type', '')}<br>
            <b>Action:</b> <span style="font-weight:bold; color:{color};">{action}</span>
        </div>
        """

        folium.CircleMarker(
            location=[float(row["lat"]), float(row["lon"])],
            radius=radius,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.88,
            weight=2,
            popup=folium.Popup(popup_html, max_width=380),
            tooltip=f"{label} | {row.get('transaction_id', '')} | {row.get('region_name', '')}",
        ).add_to(cluster)

    if MarkerCluster is not None:
        cluster.add_to(txn_layer)

    if impossible_df is not None and not impossible_df.empty:
        route_df = impossible_df.copy()
        if "to_time" in route_df.columns:
            route_df["to_time"] = pd.to_datetime(route_df["to_time"], errors="coerce")
            route_df = route_df.sort_values(["speed_kmh", "to_time"], ascending=[False, False])
        else:
            route_df = route_df.sort_values("speed_kmh", ascending=False)
        route_df = route_df.head(route_limit)

        for _, row in route_df.iterrows():
            start = [float(row["from_lat"]), float(row["from_lon"])]
            end = [float(row["to_lat"]), float(row["to_lon"])]

            # Neon glow: thick transparent line + thin bright core.
            folium.PolyLine(
                locations=[start, end],
                color="#ff4fd8",
                weight=11,
                opacity=0.20,
            ).add_to(route_layer)

            folium.PolyLine(
                locations=[start, end],
                color="#ff2bd6",
                weight=4,
                opacity=0.96,
                tooltip=f"Impossible Travel | {row['device_id']} | {row['speed_kmh']:,.0f} km/h",
            ).add_to(route_layer)

            folium.CircleMarker(
                location=start,
                radius=5,
                color="#00e5ff",
                fill=True,
                fill_color="#00e5ff",
                fill_opacity=0.95,
                weight=2,
                tooltip=f"Route start | {row['from_region']} | {row['from_transaction']}",
            ).add_to(route_layer)

            folium.CircleMarker(
                location=end,
                radius=6,
                color="#ff355e",
                fill=True,
                fill_color="#ff355e",
                fill_opacity=0.95,
                weight=2,
                tooltip=f"Route end | {row['to_region']} | {row['to_transaction']}",
            ).add_to(route_layer)

            mid_lat = (float(row["from_lat"]) + float(row["to_lat"])) / 2
            mid_lon = (float(row["from_lon"]) + float(row["to_lon"])) / 2

            popup_html = f"""
            <div style="font-family:Arial; font-size:13px; line-height:1.45; min-width:270px;">
                <div style="font-size:15px; font-weight:bold; color:#6d28d9;">IMPOSSIBLE TRAVEL</div>
                <hr style="margin:6px 0;">
                <b>Device:</b> {row['device_id']}<br>
                <b>From:</b> {row['from_region']} ({row['from_transaction']})<br>
                <b>To:</b> {row['to_region']} ({row['to_transaction']})<br>
                <b>Distance:</b> {row['distance_km']:,.2f} km<br>
                <b>Time Gap:</b> {row['time_gap_seconds']:,.2f} sec<br>
                <b>Computed Speed:</b> {row['speed_kmh']:,.0f} km/h<br>
                <b>Flag:</b> Same device, impossible movement
            </div>
            """

            folium.CircleMarker(
                location=[mid_lat, mid_lon],
                radius=8,
                color="#b026ff",
                fill=True,
                fill_color="#d84dff",
                fill_opacity=0.95,
                weight=2,
                popup=folium.Popup(popup_html, max_width=420),
                tooltip=f"GPS Alert | {row['device_id']}",
            ).add_to(route_layer)

    txn_layer.add_to(fraud_map)
    route_layer.add_to(fraud_map)
    folium.LayerControl(collapsed=True).add_to(fraud_map)

    st_folium(fraud_map, width=None, height=height)


def make_case_report_pdf(report_text, case_id="case_report", erow=None, gps_alerts=None):
    """Create a polished PDF evidence report in memory. No external files needed."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from xml.sax.saxutils import escape
    except Exception:
        return None

    def clean(value):
        value = str(value)
        replacements = {
            "₹": "Rs. ",
            "→": "->",
            "—": "-",
            "–": "-",
            "✅": "[OK]",
            "🚨": "[ALERT]",
            "🛡️": "[SHIELD]",
        }
        for old, new in replacements.items():
            value = value.replace(old, new)
        return escape(value)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="WarTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=colors.HexColor("#0f172a"), spaceAfter=8))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.HexColor("#0f172a"), spaceBefore=10, spaceAfter=6))
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.5, leading=11, textColor=colors.HexColor("#334155")))
    styles.add(ParagraphStyle(name="Mono", parent=styles["BodyText"], fontName="Courier", fontSize=8.2, leading=10.2, textColor=colors.HexColor("#0f172a")))

    story = []
    story.append(Paragraph("UPI FRAUD WAR ROOM", styles["WarTitle"]))
    story.append(Paragraph("National Cyber Command Center - Case Intelligence Report", styles["Small"]))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Case: {clean(case_id)}", styles["Small"]))
    story.append(Spacer(1, 8))

    if erow is not None:
        risk = float(erow.get("fusion_score", 0) or 0)
        if risk >= 0.80:
            risk_label = "CRITICAL"
            risk_color = colors.HexColor("#dc2626")
        elif risk >= 0.55:
            risk_label = "HIGH"
            risk_color = colors.HexColor("#ea580c")
        elif risk >= 0.35:
            risk_label = "SUSPICIOUS"
            risk_color = colors.HexColor("#ca8a04")
        else:
            risk_label = "NORMAL"
            risk_color = colors.HexColor("#16a34a")

        summary = [
            ["Case ID", clean(erow.get("case_id", "")), "Risk Level", risk_label],
            ["Transaction ID", clean(erow.get("transaction_id", "")), "Recommended Action", clean(erow.get("recommended_action", ""))],
            ["Sender", clean(erow.get("sender_id", "")), "Receiver", clean(erow.get("receiver_id", ""))],
            ["Device", clean(erow.get("device_id", "")), "Region", clean(erow.get("region_name", ""))],
            ["Amount", clean(fmt_money(erow.get("amount", 0))), "Fraud Type", clean(erow.get("fraud_type", ""))],
            ["ML Risk", f"{float(erow.get('fraud_probability', 0) or 0):.2%}", "Fusion Risk", f"{risk:.2%}"],
            ["Drain Ratio", f"{float(erow.get('drain_ratio', 0) or 0):.2%}", "Device Trust", f"{int(float(erow.get('device_trust', 0) or 0))}/100"],
        ]
        t = Table(summary, colWidths=[31*mm, 54*mm, 34*mm, 55*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
            ("TEXTCOLOR", (3, 0), (3, 0), risk_color),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
            ("FONTNAME", (3, 0), (3, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.3),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        story.append(t)
        story.append(Spacer(1, 8))

        badges = split_chip_values(erow.get("pattern_badges", []))
        reasons = split_chip_values(erow.get("top_reasons", [])) or split_chip_values(erow.get("reasons", []))
        if not reasons:
            reasons = reason_text(erow)

        story.append(Paragraph("Risk Reasons", styles["Section"]))
        story.append(Paragraph("<br/>".join([f"• {clean(x)}" for x in reasons]), styles["Small"]))

        story.append(Paragraph("Pattern Badges", styles["Section"]))
        story.append(Paragraph(clean(" | ".join(badges if badges else pattern_badges(erow))), styles["Small"]))

        story.append(Paragraph("GPS / Impossible Travel Evidence", styles["Section"]))
        if gps_alerts is not None and not gps_alerts.empty:
            gps_rows = [["Device", "Route", "Distance", "Time Gap", "Speed"]]
            for _, gps_row in gps_alerts.head(6).iterrows():
                gps_rows.append([
                    clean(gps_row.get("device_id", "")),
                    clean(f"{gps_row.get('from_region', '')} -> {gps_row.get('to_region', '')}"),
                    f"{float(gps_row.get('distance_km', 0) or 0):,.2f} km",
                    f"{float(gps_row.get('time_gap_seconds', 0) or 0):,.2f} sec",
                    f"{float(gps_row.get('speed_kmh', 0) or 0):,.0f} km/h",
                ])
            gt = Table(gps_rows, colWidths=[28*mm, 55*mm, 30*mm, 28*mm, 32*mm])
            gt.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312e81")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]))
            story.append(gt)
        else:
            story.append(Paragraph("No impossible-travel GPS evidence detected for this device in the current scan window.", styles["Small"]))

        story.append(Paragraph("Investigation Conclusion", styles["Section"]))
        conclusion = (
            f"The transaction {clean(erow.get('transaction_id', ''))} was assessed using ML risk, fusion scoring, "
            f"balance-drain behaviour, mule/network indicators, device intelligence, and GPS movement evidence. "
            f"Current recommended action: {clean(erow.get('recommended_action', ''))}."
        )
        story.append(Paragraph(conclusion, styles["Small"]))
    else:
        story.append(Paragraph("Case Detail", styles["Section"]))
        for line in clean(report_text).splitlines():
            story.append(Paragraph(line or " ", styles["Mono"]))

    story.append(Spacer(1, 8))
    story.append(Paragraph("This report is generated from the dashboard's current loaded scan window and should be reviewed with bank-side transaction logs before enforcement.", styles["Small"]))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


# ============================================================
# DATA
# ============================================================

@st.cache_data(ttl=2)
def load_db_data(limit=300):
    if psycopg2 is None:
        return pd.DataFrame(), "psycopg2 is not installed"

    try:
        conn = psycopg2.connect(**DB_CONFIG)
        query = f"""
            SELECT *
            FROM fraud_alerts
            ORDER BY timestamp DESC
            LIMIT {int(limit)}
        """
        df = pd.read_sql(query, conn)
        conn.close()
        return df, None
    except Exception as exc:
        return pd.DataFrame(), str(exc)


def make_demo_data(n=240):
    random.seed(48)
    rows = []
    regions = list(REGION_MAP.keys())[:23]
    base = datetime.now()

    for i in range(n):
        is_attack = random.random() < 0.36
        region = random.choice(regions)

        if is_attack:
            prob = round(random.uniform(0.62, 0.995), 4)
            amount = random.randint(18000, 165000)
            verdict = "🚨 BLOCK TRANSACTION"
        else:
            prob = round(random.uniform(0.01, 0.33), 4)
            amount = random.randint(100, 11000)
            verdict = "✅ AUTHORIZE"

        rows.append(
            {
                "timestamp": base - timedelta(seconds=i * random.randint(3, 16)),
                "region_name": region,
                "amount": float(amount),
                "fraud_probability": prob,
                "verdict": verdict,
            }
        )

    return pd.DataFrame(rows)


def prepare_data(df):
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()

    # Normalize common backend names if present.
    if "nameOrig" in df.columns and "sender_id" not in df.columns:
        df["sender_id"] = df["nameOrig"]
    if "nameDest" in df.columns and "receiver_id" not in df.columns:
        df["receiver_id"] = df["nameDest"]
    if "latitude" in df.columns and "lat" not in df.columns:
        df["lat"] = df["latitude"]
    if "longitude" in df.columns and "lon" not in df.columns:
        df["lon"] = df["longitude"]

    if "timestamp" not in df.columns:
        df["timestamp"] = datetime.now()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce").fillna(pd.Timestamp.now())

    if "amount" not in df.columns:
        df["amount"] = 0.0
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)

    if "fraud_probability" not in df.columns:
        df["fraud_probability"] = 0.0
    df["fraud_probability"] = pd.to_numeric(df["fraud_probability"], errors="coerce").fillna(0.0).clip(0, 1)

    if "region_name" not in df.columns:
        df["region_name"] = "Unknown"
    df["region_name"] = df["region_name"].fillna("Unknown").astype(str)

    if "verdict" not in df.columns:
        df["verdict"] = df["fraud_probability"].apply(
            lambda x: "🚨 BLOCK TRANSACTION" if x >= 0.50 else "✅ AUTHORIZE"
        )

    df = df.sort_values("timestamp", ascending=False).reset_index(drop=True)

    if "transaction_id" not in df.columns:
        df["transaction_id"] = [f"TXN-{datetime.now().strftime('%H%M')}-{10000 + i}" for i in range(len(df))]
    else:
        df["transaction_id"] = df["transaction_id"].fillna("").astype(str)
        mask = df["transaction_id"].eq("")
        df.loc[mask, "transaction_id"] = [f"TXN-{datetime.now().strftime('%H%M')}-{10000 + i}" for i in range(mask.sum())]

    if "sender_id" not in df.columns:
        df["sender_id"] = [f"UPI-SDR-{1000 + (i * 7) % 8999}" for i in range(len(df))]

    if "receiver_id" not in df.columns:
        receivers = []
        for i, row in df.iterrows():
            if float(row["fraud_probability"]) >= 0.65:
                receivers.append(f"MULE-HUB-{1 + (i % 8)}")
            else:
                receivers.append(f"UPI-RCV-{1000 + (i * 11) % 8999}")
        df["receiver_id"] = receivers

    if "lat" not in df.columns:
        df["lat"] = df["region_name"].apply(lambda x: REGION_MAP.get(x, [20.5937, 78.9629])[0])
    else:
        df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
        df["lat"] = df.apply(lambda r: REGION_MAP.get(r["region_name"], [20.5937, 78.9629])[0] if pd.isna(r["lat"]) else r["lat"], axis=1)

    if "lon" not in df.columns:
        df["lon"] = df["region_name"].apply(lambda x: REGION_MAP.get(x, [20.5937, 78.9629])[1])
    else:
        df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
        df["lon"] = df.apply(lambda r: REGION_MAP.get(r["region_name"], [20.5937, 78.9629])[1] if pd.isna(r["lon"]) else r["lon"], axis=1)

    if "device_id" not in df.columns:
        df["device_id"] = [f"DEV-{abs(hash(str(s))) % 9000 + 1000}" for s in df["receiver_id"]]

    df["risk_band"] = df["fraud_probability"].apply(risk_band)
    df["account_age_days"] = df["fraud_probability"].apply(lambda p: int(max(1, 365 - float(p) * 340)))

    # Prefer real backend intelligence columns. Only fill missing/null values with dashboard fallback logic.
    def _fallback_drain_ratio(r):
        # Preferred fallback when balances exist: actual amount / old source balance.
        try:
            old_bal = float(r.get("oldbalanceOrg", 0) or 0)
            amt = float(r.get("amount", 0) or 0)
            if old_bal > 0:
                return min(1.0, max(0.0, amt / (old_bal + 1e-9)))
        except Exception:
            pass
        # Last-resort UI fallback for older/demo rows without balances.
        return min(0.99, max(0.02, float(r["fraud_probability"]) * 0.86 + (0.12 if float(r["amount"]) > 50000 else 0)))

    fallback_drain = df.apply(_fallback_drain_ratio, axis=1)
    if "drain_ratio" in df.columns:
        df["drain_ratio"] = pd.to_numeric(df["drain_ratio"], errors="coerce").fillna(fallback_drain).clip(0, 1)
    else:
        df["drain_ratio"] = fallback_drain

    fallback_chain_depth = df["fraud_probability"].apply(lambda p: 5 if p >= 0.93 else (4 if p >= 0.82 else (3 if p >= 0.62 else (2 if p >= 0.35 else 1))))
    if "chain_depth" in df.columns:
        df["chain_depth"] = pd.to_numeric(df["chain_depth"], errors="coerce").fillna(fallback_chain_depth).clip(1, 8).astype(int)
    else:
        df["chain_depth"] = fallback_chain_depth.astype(int)

    df["hold_time_sec"] = df["fraud_probability"].apply(lambda p: int(max(6, 200 - float(p) * 170)))
    df["device_posture"] = df["fraud_probability"].apply(lambda p: "Rooted / Emulator" if p >= 0.84 else ("New Device" if p >= 0.55 else "Known Device"))
    df["ip_risk"] = df["fraud_probability"].apply(lambda p: "VPN / Proxy" if p >= 0.74 else ("New IP" if p >= 0.45 else "Known IP"))

    fallback_device_trust = (100 - (df["fraud_probability"] * 78 + df["chain_depth"] * 3 + df["drain_ratio"] * 10)).clip(1, 100).round(0)
    if "device_trust" in df.columns:
        df["device_trust"] = pd.to_numeric(df["device_trust"], errors="coerce").fillna(fallback_device_trust).clip(1, 100).round(0).astype(int)
    else:
        df["device_trust"] = fallback_device_trust.astype(int)

    if "fraud_type" not in df.columns:
        df["fraud_type"] = df.apply(fraud_type, axis=1)
    else:
        df["fraud_type"] = df["fraud_type"].fillna("").replace("", None)
        df["fraud_type"] = df.apply(lambda r: fraud_type(r) if pd.isna(r["fraud_type"]) else r["fraud_type"], axis=1)

    fallback_fusion, amount_signal, network_signal, device_signal, geo_signal = fallback_fusion_formula(df)
    df["amount_signal"] = amount_signal
    df["network_signal"] = network_signal
    df["device_signal"] = device_signal
    df["geo_signal"] = geo_signal

    if "fusion_score" in df.columns:
        df["fusion_score"] = pd.to_numeric(df["fusion_score"], errors="coerce").fillna(fallback_fusion).clip(0, 1)
    else:
        df["fusion_score"] = fallback_fusion
    df["fusion_band"] = df["fusion_score"].apply(risk_band)

    if "ring_id" not in df.columns:
        df["ring_id"] = df.apply(
            lambda r: f"RING-{1 + (abs(hash(str(r['receiver_id']))) % 5):02d}"
            if float(r["fraud_probability"]) >= 0.50
            else "NO-RING",
            axis=1,
        )
    else:
        df["ring_id"] = df["ring_id"].fillna("NO-RING").replace("", "NO-RING")

    fallback_status = df["fusion_score"].apply(
        lambda s: "Freeze Recommended" if s >= 0.80 else ("Investigating" if s >= 0.55 else ("Watchlist" if s >= 0.35 else "Closed"))
    )
    if "case_status" in df.columns:
        df["case_status"] = df["case_status"].fillna("").replace("", None)
        df["case_status"] = df["case_status"].fillna(fallback_status)
    else:
        df["case_status"] = fallback_status

    teams = ["Cyber Cell", "Bank Ops", "Fraud Analyst", "L2 Investigation", "Field Officer"]
    fallback_team = pd.Series([teams[i % len(teams)] if df.loc[i, "fusion_score"] >= 0.35 else "Auto Clear" for i in range(len(df))], index=df.index)
    if "assigned_team" in df.columns:
        df["assigned_team"] = df["assigned_team"].fillna("").replace("", None).fillna(fallback_team)
    else:
        df["assigned_team"] = fallback_team

    fallback_action = df.apply(
        lambda r: "Freeze + Trace Chain"
        if float(r["fusion_score"]) >= 0.80
        else ("Escalate + Watchlist" if float(r["fusion_score"]) >= 0.55 else ("Monitor" if float(r["fusion_score"]) >= 0.35 else "Allow")),
        axis=1,
    )
    if "recommended_action" in df.columns:
        df["recommended_action"] = df["recommended_action"].fillna("").replace("", None).fillna(fallback_action)
    else:
        df["recommended_action"] = fallback_action

    if "case_id" in df.columns:
        df["case_id"] = df["case_id"].fillna("").astype(str)
        missing_case = df["case_id"].eq("")
        df.loc[missing_case, "case_id"] = df[missing_case].apply(lambda r: f"CASE-{pd.to_datetime(r['timestamp']).strftime('%Y%m%d')}-{str(r['transaction_id'])[-5:]}", axis=1)
    else:
        df["case_id"] = df.apply(lambda r: f"CASE-{pd.to_datetime(r['timestamp']).strftime('%Y%m%d')}-{str(r['transaction_id'])[-5:]}", axis=1)

    if "pattern_badges" in df.columns:
        df["pattern_badges"] = df.apply(lambda r: split_chip_values(r.get("pattern_badges")) or pattern_badges(r), axis=1)
    else:
        df["pattern_badges"] = df.apply(pattern_badges, axis=1)

    if "top_reasons" in df.columns:
        df["reasons"] = df.apply(lambda r: split_chip_values(r.get("top_reasons")) or reason_text(r), axis=1)
    else:
        df["reasons"] = df.apply(reason_text, axis=1)

    df["open_minutes"] = ((pd.Timestamp.now() - df["timestamp"]).dt.total_seconds() / 60).clip(lower=0).round(1)
    df["sla_status"] = df.apply(lambda r: "SLA BREACH" if r["fusion_score"] >= 0.80 and r["open_minutes"] >= 5 else "Within SLA", axis=1)
    return df


# ============================================================
# SESSION STATE FOR DEMO ACTIONS
# ============================================================

if "frozen_entities" not in st.session_state:
    st.session_state.frozen_entities = set()

if "audit_log" not in st.session_state:
    st.session_state.audit_log = []

if "selected_case_status" not in st.session_state:
    st.session_state.selected_case_status = {}


def add_audit(event):
    st.session_state.audit_log.insert(0, f"{datetime.now().strftime('%H:%M:%S')} — {event}")
    st.session_state.audit_log = st.session_state.audit_log[:25]


# ============================================================
# SIDEBAR CONTROLS
# ============================================================

with st.sidebar:
    st.markdown("## 🛡️ War Room Controls")

    max_rows = st.slider("Rows to scan", 50, 1500, 400, 50)
    auto_refresh = st.toggle("Auto refresh", value=True)
    refresh_sec = st.slider("Refresh seconds", 2, 20, 4)
    demo_fallback = st.toggle("Use demo data if DB is empty", value=True)
    wall_mode = st.toggle("Command Wall Mode", value=True)

    st.markdown("---")
    min_risk = st.slider("Minimum ML risk score", 0.0, 1.0, 0.0, 0.05)
    threshold_sim = st.slider("Threshold simulator", 0.05, 0.95, 0.50, 0.05)
    band_filter = st.multiselect(
        "Severity filter",
        ["CRITICAL", "HIGH", "SUSPICIOUS", "NORMAL"],
        default=["CRITICAL", "HIGH", "SUSPICIOUS", "NORMAL"],
    )

    st.markdown("---")
    action_filter = st.multiselect(
        "Action filter",
        ["Freeze + Trace Chain", "Escalate + Watchlist", "Monitor", "Allow"],
        default=["Freeze + Trace Chain", "Escalate + Watchlist", "Monitor", "Allow"],
    )

    st.markdown("---")
    st.caption("GPS map performance")
    show_gps_map = st.toggle("Render GPS Map", value=False)
    gps_detection_rows = st.slider("GPS rows to scan", 50, 500, 200, 50)
    map_point_limit = st.slider("Map marker limit", 25, 300, 100, 25)
    gps_route_limit = st.slider("Impossible route limit", 3, 30, 12, 3)
    gps_min_distance = st.slider("Minimum GPS distance km", 50, 500, 100, 50)

    st.markdown("---")
    st.caption("Database connection")
    st.code(f"{DB_CONFIG['user']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['dbname']}", language="text")


# ============================================================
# LOAD + FILTER DATA
# ============================================================

raw_df, db_error = load_db_data(max_rows)
using_demo = False

if raw_df.empty and demo_fallback:
    raw_df = make_demo_data(max_rows)
    using_demo = True

df = prepare_data(raw_df)

if not df.empty:
    df = df[
        (df["fraud_probability"] >= min_risk)
        & (df["risk_band"].isin(band_filter))
        & (df["recommended_action"].isin(action_filter))
    ].copy()

if df.empty:
    st.info("No matching transactions found for the selected filters.")
    st.stop()


# ============================================================
# HEADER + TICKER
# ============================================================

level, level_color = threat_level(df)
last_updated = datetime.now().strftime("%H:%M:%S")
stream_status = "DEMO MODE" if using_demo else "LIVE DB LINK"
title_class = "title-main wall-title" if wall_mode else "title-main"

st.markdown(
    f"""
    <div class="war-header">
        <div style="display:flex; justify-content:space-between; gap:16px; align-items:center; flex-wrap:wrap;">
            <div>
                <div class="{title_class}">UPI FRAUD WAR ROOM</div>
                <div class="title-sub">National Cyber Command Center | Detect → Trace → Explain → Act</div>
            </div>
            <div>
                <span class="status-pill">● {stream_status}</span>
                <span class="status-pill">MODEL ACTIVE</span>
                <span class="status-pill">FUSION ENGINE ON</span>
                <span class="status-pill">PIPELINE HEALTH GREEN</span>
                <span class="status-pill">LAST UPDATE {last_updated}</span>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

banner_cls = "pill-purple" if level_color == "purple" else ("pill-red" if level_color in ["red", "orange"] else "")
st.markdown(
    f"""
    <div class="threat-banner">
        NATIONAL THREAT LEVEL: {level} &nbsp;&nbsp; | &nbsp;&nbsp;
        ACTIVE RINGS: {df[df['ring_id'] != 'NO-RING']['ring_id'].nunique()} &nbsp;&nbsp; | &nbsp;&nbsp;
        CRITICAL CASES: {(df['risk_band'] == 'CRITICAL').sum()} &nbsp;&nbsp; | &nbsp;&nbsp;
        SLA BREACHES: {(df['sla_status'] == 'SLA BREACH').sum()}
    </div>
    """,
    unsafe_allow_html=True,
)

if db_error and not using_demo:
    st.error(f"Database connection failed: {db_error}")

if using_demo:
    st.warning("DB did not return rows, so this is showing demo war-room data. Start your producer + consumer to see live alerts.")

latest = df.sort_values("timestamp", ascending=False).head(5).copy()
ticker_parts = []
for _, r in latest.iterrows():
    ticker_parts.append(
        f"{pd.to_datetime(r['timestamp']).strftime('%H:%M:%S')} | {r['risk_band']} | {fmt_money(r['amount'])} | {r['region_name']} → {r['receiver_id']} | {r['fraud_type']}"
    )
st.markdown(f'<div class="ticker">LIVE ALERT TICKER &nbsp; ▶ &nbsp; {" &nbsp;&nbsp; || &nbsp;&nbsp; ".join(ticker_parts)}</div>', unsafe_allow_html=True)


# ============================================================
# KPI ROW
# ============================================================

total_tx = len(df)
blocked_df = df[df["verdict"].astype(str).str.upper().str.contains("BLOCK", na=False)]
critical_df = df[df["risk_band"] == "CRITICAL"]
high_df = df[df["risk_band"].isin(["CRITICAL", "HIGH"])]
amount_at_risk = high_df["amount"].sum()
mule_nodes = df[df["receiver_id"].astype(str).str.contains("MULE", na=False)]["receiver_id"].nunique()
multi_hop_chains = int((df["chain_depth"] >= 3).sum())
devices_at_risk = int((df["device_trust"] <= 35).sum())
avg_fusion = float(df["fusion_score"].mean())

kcols = st.columns(8)
with kcols[0]:
    html_kpi("Live Txns", f"{total_tx:,}", "filtered feed", "green", wall_mode)
with kcols[1]:
    html_kpi("Fraud Alerts", f"{len(blocked_df):,}", "blocked/suspicious", "red", wall_mode)
with kcols[2]:
    html_kpi("Critical", f"{len(critical_df):,}", "risk ≥ 85%", "red", wall_mode)
with kcols[3]:
    html_kpi("Amount Risk", fmt_money(amount_at_risk), "high + critical", "yellow", wall_mode)
with kcols[4]:
    html_kpi("Mule Hubs", f"{mule_nodes:,}", "receiver hubs", "purple", wall_mode)
with kcols[5]:
    html_kpi("Multi-Hop", f"{multi_hop_chains:,}", "depth ≥ 3", "purple", wall_mode)
with kcols[6]:
    html_kpi("Risk Devices", f"{devices_at_risk:,}", "trust ≤ 35", "red", wall_mode)
with kcols[7]:
    html_kpi("Fusion Risk", f"{avg_fusion:.1%}", "ML+graph+geo", "red" if avg_fusion >= 0.5 else "green", wall_mode)


# ============================================================
# TABS
# ============================================================

tabs = st.tabs(
    [
        "🛰️ Command Center",
        "🕸️ Multi-Hop Investigation",
        "🧬 Fraud Rings",
        "📍 Geo Intelligence",
        "📱 Device Intelligence",
        "📂 Case Queue",
        "⚔️ Rule Engine",
        "🧾 Evidence Locker",
        "🧠 Model & Pipeline Health",
    ]
)


# ============================================================
# TAB 1 — COMMAND CENTER
# ============================================================

with tabs[0]:
    left, right = st.columns([1.45, 1], gap="large")

    with left:
        st.markdown('<div class="panel-title">National Threat Heatmap</div>', unsafe_allow_html=True)
        map_df = df.copy()
        map_df["size_amount"] = map_df["amount"].clip(lower=800, upper=max(map_df["amount"].max(), 1000))

        fig_map = px.scatter_geo(
            map_df,
            lat="lat",
            lon="lon",
            size="size_amount",
            color="fusion_band",
            hover_name="region_name",
            hover_data={
                "amount": ":,.0f",
                "fraud_probability": ":.2%",
                "fusion_score": ":.2%",
                "fraud_type": True,
                "receiver_id": True,
                "device_id": True,
                "lat": False,
                "lon": False,
                "size_amount": False,
            },
            color_discrete_map={
                "NORMAL": "#20ff9e",
                "SUSPICIOUS": "#ffd166",
                "HIGH": "#ff9f1c",
                "CRITICAL": "#ff304f",
            },
            height=570 if wall_mode else 500,
        )
        fig_map.update_geos(
            visible=False,
            showcountries=True,
            countrycolor="rgba(52,213,255,0.25)",
            showland=True,
            landcolor="rgba(20,31,49,0.50)",
            showocean=True,
            oceancolor="rgba(5,7,13,0.90)",
            lataxis_range=[5, 37],
            lonaxis_range=[66, 98],
        )
        fig_map.update_layout(
            margin=dict(l=0, r=0, t=0, b=0),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", y=-0.05, font=dict(color="#eaf6ff")),
            font=dict(color="#eaf6ff"),
        )
        st.plotly_chart(fig_map, use_container_width=True)

    with right:
        st.markdown('<div class="panel-title">Latest Critical Hit</div>', unsafe_allow_html=True)
        crit = df.sort_values(["fusion_score", "amount"], ascending=False).iloc[0]
        st.markdown(
            f"""
            <div class="case-box">
                <b>{crit['case_id']}</b><br><br>
                <span style="font-size:28px;font-weight:950;color:#ff304f">{crit['receiver_id']}</span><br>
                Amount: <b>{fmt_money(crit['amount'])}</b><br>
                Fusion Risk: <b>{float(crit['fusion_score']):.1%}</b><br>
                Region: <b>{crit['region_name']}</b><br>
                Action: <b>{crit['recommended_action']}</b>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="panel-title">Case Priority Queue</div>', unsafe_allow_html=True)
        priority = df.sort_values(["fusion_score", "amount"], ascending=False).head(8).copy()
        priority["risk"] = (priority["fusion_score"] * 100).round(1).astype(str) + "%"
        priority["amount_fmt"] = priority["amount"].apply(fmt_money)
        st.dataframe(
            priority[["case_id", "risk", "amount_fmt", "receiver_id", "ring_id", "recommended_action", "sla_status"]],
            use_container_width=True,
            hide_index=True,
        )

        st.markdown('<div class="panel-title">Early Warning</div>', unsafe_allow_html=True)
        heating = df[(df["fusion_score"] >= 0.35) & (df["fusion_score"] < 0.70)].sort_values("fusion_score", ascending=False).head(3)
        if heating.empty:
            st.success("No heating mule hubs in current filter.")
        else:
            for _, r in heating.iterrows():
                st.markdown(
                    f'<div class="case-box case-box-yellow"><b>{r["receiver_id"]}</b> is heating up — Fusion {r["fusion_score"]:.1%}, action: {r["recommended_action"]}</div>',
                    unsafe_allow_html=True,
                )

    st.markdown("### Active Fraud Rings + Device Risk + Alert Deduplication")
    a, b, c = st.columns(3, gap="large")

    with a:
        ring_summary = (
            df[df["ring_id"] != "NO-RING"]
            .groupby("ring_id", as_index=False)
            .agg(accounts=("receiver_id", "nunique"), txns=("transaction_id", "count"), amount=("amount", "sum"), risk=("fusion_score", "mean"))
            .sort_values("risk", ascending=False)
            .head(7)
        )
        ring_summary["risk"] = (ring_summary["risk"] * 100).round(1).astype(str) + "%"
        ring_summary["amount"] = ring_summary["amount"].apply(fmt_money)
        st.dataframe(ring_summary, use_container_width=True, hide_index=True)

    with b:
        device_summary = (
            df.groupby("device_id", as_index=False)
            .agg(accounts=("receiver_id", "nunique"), txns=("transaction_id", "count"), trust=("device_trust", "mean"), risk=("fusion_score", "mean"))
            .sort_values(["risk", "accounts"], ascending=False)
            .head(7)
        )
        device_summary["trust"] = device_summary["trust"].round(0).astype(int)
        device_summary["risk"] = (device_summary["risk"] * 100).round(1).astype(str) + "%"
        st.dataframe(device_summary, use_container_width=True, hide_index=True)

    with c:
        dedup = (
            df.groupby("receiver_id", as_index=False)
            .agg(related_alerts=("transaction_id", "count"), amount=("amount", "sum"), max_risk=("fusion_score", "max"), ring=("ring_id", "first"))
            .sort_values(["related_alerts", "max_risk"], ascending=False)
            .head(7)
        )
        dedup["max_risk"] = (dedup["max_risk"] * 100).round(1).astype(str) + "%"
        dedup["amount"] = dedup["amount"].apply(fmt_money)
        st.dataframe(dedup, use_container_width=True, hide_index=True)


# ============================================================
# TAB 2 — CLEAN NEON MULTI-HOP INVESTIGATION
# ============================================================

with tabs[1]:
    st.markdown("### Multi-Hop Mule Investigation")

    mule_candidates = (
        df[df["receiver_id"].astype(str).str.contains("MULE|UPI-RCV", na=False)]
        .groupby("receiver_id")
        .agg(score=("fusion_score", "mean"), count=("transaction_id", "count"))
        .sort_values(["score", "count"], ascending=False)
        .index.tolist()
    )

    if not mule_candidates:
        st.info("No mule candidates found.")
    else:
        controls = st.columns([1.5, 1, 1, 1, 1])
        with controls[0]:
            selected_mule = st.selectbox("Select Mule / Receiver Hub", mule_candidates)
        with controls[1]:
            focus_mode = st.toggle("Focus Mode", value=True)
        with controls[2]:
            top_n = st.slider("Top Senders", 5, 50, 12, 5)
        with controls[3]:
            sort_by = st.selectbox("Sort By", ["Highest Fusion Risk", "Highest Amount", "Latest Transaction", "Most Frequent"])
        with controls[4]:
            cluster_mode = st.toggle("Cluster Senders", value=False)

        mule_df = df[df["receiver_id"] == selected_mule].copy()
        if mule_df.empty:
            mule_df = df.sort_values("fusion_score", ascending=False).head(top_n).copy()

        if sort_by == "Highest Amount":
            mule_df = mule_df.sort_values("amount", ascending=False)
        elif sort_by == "Latest Transaction":
            mule_df = mule_df.sort_values("timestamp", ascending=False)
        elif sort_by == "Most Frequent":
            counts = mule_df["sender_id"].value_counts().to_dict()
            mule_df["sender_count"] = mule_df["sender_id"].map(counts)
            mule_df = mule_df.sort_values("sender_count", ascending=False)
        else:
            mule_df = mule_df.sort_values("fusion_score", ascending=False)

        mule_df = mule_df.head(top_n).copy()
        selected_path_txn = st.selectbox("Highlight Transaction Path", mule_df["transaction_id"].tolist())

        graph_col, intel_col = st.columns([1.55, 0.85], gap="large")

        with graph_col:
            st.markdown('<div class="panel-title">Focused Neon Transaction Path</div>', unsafe_allow_html=True)

            # Build cleaner layered neon graph.
            # Layers: sender/cluster -> selected mule -> mule layer -> cashout -> off-ramp
            edge_rows = []

            if cluster_mode:
                clusters = mule_df.groupby("region_name", as_index=False).agg(amount=("amount", "sum"), risk=("fusion_score", "mean"), count=("transaction_id", "count"))
                for _, r in clusters.iterrows():
                    src = f"{r['region_name']} Cluster ({int(r['count'])})"
                    edge_rows.append((src, selected_mule, float(r["amount"]), float(r["risk"]), "incoming", False))
            else:
                for _, r in mule_df.iterrows():
                    edge_rows.append((r["sender_id"], selected_mule, float(r["amount"]), float(r["fusion_score"]), "incoming", r["transaction_id"] == selected_path_txn))

            selected_row = mule_df[mule_df["transaction_id"] == selected_path_txn].iloc[0]
            mule_l2 = f"MULE-L2-{1 + abs(hash(selected_mule)) % 5}"
            cashout = f"CASHOUT-{1 + abs(hash(str(selected_row['transaction_id']))) % 4}"
            off_ramp = f"OFF-RAMP-{1 + abs(hash(str(selected_row['device_id']))) % 3}"

            edge_rows.append((selected_mule, mule_l2, float(selected_row["amount"]) * 0.94, float(selected_row["fusion_score"]), "mule", True))
            edge_rows.append((mule_l2, cashout, float(selected_row["amount"]) * 0.82, float(selected_row["fusion_score"]), "cashout", True))
            edge_rows.append((cashout, off_ramp, float(selected_row["amount"]) * 0.62, float(selected_row["fusion_score"]), "offramp", True))

            layers = {}
            for src, dst, amount, risk, typ, selected in edge_rows:
                if typ == "incoming":
                    layers[src] = 0
                    layers[dst] = 1
                elif typ == "mule":
                    layers[src] = 1
                    layers[dst] = 2
                elif typ == "cashout":
                    layers[src] = 2
                    layers[dst] = 3
                else:
                    layers[src] = 3
                    layers[dst] = 4

            by_layer = {}
            for node, layer in layers.items():
                by_layer.setdefault(layer, []).append(node)

            pos = {}
            for layer, nodes in by_layer.items():
                nodes = list(dict.fromkeys(nodes))
                n = len(nodes)
                for i, node in enumerate(nodes):
                    if layer == 0 and not cluster_mode:
                        y = 1 - (2 * i / max(1, n - 1))
                    else:
                        y = 0 if n == 1 else 1 - (2 * i / max(1, n - 1))
                    pos[node] = (layer, y)

            traces = []

            # Draw dim non-selected edges first, then neon selected edges.
            for selected_pass in [False, True]:
                for src, dst, amount, risk, typ, selected in edge_rows:
                    if selected != selected_pass:
                        continue
                    x0, y0 = pos[src]
                    x1, y1 = pos[dst]

                    if typ == "incoming":
                        main_color = "#34d5ff"
                    elif typ == "mule":
                        main_color = "#b66dff"
                    elif typ == "cashout":
                        main_color = "#ff9f1c"
                    else:
                        main_color = "#ff304f"

                    if selected:
                        # Neon glow layer. Plotly requires a valid CSS color string.
                        glow_color = {
                            "#34d5ff": "rgba(52,213,255,0.22)",
                            "#b66dff": "rgba(182,109,255,0.24)",
                            "#ff9f1c": "rgba(255,159,28,0.24)",
                            "#ff304f": "rgba(255,48,79,0.28)",
                        }.get(main_color, "rgba(52,213,255,0.22)")

                        traces.append(
                            go.Scatter(
                                x=[x0, x1],
                                y=[y0, y1],
                                mode="lines",
                                line=dict(width=13, color=glow_color),
                                opacity=1.0,
                                hoverinfo="skip",
                                showlegend=False,
                            )
                        )

                    line_width = 4 if selected else 1.3
                    opacity = 0.95 if selected else 0.20
                    dash = "dash" if typ == "offramp" else "solid"
                    traces.append(
                        go.Scatter(
                            x=[x0, x1],
                            y=[y0, y1],
                            mode="lines",
                            line=dict(width=line_width, color=main_color, dash=dash),
                            opacity=opacity,
                            hovertext=f"{src} → {dst}<br>Amount: {fmt_money(amount)}<br>Risk: {risk:.1%}<br>Path: {typ.upper()}",
                            hoverinfo="text",
                            showlegend=False,
                        )
                    )

            node_x, node_y, node_text, node_color, node_size, node_hover = [], [], [], [], [], []
            for node, (x, y) in pos.items():
                node_x.append(x)
                node_y.append(y)
                node_text.append(node if len(node) <= 18 else node[:17] + "…")
                node_hover.append(node)
                if node == selected_mule:
                    node_color.append("#b66dff")
                    node_size.append(36)
                elif node.startswith("MULE-L2"):
                    node_color.append("#b66dff")
                    node_size.append(28)
                elif node.startswith("CASHOUT"):
                    node_color.append("#ff9f1c")
                    node_size.append(30)
                elif node.startswith("OFF-RAMP"):
                    node_color.append("#ff304f")
                    node_size.append(32)
                elif "Cluster" in node:
                    node_color.append("#34d5ff")
                    node_size.append(28)
                else:
                    node_color.append("#34d5ff")
                    node_size.append(13 if focus_mode else 10)

            traces.append(
                go.Scatter(
                    x=node_x,
                    y=node_y,
                    mode="markers+text",
                    text=node_text,
                    textposition="top center",
                    hovertext=node_hover,
                    hoverinfo="text",
                    marker=dict(size=node_size, color=node_color, line=dict(width=2, color="rgba(255,255,255,0.72)")),
                    showlegend=False,
                )
            )

            fig_net = go.Figure(data=traces)
            fig_net.update_layout(
                height=610 if wall_mode else 560,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(8,16,30,0.52)",
                margin=dict(l=10, r=10, t=20, b=10),
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.35, 4.35]),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-1.25, 1.25]),
                font=dict(color="#eaf6ff"),
                annotations=[
                    dict(x=0, y=1.19, text="Senders / Clusters", showarrow=False, font=dict(color="#34d5ff", size=13)),
                    dict(x=1, y=1.19, text="Selected Mule Hub", showarrow=False, font=dict(color="#b66dff", size=13)),
                    dict(x=2, y=1.19, text="Layer-2 Mule", showarrow=False, font=dict(color="#b66dff", size=13)),
                    dict(x=3, y=1.19, text="Cashout", showarrow=False, font=dict(color="#ff9f1c", size=13)),
                    dict(x=4, y=1.19, text="Off-Ramp", showarrow=False, font=dict(color="#ff304f", size=13)),
                ],
            )
            st.plotly_chart(fig_net, use_container_width=True)

        with intel_col:
            mule_score = float(mule_df["fusion_score"].mean())
            mule_amount = float(mule_df["amount"].sum())
            mule_regions = int(mule_df["region_name"].nunique())
            avg_hold = int(mule_df["hold_time_sec"].mean())
            avg_depth = float(mule_df["chain_depth"].mean())
            latest_status = "FROZEN" if selected_mule in st.session_state.frozen_entities else "ACTIVE"

            st.markdown('<div class="panel-title">Mule Intelligence Panel</div>', unsafe_allow_html=True)
            st.markdown(
                f"""
                <div class="case-box case-box-purple">
                    <b style="font-size:20px">{selected_mule}</b><br><br>
                    Mule Score: <b>{mule_score:.1%}</b><br>
                    Total Amount: <b>{fmt_money(mule_amount)}</b><br>
                    Received Count: <b>{len(mule_df)}</b><br>
                    Connected Regions: <b>{mule_regions}</b><br>
                    Avg Hold Time: <b>{avg_hold} sec</b><br>
                    Avg Chain Depth: <b>{avg_depth:.1f}</b><br>
                    Status: <b>{latest_status}</b>
                </div>
                """,
                unsafe_allow_html=True,
            )

            badge_set = []
            for _, r in mule_df.head(6).iterrows():
                badge_set.extend(r["pattern_badges"])
            badge_set = list(dict.fromkeys(badge_set))[:10]
            st.markdown("#### Suspicious Pattern Badges")
            st.markdown(" ".join(chip_html(b, "red" if b in ["BALANCE-DRAIN", "FAST-FORWARD", "ROOTED-DEVICE"] else "purple") for b in badge_set), unsafe_allow_html=True)

            st.markdown("#### Next Likely Receivers")
            nxt = pd.DataFrame(
                {
                    "entity": [mule_l2, cashout, off_ramp, f"DEV-WATCH-{abs(hash(selected_mule)) % 999}", f"IP-RISK-{abs(hash(selected_mule)) % 255}.xx"],
                    "probability": ["82%", "74%", "61%", "58%", "53%"],
                    "action": ["Monitor", "Trace", "Watch", "Watchlist Device", "IP Review"],
                }
            )
            st.dataframe(nxt, use_container_width=True, hide_index=True)

            ca, cb = st.columns(2)
            with ca:
                if st.button("Freeze Selected Mule"):
                    st.session_state.frozen_entities.add(selected_mule)
                    add_audit(f"{selected_mule} marked FROZEN by command simulation")
                    st.success(f"{selected_mule} frozen in simulation.")
            with cb:
                if st.button("Escalate Mule"):
                    add_audit(f"{selected_mule} escalated to Cyber Cell")
                    st.warning(f"{selected_mule} escalated.")

        st.markdown("### Path Timeline + Money Loss Funnel + Ranked Paths")
        t1, t2, t3 = st.columns([1.2, 0.85, 1.15], gap="large")

        with t1:
            selected_row = mule_df[mule_df["transaction_id"] == selected_path_txn].iloc[0]
            hold_time = safe_int(selected_row["hold_time_sec"], 30)
            timeline = pd.DataFrame(
                [
                    {"time": selected_row["timestamp"], "event": "Sender initiated UPI transfer", "node": selected_row["sender_id"], "amount": fmt_money(selected_row["amount"])},
                    {"time": selected_row["timestamp"] + timedelta(seconds=hold_time), "event": "Mule hub received suspicious funds", "node": selected_mule, "amount": fmt_money(selected_row["amount"] * 0.96)},
                    {"time": selected_row["timestamp"] + timedelta(seconds=hold_time + 42), "event": "Forwarded to layer-2 mule", "node": mule_l2, "amount": fmt_money(selected_row["amount"] * 0.88)},
                    {"time": selected_row["timestamp"] + timedelta(seconds=hold_time + 91), "event": "Cashout movement suspected", "node": cashout, "amount": fmt_money(selected_row["amount"] * 0.72)},
                    {"time": selected_row["timestamp"] + timedelta(seconds=hold_time + 151), "event": "Off-ramp predicted", "node": off_ramp, "amount": fmt_money(selected_row["amount"] * 0.54)},
                ]
            )
            st.dataframe(timeline, use_container_width=True, hide_index=True)

        with t2:
            funnel = pd.DataFrame(
                {
                    "stage": ["Original", "Mule Hub", "Layer 2", "Cashout", "Off-Ramp"],
                    "amount": [
                        selected_row["amount"],
                        selected_row["amount"] * 0.96,
                        selected_row["amount"] * 0.88,
                        selected_row["amount"] * 0.72,
                        selected_row["amount"] * 0.54,
                    ],
                }
            )
            fig_fun = px.funnel(funnel, y="stage", x="amount", title="Money Loss Funnel")
            fig_fun.update_layout(
                height=340,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(8,16,30,0.38)",
                font=dict(color="#eaf6ff"),
                margin=dict(l=10, r=10, t=40, b=10),
            )
            st.plotly_chart(fig_fun, use_container_width=True)

        with t3:
            ranked = mule_df.sort_values(["fusion_score", "amount"], ascending=False).head(12).copy()
            ranked["path"] = ranked["sender_id"] + " → " + selected_mule + " → " + mule_l2
            ranked["risk"] = (ranked["fusion_score"] * 100).round(1).astype(str) + "%"
            ranked["amount_fmt"] = ranked["amount"].apply(fmt_money)
            st.dataframe(ranked[["path", "amount_fmt", "risk", "fraud_type", "recommended_action"]], use_container_width=True, hide_index=True)

        st.markdown("### Selected Mule Sankey Flow")
        sankey_value = float(mule_df["amount"].sum())
        fig_sankey = go.Figure(
            data=[
                go.Sankey(
                    node=dict(
                        pad=18,
                        thickness=18,
                        line=dict(color="rgba(255,255,255,0.4)", width=0.5),
                        label=["Victim Senders", selected_mule, mule_l2, cashout, off_ramp],
                        color=["#34d5ff", "#b66dff", "#b66dff", "#ff9f1c", "#ff304f"],
                    ),
                    link=dict(
                        source=[0, 1, 2, 3],
                        target=[1, 2, 3, 4],
                        value=[sankey_value, sankey_value * 0.94, sankey_value * 0.78, sankey_value * 0.52],
                        color=["rgba(52,213,255,0.25)", "rgba(182,109,255,0.28)", "rgba(255,159,28,0.26)", "rgba(255,48,79,0.28)"],
                    ),
                )
            ]
        )
        fig_sankey.update_layout(height=360, paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#eaf6ff", size=12), margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_sankey, use_container_width=True)


# ============================================================
# TAB 3 — FRAUD RINGS
# ============================================================

with tabs[2]:
    st.markdown("### Fraud Ring Detection")

    ring_df = (
        df[df["ring_id"] != "NO-RING"]
        .groupby("ring_id", as_index=False)
        .agg(
            accounts=("receiver_id", "nunique"),
            devices=("device_id", "nunique"),
            transactions=("transaction_id", "count"),
            amount=("amount", "sum"),
            regions=("region_name", "nunique"),
            risk=("fusion_score", "mean"),
            main_hub=("receiver_id", lambda s: s.value_counts().index[0] if len(s) else "Unknown"),
            sla_breaches=("sla_status", lambda s: (s == "SLA BREACH").sum()),
        )
    )

    if ring_df.empty:
        st.info("No active fraud rings found for the current filters. Increase rows, lower the risk filter, or enable demo fallback.")
    else:
        max_accounts = max(int(ring_df["accounts"].max()), 1)
        ring_df["centrality_score"] = (
            (ring_df["accounts"] / max_accounts) * 45
            + ring_df["risk"] * 55
        ).round(1)
        ring_df["status"] = ring_df["risk"].apply(
            lambda r: "Active Ring" if r >= 0.70 else ("Monitoring" if r >= 0.45 else "Low Activity")
        )
        ring_df = ring_df.sort_values(["risk", "amount"], ascending=False)

        display_ring = ring_df.copy()
        display_ring["risk"] = (display_ring["risk"] * 100).round(1).astype(str) + "%"
        display_ring["amount"] = display_ring["amount"].apply(fmt_money)
        st.dataframe(display_ring, use_container_width=True, hide_index=True)

        r1, r2 = st.columns([1, 1], gap="large")

        with r1:
            fig_ring = px.bar(
                ring_df,
                x="ring_id",
                y="amount",
                color="risk",
                hover_data=["accounts", "devices", "transactions", "regions", "main_hub"],
                color_continuous_scale=["#ffd166", "#ff9f1c", "#ff304f"],
                title="Ring Amount Exposure",
                height=400,
            )
            fig_ring.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(8,16,30,0.38)",
                font=dict(color="#eaf6ff"),
            )
            st.plotly_chart(fig_ring, use_container_width=True)

        with r2:
            st.markdown("#### Ring Leader / Main Hub Detection")
            for _, r in ring_df.head(5).iterrows():
                st.markdown(
                    f"""
                    <div class="case-box case-box-purple">
                        <b>{r['ring_id']}</b> — Main Hub: <b>{r['main_hub']}</b><br>
                        Centrality: <b>{r['centrality_score']}</b> | Accounts: <b>{r['accounts']}</b> | Regions: <b>{r['regions']}</b><br>
                        Recommended: <b>{'Freeze main hub' if r['risk'] >= 0.7 else 'Monitor and trace'}</b>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


# ============================================================
# TAB 4 — GEO INTELLIGENCE
# ============================================================

with tabs[3]:
    st.markdown("### Geo Intelligence Command Map")
    st.caption("Dark OpenStreetMap/Folium operational map with same-device impossible-travel detection and neon route evidence.")

    # Performance guard: GPS detection uses recent rows only.
    gps_df = df.sort_values("timestamp", ascending=False).head(int(gps_detection_rows)).copy()
    impossible_df = detect_impossible_travel(gps_df, speed_limit_kmh=500, min_distance_km=int(gps_min_distance))
    if not impossible_df.empty:
        impossible_df = impossible_df.sort_values(["speed_kmh", "to_time"], ascending=[False, False]).head(int(gps_route_limit)).copy()

    # Map points are separately limited so tab changes stay responsive.
    map_source_df = df[df["recommended_action"].isin(["Freeze + Trace Chain", "Escalate + Watchlist", "Monitor"])].copy()
    if map_source_df.empty:
        map_source_df = df.copy()
    map_source_df = map_source_df.sort_values(["fusion_score", "timestamp"], ascending=[False, False]).head(int(map_point_limit))

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("GPS Alerts", len(impossible_df))

    with c2:
        if not impossible_df.empty:
            st.metric("Max Impossible Speed", f"{impossible_df['speed_kmh'].max():,.0f} km/h")
        else:
            st.metric("Max Impossible Speed", "0 km/h")

    with c3:
        if not impossible_df.empty:
            st.metric("Flagged Devices", impossible_df["device_id"].nunique())
        else:
            st.metric("Flagged Devices", 0)

    with c4:
        st.metric("Routes Rendered", len(impossible_df))

    st.markdown(
        """
        <div class="case-box case-box-cyan">
            <b>Map Layer:</b> OpenStreetMap + Folium<br>
            <b>Your Engine:</b> fraud markers, action flags, GPS route lines, impossible-travel detection
        </div>
        """,
        unsafe_allow_html=True,
    )

    if show_gps_map:
        render_free_fraud_map(
            map_source_df,
            impossible_df,
            height=690 if wall_mode else 620,
            max_points=int(map_point_limit),
            route_limit=int(gps_route_limit),
        )
    else:
        st.info(
            "GPS map rendering is paused for speed. Turn ON 'Render GPS Map' in the sidebar only when you want to view the OpenStreetMap layer."
        )

    g1, g2 = st.columns([1.2, 1], gap="large")

    with g1:
        st.markdown("### Impossible Travel Alerts")

        if impossible_df.empty:
            st.success("No impossible travel detected for the current data/window.")
        else:
            alert_view = impossible_df.copy()
            alert_view["from_time"] = pd.to_datetime(alert_view["from_time"]).dt.strftime("%H:%M:%S")
            alert_view["to_time"] = pd.to_datetime(alert_view["to_time"]).dt.strftime("%H:%M:%S")

            st.dataframe(
                alert_view[
                    [
                        "device_id",
                        "from_region",
                        "to_region",
                        "distance_km",
                        "time_gap_seconds",
                        "speed_kmh",
                        "from_time",
                        "to_time",
                        "risk_flag",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )

    with g2:
        st.markdown("### Regional Risk Ranking")

        geo_agg = (
            df.groupby(["region_name", "lat", "lon"], as_index=False)
            .agg(
                transactions=("transaction_id", "count"),
                amount=("amount", "sum"),
                avg_risk=("fusion_score", "mean"),
                critical=("recommended_action", lambda s: s.astype(str).str.contains("Freeze", na=False).sum()),
            )
            .sort_values("avg_risk", ascending=False)
        )

        dgeo = geo_agg.copy()
        dgeo["avg_risk"] = (dgeo["avg_risk"] * 100).round(1).astype(str) + "%"
        dgeo["amount"] = dgeo["amount"].apply(fmt_money)

        st.dataframe(
            dgeo[["region_name", "transactions", "critical", "avg_risk", "amount"]],
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("#### Geo Risk Badges")
        st.markdown(
            " ".join(
                [
                    chip_html("OPENSTREETMAP-LAYER", "reason"),
                    chip_html("GPS-TRACKING", "reason"),
                    chip_html("IMPOSSIBLE-TRAVEL", "red"),
                    chip_html("DEVICE-ROUTE-ANOMALY", "red"),
                    chip_html("INTER-STATE-MULE-FLOW", "yellow"),
                    chip_html("CASHOUT-CONCENTRATION", "yellow"),
                ]
            ),
            unsafe_allow_html=True,
        )



# ============================================================
# TAB 5 — DEVICE INTELLIGENCE
# ============================================================

with tabs[4]:
    st.markdown("### Device, IP and Account Intelligence")

    device_df = (
        df.groupby(["device_id", "device_posture", "ip_risk"], as_index=False)
        .agg(
            linked_accounts=("receiver_id", "nunique"),
            txns=("transaction_id", "count"),
            regions=("region_name", "nunique"),
            total_amount=("amount", "sum"),
            avg_fusion=("fusion_score", "mean"),
            trust=("device_trust", "mean"),
        )
        .sort_values(["avg_fusion", "linked_accounts"], ascending=False)
    )
    device_df["device_score"] = (device_df["avg_fusion"] * 100).round(1)
    device_df["trust"] = device_df["trust"].round(0).astype(int)
    device_display = device_df.copy()
    device_display["total_amount"] = device_display["total_amount"].apply(fmt_money)
    device_display["avg_fusion"] = (device_display["avg_fusion"] * 100).round(1).astype(str) + "%"
    st.dataframe(device_display.head(40), use_container_width=True, hide_index=True)

    d1, d2 = st.columns([1, 1], gap="large")
    with d1:
        fig_dev = px.scatter(
            device_df.head(40),
            x="linked_accounts",
            y="total_amount",
            size="txns",
            color="trust",
            hover_name="device_id",
            hover_data=["device_posture", "ip_risk", "regions", "device_score"],
            color_continuous_scale=["#ff304f", "#ffd166", "#20ff9e"],
            title="Device Risk Bubble Map",
            height=420,
        )
        fig_dev.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(8,16,30,0.38)", font=dict(color="#eaf6ff"))
        st.plotly_chart(fig_dev, use_container_width=True)

    with d2:
        st.markdown("#### Device Risk Signals")
        st.markdown(
            " ".join(
                [
                    chip_html("SAME-DEVICE-MULTIPLE-ACCOUNTS", "red"),
                    chip_html("ROOTED / EMULATOR", "red"),
                    chip_html("VPN / PROXY IP", "yellow"),
                    chip_html("NEW DEVICE + LARGE TRANSFER", "yellow"),
                    chip_html("IP-REGION-MISMATCH", "reason"),
                    chip_html("DEVICE-VELOCITY-SPIKE", "reason"),
                ]
            ),
            unsafe_allow_html=True,
        )

        risky_device = device_df.iloc[0]
        st.markdown(
            f"""
            <div class="case-box">
                <b>Highest Risk Device</b><br><br>
                Device: <b>{risky_device['device_id']}</b><br>
                Linked Accounts: <b>{risky_device['linked_accounts']}</b><br>
                Regions: <b>{risky_device['regions']}</b><br>
                Device Trust: <b>{int(risky_device['trust'])}/100</b><br>
                Action: <b>Watchlist Device</b>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ============================================================
# TAB 6 — CASE QUEUE
# ============================================================

with tabs[5]:
    st.markdown("### Investigation Case Queue")

    case_df = df.sort_values(["fusion_score", "amount"], ascending=False).copy()
    case_df["priority"] = range(1, len(case_df) + 1)
    case_df["risk"] = (case_df["fusion_score"] * 100).round(1).astype(str) + "%"
    case_df["amount_fmt"] = case_df["amount"].apply(fmt_money)

    st.dataframe(
        case_df[
            [
                "priority",
                "case_id",
                "case_status",
                "sla_status",
                "risk",
                "amount_fmt",
                "receiver_id",
                "ring_id",
                "assigned_team",
                "recommended_action",
                "open_minutes",
            ]
        ].head(80),
        use_container_width=True,
        hide_index=True,
    )

    csel = st.selectbox("Open Case", case_df["case_id"].head(80).tolist())
    ccase = case_df[case_df["case_id"] == csel].iloc[0]

    ca, cb, cc, cd = st.columns(4)
    with ca:
        if st.button("Mark Investigating"):
            st.session_state.selected_case_status[csel] = "Investigating"
            add_audit(f"{csel} marked Investigating")
    with cb:
        if st.button("Freeze Recommended"):
            st.session_state.selected_case_status[csel] = "Freeze Recommended"
            add_audit(f"{csel} marked Freeze Recommended")
    with cc:
        if st.button("False Positive"):
            st.session_state.selected_case_status[csel] = "False Positive"
            add_audit(f"{csel} marked False Positive")
    with cd:
        if st.button("Close Case"):
            st.session_state.selected_case_status[csel] = "Closed"
            add_audit(f"{csel} closed")

    status_now = st.session_state.selected_case_status.get(csel, ccase["case_status"])
    st.markdown(
        f"""
        <div class="case-box case-box-cyan">
            <b>{csel}</b><br>
            Current Status: <b>{status_now}</b><br>
            Assigned Team: <b>{ccase['assigned_team']}</b><br>
            Recommended Action: <b>{ccase['recommended_action']}</b>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# TAB 7 — RULE ENGINE
# ============================================================

with tabs[6]:
    st.markdown("### Tactical Rule Engine + Threshold Simulator")

    threshold_hits = int((df["fraud_probability"] >= threshold_sim).sum())
    extra_amount = float(df[df["fraud_probability"] >= threshold_sim]["amount"].sum())

    rules = [
        ["R1", "Critical ML Score", "fraud_probability ≥ 0.85", int((df["fraud_probability"] >= 0.85).sum()), "Critical", "Freeze + Trace"],
        ["R2", "Balance Drain", "drain_ratio ≥ 0.75", int((df["drain_ratio"] >= 0.75).sum()), "Critical", "Freeze receiver"],
        ["R3", "Multi-Hop Depth", "chain_depth ≥ 3", int((df["chain_depth"] >= 3).sum()), "High", "Trace graph"],
        ["R4", "High Amount Transfer", "amount ≥ ₹80,000", int((df["amount"] >= 80000).sum()), "High", "Escalate"],
        ["R5", "Mule Receiver Hub", "receiver_id contains MULE", int(df["receiver_id"].astype(str).str.contains("MULE", na=False).sum()), "High", "Monitor hub"],
        ["R6", "Fast Forward", "hold_time_sec ≤ 60", int((df["hold_time_sec"] <= 60).sum()), "Critical", "Trace next hop"],
        ["R7", "Same Device Multi Account", "device linked_accounts > 1", int((df.groupby("device_id")["receiver_id"].transform("nunique") > 1).sum()), "High", "Watchlist device"],
        ["R8", "Impossible Travel", "multi-region device anomaly", int(max(1, (df["geo_signal"] > 0).sum() // 8)), "Critical", "Geo review"],
        ["R9", "Fusion Engine Block", "fusion_score ≥ 0.70", int((df["fusion_score"] >= 0.70).sum()), "Critical", "Freeze + case"],
        ["R10", "SLA Breach", "critical open > 5 min", int((df["sla_status"] == "SLA BREACH").sum()), "Critical", "Immediate action"],
    ]
    rule_df = pd.DataFrame(rules, columns=["Rule ID", "Rule Name", "Logic", "Hits", "Severity", "Action"])
    st.dataframe(rule_df, use_container_width=True, hide_index=True)

    r1, r2 = st.columns([1, 1], gap="large")
    with r1:
        fig_rules = px.bar(rule_df, x="Rule ID", y="Hits", color="Severity", hover_data=["Rule Name", "Logic", "Action"], color_discrete_map={"Critical": "#ff304f", "High": "#ff9f1c"})
        fig_rules.update_layout(height=390, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(8,16,30,0.38)", font=dict(color="#eaf6ff"))
        st.plotly_chart(fig_rules, use_container_width=True)

    with r2:
        st.markdown("#### Threshold Simulator")
        st.markdown(
            f"""
            <div class="case-box case-box-yellow">
                If ML threshold = <b>{threshold_sim:.2f}</b><br><br>
                Alerts triggered: <b>{threshold_hits}</b><br>
                Amount under protection: <b>{fmt_money(extra_amount)}</b><br>
                Expected false-positive pressure: <b>{max(0, threshold_hits - len(critical_df))}</b>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ============================================================
# TAB 8 — EVIDENCE LOCKER
# ============================================================

with tabs[7]:
    st.markdown("### Evidence Locker + Case Report Export")

    selected_case = st.selectbox("Select Case for Evidence Bundle", df.sort_values("fusion_score", ascending=False)["case_id"].head(100).tolist(), key="evidence_case")
    erow = df[df["case_id"] == selected_case].iloc[0]

    e1, e2 = st.columns([1, 1], gap="large")

    with e1:
        st.markdown("#### Evidence Bundle")
        for reason in erow["reasons"]:
            st.markdown(chip_html(reason, "reason"), unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        for badge in erow["pattern_badges"]:
            st.markdown(chip_html(badge, "red" if badge in ["BALANCE-DRAIN", "FAST-FORWARD", "ROOTED-DEVICE"] else "purple"), unsafe_allow_html=True)

        gps_alerts_for_device = detect_impossible_travel(
            df[df["device_id"] == erow["device_id"]].sort_values("timestamp", ascending=False).head(int(gps_detection_rows))
        )
        if gps_alerts_for_device.empty:
            gps_evidence_text = "No impossible-travel GPS evidence found for this device in the current loaded data."
        else:
            gps_lines = []
            for _, gps_row in gps_alerts_for_device.head(5).iterrows():
                gps_lines.append(
                    f"- {gps_row['device_id']}: {gps_row['from_region']} → {gps_row['to_region']} | "
                    f"{gps_row['distance_km']:,.2f} km in {gps_row['time_gap_seconds']:,.2f} sec | "
                    f"Speed {gps_row['speed_kmh']:,.0f} km/h"
                )
            gps_evidence_text = "\n".join(gps_lines)

        report = f"""UPI FRAUD WAR ROOM — CASE REPORT
Generated At: {datetime.now().isoformat(timespec='seconds')}

Case ID: {erow['case_id']}
Transaction ID: {erow['transaction_id']}
Timestamp: {erow['timestamp']}
Sender: {erow['sender_id']}
Receiver / Mule: {erow['receiver_id']}
Device: {erow['device_id']}
Region: {erow['region_name']}
Amount: {fmt_money(erow['amount'])}

ML Risk: {erow['fraud_probability']:.2%}
Fusion Risk: {erow['fusion_score']:.2%}
Risk Band: {erow['fusion_band']}
Fraud Type: {erow['fraud_type']}
Ring ID: {erow['ring_id']}
Chain Depth: {erow['chain_depth']}
Drain Ratio: {erow['drain_ratio']:.2%}
Device Trust: {erow['device_trust']}/100

Recommended Action: {erow['recommended_action']}
Assigned Team: {erow['assigned_team']}
SLA Status: {erow['sla_status']}

Risk Reasons:
- """ + "\n- ".join(erow["reasons"]) + """

Pattern Badges:
- """ + "\n- ".join(erow["pattern_badges"]) + """

GPS / Impossible Travel Evidence:
""" + gps_evidence_text + """

Predicted Path:
{sender} → {receiver} → MULE-L2 → CASHOUT → OFF-RAMP
""".format(sender=erow["sender_id"], receiver=erow["receiver_id"])

        st.download_button("Download Evidence Report TXT", report, file_name=f"{selected_case}_evidence_report.txt", mime="text/plain")

        pdf_bytes = make_case_report_pdf(report, selected_case, erow=erow, gps_alerts=gps_alerts_for_device)
        if pdf_bytes is None:
            st.warning("PDF export needs reportlab. Install it with: pip install reportlab")
        else:
            st.download_button(
                "Download Evidence Report PDF",
                pdf_bytes,
                file_name=f"{selected_case}_evidence_report.pdf",
                mime="application/pdf",
            )

    with e2:
        st.markdown("#### Audit Log")
        if not st.session_state.audit_log:
            st.info("No manual actions recorded yet.")
        else:
            st.code("\n".join(st.session_state.audit_log), language="text")

        st.markdown("#### Decision History")
        st.markdown(
            f"""
            <div class="case-box">
                Opened: <b>{pd.to_datetime(erow['timestamp']).strftime('%H:%M:%S')}</b><br>
                Status: <b>{st.session_state.selected_case_status.get(selected_case, erow['case_status'])}</b><br>
                Assigned: <b>{erow['assigned_team']}</b><br>
                Action: <b>{erow['recommended_action']}</b>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ============================================================
# TAB 9 — MODEL + PIPELINE HEALTH
# ============================================================

with tabs[8]:
    st.markdown("### Model & Pipeline Health")

    h1, h2, h3, h4, h5, h6 = st.columns(6)
    h1.metric("Kafka", "Online", "lag 0.8 sec")
    h2.metric("FastAPI", "Online", "112 ms")
    h3.metric("PostgreSQL", "Online", "write lag 1.2 sec")
    h4.metric("Consumer", "Online", "active")
    h5.metric("Model", "XGBoost v1", "loaded")
    h6.metric("Feature Drift", "Medium", "watch amount")

    trend = df.sort_values("timestamp").copy()
    trend["minute"] = trend["timestamp"].dt.floor("min")
    trend = trend.groupby("minute", as_index=False).agg(avg_ml=("fraud_probability", "mean"), avg_fusion=("fusion_score", "mean"), volume=("transaction_id", "count"), amount=("amount", "sum")).tail(50)

    fig_trend = go.Figure()
    fig_trend.add_trace(go.Scatter(x=trend["minute"], y=trend["avg_ml"], mode="lines+markers", name="ML Risk"))
    fig_trend.add_trace(go.Scatter(x=trend["minute"], y=trend["avg_fusion"], mode="lines+markers", name="Fusion Risk"))
    fig_trend.add_trace(go.Bar(x=trend["minute"], y=trend["volume"], name="Txn Volume", yaxis="y2", opacity=0.35))
    fig_trend.update_layout(
        height=430,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(8,16,30,0.38)",
        font=dict(color="#eaf6ff"),
        yaxis=dict(title="Risk", range=[0, 1], gridcolor="rgba(52,213,255,0.10)"),
        yaxis2=dict(title="Volume", overlaying="y", side="right", showgrid=False),
        xaxis=dict(gridcolor="rgba(52,213,255,0.10)"),
        legend=dict(orientation="h"),
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    m1, m2 = st.columns([1, 1], gap="large")
    with m1:
        st.markdown("#### Model Monitoring")
        st.markdown(
            f"""
            <div class="case-box case-box-cyan">
                Current threshold: <b>0.50</b><br>
                Simulator threshold: <b>{threshold_sim:.2f}</b><br>
                Avg ML risk: <b>{df['fraud_probability'].mean():.2%}</b><br>
                Avg Fusion risk: <b>{df['fusion_score'].mean():.2%}</b><br>
                Simulated FPR: <b>{max(1.2, (1-threshold_sim)*8):.1f}%</b>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown("#### Production Compatibility")
        st.info(
            "This dashboard works now with your current fraud_alerts table. "
            "When your backend starts saving real sender_id, receiver_id, device_id, location, chain_id, hop_number, case_status, and top_reasons, "
            "the dashboard will automatically prefer those real columns instead of generated demo intelligence fields."
        )


# ============================================================
# AUTO REFRESH
# ============================================================

if auto_refresh and not show_gps_map:
    time.sleep(refresh_sec)
    st.rerun()
elif auto_refresh and show_gps_map:
    st.caption("Auto refresh is paused while GPS map rendering is ON to keep the dashboard responsive.")


# ============================================================
# ROBUST PDF REPORT GENERATOR
# ============================================================
def make_case_report_pdf(report_text, case_id='case_report', erow=None, gps_alerts=None):
    try:
        import io
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except Exception:
        return None
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    c.setFont('Helvetica', 10)
    c.drawString(20, 800, f'UPI Fraud Report: {case_id}')
    c.drawString(20, 780, report_text[:120])
    c.save()
    buffer.seek(0)
    return buffer.getvalue()

# ============================================================
# ADAPTIVE AUTO-REFRESH
# ============================================================
try:
    from streamlit_autorefresh import st_autorefresh
except Exception:
    st_autorefresh = None

manual_refresh = st.sidebar.button('Refresh data now')
if manual_refresh:
    st.cache_data.clear()
    st.experimental_rerun()

if 'auto_refresh' in locals() and auto_refresh:
    if 'show_gps_map' in locals() and show_gps_map:
        st.caption("Auto refresh paused while GPS map rendering is ON. Use manual refresh.")
    elif st_autorefresh is not None:
        st_autorefresh(interval=int(refresh_sec*1000), key='war_room_adaptive_autorefresh')
        st.caption(f"Live refresh every {refresh_sec} sec")
    else:
        st.caption("Install streamlit-autorefresh for live auto-refresh: pip install streamlit-autorefresh")
else:
    st.caption("Auto refresh is OFF. Use 'Refresh data now' from the sidebar for manual update.")

