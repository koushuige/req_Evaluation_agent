"""
Word 文档解析工具
"""

from pathlib import Path
from docx import Document


class WordParser:
    """Word 文档解析工具"""

    @staticmethod
    def extract_text(file_path: str) -> str:
        """提取 Word 文档全文"""
        doc = Document(file_path)

        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)

        return "\n".join(paragraphs)

    @staticmethod
    def extract_tables(file_path: str) -> list[list[str]]:
        """提取文档中的表格"""
        doc = Document(file_path)
        tables = []

        for table in doc.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                table_data.append(row_data)
            tables.append(table_data)

        return tables
