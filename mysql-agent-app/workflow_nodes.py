"""
Node implementations for the LangGraph workflow.
Each node uses the MCP client to interact with the database.
Uses improved prompts from prompts.py enforcing Constitutional AI patterns.
"""

import os
import json
import time
import asyncio
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_anthropic import ChatAnthropic
from langchain_upstage import ChatUpstage   
from langchain_core.messages import HumanMessage
from workflow_state import AgentState
from prompts import (
    SYSTEM_IDENTITY,
    TABLE_SELECTION_PROMPT,
    SQL_GENERATION_PROMPT,
    CHART_DECISION_PROMPT,
    ANSWER_SYNTHESIS_PROMPT,
    FOLLOW_UP_SUGGESTION_PROMPT
)

# ... (Previous code) ...


# Initialize LLM
# llm = ChatGoogleGenerativeAI(
#     model=os.getenv("LLM_MODEL", "gemini-3-pro-preview"),
#     api_key=os.getenv("OPENAI_API_KEY","AIzaSyCJbI3WOsCWTgFTd7g6-2InKUQn0jFEUyE"),
#     temperature=0
# )
# llm = ChatGoogleGenerativeAI(
#     model=os.getenv("LLM_MODEL", "gemini-3-pro-preview"),
#     api_key=os.getenv("OPENAI_API_KEY","AIzaSyCJbI3WOsCWTgFTd7g6-2InKUQn0jFEUyE"),
#     temperature=0
# )
# llm = ChatAnthropic(
#     model="claude-haiku-4-5-20251001",
#     api_key=os.getenv("OPENAI_API_KEY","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"),
#     temperature=0
# )
llm = ChatUpstage(
    api_key="up_Pad5eTgtDJ5wY2j44rcNweQLDcyO5", 
    model="solar-pro2",
    reasoning_effort="high",
    max_retries=5,
    request_timeout=60.0 # Increase timeout/retries for stability
)


# OPTIMIZATION: Schema caching to avoid redundant database calls
_schema_cache = {}
_cache_ttl = 3600  # 1 hour cache TTL

def analyze_intent(state: AgentState, mcp_client):
    """Extract the question from state."""
    print(f"DEBUGGING: NODE analyze_intent START - Question: {state['question']}", flush=True)
    # Simple pass-through - question is already in the state
    print("DEBUGGING: NODE analyze_intent END", flush=True)
    return {"question": state["question"]}

async def get_relevant_tables(state: AgentState, mcp_client):
    """Identify which tables are relevant using MCP list_tables."""
    print("DEBUG: NODE get_relevant_tables START", flush=True)
    try:
        # Reverting mocks to test real connection
        tables_summary = await mcp_client.list_tables()
        print(f"DEBUG: Retrieved {len(tables_summary)} tables from MCP", flush=True)
        
        # Use improved prompt
        chain = TABLE_SELECTION_PROMPT | llm
        print("DEBUG: Invoking table selection LLM...", flush=True)
        # FIX: Use ainvoke (async) instead of invoke (sync) to prevent blocking
        response = await chain.ainvoke({
            "system_identity": SYSTEM_IDENTITY,
            "tables_summary": json.dumps(tables_summary, indent=2),
            "question": state['question']
        })
        print("DEBUG: Table selection LLM response received", flush=True)
        
        try:
            content = response.content.replace("```json", "").replace("```", "").strip()
            relevant_tables = json.loads(content)
            if not isinstance(relevant_tables, list):
                relevant_tables = [t['TABLE_NAME'] for t in tables_summary[:3]]
        except Exception as e:
            print(f"DEBUG: JSON parsing failed: {e}", flush=True)
            # Fallback to simple heuristic if JSON parsing fails
            relevant_tables = [t['TABLE_NAME'] for t in tables_summary[:8]]  # Limit to 5 tables to prevent context overflow
        
        # CRITICAL OPTIMIZATION: Limit to 5 tables to prevent context overflow  
        relevant_tables = relevant_tables[:8]  # Reduced from 10 to save tokens

        
        print(f"DEBUGGING: NODE get_relevant_tables END - Selected {len(relevant_tables)} tables", flush=True)
        return {"relevant_tables": relevant_tables}
    except Exception as e:
        print(f"ERROR inside get_relevant_tables: {e}", flush=True)
        import traceback
        traceback.print_exc()
        raise

