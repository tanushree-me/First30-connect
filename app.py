import streamlit as st
import pandas as pd
import folium
from datetime import datetime
from streamlit_folium import st_folium
from backend.triage import calculate_priority, cluster_duplicates
from backend.mud_detection import detect_buried_victim

st.set_page_config(
    page_title="First30 Connect | Tactical GCS",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Tactical Dark-Mode CSS ---
st.markdown("""
<style>
    .stApp {
        background-color: #0b111a;
        color: #e2e8f0;
    }
    section[data-testid="stSidebar"] {
        background-color: #101722;
        border-right: 1px solid #1e293b;
    }
    /* Bright sidebar text */
    section[data-testid="stSidebar"] * {
        color: #e2e8f0 !important;
    }
    section[data-testid="stSidebar"] .stCaption,
    section[data-testid="stSidebar"] small {
        color: #94a3b8 !important;
    }
    /* Dark inputs inside sidebar (Active LoRa Breadcrumbs, etc.) */
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] div[data-baseweb="input"] {
        background-color: #1e293b !important;
        color: #f8fafc !important;
        border-color: #334155 !important;
    }
    section[data-testid="stSidebar"] button {
        background-color: #1e293b !important;
        color: #f8fafc !important;
        border-color: #334155 !important;
    }
    /* Bright labels for Incident Log multiselect filters */
    div[data-testid="stMultiSelect"] label p {
        color: #f1f5f9 !important;
        font-weight: 600 !important;
    }
    /* Dark tactical filter for OpenStreetMap (no API key needed) */
    iframe[title="streamlit_folium.st_folium"] {
        filter: invert(92%) hue-rotate(180deg) brightness(0.95) contrast(1.05);
        border-radius: 8px;
    }
    .tactical-card {
        background-color: #131c2b;
        border-left: 4px solid #ef4444;
        border-top: 1px solid #243044;
        border-right: 1px solid #243044;
        border-bottom: 1px solid #243044;
        padding: 12px 14px;
        border-radius: 6px;
        margin-bottom: 10px;
    }
    .tactical-card-yellow {
        border-left: 4px solid #eab308;
    }
    .telemetry-bar {
        background-color: #0f172a;
        border: 1px solid #1e293b;
        border-radius: 8px;
        padding: 12px 16px;
        font-family: monospace;
        font-size: 0.82rem;
        color: #94a3b8;
        margin-top: 10px;
    }
    .badge-ok { color: #22c55e; font-weight: 600; font-size: 0.8rem; }
    /* Dark buttons (DISPATCH / VOLUNTEER / RESOLVE / forms / tamper test / download) */
    .stButton > button,
    .stDownloadButton > button {
        width: 100%;
        border-radius: 5px;
        font-weight: 600;
        font-size: 0.75rem;
        letter-spacing: 0.02em;
        background-color: #1e293b !important;
        color: #f8fafc !important;
        border: 1px solid #334155 !important;
    }
    .stButton > button:hover,
    .stDownloadButton > button:hover {
        background-color: #334155 !important;
        border-color: #475569 !important;
    }
</style>
""", unsafe_allow_html=True)

# --- Default Demo State Helper ---
def init_demo_state():
    now = datetime.now().strftime("%H:%M:%S")
    st.session_state.alerts = [
        {"id": 1, "lat": 11.0168, "lon": 76.9558, "need": "Trapped", "description": "2 elderly trapped on roof", "landmark": "Near Gandhipuram Signal", "priority": "Critical (Red)", "status": "Open", "source": "RELAY-DRONE-01 Mesh", "score": 9.4},
        {"id": 2, "lat": 11.0169, "lon": 76.9559, "need": "Trapped", "description": "Same street - rising water", "landmark": "Near Gandhipuram Signal", "priority": "Critical (Red)", "status": "Open", "source": "Proxy Report", "score": 9.4},
        {"id": 3, "lat": 11.0220, "lon": 76.9610, "need": "Food & Water", "description": "Need 20 water bottles & 30 blankets", "landmark": "Cross Cut Road Junction", "priority": "Supplies (Yellow)", "status": "Open", "source": "LoRa Kiosk", "score": 5.2},
    ]
    st.session_state.offline_queue = []
    st.session_state.shelters = [
        {"name": "Saravanampatti Govt School", "lat": 11.0300, "lon": 76.9950, "beds": 45, "food_packs": 120, "blankets_surplus": 50},
        {"name": "Gandhipuram Community Hall", "lat": 11.0183, "lon": 76.9665, "beds": 18, "food_packs": 60, "blankets_surplus": 25},
    ]
    st.session_state.silent_zones = [
        {"name": "RS Puram East Lane 4 (0 Check-ins)", "lat": 11.0080, "lon": 76.9480},
        {"name": "Peelamedu Block 4 (0 Check-ins)", "lat": 11.0280, "lon": 77.0020},
    ]
    st.session_state.safe_checkins = []
    st.session_state.road_hazards = [
        {"location": "Avinashi Road Underpass (Water: 1.4m)", "type": "Flooded Road", "lat": 11.0145, "lon": 76.9700},
    ]
    st.session_state.telemetry_log = [
        f"[{now}] DTN-409 initialized | Ed25519 keyring loaded",
        f"[{now}] LoRa Mesh link active | Packet Loss: 0.04%",
    ]
    st.session_state.audit_log = [
        {"Packet ID": "DTN-407", "Source Node": "RELAY-DRONE-01", "Timestamp": now, "Signature Hash": "2eaa5e8d99...83aa8", "Status": "VERIFIED"},
        {"Packet ID": "DTN-408", "Source Node": "LoRa Kiosk #2", "Timestamp": now, "Signature Hash": "7f3c19ab42...1d04e", "Status": "VERIFIED"},
        {"Packet ID": "DTN-409", "Source Node": "Proxy Report", "Timestamp": now, "Signature Hash": "9a12e4bc08...6f91c", "Status": "VERIFIED"},
    ]
    st.session_state.active_volunteers = 14

if "alerts" not in st.session_state:
    init_demo_state()

def log_event(msg: str):
    ts = datetime.now().strftime("%H:%M:%S")
    st.session_state.telemetry_log.append(f"[{ts}] {msg}")
    st.session_state.telemetry_log = st.session_state.telemetry_log[-8:]

DRONE_PUBLIC_KEY = "2eaa5e8d9943e8f60e75455d59795a2fb9ff9ee98a9719c59bf01358cf283aa8"

# --- Sidebar: Tactical Telemetry & Fail-Safe Controls ---
st.sidebar.markdown("## First30 Connect")
st.sidebar.caption("Tactical Incident Command GCS v2.4 (Offline-First)")

mode = st.sidebar.radio("SELECT ROLE VIEW", [
    "Rescue Command Dashboard",
    "Citizen & Proxy SOS App",
    "Volunteer & Resource Providers",
    "Offline First-Aid Guide",
    "Mud-Buried Victim Pod (Phase 2)"
])

st.sidebar.divider()
st.sidebar.subheader("NETWORK & TELEMETRY")
network_online = st.sidebar.toggle("Cell Tower Network Online", value=True)
if not network_online:
    st.sidebar.error("BLACKOUT MODE: DTN Store-and-Forward / LoRa Mesh Active")
elif st.session_state.offline_queue:
    if st.sidebar.button(f"SYNC {len(st.session_state.offline_queue)} QUEUED ALERTS"):
        count = len(st.session_state.offline_queue)
        st.session_state.alerts.extend(st.session_state.offline_queue)
        st.session_state.offline_queue.clear()
        log_event(f"Relay queue flushed ({count} alerts synced, 0% loss)")
        st.sidebar.success("Synced via LoRa Relay Mesh!")

st.sidebar.divider()
st.sidebar.subheader("RELAY DRONE FAIL-SAFE")
drone_battery = st.sidebar.slider("Drone Battery (%)", 10, 100, 72)
gps_available = st.sidebar.toggle("GPS Signal Available", value=True)
breadcrumbs_active = st.sidebar.number_input("Active LoRa Breadcrumbs", 0, 5, 3)

if drone_battery <= 25:
    st.sidebar.error("BATTERY <= 25%: Auto-RTH for 60s hot-swap. Alerts cached in flash.")
if not gps_available:
    st.sidebar.warning("GPS LOST: Swapped to VIO Optical Flow + Offline (0,0) Map")

st.sidebar.caption("Node 1: -91dBm | Node 2: -84dBm | Node 3: -79dBm")
st.sidebar.caption(f"Ed25519 Verified: {DRONE_PUBLIC_KEY[:18]}...")
st.sidebar.caption("Mesh Packet Loss: *0.04%*")

st.sidebar.divider()
if st.sidebar.button("RESET DEMO DATA"):
    init_demo_state()
    st.sidebar.success("Demo state reset!")
    st.rerun()

# --- VIEW 1: TACTICAL RESCUE COMMAND DASHBOARD ---
if mode == "Rescue Command Dashboard":
    st.markdown("### TACTICAL RESCUE COMMAND DASHBOARD — COIMBATORE SECTOR")

    # --- Top-Bar System Status Strip ---
    sys_status = "ONLINE" if network_online else "BLACKOUT / DTN"
    nav_status = "GPS LOCK / VIO STANDBY" if gps_available else "VIO OPTICAL FLOW (NO GPS)"
    st.markdown(f"""
    <div style="background-color:#0f172a; border:1px solid #1e293b; border-left:4px solid {'#22c55e' if network_online else '#f87171'};
                border-radius:6px; padding:8px 14px; font-family:monospace; font-size:0.78rem; color:#cbd5e1; margin-bottom:12px;">
        <b>SYSTEM:</b> <span style="color:{'#4ade80' if network_online else '#f87171'};">{sys_status}</span> &nbsp;|&nbsp;
        <b>MESH:</b> LoRa-915MHz ({int(breadcrumbs_active)} NODES) &nbsp;|&nbsp;
        <b>CRYPTO:</b> <span style="color:#4ade80;">Ed25519 ACTIVE</span> &nbsp;|&nbsp;
        <b>NAV:</b> {nav_status} &nbsp;|&nbsp;
        <b>SECTOR:</b> COIMBATORE
    </div>
    """, unsafe_allow_html=True)

    df = pd.DataFrame(st.session_state.alerts)
    open_df = df[df["status"] != "Resolved"] if not df.empty else df
    clustered = cluster_duplicates(open_df)

    # Top KPIs
    sos_count = int((open_df["priority"] == "Critical (Red)").sum()) if not open_df.empty else 0
    sup_count = int((open_df["priority"] == "Supplies (Yellow)").sum()) if not open_df.empty else 0
    bed_count = sum(s["beds"] for s in st.session_state.shelters)
    vol_count = st.session_state.active_volunteers
    q_count = len(st.session_state.offline_queue)

    c1, c2, c3, c4, c5 = st.columns(5)
    for col, label, val, color in [
        (c1, "CRITICAL SOS", sos_count, "#f87171"),
        (c2, "SUPPLY REQ", sup_count, "#facc15"),
        (c3, "SHELTER BEDS", bed_count, "#38bdf8"),
        (c4, "VOLUNTEERS", vol_count, "#4ade80"),
        (c5, "DTN QUEUE", q_count, "#c084fc"),
    ]:
        col.markdown(f"""
        <div style="background-color:#131c2b; border:1px solid #243044; border-radius:8px; padding:12px 14px; margin-bottom:12px;">
            <div style="color:{color}; font-size:0.78rem; font-weight:700; letter-spacing:0.05em;">{label}</div>
            <div style="color:#ffffff; font-size:1.7rem; font-weight:700; line-height:1.2; margin-top:4px;">{val}</div>
        </div>
        """, unsafe_allow_html=True)

    col_map, col_list = st.columns([2.05, 1.15])
    with col_map:
        # --- Multi-Layer Tactical Map Toggles ---
        t1, t2, t3, t4 = st.columns(4)
        show_mesh = t1.checkbox("LoRa Mesh", value=True)
        show_silent = t2.checkbox("Silent Zones", value=True)
        show_hazards = t3.checkbox("Road Hazards", value=True)
        show_shelters = t4.checkbox("Shelters", value=True)

        m = folium.Map(location=[11.0200, 76.9680], zoom_start=12, tiles="OpenStreetMap")

        # --- Overlapping LoRa Mesh Coverage Polygons / Rings ---
        drone_pos = [11.0215, 76.9720]
        breadcrumb_nodes = [
            {"name": "LoRa Node 1 (Gandhipuram)", "pos": [11.0180, 76.9610], "rssi": "-91 dBm"},
            {"name": "LoRa Node 2 (Peelamedu)", "pos": [11.0255, 76.9880], "rssi": "-84 dBm"},
            {"name": "LoRa Node 3 (RS Puram)", "pos": [11.0110, 76.9520], "rssi": "-79 dBm"},
            {"name": "LoRa Node 4 (Saravanampatti)", "pos": [11.0310, 76.9850], "rssi": "-82 dBm"},
            {"name": "LoRa Node 5 (Race Course)", "pos": [11.0060, 76.9760], "rssi": "-88 dBm"},
        ]

        if show_mesh:
            folium.Circle(
                location=drone_pos,
                radius=950,
                color="#a855f7",
                weight=1.8,
                dash_array="6, 6",
                fill=True,
                fill_color="#a855f7",
                fill_opacity=0.07,
                popup="RELAY-DRONE-01 LoRa Mesh Range (~1.8 km)"
            ).add_to(m)

            for node in breadcrumb_nodes[:int(breadcrumbs_active)]:
                folium.Circle(
                    location=node["pos"],
                    radius=650,
                    color="#06b6d4",
                    weight=1.4,
                    dash_array="4, 6",
                    fill=True,
                    fill_color="#06b6d4",
                    fill_opacity=0.06,
                    popup=f"<b>{node['name']}</b><br>RSSI: {node['rssi']}<br>72+ hr backup"
                ).add_to(m)
                folium.PolyLine(
                    locations=[drone_pos, node["pos"]],
                    color="#38bdf8",
                    weight=1.5,
                    dash_array="5, 5",
                    opacity=0.7
                ).add_to(m)
                folium.CircleMarker(
                    location=node["pos"],
                    radius=5,
                    color="#06b6d4",
                    fill=True,
                    fill_color="#06b6d4",
                    fill_opacity=0.9,
                    popup=f"<b>{node['name']}</b><br>RSSI: {node['rssi']}"
                ).add_to(m)

        # Active Alerts
        for _, row in clustered.iterrows():
            is_red = "Red" in row["priority"]
            color = "red" if is_red else "orange"
            if is_red:
                folium.Circle(
                    location=[row["lat"], row["lon"]],
                    radius=300,
                    color="#ef4444",
                    weight=1.5,
                    fill=True,
                    fill_opacity=0.18
                ).add_to(m)
            popup = f"<b>{row['need']}</b> ({row['count']} alert(s))<br>{row['description']}<br>Status: {row['status']}"
            folium.Marker([row["lat"], row["lon"]], popup=popup, icon=folium.Icon(color=color)).add_to(m)

        # Open Shelters
        if show_shelters:
            for s in st.session_state.shelters:
                folium.Marker(
                    [s["lat"], s["lon"]],
                    popup=f"<b>Shelter:</b> {s['name']}<br>Beds: {s['beds']} | Food: {s['food_packs']} | Surplus: {s['blankets_surplus']}",
                    icon=folium.Icon(color="blue", icon="home")
                ).add_to(m)

        # Relay Drone
        folium.Marker(
            drone_pos,
            popup=f"<b>RELAY-DRONE-01</b><br>ALT: 120m | BAT: {drone_battery}%<br>Nav: {'GPS' if gps_available else 'VIO Optical Flow'}",
            icon=folium.Icon(color="purple", icon="plane")
        ).add_to(m)

        # Road Hazards
        if show_hazards:
            for h in st.session_state.road_hazards:
                folium.Marker(
                    [h["lat"], h["lon"]],
                    popup=f"<b>HAZARD:</b> {h['type']}<br>{h['location']}",
                    icon=folium.Icon(color="darkred", icon="warning-sign")
                ).add_to(m)

        # Silent Zones
        if show_silent:
            for z in st.session_state.silent_zones:
                folium.Circle(
                    location=[z["lat"], z["lon"]],
                    radius=320,
                    color="#f97316",
                    weight=2,
                    fill=True,
                    fill_opacity=0.14,
                    popup=f"<b>SILENT ZONE:</b> {z['name']}<br>Volunteer sweep recommended."
                ).add_to(m)

        st_folium(m, width=None, height=455, use_container_width=True)
        st.caption("🔴 Critical SOS (P1)  |  🟡 Supply Need (P2)  |  🔵 Shelter Node  |  🟣 Relay Drone  |  🩵 LoRa Breadcrumb  |  ⚠️ Road Hazard  |  🟠 Silent Sweep Area")

    with col_list:
        st.markdown("#### CLUSTERED PRIORITY QUEUE")
        if clustered.empty:
            st.success("All active incidents resolved.")
        for idx, row in clustered.sort_values("priority").iterrows():
            is_red = "Red" in row["priority"]
            card_cls = "tactical-card" if is_red else "tactical-card tactical-card-yellow"
            badge = "🔴" if is_red else "🟡"
            pid = f"P1-00{idx+1}" if is_red else f"P2-00{idx+1}"
            score = "9.4/10" if is_red else "5.2/10"

            st.markdown(f"""
            <div class="{card_cls}">
                <div style="font-weight:700; font-size:0.9rem;">{badge} {row['need'].upper()} — {row['count']} REPORT(S) [{pid}]</div>
                <div class="badge-ok">✓ Ed25519 Verified | RELAY-DRONE-01</div>
                <div style="font-size:0.78rem; color:#cbd5e1; margin-top:4px;">
                    Coords: {row['lat']:.4f}°N, {row['lon']:.4f}°E<br>
                    Details: {row['description']}<br>
                    Telemetry: Triage Score <b>{score}</b> | Status: <b>{row['status'].upper()}</b>
                </div>
            </div>
            """, unsafe_allow_html=True)

            b1, b2, b3 = st.columns(3)
            if b1.button("DISPATCH", key=f"disp_{idx}"):
                for a in st.session_state.alerts:
                    if round(a["lat"], 3) == row["zone_lat"] and round(a["lon"], 3) == row["zone_lon"] and a["need"] == row["need"]:
                        a["status"] = "Dispatched"
                log_event(f"Dispatched rescue unit to {row['need']} [{pid}]")
                st.rerun()
            if b2.button("VOLUNTEER", key=f"vol_{idx}"):
                for a in st.session_state.alerts:
                    if round(a["lat"], 3) == row["zone_lat"] and round(a["lon"], 3) == row["zone_lon"] and a["need"] == row["need"]:
                        a["status"] = "Assigned"
                if st.session_state.active_volunteers > 0:
                    st.session_state.active_volunteers -= 1
                log_event(f"Assigned volunteer to {row['need']} [{pid}]")
                st.rerun()
            if b3.button("RESOLVE", key=f"res_{idx}"):
                for a in st.session_state.alerts:
                    if round(a["lat"], 3) == row["zone_lat"] and round(a["lon"], 3) == row["zone_lon"] and a["need"] == row["need"]:
                        a["status"] = "Resolved"
                log_event(f"Incident {pid} ({row['need']}) marked RESOLVED")
                st.rerun()

    # --- LIVE SIGNAL & TELEMETRY CHARTS ---
    st.markdown("---")
    st.markdown("#### LIVE SIGNAL & TELEMETRY ANALYTICS")
    ch1, ch2, ch3 = st.columns(3)

    with ch1:
        st.caption("*LoRa Mesh RSSI Signal Strength (dBm)*")
        rssi_df = pd.DataFrame({
            "Time (m)": ["T-5", "T-4", "T-3", "T-2", "T-1", "Now"],
            "Node 1": [-94, -92, -93, -90, -92, -91],
            "Node 2": [-86, -85, -83, -85, -84, -84],
            "Node 3": [-81, -80, -78, -79, -80, -79],
        }).set_index("Time (m)")
        st.line_chart(rssi_df, height=190)

    with ch2:
        st.caption("*RELAY-DRONE-01 Battery Drain vs. 25% Auto-RTH*")
        bat_vals = [max(drone_battery - i * 8, 5) for i in range(7)]
        bat_df = pd.DataFrame({
            "Min Ahead": ["+0m", "+4m", "+8m", "+12m", "+16m", "+20m", "+24m"],
            "Battery %": bat_vals,
            "Auto-RTH (25%)": [25] * 7,
        }).set_index("Min Ahead")
        st.line_chart(bat_df, height=190, color=["#38bdf8", "#ef4444"])

    with ch3:
        st.caption("*DTN Store-and-Forward Packet Delivery*")
        delivered = len(st.session_state.alerts)
        queued = len(st.session_state.offline_queue)
        total = max(delivered + queued, 1)
        delivery_pct = int((delivered / total) * 100)
        st.progress(delivery_pct / 100, text=f"Delivered: {delivery_pct}% ({delivered}/{total} packets)")
        dtn_df = pd.DataFrame({
            "Packets": [delivered, queued]
        }, index=["Delivered", "Queued (DTN)"])
        st.bar_chart(dtn_df, height=145, color="#22c55e")

    # --- Security & Cryptographic Audit Panel ---
    st.markdown("---")
    st.markdown("#### SECURITY & CRYPTOGRAPHIC AUDIT PANEL (Ed25519)")
    sec_col1, sec_col2 = st.columns([2.6, 1.4])

    with sec_col2:
        st.caption("*Tamper-Test Demo*")
        if st.button("SIMULATE SPOOFED PACKET"):
            ts_spoof = datetime.now().strftime("%H:%M:%S")
            fake_id = f"ATK-{100 + len(st.session_state.audit_log)}"
            st.session_state.audit_log.insert(0, {
                "Packet ID": fake_id,
                "Source Node": "UNKNOWN (Spoofed)",
                "Timestamp": ts_spoof,
                "Signature Hash": "0000deadbf...INVALID",
                "Status": "UNVERIFIED — DROPPED",
            })
            log_event(f"SECURITY ALERT: {fake_id} invalid Ed25519 signature — DROPPED")
            st.error(f"Blocked {fake_id}: Invalid Ed25519 signature!")

    with sec_col1:
        audit_df = pd.DataFrame(st.session_state.audit_log)

        def highlight_status(val):
            if "VERIFIED" in str(val) and "UNVERIFIED" not in str(val):
                return "color: #22c55e; font-weight: 700;"
            return "color: #f87171; font-weight: 700;"

        st.dataframe(
            audit_df.style.map(highlight_status, subset=["Status"]),
            use_container_width=True,
            hide_index=True,
            height=180
        )

    # --- Structured Incident Log & One-Click CSV Export ---
    st.markdown("---")
    st.markdown("#### STRUCTURED INCIDENT LOG & SITUATION REPORT EXPORT")

    log_df = pd.DataFrame(st.session_state.alerts).copy()
    if not log_df.empty:
        if "score" not in log_df.columns:
            log_df["score"] = log_df["priority"].apply(lambda p: 9.4 if "Red" in str(p) else 5.2)
        else:
            log_df["score"] = log_df.apply(
                lambda r: r["score"] if pd.notna(r["score"]) else (9.4 if "Red" in str(r["priority"]) else 5.2),
                axis=1
            )

        f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.2, 1.4])
        sel_priority = f1.multiselect("Priority", sorted(log_df["priority"].unique()), default=list(sorted(log_df["priority"].unique())))
        sel_status = f2.multiselect("Status", sorted(log_df["status"].unique()), default=list(sorted(log_df["status"].unique())))
        sel_source = f3.multiselect("Source", sorted(log_df["source"].unique()), default=list(sorted(log_df["source"].unique())))

        filtered_log = log_df[
            log_df["priority"].isin(sel_priority)
            & log_df["status"].isin(sel_status)
            & log_df["source"].isin(sel_source)
        ].copy()

        display_cols = pd.DataFrame({
            "ID": filtered_log["id"],
            "Need": filtered_log["need"],
            "Priority": filtered_log["priority"],
            "Triage Score": filtered_log["score"].apply(lambda s: f"{float(s):.1f}/10"),
            "Coords": filtered_log.apply(lambda r: f"{r['lat']:.4f}°N, {r['lon']:.4f}°E", axis=1),
            "Source": filtered_log["source"],
            "Status": filtered_log["status"],
            "Details": filtered_log["description"],
        })

        with f4:
            st.write("")
            csv_data = display_cols.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="DOWNLOAD REPORT (.CSV)",
                data=csv_data,
                file_name=f"first30_connect_sitrep_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv",
                use_container_width=True,
            )

        st.dataframe(display_cols, use_container_width=True, hide_index=True, height=210)
    else:
        st.info("No incidents recorded yet.")

    # --- Real-Time Telemetry & Data Stream Footer ---
    ts_now = datetime.now().strftime("%H:%M:%S")
    nav_mode = "GPS Lock" if gps_available else "VIO Optical Flow"
    st.markdown(f"""
    <div class="telemetry-bar">
        <b>REAL-TIME TELEMETRY & DATA STREAM</b> &nbsp;|&nbsp;
        Timestamp: <b>{ts_now}</b> &nbsp;|&nbsp;
        Packet ID: <b>DTN-409</b> &nbsp;|&nbsp;
        Node: <b>DRONE-01 ({nav_mode})</b> &nbsp;|&nbsp;
        Signal: <b>-84dBm</b> &nbsp;|&nbsp;
        Payload: <b>128 bytes (Signed)</b><br>
        <span style="color:#64748b;">{' &nbsp;|&nbsp; '.join(st.session_state.telemetry_log[-3:])}</span>
    </div>
    """, unsafe_allow_html=True)

