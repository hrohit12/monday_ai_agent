import pandas as pd

def json_to_dataframe(api_response: dict) -> pd.DataFrame:
    """
    Parses a Monday.com GraphQL JSON response into a cleaned pandas DataFrame.
    
    Args:
        api_response (dict): The raw JSON response returned by the API.
        
    Returns:
        pd.DataFrame: A dynamically generated DataFrame with cleaned text values.
    """
    try:
        boards = api_response["data"]["boards"]
        if not boards:
            return pd.DataFrame()
            
        board = boards[0]
        
        # Handle both the direct 'items' array and the newer 'items_page' cursor-based structure
        if "items_page" in board and "items" in board["items_page"]:
            items = board["items_page"]["items"]
        elif "items" in board:
            items = board["items"]
        else:
            items = []
            
    except (KeyError, TypeError):
        raise ValueError("Invalid API response format: Could not extract items array.")

    extracted_data = []

    for item in items:
        # Start the row dictionary with the 'Item Name' mapped from item['name']
        row = {"Item Name": item.get("name", "")}
        if row["Item Name"] is None:
            row["Item Name"] = ""
        else:
            row["Item Name"] = str(row["Item Name"]).strip()

        # Iterate over column_values
        column_values = item.get("column_values", [])
        for col in column_values:
            try:
                col_title = col["column"]["title"]
            except (KeyError, TypeError):
                col_title = "Unknown Column"
                
            raw_text = col.get("text")
            
            # Handle missing values: convert None to an empty string
            if raw_text is None:
                clean_string = ""
            else:
                # Strip whitespace from text values
                clean_string = str(raw_text).strip()
                
            row[col_title] = clean_string
            
        extracted_data.append(row)

    # Convert the list of dictionaries into a DataFrame
    df = pd.DataFrame(extracted_data)
    
    # Handle any remaining NaN values that pandas might have introduced for sparse columns
    df = df.fillna("")

    return df

def normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalizes a pandas DataFrame by standardizing column names, converting numeric
    and date columns, and filling NaN values appropriately.
    """
    df = df.copy()
    
    # Standardize column names: strip whitespace, lowercase, replace spaces with underscore
    df.columns = df.columns.astype(str).str.strip().str.lower().str.replace(' ', '_')
    
    for col in df.columns:
        # Count non-empty values to determine column type
        non_empty_series = df[col].replace('', pd.NA)
        if non_empty_series.isna().all():
            continue
            
        non_empty_count = non_empty_series.notna().sum()
        
        # 1. Try numeric conversion
        num_converted = pd.to_numeric(df[col], errors='coerce')
        num_valid = num_converted.notna().sum()
        
        # If the majority of non-empty values are numeric, treat as numeric column
        if num_valid > 0 and (num_valid / non_empty_count) >= 0.5:
            df[col] = num_converted
            # Fill NaN numeric values with 0
            df[col] = df[col].fillna(0)
            continue
            
        # 2. Try datetime conversion
        # Use format='mixed' to avoid UserWarning for mixed formats, if pandas version supports it, else default
        try:
            date_converted = pd.to_datetime(df[col], errors='coerce', format='mixed')
        except ValueError:
            date_converted = pd.to_datetime(df[col], errors='coerce')
            
        date_valid = date_converted.notna().sum()
        
        # If the majority of non-empty values are dates, treat as datetime column
        if date_valid > 0 and (date_valid / non_empty_count) >= 0.5:
            df[col] = date_converted
            continue
            
        # 3. Text columns are kept unchanged
        
    return df
