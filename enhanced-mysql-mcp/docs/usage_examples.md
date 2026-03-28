# Usage Examples

This document provides various scenarios and examples for using the Enhanced MySQL MCP Server.

## 1. Basic Data Retrieval

The server excels at converting natural language questions into precise SQL queries.

**User Prompt:**
> "Show me the top 5 Asset Management Companies (AMCs) sorted by their Assets Under Management (AUM)."

**Agent Action:**
1.  **Identifies Tables**: Finds `amc_master` and `amc_aum` tables.
2.  **Generates SQL**:
    ```sql
    SELECT a.amc_name, sum(b.total_aum) as total_aum 
    FROM amc_master a 
    JOIN amc_aum b ON a.amc_code = b.amc_code 
    GROUP BY a.amc_name 
    ORDER BY total_aum DESC 
    LIMIT 5;
    ```
3.  **Result**: Returns a JSON list of AMCs and their AUM.

---

## 2. Automatic Chart Generation

The agent automatically detects when to visualize data.

**User Prompt:**
> "Compare the AUM distribution of the top 5 scheme categories as a pie chart."

**Agent Action:**
1.  **Identifies Tables**: `scheme_master`, `average_scheme_aum`.
2.  **Generates SQL**: Aggregates AUM by category.
3.  **visualization Check**: Detects that the user asked for a "pie chart" or that the data is categorical with numerical values suitable for distribution.
4.  **Generates Chart**: Creates a pie chart image using Matplotlib.
5.  **Result**: Returns the path to the generated image file (e.g., `.../charts/chart_a1b2c3d4.png`).

---

## 3. Complex Multi-Table Analysis

**User Prompt:**
> "Which fund managers manage schemes with the highest average returns in the 'Equity' category?"

**Agent Action:**
1.  **Identifies Tables**: `scheme_master`, `fund_manager_master`, `scheme_fund_manager_map`, `scheme_returns`.
2.  **Generates SQL**: Performs complex JOINs across 4 tables.
3.  **Correction Loop**: If the initial query fails (e.g., ambiguous column name), the agent reads the error, corrects the SQL, and tries again.

## 4. Schema Exploration

**User Prompt:**
> "What information do we have about fund managers?"

**Agent Action:**
1.  **Analysis**: Recognizes a general question about schema/content.
2.  **Schema Lookup**: Retrieves the schema for `fund_manager_master`.
3.  **Synthesis**: "We have the `fund_manager_master` table which contains columns for `manager_name`, `qualification`, `experience_years`, and `joining_date`."

## Tips for Best Results

*   **Be Specific**: "Show me the trend of AUM over time" is better than "Show me AUM".
*   **Mention Chart Types**: Explicitly asking for a "bar chart" or "line graph" guarantees a visualization.
*   **Correction**: If the agent gets it wrong, just say "No, I meant the AUM for *Debt* funds only". The agent maintains context.