# --- VIEW 2: CITIZEN & PROXY SOS APP ---
elif mode == "Citizen & Proxy SOS App":
    st.markdown("### CITIZEN & PROXY SOS APP")

    with st.expander('✅ "I Am Safe" One-Tap Check-In (Clears Silent Zone Alerts)'):
        safe_area = st.text_input("Your Street / Area", placeholder="e.g., RS Puram East Lane 4")
        if st.button("Check In as Safe"):
            area_clean = safe_area.strip()
            if area_clean:
                st.session_state.safe_checkins.append(area_clean)
                before_count = len(st.session_state.silent_zones)
                st.session_state.silent_zones = [
                    z for z in st.session_state.silent_zones
                    if area_clean.lower() not in z["name"].lower()
                ]
                cleared = before_count - len(st.session_state.silent_zones)
                if cleared > 0:
                    log_event(f"Safe check-in cleared {cleared} Silent Zone(s) at {area_clean}")
                    st.success(f"Marked safe at *{area_clean}* — Silent Zone automatically cleared from the map!")
                else:
                    log_event(f"Safe check-in logged at {area_clean}")
                    st.success(f"Marked safe at *{area_clean}*!")

    voice_sample = st.selectbox("Optional: Tamil / English Voice-to-SOS Demo", [
        "-- Type manually below --",
        "எங்க வீட்டுல வயசானவங்க சிக்கியிருக்காங்க (Elderly trapped at home)",
        "குடிக்கத் தண்ணீர் மற்றும் உணவு தேவை (Need drinking water & food)",
        "மருத்துவ உதவி அவசரமாக தேவை (Urgent medical help needed)"
    ])

    with st.form("sos_form"):
        source = st.selectbox("Reporting Mode", ["Citizen App", "Proxy Report (For Neighbor)", "Offline LoRa Kiosk"])
        need = st.selectbox("What do you need?", ["Trapped", "Medical Emergency", "Food & Water", "Medicine", "Shelter Info"])
        default_desc = "" if voice_sample.startswith("--") else voice_sample
        desc = st.text_area("Short details (Tamil/English or voice-to-text summary)", value=default_desc)
        landmark = st.text_input("Manual Landmark Fallback", placeholder="e.g., Opposite Govt School Gate")
        c_lat, c_lon = st.columns(2)
        lat = c_lat.number_input("Latitude", value=11.0170, format="%.4f")
        lon = c_lon.number_input("Longitude", value=76.9560, format="%.4f")
        submitted = st.form_submit_button("SEND SOS ALERT")

        if submitted:
            priority = calculate_priority(need, desc)
            full_desc = f"{desc or 'Emergency assistance requested'}"
            if landmark:
                full_desc += f" [Landmark: {landmark}]"
            new_alert = {
                "id": len(st.session_state.alerts) + len(st.session_state.offline_queue) + 1,
                "lat": lat, "lon": lon, "need": need,
                "description": full_desc, "landmark": landmark,
                "priority": priority, "status": "Open", "source": source
            }
            if network_online:
                st.session_state.alerts.append(new_alert)
                log_event(f"Direct SOS received: {need} ({priority})")
                st.success(f"SOS sent directly! Priority: {priority}")
            else:
                st.session_state.offline_queue.append(new_alert)
                log_event(f"Blackout mode: queued offline SOS ({need})")
                st.warning("No cell network! Alert saved locally and queued for LoRa Relay sync.")

    st.divider()
    st.subheader("Live Request Status Tracker")
    for a in st.session_state.alerts:
        st.write(f"• *#{a['id']} {a['need']}* — {a['description']} → Status: *{a['status']}*")

