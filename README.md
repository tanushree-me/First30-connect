# First30 Connect

*KG HackForge — Problem Statement 8: The First 30 Minutes (Disaster Communication Gap)*  
KG College of Arts and Science, Coimbatore

TRUST-SWARM CommBridge is an offline-first tactical disaster communication dashboard and Citizen/Volunteer SOS platform built for floods, fires, and landslides. It connects four groups—affected people, volunteers, resource providers, and rescue teams—using a store-and-forward DTN queue, simulated LoRa mesh coverage, Ed25519 signature verification, and automated priority triage.

## Key Features
- *Tactical Rescue Command Dashboard:* Live dark-mode Folium map with toggleable layers (LoRa Mesh, Silent Zones, Road Hazards, Shelters), overlapping LoRa breadcrumb rings, and color-coded KPIs.
- *Automated Triage & Duplicate Clustering:* Groups nearby identical SOS alerts into a single prioritized incident card with DISPATCH UNIT, ASSIGN VOLUNTEER, and RESOLVE actions.
- *Blackout Mode & DTN Sync:* Toggle cell towers offline to queue SOS packets locally and flush them live when the relay link returns.
- *Security & Cryptographic Audit Panel:* Displays Ed25519 verification status (VERIFIED / UNVERIFIED — DROPPED) with a live SIMULATE SPOOFED PACKET tamper test.
- *Live Signal & Telemetry Analytics:* Real-time charts for LoRa RSSI (dBm), drone battery drain vs. 25% Auto-RTH, and DTN packet delivery.
- *Structured Incident Log & CSV Export:* Filter alerts by priority, status, and source, and download an offline situation report (.csv).
- *Role Views:* Citizen & Proxy SOS App (with Tamil/English demo phrases & "I Am Safe" check-in), Volunteer & Resource Providers (shelter stock + road hazards), Offline First-Aid Guide (Tamil & English), and Phase-2 Mud-Buried Victim Sensing Pod.

## Project Structure
```text
Hackathon-project/
├── .streamlit/config.toml   # Native dark theme
├── app.py                   # Main Streamlit application
├── backend/
│   ├── triage.py            # Priority scoring & duplicate clustering
│   └── mud_detection.py     # Phase-2 4-layer buried-victim detection
├── database/
│   ├── schema.sql           # Relational schema blueprint
│   └── sample_data.json     # Coimbatore seed data
├── docs/                    # Screenshots, diagrams & PPT PDF
├── tests/
│   └── test_triage.py       # Unit tests for triage & clustering
├── requirements.txt
└── README.md