async def generate_sql(state: AgentState, mcp_client):
    """Generate SQL using MCP describe_table for schema info and get_table_data for samples."""
    
    # OPTIMIZATION: Parallel fetching of schemas and samples
    async def fetch_table_info(table):
        """Fetch schema and sample data for a single table with caching."""
        try:
            # Check cache for schema
            cache_key = f"schema_{table}"
            current_time = time.time()
            
            if cache_key in _schema_cache:
                cached_time, cached_schema = _schema_cache[cache_key]
                if current_time - cached_time < _cache_ttl:
                    # Use cached schema
                    table_info = cached_schema
                else:
                    # Cache expired, fetch fresh
                    print(f"DEBUG: describe_table({table}) calling...", flush=True)
                    table_info = await mcp_client.describe_table(table)
                    _schema_cache[cache_key] = (current_time, table_info)
            else:
                # Not in cache, fetch and cache
                print(f"DEBUG: describe_table({table}) calling...", flush=True)
                table_info = await mcp_client.describe_table(table)
                _schema_cache[cache_key] = (current_time, table_info)
            
            # Get Sample Data (always fetch fresh, limit 3 rows for better context)
            try:
                print(f"DEBUG: get_table_data({table}) calling...", flush=True)
                sample_rows = await mcp_client.get_table_data(table, limit=15)  # Balanced: enough context without token overflow
                samples = sample_rows.get('data', [])
            except Exception as e:
                print(f"DEBUG: Failed to get samples for {table}: {e}", flush=True)
                samples = "No samples available"
            
            return {
                "table": table,
                "columns": table_info.get("schema", []),
                "samples": samples
            }
        except Exception as e:
            print(f"DEBUG: Failed to fetch info for {table}: {e}", flush=True)
            return None
    
    # Fetch all tables in parallel
    print(f"DEBUG: Fetching schemas for {len(state['relevant_tables'])} tables in parallel...")
    start_time = time.time()
    
    tasks = [fetch_table_info(table) for table in state["relevant_tables"]]
    results = await asyncio.gather(*tasks)
    
    fetch_time = time.time() - start_time
    print(f"DEBUG: Schema fetching completed in {fetch_time:.2f}s")
    
    # Process results
    schemas = []
    samples = {}
    
    for result in results:
        if result:
            schemas.append({
                "table": result["table"],
                "columns": result["columns"]
            })
            samples[result["table"]] = result["samples"]
            
    # Use improved prompt with Few-Shot examples AND Sample Data
    chain = SQL_GENERATION_PROMPT | llm
    
    prompt_inputs = {
        "system_identity": SYSTEM_IDENTITY,
        "question": state['question'],
        "schemas": json.dumps(schemas, indent=2),
        "sample_data": json.dumps(samples, indent=2),
        "error": state.get('error', 'None')
    }
    
    # DEBUG: Print exact context to see if sample data is adequate
    print("\nDEBUG: SQL Prompt Config:")
    print(f"Schemas Keys: {[s['table'] for s in schemas]}")
    print(f"Sample Data Keys: {list(samples.keys())}")
    print("DEBUG: Invoking LLM for SQL generation...")
    
    try:
        # Add timeout to prevent hanging
        response = await asyncio.wait_for(
            chain.ainvoke(prompt_inputs),
            timeout=60.0  # 60 second timeout
        )
        print("DEBUG: LLM response received")
    except asyncio.TimeoutError:
        print("ERROR: LLM timeout - SQL generation took too long")
        return {
            "sql_query": None,
            "error": "SQL generation timed out. The query might be too complex. Please try a simpler question."
        }
    except Exception as e:
        print(f"ERROR: LLM invocation failed: {e}")
        return {
            "sql_query": None,
            "error": f"Failed to generate SQL: {str(e)}"
        }
    
    
    # Robust extraction using regex
    import re
    match = re.search(r"```sql(.*?)```", response.content, re.DOTALL)
    if match:
        sql = match.group(1).strip()
    else:
        # Fallback: try to find just the raw query if no markdown
        cleaned = response.content.replace("```sql", "").replace("```", "").strip()
        # Remove "Thought:" lines if present
        lines = [l for l in cleaned.split('\n') if not l.lower().startswith('thought:')]
        sql = "\n".join(lines).strip()
    
    print(f"DEBUG: Extracted SQL (first 100 chars): {sql[:100]}...")
    
    # VALIDATION: Check if it looks like SQL
    # More robust check: find the first occurrence of a SQL keyword
    import re
    
    # 1. Strip common prefixes like "SQL:" or "sql:"
    cleaned_sql = re.sub(r'(?i)^\s*sql:\s*', '', sql).strip()
    
    # 2. Regex to find the start of the query
    # (?m) enables multiline mode
    # ^\s* matches start of line + optional whitespace (after stripping prefix)
    # (SELECT|SHOW|DESCRIBE|WITH) matches only valid SQL starters
    # \b matches word boundary
    
    sql_pattern = re.compile(r'(?m)^\s*(SELECT|SHOW|DESCRIBE|WITH)\b', re.IGNORECASE)
    match = sql_pattern.search(cleaned_sql)
    
    if match:
        # Found SQL! Strip everything before it
        start_index = match.start()
        sql = cleaned_sql[start_index:]
        print(f"DEBUG: Found SQL keyword at index {start_index} (Start of Line), cleaned sql.")
    else:
        print("DEBUG: Response does not start with SELECT/SHOW/DESCRIBE. Treating as explanation.")
        
        # SANITIZATION: Mask schema details in the explanation
        sanitized_explanation = sql
        
        # 1. Mask known table names
        if state.get("relevant_tables"):
            for table in state["relevant_tables"]:
                 # Case-insensitive replacement
                 sanitized_explanation = re.sub(re.escape(table), "[Table]", sanitized_explanation, flags=re.IGNORECASE)
        
        # 2. Mask potential column references (table.column)
        sanitized_explanation = re.sub(r'\b[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+\b', '[Data Field]', sanitized_explanation)
        
        # Add graceful header
        final_msg = f"### 📉 Query Not Possible\n\n{sanitized_explanation}"
        
        return {
            "sql_query": "", 
            "final_answer": final_msg,  
            "error": None
        }
        
    return {"sql_query": sql, "error": None}

