"""
Calculation Tools for Financial Analysis
Provides dedicated calculation functions to be exposed as MCP tools.
The LLM should ALWAYS call these tools instead of performing calculations directly.
"""

import pandas as pd
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime, timedelta
import numpy as np
from .db import execute_query_df


# ============================================================================
# 📊 AGGREGATION TOOLS
# ============================================================================

def calculate_average_nav(
    scheme_codes: List[str],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate average NAV for scheme(s) over a time period.
    
    Args:
        scheme_codes: List of scheme codes
        start_date: Start date (YYYY-MM-DD), optional
        end_date: End date (YYYY-MM-DD), optional
        
    Returns:
        Dictionary with average NAV per scheme
    """
    scheme_list = "','".join(scheme_codes)
    
    query = f"""
        SELECT 
            schemecode,
            AVG(CAST(c_nav AS DECIMAL(10,4))) as avg_nav,
            MIN(CAST(c_nav AS DECIMAL(10,4))) as min_nav,
            MAX(CAST(c_nav AS DECIMAL(10,4))) as max_nav,
            COUNT(*) as data_points
        FROM mf_return
        WHERE schemecode IN ('{scheme_list}')
    """
    
    if start_date:
        query += f" AND c_date >= '{start_date}'"
    if end_date:
        query += f" AND c_date <= '{end_date}'"
    
    query += " GROUP BY schemecode"
    
    df = execute_query_df(query)
    
    return {
        "results": df.to_dict(orient='records'),
        "count": len(df)
    }


def calculate_rolling_returns(
    scheme_code: str,
    periods: List[str] = ['1y', '3y', '5y'],
    as_of_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate rolling returns for specified periods (1y, 3y, 5y).
    
    Args:
        scheme_code: Scheme code
        periods: List of periods ('1y', '3y', '5y')
        as_of_date: As of date (YYYY-MM-DD), defaults to latest
        
    Returns:
        Dictionary with rolling returns for each period
    """
    if not as_of_date:
        # Get latest date
        date_query = f"SELECT MAX(c_date) as max_date FROM mf_annualized_return WHERE schemecode = '{scheme_code}'"
        as_of_date = execute_query_df(date_query).iloc[0]['max_date']
    
    query = f"""
        SELECT 
            schemecode,
            c_date,
            CAST(1yearret AS DECIMAL(10,4)) as return_1y,
            CAST(3yearret AS DECIMAL(10,4)) as return_3y,
            CAST(5yearret AS DECIMAL(10,4)) as return_5y
        FROM mf_annualized_return
        WHERE schemecode = '{scheme_code}'
        AND c_date = '{as_of_date}'
    """
    
    df = execute_query_df(query)
    
    if df.empty:
        return {"error": "No data found for the specified scheme and date"}
    
    result = df.iloc[0].to_dict()
    
    return {
        "scheme_code": scheme_code,
        "as_of_date": str(as_of_date),
        "rolling_returns": result
    }


def calculate_category_averages(
    category_code: str,
    metric: str = 'incret',
    as_of_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate average metrics grouped by category.
    
    Args:
        category_code: Category code (classcode)
        metric: Metric to average (incret, ytdret, etc.)
        as_of_date: As of date, defaults to latest
        
    Returns:
        Category average metrics
    """
    if not as_of_date:
        date_query = "SELECT MAX(date) as max_date FROM category_wise_return"
        as_of_date = execute_query_df(date_query).iloc[0]['max_date']
    
    query = f"""
        SELECT 
            classcode,
            classname,
            date,
            CAST({metric} AS DECIMAL(10,4)) as avg_value
        FROM category_wise_return
        WHERE classcode = '{category_code}'
        AND date = '{as_of_date}'
    """
    
    df = execute_query_df(query)
    
    return {
        "category": category_code,
        "metric": metric,
        "as_of_date": str(as_of_date),
        "average": df.to_dict(orient='records')
    }


def calculate_percentile_ranking(
    metric_column: str,
    table: str = 'mf_annualized_return',
    percentile: int = 90,
    order: str = 'top'
) -> Dict[str, Any]:
    """
    Calculate top/bottom percentile ranking.
    
    Args:
        metric_column: Column to rank by
        table: Table name
        percentile: Percentile threshold (default 90 for top 10%)
        order: 'top' or 'bottom'
        
    Returns:
        Schemes in the specified percentile
    """
    direction = 'DESC' if order == 'top' else 'ASC'
    
    query = f"""
        SELECT 
            schemecode,
            CAST({metric_column} AS DECIMAL(10,4)) as metric_value,
            PERCENT_RANK() OVER (ORDER BY CAST({metric_column} AS DECIMAL(10,4)) DESC) * 100 as percentile_rank
        FROM {table}
        WHERE {metric_column} IS NOT NULL
        ORDER BY metric_value {direction}
    """
    
    df = execute_query_df(query)
    
    # Filter by percentile
    if order == 'top':
        filtered_df = df[df['percentile_rank'] <= (100 - percentile)]
    else:
        filtered_df = df[df['percentile_rank'] >= percentile]
    
    return {
        "total_schemes": len(df),
        "percentile": percentile,
        "order": order,
        "results": filtered_df.to_dict(orient='records')
    }


def calculate_group_statistics(
    group_by: str,
    metric: str,
    table: str,
    aggregation: str = 'sum'
) -> Dict[str, Any]:
    """
    Calculate statistics grouped by a column (AMC, category, etc.).
    
    Args:
        group_by: Column to group by (e.g., 'amc_code')
        metric: Metric to aggregate
        table: Table name
        aggregation: 'sum', 'avg', 'count', 'min', 'max'
        
    Returns:
        Grouped statistics
    """
    agg_func = aggregation.upper()
    
    query = f"""
        SELECT 
            {group_by},
            {agg_func}(CAST({metric} AS DECIMAL(20,2))) as {aggregation}_value,
            COUNT(*) as record_count
        FROM {table}
        WHERE {metric} IS NOT NULL
        GROUP BY {group_by}
        ORDER BY {aggregation}_value DESC
    """
    
    df = execute_query_df(query)
    
    return {
        "group_by": group_by,
        "metric": metric,
        "aggregation": aggregation,
        "results": df.to_dict(orient='records')
    }


# ============================================================================
# 📈 PERFORMANCE TOOLS
# ============================================================================

def calculate_cagr(
    scheme_code: str,
    start_date: str,
    end_date: str
) -> Dict[str, Any]:
    """
    Calculate Compound Annual Growth Rate (CAGR).
    
    Args:
        scheme_code: Scheme code
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        
    Returns:
        CAGR calculation result
    """
    query = f"""
        SELECT 
            c_date as date,
            CAST(c_nav AS DECIMAL(10,4)) as nav
        FROM mf_return
        WHERE schemecode = '{scheme_code}'
        AND c_date IN ('{start_date}', '{end_date}')
        ORDER BY c_date
    """
    
    df = execute_query_df(query)
    
    if len(df) < 2:
        return {"error": "Insufficient data points for CAGR calculation"}
    
    start_nav = float(df.iloc[0]['nav'])
    end_nav = float(df.iloc[-1]['nav'])
    start = pd.to_datetime(df.iloc[0]['date'])
    end = pd.to_datetime(df.iloc[-1]['date'])
    
    years = (end - start).days / 365.25
    
    if years <= 0 or start_nav <= 0:
        return {"error": "Invalid data for CAGR calculation"}
    
    cagr = (pow(end_nav / start_nav, 1/years) - 1) * 100
    
    return {
        "scheme_code": scheme_code,
        "start_date": str(start_date),
        "end_date": str(end_date),
        "start_nav": start_nav,
        "end_nav": end_nav,
        "years": round(years, 2),
        "cagr_percent": round(cagr, 2)
    }


def calculate_xirr(
    cash_flows: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Calculate XIRR (Internal Rate of Return) for irregular cash flows.
    
    Args:
        cash_flows: List of {date: 'YYYY-MM-DD', amount: float} dicts
                   Negative for investments, positive for redemptions
    
    Returns:
        XIRR percentage
    """
    if len(cash_flows) < 2:
        return {"error": "At least 2 cash flows required"}
    
    # Convert to pandas for calculation
    df = pd.DataFrame(cash_flows)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')
    
    # XIRR calculation using Newton-Raphson method
    def xirr_func(rate, cash_flows_df):
        base_date = cash_flows_df.iloc[0]['date']
        npv = 0
        for _, row in cash_flows_df.iterrows():
            days = (row['date'] - base_date).days
            npv += row['amount'] / pow(1 + rate, days / 365.0)
        return npv
    
    # Newton-Raphson iteration
    rate = 0.1  # Initial guess
    epsilon = 0.0001
    max_iterations = 100
    
    for _ in range(max_iterations):
        npv = xirr_func(rate, df)
        
        # Calculate derivative
        npv_deriv = 0
        base_date = df.iloc[0]['date']
        for _, row in df.iterrows():
            days = (row['date'] - base_date).days
            npv_deriv -= row['amount'] * days / 365.0 / pow(1 + rate, days / 365.0 + 1)
        
        if abs(npv) < epsilon:
            break
            
        if npv_deriv == 0:
            return {"error": "XIRR calculation failed (derivative is zero)"}
        
        rate = rate - npv / npv_deriv
    
    return {
        "xirr_percent": round(rate * 100, 2),
        "cash_flow_count": len(cash_flows),
        "period_days": (df.iloc[-1]['date'] - df.iloc[0]['date']).days
    }


def calculate_drawdown(
    scheme_code: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate maximum drawdown and current drawdown.
    
    Args:
        scheme_code: Scheme code
        start_date: Start date (YYYY-MM-DD), optional
        end_date: End date (YYYY-MM-DD), optional
        
    Returns:
        Drawdown metrics
    """
    query = f"""
        SELECT 
            c_date as date,
            CAST(c_nav AS DECIMAL(10,4)) as nav
        FROM mf_return
        WHERE schemecode = '{scheme_code}'
    """
    
    if start_date:
        query += f" AND c_date >= '{start_date}'"
    if end_date:
        query += f" AND c_date <= '{end_date}'"
    
    query += " ORDER BY c_date"
    
    df = execute_query_df(query)
    
    if df.empty:
        return {"error": "No data found"}
    
    df['nav'] = df['nav'].astype(float)
    df['cummax'] = df['nav'].cummax()
    df['drawdown'] = (df['nav'] - df['cummax']) / df['cummax'] * 100
    
    max_drawdown_idx = df['drawdown'].idxmin()
    max_drawdown = df.loc[max_drawdown_idx]
    
    current_drawdown = df.iloc[-1]['drawdown']
    
    return {
        "scheme_code": scheme_code,
        "max_drawdown_percent": round(float(max_drawdown['drawdown']), 2),
        "max_drawdown_date": str(max_drawdown['date']),
        "current_drawdown_percent": round(float(current_drawdown), 2),
        "current_nav": float(df.iloc[-1]['nav']),
        "current_peak_nav": float(df.iloc[-1]['cummax'])
    }


def calculate_volatility(
    scheme_code: str,
    period_days: int = 365,
    as_of_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate volatility (standard deviation of returns).
    
    Args:
        scheme_code: Scheme code
        period_days: Period in days for calculation
        as_of_date: As of date, defaults to latest
        
    Returns:
        Volatility metrics
    """
    if not as_of_date:
        date_query = f"SELECT MAX(c_date) as max_date FROM mf_return WHERE schemecode = '{scheme_code}'"
        result = execute_query_df(date_query)
        as_of_date = result.iloc[0]['max_date']
    
    start_date = pd.to_datetime(as_of_date) - timedelta(days=period_days)
    
    query = f"""
        SELECT 
            c_date as date,
            CAST(1dayret AS DECIMAL(10,4)) as daily_return
        FROM mf_return
        WHERE schemecode = '{scheme_code}'
        AND c_date >= '{start_date}'
        AND c_date <= '{as_of_date}'
        AND 1dayret IS NOT NULL
        ORDER BY c_date
    """
    
    df = execute_query_df(query)
    
    if df.empty:
        return {"error": "No return data found"}
    
    returns = df['daily_return'].astype(float)
    
    volatility_daily = returns.std()
    volatility_annual = volatility_daily * np.sqrt(252)  # Annualized
    
    return {
        "scheme_code": scheme_code,
        "period_days": period_days,
        "as_of_date": str(as_of_date),
        "volatility_daily_percent": round(float(volatility_daily), 4),
        "volatility_annual_percent": round(float(volatility_annual), 2),
        "data_points": len(df)
    }


def calculate_sharpe_ratio(
    scheme_code: str,
    risk_free_rate: float = 6.5,
    period_days: int = 365,
    as_of_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate Sharpe Ratio (risk-adjusted return).
    
    Args:
        scheme_code: Scheme code
        risk_free_rate: Risk-free rate (annual %), default 6.5%
        period_days: Period for calculation
        as_of_date: As of date
        
    Returns:
        Sharpe ratio
    """
    # Get return
    return_query = f"""
        SELECT CAST(1yearret AS DECIMAL(10,4)) as annual_return
        FROM mf_annualized_return
        WHERE schemecode = '{scheme_code}'
        ORDER BY c_date DESC
        LIMIT 1
    """
    
    return_df = execute_query_df(return_query)
    
    if return_df.empty:
        return {"error": "No return data found"}
    
    annual_return = float(return_df.iloc[0]['annual_return'])
    
    # Get volatility
    vol_result = calculate_volatility(scheme_code, period_days, as_of_date)
    
    if 'error' in vol_result:
        return vol_result
    
    volatility = vol_result['volatility_annual_percent']
    
    if volatility == 0:
        return {"error": "Volatility is zero"}
    
    sharpe = (annual_return - risk_free_rate) / volatility
    
    return {
        "scheme_code": scheme_code,
        "annual_return_percent": round(annual_return, 2),
        "risk_free_rate_percent": risk_free_rate,
        "volatility_annual_percent": round(volatility, 2),
        "sharpe_ratio": round(sharpe, 2)
    }


def calculate_sortino_ratio(
    scheme_code: str,
    risk_free_rate: float = 6.5,
    period_days: int = 365,
    as_of_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate Sortino Ratio (downside risk-adjusted return).
    
    Args:
        scheme_code: Scheme code
        risk_free_rate: Risk-free rate (annual %)
        period_days: Period for calculation
        as_of_date: As of date
        
    Returns:
        Sortino ratio
    """
    if not as_of_date:
        date_query = f"SELECT MAX(c_date) as max_date FROM mf_return WHERE schemecode = '{scheme_code}'"
        result = execute_query_df(date_query)
        as_of_date = result.iloc[0]['max_date']
    
    start_date = pd.to_datetime(as_of_date) - timedelta(days=period_days)
    
    # Get returns
    query = f"""
        SELECT 
            CAST(1dayret AS DECIMAL(10,4)) as daily_return
        FROM mf_return
        WHERE schemecode = '{scheme_code}'
        AND c_date >= '{start_date}'
        AND c_date <= '{as_of_date}'
        AND 1dayret IS NOT NULL
    """
    
    df = execute_query_df(query)
    
    if df.empty:
        return {"error": "No return data found"}
    
    returns = df['daily_return'].astype(float)
    
    # Calculate downside deviation (only negative returns)
    negative_returns = returns[returns < 0]
    downside_deviation = negative_returns.std() * np.sqrt(252)  # Annualized
    
    # Get annual return
    return_query = f"""
        SELECT CAST(1yearret AS DECIMAL(10,4)) as annual_return
        FROM mf_annualized_return
        WHERE schemecode = '{scheme_code}'
        ORDER BY c_date DESC
        LIMIT 1
    """
    
    return_df = execute_query_df(return_query)
    annual_return = float(return_df.iloc[0]['annual_return'])
    
    if downside_deviation == 0:
        return {"error": "Downside deviation is zero"}
    
    sortino = (annual_return - risk_free_rate) / downside_deviation
    
    return {
        "scheme_code": scheme_code,
        "annual_return_percent": round(annual_return, 2),
        "risk_free_rate_percent": risk_free_rate,
        "downside_deviation_percent": round(float(downside_deviation), 2),
        "sortino_ratio": round(sortino, 2)
    }


def calculate_alpha_beta(
    scheme_code: str,
    benchmark_code: str,
    period_days: int = 365,
    as_of_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate Alpha and Beta vs benchmark.
    
    Args:
        scheme_code: Scheme code
        benchmark_code: Benchmark index code
        period_days: Period for calculation
        as_of_date: As of date
        
    Returns:
        Alpha and Beta values
    """
    if not as_of_date:
        date_query = f"SELECT MAX(c_date) as max_date FROM mf_return WHERE schemecode = '{scheme_code}'"
        result = execute_query_df(date_query)
        as_of_date = result.iloc[0]['max_date']
    
    start_date = pd.to_datetime(as_of_date) - timedelta(days=period_days)
    
    # Get scheme returns
    scheme_query = f"""
        SELECT 
            c_date as date,
            CAST(1dayret AS DECIMAL(10,4)) as return_pct
        FROM mf_return
        WHERE schemecode = '{scheme_code}'
        AND c_date >= '{start_date}'
        AND c_date <= '{as_of_date}'
        AND 1dayret IS NOT NULL
    """
    
    scheme_df = execute_query_df(scheme_query)
    
    # Get benchmark returns
    benchmark_query = f"""
        SELECT 
            date,
            CAST(incret AS DECIMAL(10,4)) as return_pct
        FROM benchmark_indices_absolute_return
        WHERE index_code = '{benchmark_code}'
        AND date >= '{start_date}'
        AND date <= '{as_of_date}'
    """
    
    benchmark_df = execute_query_df(benchmark_query)
    
    # Merge on date
    merged = pd.merge(
        scheme_df, 
        benchmark_df, 
        on='date', 
        suffixes=('_scheme', '_benchmark')
    )
    
    if len(merged) < 30:
        return {"error": "Insufficient overlapping data points"}
    
    x = merged['return_pct_benchmark'].astype(float).values
    y = merged['return_pct_scheme'].astype(float).values
    
    # Calculate beta (slope of regression)
    covariance = np.cov(x, y)[0][1]
    variance = np.var(x)
    
    if variance == 0:
        return {"error": "Benchmark variance is zero"}
    
    beta = covariance / variance
    
    # Calculate alpha
    mean_scheme_return = np.mean(y)
    mean_benchmark_return = np.mean(x)
    alpha = mean_scheme_return - (beta * mean_benchmark_return)
    
    # Annualize alpha
    alpha_annual = alpha * 252
    
    return {
        "scheme_code": scheme_code,
        "benchmark_code": benchmark_code,
        "period_days": period_days,
        "alpha_annual_percent": round(float(alpha_annual), 2),
        "beta": round(float(beta), 2),
        "data_points": len(merged)
    }


# ============================================================================
# ⚖️ COMPARISON TOOLS
# ============================================================================

def compare_fund_vs_benchmark(
    scheme_code: str,
    benchmark_code: str,
    periods: List[str] = ['1y', '3y', '5y']
) -> Dict[str, Any]:
    """
    Compare fund performance against benchmark.
    
    Args:
        scheme_code: Scheme code
        benchmark_code: Benchmark index code
        periods: List of periods to compare
        
    Returns:
        Comparison results
    """
    # Get fund returns
    fund_query = f"""
        SELECT 
            CAST(1yearret AS DECIMAL(10,4)) as return_1y,
            CAST(3yearret AS DECIMAL(10,4)) as return_3y,
            CAST(5yearret AS DECIMAL(10,4)) as return_5y
        FROM mf_annualized_return
        WHERE schemecode = '{scheme_code}'
        ORDER BY c_date DESC
        LIMIT 1
    """
    
    fund_df = execute_query_df(fund_query)
    
    # Get benchmark returns
    benchmark_query = f"""
        SELECT 
            CAST(incret AS DECIMAL(10,4)) as return_1y
        FROM benchmark_indices_annualized_return
        WHERE index_code = '{benchmark_code}'
        ORDER BY date DESC
        LIMIT 1
    """
    
    benchmark_df = execute_query_df(benchmark_query)
    
    if fund_df.empty or benchmark_df.empty:
        return {"error": "Data not found"}
    
    results = []
    for period in periods:
        col_name = f'return_{period}'
        if col_name in fund_df.columns:
            fund_return = float(fund_df.iloc[0][col_name]) if not pd.isna(fund_df.iloc[0][col_name]) else None
            # Note: benchmark might not have all periods
            benchmark_return = float(benchmark_df.iloc[0]['return_1y']) if period == '1y' else None
            
            if fund_return is not None and benchmark_return is not None:
                outperformance = fund_return - benchmark_return
            else:
                outperformance = None
            
            results.append({
                "period": period,
                "fund_return_percent": fund_return,
                "benchmark_return_percent": benchmark_return,
                "outperformance_percent": round(outperformance, 2) if outperformance else None
            })
    
    return {
        "scheme_code": scheme_code,
        "benchmark_code": benchmark_code,
        "comparisons": results
    }


def compare_fund_vs_category(
    scheme_code: str,
    category_code: str,
    as_of_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Compare fund vs category average.
    
    Args:
        scheme_code: Scheme code
        category_code: Category code
        as_of_date: As of date
        
    Returns:
        Comparison results
    """
    # Get fund return
    fund_query = f"""
        SELECT 
            CAST(incret AS DECIMAL(10,4)) as fund_return
        FROM mf_annualized_return
        WHERE schemecode = '{scheme_code}'
        ORDER BY c_date DESC
        LIMIT 1
    """
    
    fund_df = execute_query_df(fund_query)
    
    # Get category average
    category_result = calculate_category_averages(category_code, 'incret', as_of_date)
    
    if fund_df.empty or 'error' in category_result:
        return {"error": "Data not found"}
    
    fund_return = float(fund_df.iloc[0]['fund_return'])
    category_avg = float(category_result['average'][0]['avg_value'])
    
    outperformance = fund_return - category_avg
    
    return {
        "scheme_code": scheme_code,
        "category_code": category_code,
        "fund_return_percent": round(fund_return, 2),
        "category_avg_percent": round(category_avg, 2),
        "outperformance_percent": round(outperformance, 2)
    }


def rank_multiple_funds(
    scheme_codes: List[str],
    metric: str = '1yearret',
    order: str = 'desc'
) -> Dict[str, Any]:
    """
    Rank multiple funds by a metric.
    
    Args:
        scheme_codes: List of scheme codes
        metric: Metric to rank by
        order: 'desc' or 'asc'
        
    Returns:
        Ranked list of funds
    """
    scheme_list = "','".join(scheme_codes)
    direction = 'DESC' if order == 'desc' else 'ASC'
    
    query = f"""
        SELECT 
            schemecode,
            CAST({metric} AS DECIMAL(10,4)) as metric_value,
            RANK() OVER (ORDER BY CAST({metric} AS DECIMAL(10,4)) DESC) as rank_position
        FROM mf_annualized_return
        WHERE schemecode IN ('{scheme_list}')
        AND {metric} IS NOT NULL
        ORDER BY metric_value {direction}
    """
    
    df = execute_query_df(query)
    
    return {
        "metric": metric,
        "total_funds": len(df),
        "rankings": df.to_dict(orient='records')
    }


# ============================================================================
# 🧮 SCENARIO TOOLS
# ============================================================================

def calculate_sip_returns(
    scheme_code: str,
    monthly_amount: float,
    start_date: str,
    end_date: Optional[str] = None,
    step_up_percent: float = 0
) -> Dict[str, Any]:
    """
    Calculate SIP investment returns.
    
    Args:
        scheme_code: Scheme code
        monthly_amount: Monthly SIP amount
        start_date: SIP start date (YYYY-MM-DD)
        end_date: SIP end date (defaults to latest NAV date)
        step_up_percent: Annual step-up percentage
        
    Returns:
        SIP return calculation
    """
    if not end_date:
        date_query = f"SELECT MAX(c_date) as max_date FROM mf_return WHERE schemecode = '{scheme_code}'"
        result = execute_query_df(date_query)
        end_date = result.iloc[0]['max_date']
    
    # Get NAV on first day of each month
    query = f"""
        SELECT 
            DATE_FORMAT(c_date, '%Y-%m-01') as month_start,
            MIN(c_date) as actual_date,
            CAST(c_nav AS DECIMAL(10,4)) as nav
        FROM mf_return
        WHERE schemecode = '{scheme_code}'
        AND c_date >= '{start_date}'
        AND c_date <= '{end_date}'
        GROUP BY month_start
        ORDER BY month_start
    """
    
    df = execute_query_df(query)
    
    if df.empty:
        return {"error": "No NAV data found for the period"}
    
    # Calculate SIP
    total_invested = 0
    total_units = 0
    current_monthly_amount = monthly_amount
    
    for idx, row in df.iterrows():
        # Apply step-up annually
        year_diff = (pd.to_datetime(row['actual_date']) - pd.to_datetime(start_date)).days / 365.25
        if step_up_percent > 0 and year_diff >= 1:
            current_monthly_amount = monthly_amount * pow(1 + step_up_percent/100, int(year_diff))
        
        nav = float(row['nav'])
        units = current_monthly_amount / nav
        total_units += units
        total_invested += current_monthly_amount
    
    # Current value
    final_nav = float(df.iloc[-1]['nav'])
    current_value = total_units * final_nav
    
    # Returns
    absolute_return = current_value - total_invested
    return_percent = (absolute_return / total_invested) * 100 if total_invested > 0 else 0
    
    # XIRR calculation
    cash_flows = [
        {"date": row['actual_date'], "amount": -current_monthly_amount}
        for _, row in df.iterrows()
    ]
    cash_flows.append({"date": df.iloc[-1]['actual_date'], "amount": current_value})
    
    xirr_result = calculate_xirr(cash_flows)
    
    return {
        "scheme_code": scheme_code,
        "monthly_amount": monthly_amount,
        "step_up_percent": step_up_percent,
        "start_date": str(start_date),
        "end_date": str(end_date),
        "installments": len(df),
        "total_invested": round(total_invested, 2),
        "current_value": round(current_value, 2),
        "absolute_return": round(absolute_return, 2),
        "return_percent": round(return_percent, 2),
        "xirr_percent": xirr_result.get('xirr_percent')
    }


def calculate_lumpsum_growth(
    scheme_code: str,
    investment_amount: float,
    start_date: str,
    end_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculate lumpsum investment growth.
    
    Args:
        scheme_code: Scheme code
        investment_amount: Lumpsum amount
        start_date: Investment date (YYYY-MM-DD)
        end_date: Redemption date (defaults to latest)
        
    Returns:
        Lumpsum growth calculation
    """
    if not end_date:
        date_query = f"SELECT MAX(c_date) as max_date FROM mf_return WHERE schemecode = '{scheme_code}'"
        result = execute_query_df(date_query)
        end_date = result.iloc[0]['max_date']
    
    query = f"""
        SELECT 
            c_date as date,
            CAST(c_nav AS DECIMAL(10,4)) as nav
        FROM mf_return
        WHERE schemecode = '{scheme_code}'
        AND c_date IN (
            (SELECT MIN(c_date) FROM mf_return WHERE schemecode = '{scheme_code}' AND c_date >= '{start_date}'),
            (SELECT MAX(c_date) FROM mf_return WHERE schemecode = '{scheme_code}' AND c_date <= '{end_date}')
        )
        ORDER BY c_date
    """
    
    df = execute_query_df(query)
    
    if len(df) < 2:
        return {"error": "Insufficient data"}
    
    start_nav = float(df.iloc[0]['nav'])
    end_nav = float(df.iloc[-1]['nav'])
    actual_start_date = df.iloc[0]['date']
    actual_end_date = df.iloc[-1]['date']
    
    units = investment_amount / start_nav
    current_value = units * end_nav
    absolute_return = current_value - investment_amount
    return_percent = (absolute_return / investment_amount) * 100
    
    # Calculate CAGR
    cagr_result = calculate_cagr(scheme_code, str(actual_start_date), str(actual_end_date))
    
    return {
        "scheme_code": scheme_code,
        "investment_amount": investment_amount,
        "start_date": str(actual_start_date),
        "end_date": str(actual_end_date),
        "start_nav": start_nav,
        "end_nav": end_nav,
        "units_purchased": round(units, 4),
        "current_value": round(current_value, 2),
        "absolute_return": round(absolute_return, 2),
        "return_percent": round(return_percent, 2),
        "cagr_percent": cagr_result.get('cagr_percent')
    }


def calculate_inflation_adjusted_returns(
    scheme_code: str,
    start_date: str,
    end_date: Optional[str] = None,
    inflation_rate: float = 6.0
) -> Dict[str, Any]:
    """
    Calculate inflation-adjusted (real) returns.
    
    Args:
        scheme_code: Scheme code
        start_date: Start date
        end_date: End date
        inflation_rate: Annual inflation rate (%), default 6%
        
    Returns:
        Real returns after inflation
    """
    # Get nominal CAGR
    cagr_result = calculate_cagr(scheme_code, start_date, end_date or 'latest')
    
    if 'error' in cagr_result:
        return cagr_result
    
    nominal_return = cagr_result['cagr_percent']
    
    # Real return = ((1 + nominal) / (1 + inflation)) - 1
    real_return = ((1 + nominal_return/100) / (1 + inflation_rate/100) - 1) * 100
    
    return {
        "scheme_code": scheme_code,
        "start_date": start_date,
        "end_date": cagr_result['end_date'],
        "nominal_return_percent": round(nominal_return, 2),
        "inflation_rate_percent": inflation_rate,
        "real_return_percent": round(real_return, 2)
    }


def calculate_future_value(
    current_value: float,
    expected_return_percent: float,
    years: int
) -> Dict[str, Any]:
    """
    Project future value with expected return.
    
    Args:
        current_value: Current investment value
        expected_return_percent: Expected annual return (%)
        years: Number of years
        
    Returns:
        Projected future value
    """
    rate = expected_return_percent / 100
    future_value = current_value * pow(1 + rate, years)
    total_gain = future_value - current_value
    
    return {
        "current_value": current_value,
        "expected_return_percent": expected_return_percent,
        "years": years,
        "projected_future_value": round(future_value, 2),
        "projected_gain": round(total_gain, 2)
    }
