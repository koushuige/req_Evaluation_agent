"""
组件数据模型
支持产品线和组件版本管理
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Component(BaseModel):
    """组件基本信息"""

    id: str = Field(..., description="组件唯一标识")
    name: str = Field(..., description="组件名称")
    category: Optional[str] = Field(None, description="组件类别")
    description: Optional[str] = Field(None, description="组件描述")
    official_url: Optional[str] = Field(None, description="官网链接")
    docs_urls: list[str] = Field(default_factory=list, description="文档链接列表")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class ComponentVersion(BaseModel):
    """组件版本信息"""

    version: str = Field(..., description="版本号")
    component_id: str = Field(..., description="所属组件 ID")
    release_date: Optional[datetime] = Field(None, description="发布日期")
    specs: dict = Field(default_factory=dict, description="技术规格参数")
    docs_snapshot: list[dict] = Field(default_factory=list, description="文档快照")
    is_latest: bool = Field(default=False, description="是否最新版本")
    created_at: datetime = Field(default_factory=datetime.now)


class ProductLine(BaseModel):
    """产品线 - 版本化的组件集合"""

    id: str = Field(..., description="产品线 ID")
    name: str = Field(..., description="产品线名称")
    version: str = Field(..., description="产品版本")
    description: Optional[str] = Field(None, description="版本描述")
    components: list[Component] = Field(default_factory=list, description="组件列表")
    component_versions: dict[str, ComponentVersion] = Field(
        default_factory=dict,
        description="组件版本映射 {component_id: ComponentVersion}",
    )
    source_file: Optional[str] = Field(None, description="源 Excel 文件路径")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    def get_component(self, component_id: str) -> Optional[Component]:
        """获取指定组件"""
        for comp in self.components:
            if comp.id == component_id:
                return comp
        return None

    def get_component_version(self, component_id: str) -> Optional[ComponentVersion]:
        """获取指定组件的版本信息"""
        return self.component_versions.get(component_id)

    def mark_latest_versions(self):
        """标记各组件的最新版本"""
        version_map = {}
        for comp_id, ver in self.component_versions.items():
            if comp_id not in version_map:
                version_map[comp_id] = ver
            elif ver.release_date and version_map[comp_id].release_date:
                if ver.release_date > version_map[comp_id].release_date:
                    version_map[comp_id] = ver

        for comp_id in self.component_versions:
            self.component_versions[comp_id].is_latest = (
                comp_id in version_map
                and self.component_versions[comp_id] == version_map[comp_id]
            )
