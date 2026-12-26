import pandas as pd
from backend.triage import calculate_priority, cluster_duplicates

def test_critical_priority():
    assert calculate_priority("Trapped", "2 elderly trapped on roof") == "Critical (Red)"
    assert calculate_priority("Medical Emergency", "Need insulin urgently") == "Critical (Red)"

def test_supply_priority():
    assert calculate_priority("Food & Water", "Need 20 water bottles") == "Supplies (Yellow)"

def test_duplicate_clustering():
    alerts = pd.DataFrame([
        {"id": 1, "lat": 11.0168, "lon": 76.9558, "need": "Trapped", "description": "A", "priority": "Critical (Red)", "status": "Open"},
        {"id": 2, "lat": 11.0169, "lon": 76.9559, "need": "Trapped", "description": "B", "priority": "Critical (Red)", "status": "Open"},
    ])
    clustered = cluster_duplicates(alerts)
    assert len(clustered) == 1
    assert clustered.iloc[0]["count"] == 2