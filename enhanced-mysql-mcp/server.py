
from mcp.server.fastmcp import FastMCP
from utils import db
from utils import calculation_tools as calc
import json
import os
import sys

# Add current directory to path just in case
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Create MCP Server
mcp = FastMCP("enhanced-mysql-mcp")

@mcp.tool()
def list_tables() -> str:
    """
    List all tables in the database with their row counts and comments.
    Useful for initial exploration.
    """
    tables = db.get_all_tables_summary()
    return json.dumps(tables, indent=2)

@mcp.tool()
def describe_table(table_name: str) -> str:
    """
    Get detailed information about a specific table including schema, relationships, 
    indexes, and sample data.
    
    Args:
        table_name: Name of the table to describe
    """
    description = db.get_table_description(table_name)
    return json.dumps(description, indent=2, default=str)

@mcp.tool()
def get_table_data(table_name: str, limit: int = 10) -> str:
    """
    Get sample data from a table with optional row limit.
    
    Args:
        table_name: Name of the table
        limit: Number of rows to return (default: 10, max: 100)
    """
    data = db.get_sample_data(table_name, limit)
    stats = db.get_table_stats(table_name)
    
    result = {
        "table": table_name,
        "total_rows": stats.get("row_count", 0),
        "returned_rows": len(data),
        "data": data
    }
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def query_database(query: str) -> str:
    """
    Execute a SELECT query on the database. Only SELECT queries are allowed for security.
    Use this for direct SQL queries when you know exactly what to query.
    
    Args:
        query: The SQL SELECT query to execute
    """
    try:
        df = db.execute_query_df(query)
        result = {
            "rows": df.to_dict(orient='records'),
            "row_count": len(df),
            "columns": list(df.columns)
        }
        return json.dumps(result, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)

@mcp.tool()
def analyze_schema() -> str:
    """
    Get a comprehensive analysis of the entire database schema including all tables,
    relationships, and statistics. Useful for understanding the database structure.
    """
    analysis = db.analyze_full_schema()
    return json.dumps(analysis, indent=2, default=str)


# ============================================================================
# 📊 AGGREGATION CALCULATION TOOLS
# ============================================================================

