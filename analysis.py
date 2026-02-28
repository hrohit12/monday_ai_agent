import pandas as pd
import numpy as np

def _safe_get_col(df: pd.DataFrame, possible_names: list) -> str:
    """Helper to find a matching column from a list of possibilities."""
    df_cols = [str(c).lower().strip() for c in df.columns]
    for name in possible_names:
        name_lower = str(name).lower().strip()
        for idx, col in enumerate(df_cols):
            if name_lower in col:
                return df.columns[idx]
    return None

def calculate_pipeline_summary(df: pd.DataFrame) -> dict:
    """
    Calculates total deals, total value, and weighted pipeline.
    Expects value column to be something like 'value', 'amount', 'deal value'.
    Expects probability column to be something like 'probability', 'prob', 'chance'.
    """
    if df.empty:
        return {"total_deals": 0, "total_value": 0, "weighted_pipeline": 0, "data_quality_notes": []}

    val_col = _safe_get_col(df, ["value", "amount", "deal_value", "deal value"])
    prob_col = _safe_get_col(df, ["probability", "prob", "chance"])

    total_deals = len(df)
    
    notes = []
    
    total_value = 0
    missing_value_count = 0
    if val_col:
        s_val_raw = pd.to_numeric(df[val_col], errors='coerce')
        missing_value_count = s_val_raw.isna().sum()
        s_val = s_val_raw.fillna(0)
        total_value = float(s_val.sum())
        
        if missing_value_count > 0:
            notes.append(f"{missing_value_count} deals had missing value amounts and were treated as 0.")
    else:
        notes.append("Deal value column is missing. Total value and weighted pipeline will be 0.")

    weighted_pipeline = 0
    missing_prob_count = 0
    if val_col and prob_col:
        s_val = pd.to_numeric(df[val_col], errors='coerce').fillna(0)
        s_prob_raw = pd.to_numeric(df[prob_col], errors='coerce')
        missing_prob_count = s_prob_raw.isna().sum()
        s_prob = s_prob_raw.fillna(0)
        
        if missing_prob_count > 0:
            notes.append(f"{missing_prob_count} deals had missing probability values and were treated as 0.")
        
        # Assume probability is 0-100 or 0-1
        # If max > 1, assume it's 0-100 and divide by 100
        if s_prob.max() > 1:
            s_prob = s_prob / 100.0
            
        weighted_pipeline = float((s_val * s_prob).sum())
    elif not prob_col:
        notes.append("Probability column is missing. Weighted pipeline will be 0.")

    return {
        "total_deals": total_deals,
        "total_value": total_value,
        "weighted_pipeline": weighted_pipeline,
        "data_quality_notes": notes
    }

def sector_performance(df: pd.DataFrame, sector: str) -> dict:
    """
    Filters by sector and calculates total deals and total value.
    Expects sector column to be something like 'sector', 'industry', 'category'.
    """
    if df.empty:
        return {"total_deals": 0, "total_value": 0, "sector": sector, "data_quality_notes": []}

    sector_col = _safe_get_col(df, ["sector", "industry", "category"])
    
    if not sector_col:
        return {"total_deals": 0, "total_value": 0, "sector": sector, "error": "Sector column not found", "data_quality_notes": []}

    # Filter df by sector (case insensitive string match)
    s_sector = df[sector_col].astype(str).str.lower().str.strip()
    target_sector = str(sector).lower().strip()
    filtered_df = df[s_sector == target_sector]

    if filtered_df.empty:
        return {
            "sector": sector,
            "total_deals": 0,
            "total_value": 0,
            "error": f"No data found for the specified sector: '{sector}'.",
            "data_quality_notes": []
        }

    val_col = _safe_get_col(df, ["value", "amount", "deal_value", "deal value", "revenue"])
    total_value = 0
    notes = []
    if val_col and not filtered_df.empty:
        s_val_raw = pd.to_numeric(filtered_df[val_col], errors='coerce')
        missing_count = s_val_raw.isna().sum()
        s_val = s_val_raw.fillna(0)
        total_value = float(s_val.sum())
        
        if missing_count > 0:
            notes.append(f"{missing_count} deals in '{sector}' had missing value amounts and were treated as 0.")
        
    return {
        "sector": sector,
        "total_deals": len(filtered_df),
        "total_value": total_value,
        "data_quality_notes": notes
    }

def revenue_summary(df: pd.DataFrame) -> dict:
    """
    Calculates total amount, total billed, total collected, and outstanding.
    """
    if df.empty:
        return {
            "total_amount": 0,
            "total_billed": 0,
            "total_collected": 0,
            "outstanding": 0,
            "data_quality_notes": []
        }

    # Identify columns
    amount_col = _safe_get_col(df, ["amount", "value", "revenue", "total"])
    billed_col = _safe_get_col(df, ["billed", "invoiced"])
    collected_col = _safe_get_col(df, ["collected", "paid", "received"])

    notes = []
    
    total_amount = 0
    if amount_col:
        s_raw = pd.to_numeric(df[amount_col], errors='coerce')
        missing = s_raw.isna().sum()
        if missing > 0: notes.append(f"{missing} records had missing revenue amount.")
        total_amount = float(s_raw.fillna(0).sum())
    else:
        notes.append("Revenue amount column is missing.")

    total_billed = 0
    if billed_col:
        s_raw = pd.to_numeric(df[billed_col], errors='coerce')
        missing = s_raw.isna().sum()
        if missing > 0: notes.append(f"{missing} records had missing billed amount.")
        total_billed = float(s_raw.fillna(0).sum())
    else:
        notes.append("Billed amount column is missing.")

    total_collected = 0
    if collected_col:
        s_raw = pd.to_numeric(df[collected_col], errors='coerce')
        missing = s_raw.isna().sum()
        if missing > 0: notes.append(f"{missing} records had missing collected amount.")
        total_collected = float(s_raw.fillna(0).sum())
    else:
        notes.append("Collected amount column is missing.")

    outstanding = total_billed - total_collected

    return {
        "total_amount": total_amount,
        "total_billed": total_billed,
        "total_collected": total_collected,
        "outstanding": outstanding,
        "data_quality_notes": notes
    }
