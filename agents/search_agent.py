"""
搜索与知识构建智能体
负责搜索组件官网、爬取文档、构建知识库
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional
import re

from models.component import Component, ComponentVersion, ProductLine
from services.llm_service import LLMService
from services.search_service import SearchService
from services.vector_store import VectorStoreService


class SearchAgent:
    """搜索与知识构建智能体"""

    def __init__(
        self,
        llm_service: LLMService,
        search_service: SearchService,
        vector_store: VectorStoreService,
        max_workers: int = 4,
    ):
        self.llm = llm_service
        self.search = search_service
        self.vector_store = vector_store
        self.max_workers = max_workers

    def build_knowledge_base(
        self, product_line: ProductLine, search_queries: Optional[dict[str, str]] = None
    ) -> dict:
        """
        为产品线构建知识库

        Args:
            product_line: 产品线信息
            search_queries: 自定义搜索查询 {component_id: query}

        Returns:
            构建统计信息
        """
        stats = {
            "total_components": len(product_line.components),
            "successful": 0,
            "failed": 0,
            "errors": [],
        }

        documents = []
        metadatas = []
        ids = []

        # 并发处理组件
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {}

            for component in product_line.components:
                # 确定搜索查询
                if search_queries and component.id in search_queries:
                    query = search_queries[component.id]
                else:
                    query = self._generate_search_query(component, product_line)

                future = executor.submit(
                    self._process_component, component, product_line.version, query
                )
                futures[future] = component

            for future in as_completed(futures):
                component = futures[future]
                try:
                    result = future.result()
                    if result:
                        docs, metas, doc_ids = result
                        documents.extend(docs)
                        metadatas.extend(metas)
                        ids.extend(doc_ids)
                        stats["successful"] += 1
                except Exception as e:
                    stats["failed"] += 1
                    stats["errors"].append(f"{component.name}: {str(e)}")

        # 批量存入向量库
        if documents:
            self.vector_store.add_documents(
                product_line_id=product_line.id,
                version=product_line.version,
                product_line_name=product_line.name,
                documents=documents,
                metadatas=metadatas,
                ids=ids,
            )

        return stats

    def _generate_search_query(
        self, component: Component, product_line: ProductLine
    ) -> str:
        """生成搜索查询"""
        # 使用 LLM 生成更精确的搜索词
        prompt = f"""
为以下产品组件生成搜索查询词，用于查找官方文档和技术规格。

产品线：{product_line.name} {product_line.version}
组件名称：{component.name}
组件类别：{component.category or "未知"}
组件描述：{component.description or "无"}

请生成 3 个搜索查询词，按优先级排序，帮助找到：
1. 官方产品页面
2. 技术文档/规格书
3. 帮助文档

以 JSON 数组格式返回：["查询词 1", "查询词 2", "查询词 3"]
"""
        try:
            queries = self.llm.extract_json([{"role": "user", "content": prompt}])
            if isinstance(queries, list) and len(queries) > 0:
                return queries[0]
        except Exception:
            pass

        # 默认查询
        base_query = f"{product_line.name} {component.name}"
        if component.category:
            base_query += f" {component.category}"
        base_query += " 官方文档 技术规格"

        return base_query

    def _process_component(
        self, component: Component, version: str, query: str
    ) -> Optional[tuple[list[str], list[dict], list[str]]]:
        """处理单个组件：搜索、爬取、分块"""
        # 搜索
        search_results = self.search.search(query, num_results=5)

        documents = []
        metadatas = []
        ids = []

        # 抓取并处理前 3 个结果
        for result in search_results[:3]:
            try:
                # 简单处理，实际应该调用 fetch_page
                content = result.get("content", "") or result.get("raw_content", "")

                if not content:
                    continue

                # 分块处理
                chunks = self._chunk_document(content, chunk_size=1000)

                for i, chunk in enumerate(chunks):
                    documents.append(chunk)
                    metadatas.append(
                        {
                            "component_id": component.id,
                            "component_name": component.name,
                            "version": version,
                            "source_url": result.get("url", ""),
                            "source_type": "official_doc"
                            if self._is_official_url(result.get("url", ""))
                            else "web",
                            "chunk_index": i,
                        }
                    )
                    ids.append(f"{component.id}_{i}_{hash(chunk) % 100000}")

            except Exception as e:
                continue

        return (documents, metadatas, ids) if documents else None

    def _chunk_document(
        self, text: str, chunk_size: int = 1000, overlap: int = 200
    ) -> list[str]:
        """将文档分块"""
        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size

            # 尝试在句子边界处切断
            if end < len(text):
                # 找最近的句号/换行
                last_period = text.rfind("。", start, end)
                last_newline = text.rfind("\n", start, end)
                split_point = max(last_period, last_newline)

                if split_point > start + chunk_size // 2:
                    end = split_point + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - overlap

        return chunks

    def _is_official_url(self, url: str) -> bool:
        """判断是否为官方链接"""
        official_keywords = [
            "official",
            "docs",
            "help",
            "support",
            "specification",
            "datasheet",
        ]
        url_lower = url.lower()
        return any(kw in url_lower for kw in official_keywords)