@mcp.tool()
def calculate_average_nav(scheme_codes: list, start_date: str = None, end_date: str = None) -> str:
    """
    Calculate average NAV for scheme(s) over a time period.
    ALWAYS use this tool instead of calculating averages yourself.
    
    Args:
        scheme_codes: List of scheme codes
        start_date: Start date (YYYY-MM-DD), optional
        end_date: End date (YYYY-MM-DD), optional
    """
    result = calc.calculate_average_nav(scheme_codes, start_date, end_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_rolling_returns(scheme_code: str, periods: list = None, as_of_date: str = None) -> str:
    """
    Calculate rolling returns for specified periods (1y, 3y, 5y).
    ALWAYS use this tool for rolling return calculations.
    
    Args:
        scheme_code: Scheme code
        periods: List of periods like ['1y', '3y', '5y']
        as_of_date: As of date (YYYY-MM-DD), defaults to latest
    """
    if periods is None:
        periods = ['1y', '3y', '5y']
    result = calc.calculate_rolling_returns(scheme_code, periods, as_of_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_category_averages(category_code: str, metric: str = 'incret', as_of_date: str = None) -> str:
    """
    Calculate average metrics grouped by category.
    ALWAYS use this for category-level averages.
    
    Args:
        category_code: Category code
        metric: Metric to average (incret, ytdret, etc.)
        as_of_date: As of date
    """
    result = calc.calculate_category_averages(category_code, metric, as_of_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_percentile_ranking(metric_column: str, table: str = 'mf_annualized_return', percentile: int = 90, order: str = 'top') -> str:
    """
    Calculate top/bottom percentile ranking.
    ALWAYS use this for percentile-based rankings.
    
    Args:
        metric_column: Column to rank by
        table: Table name
        percentile: Percentile threshold (90 = top 10%)
        order: 'top' or 'bottom'
    """
    result = calc.calculate_percentile_ranking(metric_column, table, percentile, order)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_group_statistics(group_by: str, metric: str, table: str, aggregation: str = 'sum') -> str:
    """
    Calculate statistics grouped by a column (AMC, category, etc.).
    ALWAYS use this for grouping and aggregation instead of doing it yourself.
    
    Args:
        group_by: Column to group by
        metric: Metric to aggregate
        table: Table name
        aggregation: 'sum', 'avg', 'count', 'min', 'max'
    """
    result = calc.calculate_group_statistics(group_by, metric, table, aggregation)
    return json.dumps(result, indent=2, default=str)


# ============================================================================
# 📈 PERFORMANCE CALCULATION TOOLS
# ============================================================================

@mcp.tool()
def calculate_cagr(scheme_code: str, start_date: str, end_date: str) -> str:
    """
    Calculate Compound Annual Growth Rate (CAGR).
    ALWAYS use this tool for CAGR calculations.
    
    Args:
        scheme_code: Scheme code
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
    """
    result = calc.calculate_cagr(scheme_code, start_date, end_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_xirr(cash_flows: list) -> str:
    """
    Calculate XIRR (Internal Rate of Return) for irregular cash flows.
    VERY IMPORTANT: ALWAYS use this for SIP/irregular investment return calculations.
    
    Args:
        cash_flows: List of dicts with 'date' (YYYY-MM-DD) and 'amount' (negative for investment, positive for redemption)
    
    Example:
        [{"date": "2023-01-01", "amount": -10000}, {"date": "2023-06-01", "amount": -10000}, {"date": "2024-01-01", "amount": 25000}]
    """
    result = calc.calculate_xirr(cash_flows)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_drawdown(scheme_code: str, start_date: str = None, end_date: str = None) -> str:
    """
    Calculate maximum drawdown and current drawdown.
    ALWAYS use this for drawdown analysis.
    
    Args:
        scheme_code: Scheme code
        start_date: Start date (YYYY-MM-DD), optional
        end_date: End date (YYYY-MM-DD), optional
    """
    result = calc.calculate_drawdown(scheme_code, start_date, end_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_volatility(scheme_code: str, period_days: int = 365, as_of_date: str = None) -> str:
    """
    Calculate volatility (standard deviation of returns).
    ALWAYS use this for volatility/risk calculations.
    
    Args:
        scheme_code: Scheme code
        period_days: Period in days
        as_of_date: As of date
    """
    result = calc.calculate_volatility(scheme_code, period_days, as_of_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_sharpe_ratio(scheme_code: str, risk_free_rate: float = 6.5, period_days: int = 365, as_of_date: str = None) -> str:
    """
    Calculate Sharpe Ratio (risk-adjusted return).
    ALWAYS use this for Sharpe ratio calculations.
    
    Args:
        scheme_code: Scheme code
        risk_free_rate: Risk-free rate (annual %)
        period_days: Period for calculation
        as_of_date: As of date
    """
    result = calc.calculate_sharpe_ratio(scheme_code, risk_free_rate, period_days, as_of_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_sortino_ratio(scheme_code: str, risk_free_rate: float = 6.5, period_days: int = 365, as_of_date: str = None) -> str:
    """
    Calculate Sortino Ratio (downside risk-adjusted return).
    ALWAYS use this for Sortino ratio calculations.
    
    Args:
        scheme_code: Scheme code
        risk_free_rate: Risk-free rate (annual %)
        period_days: Period for calculation
        as_of_date: As of date
    """
    result = calc.calculate_sortino_ratio(scheme_code, risk_free_rate, period_days, as_of_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_alpha_beta(scheme_code: str, benchmark_code: str, period_days: int = 365, as_of_date: str = None) -> str:
    """
    Calculate Alpha and Beta vs benchmark.
    ALWAYS use this for alpha/beta calculations.
    
    Args:
        scheme_code: Scheme code
        benchmark_code: Benchmark index code
        period_days: Period for calculation
        as_of_date: As of date
    """
    result = calc.calculate_alpha_beta(scheme_code, benchmark_code, period_days, as_of_date)
    return json.dumps(result, indent=2, default=str)


# ============================================================================
# ⚖️ COMPARISON CALCULATION TOOLS
# ============================================================================

@mcp.tool()
def compare_fund_vs_benchmark(scheme_code: str, benchmark_code: str, periods: list = None) -> str:
    """
    Compare fund performance against benchmark.
    ALWAYS use this for fund vs benchmark comparisons.
    
    Args:
        scheme_code: Scheme code
        benchmark_code: Benchmark index code
        periods: List of periods like ['1y', '3y', '5y']
    """
    if periods is None:
        periods = ['1y', '3y', '5y']
    result = calc.compare_fund_vs_benchmark(scheme_code, benchmark_code, periods)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def compare_fund_vs_category(scheme_code: str, category_code: str, as_of_date: str = None) -> str:
    """
    Compare fund vs category average.
    ALWAYS use this for fund vs category comparisons.
    
    Args:
        scheme_code: Scheme code
        category_code: Category code
        as_of_date: As of date
    """
    result = calc.compare_fund_vs_category(scheme_code, category_code, as_of_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def rank_multiple_funds(scheme_codes: list, metric: str = '1yearret', order: str = 'desc') -> str:
    """
    Rank multiple funds by a metric.
    ALWAYS use this for ranking funds.
    
    Args:
        scheme_codes: List of scheme codes
        metric: Metric to rank by
        order: 'desc' or 'asc'
    """
    result = calc.rank_multiple_funds(scheme_codes, metric, order)
    return json.dumps(result, indent=2, default=str)


# ============================================================================
# 🧮 SCENARIO CALCULATION TOOLS
# ============================================================================

@mcp.tool()
def calculate_sip_returns(scheme_code: str, monthly_amount: float, start_date: str, end_date: str = None, step_up_percent: float = 0) -> str:
    """
    Calculate SIP investment returns with optional step-up.
    ALWAYS use this for SIP return calculations.
    
    Args:
        scheme_code: Scheme code
        monthly_amount: Monthly SIP amount
        start_date: SIP start date (YYYY-MM-DD)
        end_date: SIP end date (defaults to latest)
        step_up_percent: Annual step-up percentage
    """
    result = calc.calculate_sip_returns(scheme_code, monthly_amount, start_date, end_date, step_up_percent)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_lumpsum_growth(scheme_code: str, investment_amount: float, start_date: str, end_date: str = None) -> str:
    """
    Calculate lumpsum investment growth.
    ALWAYS use this for lumpsum investment calculations.
    
    Args:
        scheme_code: Scheme code
        investment_amount: Lumpsum amount
        start_date: Investment date (YYYY-MM-DD)
        end_date: Redemption date (defaults to latest)
    """
    result = calc.calculate_lumpsum_growth(scheme_code, investment_amount, start_date, end_date)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_inflation_adjusted_returns(scheme_code: str, start_date: str, end_date: str = None, inflation_rate: float = 6.0) -> str:
    """
    Calculate inflation-adjusted (real) returns.
    ALWAYS use this for real return calculations.
    
    Args:
        scheme_code: Scheme code
        start_date: Start date
        end_date: End date
        inflation_rate: Annual inflation rate (%), default 6%
    """
    result = calc.calculate_inflation_adjusted_returns(scheme_code, start_date, end_date, inflation_rate)
    return json.dumps(result, indent=2, default=str)

@mcp.tool()
def calculate_future_value(current_value: float, expected_return_percent: float, years: int) -> str:
    """
    Project future value with expected return.
    ALWAYS use this for future value projections.
    
    Args:
        current_value: Current investment value
        expected_return_percent: Expected annual return (%)
        years: Number of years
    """
    result = calc.calculate_future_value(current_value, expected_return_percent, years)
    return json.dumps(result, indent=2, default=str)


if __name__ == "__main__":
    mcp.run()