async def execute_sql(state: AgentState, mcp_client):
    """Execute SQL using MCP query_database."""
    print("DEBUG: Executing SQL query...", flush=True)
    
    current_retries = state.get("retry_count", 0)
    
    # Check if SQL is empty (meaning generate_sql skipped it due to non-SQL response)
    sql_to_run = state.get("sql_query", "").strip()
    if not sql_to_run:
        print("DEBUG: No SQL query generated. Skipping execution.", flush=True)
        return {"sql_result": [], "error": None}

    # SAFETY CHECK: Double check invalid start before sending to MCP
    # This catches cases where extraction might have failed or passed "I SELECT..." (unlikely with regex above but safe)
    valid_starts = ("SELECT", "SHOW", "DESCRIBE", "WITH")
    if not sql_to_run.upper().startswith(valid_starts):
         print(f"DEBUG: SQL safety check failed. Query '{sql_to_run[:20]}...' does not start with valid keyword.")
         return {"sql_result": [], "error": None, "final_answer": "I could not generate a valid SQL query for this request."}

    
    try:
        # Add timeout to prevent hanging on slow queries
        print(f"DEBUG: calling query_database: {state['sql_query'][:50]}...", flush=True)
        result = await asyncio.wait_for(
             mcp_client.query_database(state["sql_query"]),
             timeout=120.0  # 2 minute timeout for SQL execution
        )
        rows = result.get("rows", [])
        print(f"DEBUG: SQL execution completed, got {len(rows)} rows", flush=True)
        
        # Check for error in result dict
        if isinstance(result, dict) and "error" in result:
             return {"error": result["error"], "retry_count": current_retries + 1}
        
        # SMARTER HANDLING: If 0 rows, treat as error ONLY on first attempt
        if not rows and current_retries == 0:
             print("DEBUG: 0 rows returned on first attempt. Treating as potential error to urge retry.", flush=True)
             return {
                 "error": "Query returned 0 rows. The conditions might be too strict. Please double-check the schema and values.",
                 "retry_count": current_retries + 1,
                 "sql_result": []
             }
            
        return {"sql_result": rows, "error": None}
    except asyncio.TimeoutError:
        print("ERROR: SQL execution timeout - query took too long", flush=True)
        return {
            "error": "SQL execution timed out after 2 minutes. The query might be too complex or the database is slow. Try a simpler query or add filters to limit results.",
            "retry_count": current_retries + 1
        }
    except Exception as e:
        error_msg = str(e)
        print(f"ERROR: SQL execution failed: {error_msg}", flush=True)
        
        # SPECIAL HANDLING: Security Errors (Only SELECT...)
        if "Only SELECT" in error_msg or "read-only" in error_msg.lower():
            return {
                "sql_result": [],
                "error": None, # Clear error to prevent retries
                "final_answer": f"### 🛡️ Action Blocked\n\nFor security reasons, I can only run **READ-ONLY** queries (SELECT, SHOW, DESCRIBE).\n\nI cannot execute commands that modify the database (INSERT, UPDATE, DELETE, DROP, etc.)."
            }
            
        return {"error": error_msg, "retry_count": current_retries + 1}

