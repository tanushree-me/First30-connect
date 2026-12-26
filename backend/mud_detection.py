# backend/mud_detection.py
# TRUST-SWARM 4-Layer Sensing Pod (Phase 2 Optional Module)

def detect_buried_victim(
    thermal_delta_c: float,
    uwb_breathing_bpm: int,
    co2_ppm: int,
    rf_signal_dbm: int
) -> dict:
    score = 0
    triggers = []

    if thermal_delta_c >= 2.0:
        score += 25
        triggers.append(f"Thermal (+{thermal_delta_c:.1f}°C)")

    if 6 <= uwb_breathing_bpm <= 35:
        score += 40
        triggers.append(f"UWB Breathing ({uwb_breathing_bpm} BPM)")

    if co2_ppm >= 700:
        score += 25
        triggers.append(f"CO₂/VOC ({co2_ppm} ppm)")

    if rf_signal_dbm >= -85:
        score += 10
        triggers.append(f"RF Phone ({rf_signal_dbm} dBm)")

    if score >= 60:
        status = "CRITICAL: Buried Victim Detected (Red)"
        priority = "Critical (Red)"
    elif score >= 35:
        status = "POSSIBLE: Needs Rescue Sweep (Yellow)"
        priority = "Supplies (Yellow)"
    else:
        status = "Clear / No Living Signature"
        priority = "Safe / Info (Green)"

    return {
        "status": status,
        "priority": priority,
        "confidence": score,
        "triggers": triggers,
    }