# --- VIEW 3: VOLUNTEER & RESOURCE PROVIDERS ---
elif mode == "Volunteer & Resource Providers":
    st.markdown("### VOLUNTEERS & EMERGENCY RESOURCE PROVIDERS")

    surplus_shelter = max(st.session_state.shelters, key=lambda x: x["blankets_surplus"])
    st.info(
        f"*Smart Match Found:* {surplus_shelter['name']} has *{surplus_shelter['blankets_surplus']} surplus blankets* "
        f"and *{surplus_shelter['food_packs']} food packs* available."
    )

    with st.form("shelter_update"):
        shelter_names = [s["name"] for s in st.session_state.shelters]
        selected_name = st.selectbox("Select Shelter", shelter_names)
        u1, u2, u3 = st.columns(3)
        new_beds = u1.number_input("Open Beds", 0, 500, 30)
        new_food = u2.number_input("Food Packs", 0, 1000, 100)
        new_blankets = u3.number_input("Surplus Blankets", 0, 500, 40)
        if st.form_submit_button("Update Shelter Stock"):
            for s in st.session_state.shelters:
                if s["name"] == selected_name:
                    s["beds"], s["food_packs"], s["blankets_surplus"] = new_beds, new_food, new_blankets
            log_event(f"Shelter stock updated: {selected_name} ({new_beds} beds)")
            st.success(f"Updated live inventory for *{selected_name}*!")

    for s in st.session_state.shelters:
        st.write(f"🏠 *{s['name']}* — {s['beds']} beds | {s['food_packs']} food packs | {s['blankets_surplus']} surplus blankets")

    st.divider()
    st.subheader("Flag Flooded / Blocked Road")
    with st.form("hazard_form"):
        h_loc = st.text_input("Road / Area Name", placeholder="e.g., Trichy Road Bridge")
        h_type = st.selectbox("Hazard Type", ["Flooded Road", "Fallen Tree", "Bridge Blocked", "Power Line Down"])
        hc1, hc2 = st.columns(2)
        h_lat = hc1.number_input("Hazard Latitude", value=11.0120, format="%.4f")
        h_lon = hc2.number_input("Hazard Longitude", value=76.9680, format="%.4f")
        if st.form_submit_button("Flag Road Hazard"):
            if h_loc.strip():
                st.session_state.road_hazards.append({"location": h_loc.strip(), "type": h_type, "lat": h_lat, "lon": h_lon})
                log_event(f"Hazard flagged: {h_type} at {h_loc.strip()}")
                st.success(f"Road hazard flagged at *{h_loc.strip()}*!")

    st.divider()
    st.subheader("Claim Non-Critical Supply Requests")
    for a in st.session_state.alerts:
        if a["priority"] == "Supplies (Yellow)" and a["status"] == "Open":
            c1, c2 = st.columns([3, 1])
            c1.write(f"🟡 *{a['need']}*: {a['description']}")
            if c2.button("Claim", key=f"claim_{a['id']}"):
                a["status"] = "Claimed by Volunteer"
                log_event(f"Volunteer claimed supply request #{a['id']}")
                st.rerun()