async def check_chart_needed(state: AgentState, mcp_client):
    """Decide if a chart should be generated."""
    result = state.get("sql_result")
    question = state.get("question", "").lower()
    
    # OPTIMIZATION: Skip chart generation if too few rows
    if not result or len(result) <= 1:
        return {"chart_needed": False}
    
    # STRICT: Only generate chart if user EXPLICITLY asks for visualization
    explicit_viz_keywords = ['chart', 'graph', 'plot', 'visualize', 'visualization', 'draw']
    has_explicit_request = any(kw in question for kw in explicit_viz_keywords)
    
    # If user didn't explicitly ask for a chart, skip
    if not has_explicit_request:
        print("DEBUG: No explicit visualization request, skipping chart generation")
        return {"chart_needed": False}
        
    # User explicitly asked for visualization, proceed with LLM decision
    print("DEBUG: Explicit visualization request detected, generating chart")
    chain = CHART_DECISION_PROMPT | llm
    
    try:
        response = await asyncio.wait_for(
            chain.ainvoke({
                "system_identity": SYSTEM_IDENTITY,
                "question": state['question'],
                "data_preview": json.dumps(result[:50], indent=2)
            }),
            timeout=30.0  # 30 second timeout
        )
    except asyncio.TimeoutError:
        print("ERROR: Chart decision timeout")
        return {"chart_needed": False}
    except Exception as e:
        print(f"ERROR: Chart decision failed: {e}")
        return {"chart_needed": False}
    
    try:
        content = response.content.replace("```json", "").replace("```", "").strip()
        
        # Robust extraction: specific JSON block
        import re
        json_match = re.search(r"(\{[\s\S]*\})", content)
        if json_match:
             content = json_match.group(1)
             
        decision = json.loads(content)
        
        # Debug: Show what chart type was decided
        print(f"DEBUG: Chart decision - Type: {decision.get('type')}, Needed: {decision.get('needed')}")
        print(f"DEBUG: Full decision: {decision}")
        
        if decision.get("needed"):
            return {
                "chart_needed": True,
                "chart_type": decision.get("type"),
                "chart_details": decision  # Pass the FULL decision including type, x_axis, y_axis, title
            }
    except Exception as e:
        print(f"DEBUG: Chart decision parsing error: {e}")
        print(f"DEBUG: Raw response content: {response.content}")
        pass
        
    return {"chart_needed": False}



