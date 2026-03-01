"""
Excel 解析工具（简化版，主要逻辑在 ParserAgent）
"""
from typing import Union
import pandas as pd
from pathlib import Path


class ExcelParser:
    """Excel 文件解析工具"""
    
    @staticmethod
    def read_excel(file_path: str, sheet_name: Union[int, str] = 0) -> pd.DataFrame:
        """读取 Excel 文件"""
        return pd.read_excel(file_path, sheet_name=sheet_name)
    
    @staticmethod
    def detect_columns(df: pd.DataFrame) -> dict:
        """检测列类型"""
        column_types = {}
        
        for col in df.columns:
            sample = df[col].dropna().head(10)
            
            if sample.empty:
                column_types[col] = "empty"
            elif sample.str.contains(r"http", na=False).any():
                column_types[col] = "url"
            elif sample.apply(lambda x: isinstance(x, str) and len(x) > 50).any():
                column_types[col] = "text"
            else:
                column_types[col] = "categorical"
        
        return column_types
