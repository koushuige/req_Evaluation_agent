"""
文档解析智能体
使用 LLM 智能识别不固定格式的 Excel/Word 文档
"""

import pandas as pd
from pathlib import Path
from typing import Optional
import uuid
from datetime import datetime

from models.component import Component, ComponentVersion, ProductLine
from models.requirement import Requirement, RequirementItem
from services.llm_service import LLMService


class ParserAgent:
    """文档解析智能体"""

    def __init__(self, llm_service: LLMService):
        self.llm = llm_service

    def parse_component_excel(
        self, file_path: str, product_line_name: str, version: str
    ) -> ProductLine:
        """
        解析组件清单 Excel（不固定格式）

        使用 LLM 识别列含义，提取组件信息
        """
        # 读取 Excel
        df = pd.read_excel(file_path)

        # 使用 LLM 识别列结构
        columns_info = self._identify_columns(df)

        # 提取组件信息
        components = []
        component_versions = {}

        for idx, row in df.iterrows():
            component = self._extract_component(row, columns_info, idx)
            if component:
                components.append(component)

                # 创建版本信息
                comp_version = ComponentVersion(
                    version=version,
                    component_id=component.id,
                    release_date=datetime.now(),
                    specs=self._extract_specs(row, columns_info),
                    is_latest=True,
                )
                component_versions[component.id] = comp_version

        product_line = ProductLine(
            id=f"pl_{uuid.uuid4().hex[:8]}",
            name=product_line_name,
            version=version,
            description=f"{product_line_name} {version}",
            components=components,
            component_versions=component_versions,
            source_file=file_path,
        )
        product_line.mark_latest_versions()

        return product_line

    def _identify_columns(self, df: pd.DataFrame) -> dict:
        """使用 LLM 识别 Excel 列的含义"""
        # 准备列样本
        sample_data = df.head(5).to_dict(orient="list")

        prompt = f"""
分析以下 Excel 表格的列结构，识别每一列的含义。

列名：{list(df.columns)}
示例数据：{sample_data}

请识别以下类型的列（如果存在）：
- component_name: 组件名称
- category: 组件类别
- version: 版本号
- description: 描述
- official_url: 官网链接

请以 JSON 格式返回，格式如下：
{{
  "column_mapping": {{
    "component_name": "实际的列名或 null",
    "category": "实际的列名或 null",
    ...
  }},
  "confidence": 0.9
}}
"""

        result = self.llm.extract_json([{"role": "user", "content": prompt}])
        return result.get("column_mapping", {})

    def _extract_component(
        self, row: pd.Series, columns_info: dict, idx: int
    ) -> Optional[Component]:
        """从一行数据提取组件信息"""
        # 获取组件名称（必需）
        name_col = columns_info.get("component_name")
        if not name_col:
            # 尝试找第一个字符串列
            for col in row.index:
                if isinstance(row[col], str) and row[col]:
                    name_col = col
                    break

        if not name_col or pd.isna(row.get(name_col)):
            return None

        name = str(row.get(name_col, "")).strip()
        if not name:
            return None

        return Component(
            id=f"comp_{uuid.uuid4().hex[:8]}",
            name=name,
            category=str(row.get(columns_info.get("category", ""), "")) or None,
            description=str(row.get(columns_info.get("description", ""), "")) or None,
            official_url=str(row.get(columns_info.get("official_url", ""), "")) or None,
        )

    def _extract_specs(self, row: pd.Series, columns_info: dict) -> dict:
        """提取技术规格参数"""
        specs = {}
        # 排除已识别的列，其余作为规格参数
        known_cols = set(columns_info.values())

        for col in row.index:
            if col not in known_cols and not pd.isna(row[col]):
                specs[col] = str(row[col])

        return specs

    def parse_requirement_excel(self, file_path: str) -> Requirement:
        """解析 Excel 格式的需求文档"""
        df = pd.read_excel(file_path)

        # 使用 LLM 识别需求列
        columns_info = self._identify_requirement_columns(df)

        items = []
        for idx, row in df.iterrows():
            item = self._extract_requirement_item(row, columns_info, idx)
            if item:
                items.append(item)

        return Requirement(
            id=f"req_{uuid.uuid4().hex[:8]}",
            title=None,
            source_file=file_path,
            source_type="excel",
            items=items,
        )

    def parse_requirement_word(self, file_path: str) -> Requirement:
        """解析 Word 格式的需求文档"""
        from docx import Document

        doc = Document(file_path)

        # 提取所有文本
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)

        # 使用 LLM 提取需求项
        items = self._extract_requirements_from_text("\n".join(full_text))

        return Requirement(
            id=f"req_{uuid.uuid4().hex[:8]}",
            title=None,
            source_file=file_path,
            source_type="word",
            items=items,
        )

    def _identify_requirement_columns(self, df: pd.DataFrame) -> dict:
        """识别需求文档的列结构"""
        sample_data = df.head(5).to_dict(orient="list")

        prompt = f"""
分析需求 Excel 的列结构，识别每一列的含义。

列名：{list(df.columns)}
示例数据：{sample_data}

请识别以下类型的列：
- title: 需求标题/简述
- description: 详细描述
- category: 需求类别
- priority: 优先级

以 JSON 格式返回：
{{
  "column_mapping": {{
    "title": "列名或 null",
    "description": "列名或 null",
    ...
  }}
}}
"""
        result = self.llm.extract_json([{"role": "user", "content": prompt}])
        return result.get("column_mapping", {})

    def _extract_requirement_item(
        self, row: pd.Series, columns_info: dict, idx: int
    ) -> Optional[RequirementItem]:
        """从一行提取需求项"""
        title_col = columns_info.get("title")
        if not title_col:
            # 找第一个非空文本列
            for col in row.index:
                if isinstance(row[col], str) and row[col].strip():
                    title_col = col
                    break

        if not title_col or pd.isna(row.get(title_col)):
            return None

        title = str(row.get(title_col, "")).strip()
        if not title:
            return None

        return RequirementItem(
            id=f"item_{uuid.uuid4().hex[:8]}",
            title=title,
            description=str(row.get(columns_info.get("description", ""), "") or ""),
            category=str(row.get(columns_info.get("category", ""), "")) or None,
            priority=str(row.get(columns_info.get("priority", ""), "")) or None,
            raw_text=row.to_json(),
            extracted_params={},
        )

    def _extract_requirements_from_text(self, text: str) -> list[RequirementItem]:
        """从纯文本提取需求项"""
        prompt = f"""
从以下招标需求文档中提取所有需求项。

文档内容：
{text[:10000]}  # 限制长度

请识别每个独立的需求项，提取：
- 需求标题（简短描述）
- 详细描述
- 类别（如果可识别）
- 优先级（如果提及）

以 JSON 数组格式返回：
[
  {{
    "title": "需求标题",
    "description": "详细描述",
    "category": "类别或 null",
    "priority": "优先级或 null"
  }},
  ...
]
"""
        result = self.llm.extract_json([{"role": "user", "content": prompt}])

        items = []
        for i, req in enumerate(result if isinstance(result, list) else []):
            items.append(
                RequirementItem(
                    id=f"item_{uuid.uuid4().hex[:8]}",
                    title=req.get("title", ""),
                    description=req.get("description", ""),
                    category=req.get("category"),
                    priority=req.get("priority"),
                    raw_text=None,
                    extracted_params={},
                )
            )

        return items