async def generate_chart_node(state: AgentState, mcp_client):
    """Generate high-quality, detailed PNG charts using Plotly."""
    if not state.get("chart_needed"):
        return {}
    
    details = state.get("chart_details", {})
    sql_result = state.get("sql_result", [])
    
    # VALIDATION: Check if data exists
    if not sql_result or not isinstance(sql_result, list):
        return {
            "chart_path": None, 
            "error": "No data available for chart generation. Please ensure your query returns results."
        }

    try:
        import pandas as pd
        import plotly.express as px
        import plotly.graph_objects as go
        import os
        from datetime import datetime

        # Create DataFrame
        df = pd.DataFrame(sql_result)
        
        # VALIDATION: Check if DataFrame is empty
        if df.empty:
            return {
                "chart_path": None, 
                "error": "The query returned no data. Cannot generate chart."
            }

        # Determine chart type and axes
        print(f"DEBUG: Chart details received: {details}")
        chart_type = details.get("type", "bar").lower()
        x_col = details.get("x_axis")
        y_col = details.get("y_axis")
        print(f"DEBUG: Extracted - chart_type={chart_type}, x_col={x_col}, y_col={y_col}")
        
        # Auto-detect columns if needed
        if not x_col and len(df.columns) > 0:
            x_col = df.columns[0]
        if not y_col and len(df.columns) > 1:
            # Try to find a numeric column for Y
            numeric_cols = df.select_dtypes(include=['number']).columns
            if not numeric_cols.empty:
                y_col = numeric_cols[0]
            else:
                y_col = df.columns[1]
        
        # VALIDATION: Check if required columns exist
        if not x_col or not y_col:
            return {
                "chart_path": None,
                "error": "Insufficient columns for chart generation. Need at least 2 columns (X and Y axis)."
            }
        
        if x_col not in df.columns:
            return {
                "chart_path": None,
                "error": f"Column '{x_col}' not found in data. Available columns: {', '.join(df.columns)}"
            }
        
        # Handle multiple Y columns (list or comma-separated string)
        # Handle multiple Y columns (list or string with separators)
        # Normalize to list first
        if not isinstance(y_col, list):
            y_col = [y_col]
            
        y_cols = []
        for item in y_col:
            if isinstance(item, str):
                # Split by comma OR pipe if present
                if "|" in item:
                    y_cols.extend([col.strip() for col in item.split("|")])
                elif "," in item:
                    y_cols.extend([col.strip() for col in item.split(",")])
                else:
                    y_cols.append(item)
            else:
                y_cols.append(item)
        
        # Remove duplicates while preserving order
        y_cols = list(dict.fromkeys(y_cols))
        
        # Validate all Y columns exist
        missing_cols = [col for col in y_cols if col not in df.columns]
        if missing_cols:
            return {
                "chart_path": None,
                "error": f"Columns {missing_cols} not found in data. Available columns: {', '.join(df.columns)}"
            }
        
        # VALIDATION: Check minimum rows for chart type
        min_rows_required = {
            "pie": 1,
            "line": 2,
            "bar": 1,
            "scatter": 2
        }
        
        min_rows = min_rows_required.get(chart_type, 1)
        if len(df) < min_rows:
            return {
                "chart_path": None,
                "error": f"{chart_type.capitalize()} chart requires at least {min_rows} data points. Got {len(df)} rows."
            }

        # CRITICAL: Clean data before chart generation
        print(f"DEBUG: Data before cleaning - {len(df)} rows")
        
        # Explicitly handle Decimal conversion if present
        for col in df.columns:
            # Try to infer better types
            df[col] = df[col].apply(lambda x: float(x) if hasattr(x, 'quantize') else x)
        
        # Remove rows with NaN/Infinity/None values in key columns
        import numpy as np
        # Check subset of X and ALL Y columns
        subset_cols = [x_col] + y_cols
        
        # Ensure Y columns are numeric
        for col in y_cols:
             df[col] = pd.to_numeric(df[col], errors='coerce')
        
        df = df.dropna(subset=subset_cols)
        df = df.replace([np.inf, -np.inf], np.nan)
        df = df.dropna(subset=subset_cols)
        
        print(f"DEBUG: Data after cleaning - {len(df)} rows")
        
        # Check if we still have enough data after cleaning
        if len(df) < min_rows:
            return {
                "chart_path": None,
                "error": f"After removing invalid values, only {len(df)} rows remain. {chart_type.capitalize()} chart requires at least {min_rows} data points."
            }

        if len(df) == 0:
             return {
                 "chart_path": None,
                 "error": f"Columns {y_cols} contain no valid numeric data for charting."
             }

        # SMART SCALING: Convert to Lakhs/Crores if values are large
        # Check max value across all Y columns
        max_val = df[y_cols].max().max()
        scale_unit = ""
        
        if max_val > 10000000: # > 1 Crore
            print("DEBUG: Values > 1 Crore, scaling down by 10^7")
            for col in y_cols:
                df[col] = df[col] / 10000000
            scale_unit = " (Crores)"
        elif max_val > 100000: # > 1 Lakh
            print("DEBUG: Values > 1 Lakh, scaling down by 10^5")
            for col in y_cols:
                df[col] = df[col] / 100000
            scale_unit = " (Lakhs)"

        # Generate title with unit
        title = details.get("title", f"{', '.join(y_cols)} by {x_col}")
        if scale_unit and scale_unit not in title:
            title += scale_unit
        
        # DEBUG: Show what chart type we're generating
        print(f"DEBUG: Generating '{chart_type}' chart with x={x_col}, y={y_cols}")
        
        # AUTO-GROUPING LOGIC
        # If we have extra columns that are not x or y, use the first categorical one for color/grouping
        # This handles cases like "Compare AUM of 5 AMCs over time" where we have (Date, AMC, AUM)
        group_col = None
        if len(y_cols) == 1:
            potential_groups = [c for c in df.columns if c != x_col and c not in y_cols]
            # Filter for string/categorical columns efficiently
            for col in potential_groups:
                if df[col].dtype == 'object' or pd.api.types.is_categorical_dtype(df[col]):
                    # Check cardinality to avoid coloring by unique IDs if row count is high
                    if df[col].nunique() < 20: # Reasonable limit for legend items
                         group_col = col
                         break
        
        print(f"DEBUG: Auto-detected grouping column: {group_col}")

        # Create professional Plotly chart with detailed styling
        # Check pie first to avoid substring matching issues
        if "pie" in chart_type:
            # Pie charts only support one value column really effectively
            # Use the first Y column if multiple provided
            primary_y = y_cols[0]
            fig = px.pie(
                df, 
                names=x_col, 
                values=primary_y, 
                title=title,
                template="plotly_white",
                hole=0.3  # Donut chart style
            )
            fig.update_traces(
                textposition='inside',
                textinfo='percent+label',
                marker=dict(line=dict(color='white', width=2))
            )
            


        elif "line" in chart_type:
            fig = px.line(
                df, 
                x=x_col, 
                y=y_cols, 
                color=group_col, # Use detected group column
                title=title,
                template="plotly_white",
                markers=True
            )
            fig.update_traces(
                line=dict(width=3),
                marker=dict(size=10, line=dict(width=2, color='DarkSlateGrey'))
            )
            
        elif chart_type == "scatter":
            # Use group_col if present, otherwise fallback to y_col logic
            # Also apply "Color by X" if X is unique (Comparison mode)
            color_arg = None
            is_x_unique = df[x_col].nunique() == len(df)
            
            if is_x_unique and df[x_col].dtype == 'object':
                 color_arg = x_col
            elif group_col:
                 color_arg = group_col
            elif len(y_cols) == 1:
                 color_arg = y_cols[0]

            fig = px.scatter(
                df, 
                x=x_col, 
                y=y_cols, 
                title=title,
                template="plotly_white",
                color=color_arg 
            )
            fig.update_traces(
                marker=dict(
                    size=8,
                    line=dict(width=1, color='DarkSlateGrey')
                )
            )
            
        else:
            # Default to bar chart
            # INTELLIGENT COLORING LOGIC:
            # 1. If X-axis is unique (one bar per X), color by X to give distinct colors and proper legend keys.
            #    This fixes issues where "formatted values" were picked up as groups, or where bars were all same color.
            # 2. If X-axis is NOT unique (stacked/grouped), use the detected group_col (e.g. Category, Year).
            
            color_arg = None
            is_x_unique = df[x_col].nunique() == len(df)
            
            if is_x_unique and df[x_col].dtype == 'object':
                 # Simple comparison: Color by the item itself
                 color_arg = x_col
            elif group_col:
                 # Stacked/Grouped data: Color by the group
                 color_arg = group_col
            elif len(y_cols) == 1 and df[x_col].dtype == 'object':
                 # Fallback for single series
                 color_arg = x_col
            
            fig = px.bar(
                df, 
                x=x_col, 
                y=y_cols, 
                color=color_arg,
                title=title,
                template="plotly_white",
                barmode='group' if len(y_cols) > 1 else 'relative'
            )
            # Add value labels on bars if single series, otherwise it gets messy
            if len(y_cols) == 1:
                fig.update_traces(
                    texttemplate='%{y:,.0f}',
                    textposition='outside',
                    marker_line_color='rgb(8,48,107)',
                    marker_line_width=1.5
                )

        # Apply professional styling with responsive layout
        y_axis_title = ', '.join(y_cols) if len(y_cols) <= 2 else "Values"
        
        fig.update_layout(
            title={
                'text': title,
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20, 'family': 'Arial Black', 'color': '#2c3e50'}
            },
            xaxis={
                'title': {'text': x_col, 'font': {'size': 12, 'family': 'Arial', 'color': '#34495e'}},
                'showgrid': True,
                'gridwidth': 1,
                'gridcolor': 'LightGray',
                'tickfont': {'size': 10}
            },
            yaxis={
                'title': {'text': y_axis_title, 'font': {'size': 12, 'family': 'Arial', 'color': '#34495e'}},
                'showgrid': True,
                'gridwidth': 1,
                'gridcolor': 'LightGray',
                'tickfont': {'size': 10}
            },
            plot_bgcolor='white',
            paper_bgcolor='white',
            font={'family': 'Arial', 'color': '#2c3e50'},
            showlegend=True,  # Always show legend (Plotly handles single series gracefully)
            autosize=True,  # Enable responsive sizing
            margin=dict(l=60, r=40, t=80, b=60),  # Reduced margins
        )

        # Ensure directory exists
        chart_dir = "charts"
        if not os.path.exists(chart_dir):
            os.makedirs(chart_dir)
            
        # Generate timestamp and base filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_filename = f"chart_{timestamp}"
        
        # Save as interactive HTML with responsive config
        html_filename = f"{base_filename}.html"
        html_filepath = os.path.join(chart_dir, html_filename)
        fig.write_html(
            html_filepath,
            config={
                'responsive': True,
                'displayModeBar': True,
                'displaylogo': False
            }
        )
        
        # Save as high-quality PNG
        png_filename = f"{base_filename}.png"
        png_filepath = os.path.join(chart_dir, png_filename)
        
        # Use asyncio.to_thread to run blocking I/O (Kaleido) in a separate thread.
        # This prevents Kaleido's internal asyncio.run() from conflicting with the running loop.
        await asyncio.to_thread(
            fig.write_image,
            png_filepath,
            format='png',
            width=1000,
            height=600,
            scale=2
        )
        
        # Return absolute paths for both formats
        abs_html_path = os.path.abspath(html_filepath)
        abs_png_path = os.path.abspath(png_filepath)
        
        print(f"DEBUG: Chart saved as HTML: {abs_html_path}")
        print(f"DEBUG: Chart saved as PNG: {abs_png_path}")
        
        # Return HTML path as primary (for interactive display)
        # PNG path can be derived by changing extension
        return {"chart_path": abs_html_path}

    except Exception as e:
        print(f"DEBUG: Chart generation error: {e}")
        import traceback
        traceback.print_exc()
        return {"chart_path": None, "error": str(e)}

