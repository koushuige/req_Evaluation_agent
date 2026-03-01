"""
需求与评估结果数据模型
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class EvalStatus(str, Enum):
    """评估状态枚举"""

    SATISFIED = "satisfied"  # 满足
    PARTIALLY_SATISFIED = "partial"  # 部分满足
    NOT_SATISFIED = "not_satisfied"  # 不满足
    UNKNOWN = "unknown"  # 无法判断


class ConfidenceLevel(str, Enum):
    """置信度级别"""

    HIGH = "high"  # >80%
    MEDIUM = "medium"  # 60-80%
    LOW = "low"  # <60%


class Evidence(BaseModel):
    """评估依据/证据"""

    source_url: str = Field(..., description="来源 URL")
    source_type: str = Field(..., description="来源类型：official_doc/specsheet/etc")
    content: str = Field(..., description="证据内容片段")
    relevance_score: float = Field(..., description="相关性分数 0-1")


class RequirementItem(BaseModel):
    """单项需求"""

    id: str = Field(..., description="需求项 ID")
    title: str = Field(..., description="需求标题/简述")
    description: str = Field(..., description="需求详细描述")
    category: Optional[str] = Field(None, description="需求类别")
    priority: Optional[str] = Field(None, description="优先级")
    raw_text: Optional[str] = Field(None, description="原始文本")
    extracted_params: dict = Field(default_factory=dict, description="提取的技术参数")


class Requirement(BaseModel):
    """招标需求文档"""

    id: str = Field(..., description="需求文档 ID")
    title: Optional[str] = Field(None, description="文档标题")
    source_file: str = Field(..., description="源文件路径")
    source_type: str = Field(..., description="文件类型：excel/word")
    items: list[RequirementItem] = Field(default_factory=list, description="需求项列表")
    extracted_at: datetime = Field(default_factory=datetime.now)


class EvalResult(BaseModel):
    """单项需求的评估结果"""

    requirement_id: str = Field(..., description="需求项 ID")
    status: EvalStatus = Field(..., description="评估状态")
    confidence: ConfidenceLevel = Field(..., description="置信度")
    confidence_score: float = Field(..., description="置信度分数 0-1")

    matched_component_id: Optional[str] = Field(None, description="匹配的组件 ID")
    matched_component_name: Optional[str] = Field(None, description="匹配的组件名称")
    matched_version: Optional[str] = Field(None, description="匹配的版本")

    analysis: str = Field(..., description="分析说明")
    evidence_list: list[Evidence] = Field(default_factory=list, description="证据列表")

    gaps: list[str] = Field(default_factory=list, description="不满足的差距说明")
    recommendations: list[str] = Field(default_factory=list, description="建议")

    reviewed: bool = Field(default=False, description="是否已人工复核")
    reviewer_notes: Optional[str] = Field(None, description="复核备注")

    created_at: datetime = Field(default_factory=datetime.now)


class EvalReport(BaseModel):
    """完整评估报告"""

    id: str = Field(..., description="报告 ID")
    product_line_id: str = Field(..., description="产品线 ID")
    product_line_version: str = Field(..., description="产品版本")
    requirement_id: str = Field(..., description="需求文档 ID")

    summary: dict = Field(default_factory=dict, description="汇总统计")
    results: list[EvalResult] = Field(default_factory=list, description="评估结果列表")

    generated_at: datetime = Field(default_factory=datetime.now)
    export_path: Optional[str] = Field(None, description="导出文件路径")
