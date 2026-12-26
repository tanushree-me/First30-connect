def calculate_priority(need_type: str, description: str) -> str:
    desc = description.lower()
    if need_type in ["Trapped", "Medical Emergency"] or any(
        word in desc for word in ["unconscious", "injured", "blood", "elderly", "baby", "trapped"]
    ):
        return "Critical (Red)"
    elif need_type in ["Food & Water", "Medicine", "Shelter Info"]:
        return "Supplies (Yellow)"
    return "Safe / Info (Green)"


def cluster_duplicates(df):
    if df.empty:
        return df
    # Groups alerts within ~100m (rounding lat/lon to 3 decimals)
    df = df.copy()
    df["zone_lat"] = df["lat"].round(3)
    df["zone_lon"] = df["lon"].round(3)
    grouped = (
        df.groupby(["zone_lat", "zone_lon", "priority", "need"], as_index=False)
        .agg(
            count=("id", "count"),
            lat=("lat", "mean"),
            lon=("lon", "mean"),
            description=("description", lambda x: " | ".join(set(x))),
            status=("status", "first"),
        )
    )
    return grouped