# --- VIEW 4: OFFLINE FIRST-AID GUIDE ---
elif mode == "Offline First-Aid Guide":
    st.markdown("### OFFLINE FIRST-AID GUIDE (TAMIL & ENGLISH)")
    with st.expander("1. Drowning / Flood Rescue (வெள்ளத்தில் மூழ்கியவர்கள்)"):
        st.write("*English:* Pull the person to dry ground. Check breathing. If not breathing, begin chest compressions (100–120/min). Keep them warm.")
        st.write("*தமிழ்:* பாதுகாப்பான உலர்ந்த இடத்திற்கு கொண்டு செல்லவும். மூச்சு உள்ளதா என பார்க்கவும். இல்லையெனில் மார்பில் அழுத்தம் (CPR) கொடுக்கவும்.")
    with st.expander("2. Electric Shock (மின்சார ஷாக்)"):
        st.write("*English:* Do NOT touch the person directly while connected to power. Turn off the main switch first or use a dry wooden stick.")
        st.write("*தமிழ்:* மெயின் சுவிட்சை முதலில் அணைக்கவும். மின்சாரம் இருக்கும்போது நேரடியாகத் தொட வேண்டாம்; உலர்ந்த மரக்கட்டையை பயன்படுத்தவும்.")
    with st.expander("3. Snake Bite (பாம்புக்கடி)"):
        st.write("*English:* Keep the victim calm and still. Keep the bitten limb below heart level. Do NOT cut the wound or tie a tight tourniquet.")
        st.write("*தமிழ்:* பாதிக்கப்பட்டவரை பதற்றமின்றி அமைதியாக வைத்திருக்கவும். கடித்த இடத்தை வெட்டவோ இறுக்கமாகக் கட்டவோ வேண்டாம்.")
    with st.expander("4. Burns (தீக்காயம்)"):
        st.write("*English:* Cool the burn gently under clean, cool running water for 10–15 minutes. Cover loosely with a clean cloth. Do NOT apply ice, oil, or toothpaste.")
        st.write("*தமிழ்:* தீக்காயத்தை 10–15 நிமிடங்கள் சுத்தமான குளிர்ந்த நீரில் கழுவவும். சுத்தமான துணியால் லேசாக மூடவும். ஐஸ், எண்ணெய் அல்லது பேஸ்ட் தடவ வேண்டாம்.")

