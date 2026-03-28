
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import os
import uuid
import numpy as np

# Set style
sns.set_theme(style="whitegrid")
CHARTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)

def save_chart(fig):
    """Save figure to a file and return the absolute path."""
    filename = f"chart_{uuid.uuid4().hex[:8]}.png"
    filepath = os.path.join(CHARTS_DIR, filename)
    fig.savefig(filepath, bbox_inches='tight', dpi=100)
    plt.close(fig)
    return filepath

def generate_chart(df: pd.DataFrame, chart_type: str, x_col: str, y_col: str = None, title: str = None, **kwargs) -> str:
    """
    Generates a chart from a DataFrame.
    
    Args:
        df: Pandas DataFrame with data
        chart_type: 'bar', 'line', 'pie', 'scatter', 'hist', 'box'
        x_col: Column for X axis
        y_col: Column for Y axis (optional for some charts)
        title: Chart title
        
    Returns:
        Path to the saved image file.
    """
    plt.figure(figsize=(10, 6))
    
    if title:
        plt.title(title)
        
    try:
        if chart_type == 'bar':
            if y_col:
                sns.barplot(data=df, x=x_col, y=y_col)
            else:
                sns.countplot(data=df, x=x_col)
                
        elif chart_type == 'line':
            sns.lineplot(data=df, x=x_col, y=y_col)
            
        elif chart_type == 'scatter':
            sns.scatterplot(data=df, x=x_col, y=y_col)
            
        elif chart_type == 'hist':
            sns.histplot(data=df, x=x_col)
            
        elif chart_type == 'box':
            sns.boxplot(data=df, x=x_col, y=y_col)
            
        elif chart_type == 'pie':
            # Pie charts are handled by matplotlib directly
            plt.pie(df[y_col], labels=df[x_col], autopct='%1.1f%%')
            
        else:
            raise ValueError(f"Unsupported chart type: {chart_type}")
            
        # Rotate x labels if many
        if len(df) > 10 and chart_type != 'pie':
            plt.xticks(rotation=45)
            
        plt.tight_layout()
        return save_chart(plt.gcf())
        
    except Exception as e:
        plt.close()
        raise e
