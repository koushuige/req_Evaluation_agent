"""
系统配置模块
支持大模型配置、并发控制、知识库版本管理等
"""

import os
import json
from typing import Optional
from pydantic import BaseModel, Field
from pathlib import Path


class ModelConfig(BaseModel):
    """单个模型的配置"""

    name: str = Field(..., description="模型显示名称")
    modalities: dict = Field(
        default_factory=lambda: {"input": ["text"], "output": ["text"]}
    )
    options: dict = Field(default_factory=dict)


class LLMProviderConfig(BaseModel):
    """大模型服务商配置"""

    baseURL: str = Field(..., description="API 基础地址")
    apiKey: str = Field(..., description="API 密钥")
    models: dict[str, ModelConfig] = Field(
        default_factory=dict, description="可用模型列表"
    )


class SystemConfig(BaseModel):
    """系统全局配置"""

    # 大模型配置
    llm_providers: dict[str, LLMProviderConfig] = Field(default_factory=dict)
    default_provider: str = "dashscope"
    default_model: str = "qwen3.5-plus"

    # 并发配置
    max_workers: int = Field(default=4, ge=1, le=16, description="最大并发工作线程数")

    # 搜索引擎配置
    tavily_api_key: str = ""

    # 知识库配置
    storage_path: str = "./storage"
    vector_collection_name: str = "components"

    # 评估配置
    confidence_threshold_high: float = 0.8
    confidence_threshold_medium: float = 0.6

    # 服务配置
    host: str = "0.0.0.0"
    port: int = 80

    class Config:
        extra = "allow"


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_path: str = "./config.json"):
        self.config_path = Path(config_path)
        self.config = self._load_or_create_config()

    def _load_or_create_config(self) -> SystemConfig:
        """加载或创建默认配置"""
        if self.config_path.exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return SystemConfig(**data)
        else:
            config = self._create_default_config()
            self.save_config(config)
            return config

    def _create_default_config(self) -> SystemConfig:
        """创建默认配置"""
        return SystemConfig(
            llm_providers={
                "dashscope": LLMProviderConfig(
                    baseURL="https://coding.dashscope.aliyuncs.com/apps/anthropic/v1",
                    apiKey="YOUR_API_KEY",
                    models={
                        "qwen3.5-plus": ModelConfig(
                            name="Qwen3.5 Plus",
                            modalities={"input": ["text", "image"], "output": ["text"]},
                            options={
                                "thinking": {"type": "enabled", "budgetTokens": 1024}
                            },
                        ),
                        "qwen3-max-2026-01-23": ModelConfig(
                            name="Qwen3 Max 2026-01-23"
                        ),
                        "glm-4.7": ModelConfig(
                            name="GLM-4.7",
                            options={
                                "thinking": {"type": "enabled", "budgetTokens": 1024}
                            },
                        ),
                    },
                )
            },
            max_workers=4,
            storage_path="./storage",
        )

    def save_config(self, config: SystemConfig):
        """保存配置"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(config.model_dump(), f, ensure_ascii=False, indent=2)

    def get_llm_config(self, provider: Optional[str] = None) -> LLMProviderConfig:
        """获取指定服务商的 LLM 配置"""
        provider = provider or self.config.default_provider
        if provider not in self.config.llm_providers:
            raise ValueError(f"未知的 LLM 服务商：{provider}")
        return self.config.llm_providers[provider]

    def update_llm_api_key(self, provider: str, api_key: str):
        """更新 LLM API Key"""
        if provider in self.config.llm_providers:
            self.config.llm_providers[provider].apiKey = api_key
            self.save_config(self.config)

    def get_available_models(self, provider: Optional[str] = None) -> list[str]:
        """获取可用的模型列表"""
        provider_config = self.get_llm_config(provider)
        return list(provider_config.models.keys())


# 全局配置实例
config_manager = ConfigManager()
