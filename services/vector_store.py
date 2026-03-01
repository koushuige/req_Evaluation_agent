"""
向量数据库服务 - 基于 ChromaDB
支持版本隔离的知识库
"""

import chromadb
from chromadb.config import Settings
from typing import Optional
import hashlib
import warnings

warnings.filterwarnings("ignore", message=".*sqlite3.*")


class VectorStoreService:
    """向量存储服务"""

    def __init__(self, persist_path: str = "./storage/chroma_db"):
        try:
            # 尝试使用持久化模式
            self.client = chromadb.Client(
                Settings(
                    persist_directory=persist_path,
                    anonymized_telemetry=False,
                    is_persistent=True,
                )
            )
        except RuntimeError:
            # sqlite3 版本不支持，使用内存模式
            self.client = chromadb.Client(Settings(anonymized_telemetry=False))

        self.collections: dict[str, chromadb.Collection] = {}

    def _get_collection_name(self, product_line_id: str, version: str) -> str:
        """生成带版本信息的集合名称"""
        key = f"{product_line_id}_{version}"
        hash_key = hashlib.md5(key.encode()).hexdigest()[:8]
        return f"pl_{hash_key}"

    def get_or_create_collection(
        self, product_line_id: str, version: str, product_line_name: str
    ) -> chromadb.Collection:
        """获取或创建向量集合"""
        collection_name = self._get_collection_name(product_line_id, version)

        if collection_name not in self.collections:
            try:
                collection = self.client.get_or_create_collection(
                    name=collection_name,
                    metadata={
                        "product_line_id": product_line_id,
                        "product_line_name": product_line_name,
                        "version": version,
                    },
                )
                self.collections[collection_name] = collection
            except Exception:
                # 如果集合已存在，尝试获取
                try:
                    collection = self.client.get_collection(name=collection_name)
                    self.collections[collection_name] = collection
                except Exception:
                    raise ValueError(f"无法创建或获取集合：{collection_name}")

        return self.collections[collection_name]

    def add_documents(
        self,
        product_line_id: str,
        version: str,
        product_line_name: str,
        documents: list[str],
        metadatas: list[dict],
        ids: Optional[list[str]] = None,
    ):
        """添加文档到向量库"""
        collection = self.get_or_create_collection(
            product_line_id, version, product_line_name
        )

        if ids is None:
            ids = [
                f"doc_{i}_{hashlib.md5(doc[:50].encode()).hexdigest()[:8]}"
                for i, doc in enumerate(documents)
            ]

        collection.add(documents=documents, metadatas=metadatas, ids=ids)

    def query(
        self,
        product_line_id: str,
        version: str,
        query_text: str,
        n_results: int = 5,
        filter_metadata: Optional[dict] = None,
    ) -> dict:
        """
        查询相关文档

        Returns:
            {"documents": [...], "metadatas": [...], "distances": [...]}
        """
        collection_name = self._get_collection_name(product_line_id, version)

        if collection_name not in self.collections:
            try:
                collection = self.client.get_collection(name=collection_name)
                self.collections[collection_name] = collection
            except Exception:
                return {"documents": [], "metadatas": [], "distances": []}

        collection = self.collections[collection_name]
        where = filter_metadata or None

        results = collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        return {
            "documents": results["documents"][0] if results["documents"] else [],
            "metadatas": results["metadatas"][0] if results["metadatas"] else [],
            "distances": results["distances"][0] if results["distances"] else [],
        }

    def list_product_lines(self) -> list[dict]:
        """列出所有产品线及其版本"""
        result = []
        seen = set()

        for collection_name in self.client.list_collections():
            try:
                collection = self.client.get_collection(collection_name.name)
                metadata = collection.metadata or {}

                key = f"{metadata.get('product_line_id')}_{metadata.get('version')}"
                if key not in seen:
                    seen.add(key)
                    result.append(
                        {
                            "product_line_id": metadata.get("product_line_id"),
                            "product_line_name": metadata.get("product_line_name"),
                            "version": metadata.get("version"),
                            "collection_name": collection_name.name,
                        }
                    )
            except Exception:
                continue

        return result

    def delete_product_line(self, product_line_id: str, version: Optional[str] = None):
        """删除产品线知识库（支持按版本删除）"""
        if version:
            collection_name = self._get_collection_name(product_line_id, version)
            try:
                self.client.delete_collection(collection_name)
                if collection_name in self.collections:
                    del self.collections[collection_name]
            except Exception:
                pass
        else:
            collections = self.list_product_lines()
            for pl in collections:
                if pl["product_line_id"] == product_line_id:
                    self.delete_product_line(product_line_id, pl["version"])
