
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import json

# Output directory
OUTPUT_DIR = "test_charts"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def generate_test_chart(chart_type, data, x_col, y_cols, title):
    print(f"\n--- Testing {chart_type.upper()} Chart ---")
    df = pd.DataFrame(data)
    
    # 1. Validation & cleaning (Simulated from workflow_nodes.py)
    if not isinstance(y_cols, list):
        y_cols = [y_cols]
    
    # Smart Scaling Logic
    max_val = df[y_cols].max().max()
    scale_unit = ""
    
    if max_val > 10000000: # > 1 Crore
        print(f"Detected > 1 Crore (Max: {max_val}). Scaling by 10^7.")
        for col in y_cols:
            df[col] = df[col] / 10000000
        scale_unit = " (Crores)"
    elif max_val > 100000: # > 1 Lakh
        print(f"Detected > 1 Lakh (Max: {max_val}). Scaling by 10^5.")
        for col in y_cols:
            df[col] = df[col] / 100000
        scale_unit = " (Lakhs)"
    else:
        print(f"Normal values (Max: {max_val}). No scaling.")

    # Update title
    if scale_unit and scale_unit not in title:
        title += scale_unit
        
    print(f"Final Title: {title}")
    
    # 2. Plotting Logic
    try:
        fig = None
        if "pie" in chart_type:
            primary_y = y_cols[0]
            fig = px.pie(df, names=x_col, values=primary_y, title=title, hole=0.3)
            
        elif "line" in chart_type:
            fig = px.line(df, x=x_col, y=y_cols, title=title, markers=True)
            
        elif chart_type == "scatter":
            color_arg = y_cols[0] if len(y_cols) == 1 else None
            fig = px.scatter(df, x=x_col, y=y_cols, title=title, color=color_arg)
            
        else: # Bar
            fig = px.bar(df, x=x_col, y=y_cols, title=title, barmode='group')
            
        # Save
        filename = f"{OUTPUT_DIR}/{chart_type}_test.png"
        fig.write_image(filename)
        print(f"SUCCESS: Saved {filename}")
        
    except Exception as e:
        print(f"FAILED: {e}")

# ==========================================
# TEST CASES
# ==========================================

# 1. Bar Chart: Large Data (Crores)
generate_test_chart(
    "bar",
    [
        {"amc": "SBI Mutual Fund", "aum": 8500000000.0}, # 850 Crores
        {"amc": "HDFC Mutual Fund", "aum": 7200000000.0},
        {"amc": "ICICI Prudential", "aum": 6800000000.0} 
    ],
    "amc", ["aum"], "Top AMCs by AUM"
)

# 2. Line Chart: Medium Data (Lakhs)
generate_test_chart(
    "line",
    [
        {"year": 2020, "sales": 120000}, # 1.2 Lakhs
        {"year": 2021, "sales": 150000},
        {"year": 2022, "sales": 250000},
        {"year": 2023, "sales": 180000}
    ],
    "year", ["sales"], "Sales Trend"
)

# 3. Pie Chart: Small Data (Percentages/Counts)
generate_test_chart(
    "pie",
    [
        {"category": "Equity", "count": 45},
        {"category": "Debt", "count": 30},
        {"category": "Hybrid", "count": 15},
        {"category": "Others", "count": 10}
    ],
    "category", ["count"], "Scheme Distribution"
)

# 4. Scatter Plot: Mixed Data
generate_test_chart(
    "scatter",
    [
        {"risk_score": 10, "return": 15.5},
        {"risk_score": 20, "return": 18.2},
        {"risk_score": 30, "return": 25.0},
        {"risk_score": 5, "return": 8.0}
    ],
    "risk_score", ["return"], "Risk vs Return"
)
