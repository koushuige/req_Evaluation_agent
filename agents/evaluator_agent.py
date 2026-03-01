"""
评估分析智能体
核心评估引擎：需求匹配、分析、证据引用
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional
from datetime import datetime
import uuid

from models.component import ProductLine
from models.requirement import (
    Requirement,
    EvalResult,
    EvalStatus,
    ConfidenceLevel,
    Evidence,
)
from services.llm_service import LLMService
from services.vector_store import VectorStoreService


class EvaluatorAgent:
    """评估分析智能体"""

    def __init__(
        self,
        llm_service: LLMService,
        vector_store: VectorStoreService,
        max_workers: int = 4,
        confidence_high: float = 0.8,
        confidence_medium: float = 0.6,
    ):
        self.llm = llm_service
        self.vector_store = vector_store
        self.max_workers = max_workers
        self.confidence_high = confidence_high
        self.confidence_medium = confidence_medium

    def evaluate(
        self, product_line: ProductLine, requirement: Requirement
    ) -> list[EvalResult]:
        """
        评估产品是否满足需求

        返回所有需求项的评估结果
        """
        results = []

        # 并发评估每个需求项
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = []

            for item in requirement.items:
                future = executor.submit(self._evaluate_item, item, product_line)
                futures.append(future)

            for future in as_completed(futures):
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                except Exception as e:
                    # 创建错误结果
                    error_result = EvalResult(
                        requirement_id="unknown",
                        status=EvalStatus.UNKNOWN,
                        confidence=ConfidenceLevel.LOW,
                        confidence_score=0.0,
                        analysis=f"评估失败：{str(e)}",
                        matched_component_id=None,
                        matched_component_name=None,
                        matched_version=None,
                        reviewer_notes=None,
                    )
                    results.append(error_result)

        return results

    def _evaluate_item(self, item, product_line: ProductLine) -> Optional[EvalResult]:
        """评估单个需求项"""
        # 1. 检索相关知识
        knowledge = self.vector_store.query(
            product_line_id=product_line.id,
            version=product_line.version,
            query_text=f"{item.title} {item.description}",
            n_results=10,
        )

        # 2. 使用 LLM 分析匹配度
        analysis_result = self._analyze_match(item, product_line, knowledge)

        # 3. 确定置信度
        confidence_score = analysis_result.get("confidence_score", 0.5)
        if confidence_score >= self.confidence_high:
            confidence = ConfidenceLevel.HIGH
        elif confidence_score >= self.confidence_medium:
            confidence = ConfidenceLevel.MEDIUM
        else:
            confidence = ConfidenceLevel.LOW

        # 4. 确定评估状态
        status_map = {
            "satisfied": EvalStatus.SATISFIED,
            "partial": EvalStatus.PARTIALLY_SATISFIED,
            "not_satisfied": EvalStatus.NOT_SATISFIED,
            "unknown": EvalStatus.UNKNOWN,
        }
        status = status_map.get(
            analysis_result.get("status", "unknown"), EvalStatus.UNKNOWN
        )

        # 5. 构建证据列表
        evidence_list = []
        for i, doc in enumerate(knowledge.get("documents", [])[:5]):
            metadata = (
                knowledge.get("metadatas", [])[i]
                if i < len(knowledge.get("metadatas", []))
                else {}
            )
            evidence_list.append(
                Evidence(
                    source_url=metadata.get("source_url", "unknown"),
                    source_type=metadata.get("source_type", "unknown"),
                    content=doc[:500],  # 限制长度
                    relevance_score=1.0
                    - (
                        knowledge.get("distances", [0])[i]
                        if i < len(knowledge.get("distances", []))
                        else 0.5
                    ),
                )
            )

        return EvalResult(
            requirement_id=item.id,
            status=status,
            confidence=confidence,
            confidence_score=confidence_score,
            matched_component_id=analysis_result.get("matched_component_id"),
            matched_component_name=analysis_result.get("matched_component_name"),
            matched_version=product_line.version,
            analysis=analysis_result.get("analysis", ""),
            evidence_list=evidence_list,
            gaps=analysis_result.get("gaps", []),
            recommendations=analysis_result.get("recommendations", []),
            reviewer_notes=None,
        )

    def _analyze_match(self, item, product_line: ProductLine, knowledge: dict) -> dict:
        """使用 LLM 分析需求与产品的匹配度"""
        # 准备组件信息
        components_info = []
        for comp in product_line.components:
            version_info = product_line.get_component_version(comp.id)
            specs = version_info.specs if version_info else {}
            components_info.append(
                {
                    "id": comp.id,
                    "name": comp.name,
                    "category": comp.category,
                    "specs": specs,
                }
            )

        # 准备知识片段
        knowledge_snippets = []
        for i, doc in enumerate(knowledge.get("documents", [])[:5]):
            metadata = (
                knowledge.get("metadatas", [])[i]
                if i < len(knowledge.get("metadatas", []))
                else {}
            )
            knowledge_snippets.append(
                {
                    "content": doc[:800],
                    "source": metadata.get("source_url", "unknown"),
                    "component": metadata.get("component_name", "unknown"),
                }
            )

        prompt = f"""
请分析产品组件是否能满足以下招标需求。

【需求信息】
标题：{item.title}
描述：{item.description}
类别：{item.category or "未指定"}

【产品组件清单】
{self._format_components(components_info)}

【相关文档片段】
{self._format_knowledge(knowledge_snippets)}

请分析并返回 JSON 格式结果：
{{
  "status": "satisfied|partial|not_satisfied|unknown",
  "confidence_score": 0.0-1.0,
  "matched_component_id": "匹配的组件 ID 或 null",
  "matched_component_name": "匹配的组件名称或 null",
  "analysis": "详细分析说明，必须引用具体文档来源",
  "gaps": ["不满足的差距列表"],
  "recommendations": ["建议列表"]
}}

评分标准：
- satisfied: 完全满足需求，有明确文档依据
- partial: 部分满足，存在差距
- not_satisfied: 明确不满足
- unknown: 信息不足无法判断
"""

        try:
            result = self.llm.extract_json([{"role": "user", "content": prompt}])
            return result
        except Exception as e:
            return {
                "status": "unknown",
                "confidence_score": 0.0,
                "analysis": f"分析失败：{str(e)}",
                "gaps": [],
                "recommendations": ["需要人工复核"],
            }

    def _format_components(self, components: list[dict]) -> str:
        """格式化组件信息"""
        lines = []
        for comp in components:
            line = f"- {comp['name']} (ID: {comp['id']})"
            if comp.get("category"):
                line += f" [{comp['category']}]"
            lines.append(line)
        return "\n".join(lines)

    def _format_knowledge(self, snippets: list[dict]) -> str:
        """格式化知识片段"""
        lines = []
        for i, s in enumerate(snippets):
            lines.append(f"[{i + 1}] 来源：{s['source']}")
            lines.append(f"    组件：{s['component']}")
            lines.append(f"    内容：{s['content'][:300]}...")
            lines.append("")
        return "\n".join(lines)