# --- VIEW 5: PHASE-2 MUD-BURIED VICTIM SENSING POD ---
elif mode == "Mud-Buried Victim Pod (Phase 2)":
    st.markdown("### 4-LAYER SENSING POD: BURIED / UNCONSCIOUS VICTIM DETECTION")
    st.caption("Phase-2 module on RELAY-DRONE-01 (Thermal + UWB Radar + CO₂/VOC + Passive RF).")

    c1, c2 = st.columns(2)
    with c1:
        thermal = st.slider("Thermal Delta vs. Mud (°C)", 0.0, 10.0, 3.2, 0.1)
        uwb = st.slider("UWB Micro-Radar Breathing (BPM)", 0, 45, 16)
    with c2:
        co2 = st.slider("CO₂ / VOC Breath Level (ppm)", 400, 2000, 950, 50)
        rf = st.slider("Passive RF Phone Signal (dBm)", -110, -40, -72)

    lat = st.number_input("Scan Latitude", value=11.0195, format="%.4f")
    lon = st.number_input("Scan Longitude", value=76.9585, format="%.4f")

    result = detect_buried_victim(thermal, uwb, co2, rf)

    st.divider()
    if result["confidence"] >= 60:
        st.error(f"🔴 {result['status']} — Confidence: *{result['confidence']}%*")
    elif result["confidence"] >= 35:
        st.warning(f"🟡 {result['status']} — Confidence: *{result['confidence']}%*")
    else:
        st.success(f"🟢 {result['status']} — Confidence: *{result['confidence']}%*")

    st.write("*Triggered Sensors:*", ", ".join(result["triggers"]) if result["triggers"] else "None")

    if result["confidence"] >= 35:
        if st.button("SEND BURIED-VICTIM SOS TO COMMAND DASHBOARD"):
            st.session_state.alerts.append({
                "id": len(st.session_state.alerts) + len(st.session_state.offline_queue) + 1,
                "lat": lat, "lon": lon, "need": "Trapped",
                "description": f"4-Layer Pod ({result['confidence']}%): {', '.join(result['triggers'])}",
                "landmark": "Relay Drone Scan Zone",
                "priority": "Critical (Red)", "status": "Open",
                "source": "RELAY-DRONE-01 Sensing Pod",
            })
            log_event(f"Buried victim detected ({result['confidence']}%) -> P1 SOS queued")
            st.success("Alert sent to Rescue Command Dashboard! Switch views to see the Red pin on the map.")