async def synthesize_answer(state: AgentState, mcp_client):
    """Formulate the final answer."""
    # Check if answer was already generated (e.g. by generate_sql when no schema match found)
    if state.get("final_answer") and not state.get("sql_query"):
        print("DEBUG: Using pre-generated answer from earlier step.", flush=True)
        return {"final_answer": state["final_answer"]}

    result = state["sql_result"]
    chart = state.get("chart_path")
    
    if state.get("error"):
        return {"final_answer": f"I encountered an error querying the database: {state['error']}"}
         
    result_str = str(result[:20]) # Limit context window usage
    
    # Use improved Constitutional AI prompt
    chain = ANSWER_SYNTHESIS_PROMPT | llm
    print("DEBUG: Invoking answer synthesis LLM...", flush=True)
    # FIX: Use ainvoke (async) instead of invoke (sync)
    response = await chain.ainvoke({
        "system_identity": SYSTEM_IDENTITY,
        "question": state['question'],
        "results": result_str,
        # Parallel execution means we don't know chart status yet. 
        # We tell LLM to focus on data; Frontend handles chart display.
        "chart_status": "Chart generation running in parallel" 
    }, config={"tags": ["synthesize_answer"]})
    print("DEBUG: Answer synthesis completed", flush=True)
    
    return {"final_answer": response.content}

async def generate_followup_llm(state: AgentState, mcp_client):
    """Generate intelligent follow-up questions using LLM."""
    print("DEBUG: NODE generate_followup_llm START", flush=True)
    
    # Skip ONLY if we have neither result nor an explanation/answer
    # Skip ONLY if we have neither result nor an explanation/answer AND no error
    # We WANT to generate suggestions if there was an error, to help the user recover.
    if not state.get("sql_result") and not state.get("final_answer") and not state.get("error"):
        print("DEBUG: No SQL result, no final answer, and no error. Skipping follow-up generation")
        return {"suggested_queries": []}

    chain = FOLLOW_UP_SUGGESTION_PROMPT | llm
    
    # Prepare data preview
    data_preview = "No data available."
    if state.get("sql_result"):
        data_preview = json.dumps(state['sql_result'][:5], indent=2)
    elif state.get("final_answer"):
        data_preview = "No data available. The previous query was not possible. Suggest broad exploration questions."

    
    # Handle missing schemas (common in error cases)
    schemas_str = "{}"
    if state.get("schemas"):
        schemas_str = json.dumps(state.get('schemas'), indent=2)
    else:
        # Fallback: Fetch list of tables to give at least some context
        try:
            print("DEBUG: No schemas in state, fetching table list for context...", flush=True)
            tables = await mcp_client.list_tables()
            # Format as simple list
            simple_schemas = [{"table": t["name"], "columns": ["(Columns unknown - ask to describe)"]} for t in tables]
            schemas_str = json.dumps(simple_schemas, indent=2)
        except Exception as e:
            print(f"DEBUG: Failed to fetch fallback tables: {e}")
            schemas_str = "[]"

    try:
        print("DEBUG: Invoking follow-up generation LLM...", flush=True)
        response = await chain.ainvoke({
            "system_identity": SYSTEM_IDENTITY,
            "question": state['question'],
            "sql_query": state.get('sql_query', 'N/A'),
            "data_preview": data_preview,
            "schemas": schemas_str  # Pass fallback schemas if needed
        })
        
        # Parse JSON
        content = response.content.replace("```json", "").replace("```", "").strip()
        suggestions = json.loads(content)
        
        # Validate structure
        valid_suggestions = []
        if isinstance(suggestions, list):
            for s in suggestions:
                if "title" in s and "question" in s:
                    # Clean up question if needed
                    s['question'] = s['question'].strip()
                    valid_suggestions.append(s)
        
        print(f"DEBUG: Generated {len(valid_suggestions)} valid follow-up suggestions", flush=True)
        return {"suggested_queries": valid_suggestions}
        
    except Exception as e:
        print(f"ERROR: Follow-up generation failed: {e}", flush=True)
        return {"suggested_queries": []}

async def validate_queries_node(state: AgentState, mcp_client):
    """Pass-through validation for Natural Language suggestions (no SQL validation needed)."""
    print("DEBUG: NODE validate_queries_node START (Pass-through)", flush=True)
    
    suggestions = state.get("suggested_queries", [])
    print(f"DEBUG: Passing through {len(suggestions)} NL suggestions.", flush=True)
    
    return {"suggested_queries": suggestions, "validation_results": {}}
