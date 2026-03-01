"""
Gradio GUI 主程序 - 更新使用指南
"""
import gradio as gr
import uuid
from datetime import datetime

from config import config_manager
from models.component import ProductLine
from models.requirement import Requirement, EvalReport
from services.llm_service import LLMService
from services.search_service import SearchService
from services.vector_store import VectorStoreService
from agents.parser_agent import ParserAgent
from agents.search_agent import SearchAgent
from agents.evaluator_agent import EvaluatorAgent
from utils.report_generator import ReportGenerator


class EvaluationApp:
    def __init__(self):
        self.config = config_manager.config
        self.product_line = None
        self.requirement = None
        self.report = None
        self._init_services()
    
    def _init_services(self):
        llm_config = self.config.llm_providers.get(self.config.default_provider)
        if not llm_config:
            raise ValueError("未配置大模型服务商")
        
        self.llm_service = LLMService(
            base_url=llm_config.baseURL,
            api_key=llm_config.apiKey,
            model=self.config.default_model,
            options=llm_config.models.get(self.config.default_model, {}).options if llm_config.models.get(self.config.default_model) else {}
        )
        
        self.search_service = SearchService(tavily_api_key=self.config.tavily_api_key)
        self.vector_store = VectorStoreService(persist_path=f"{self.config.storage_path}/chroma_db")
        
        self.parser_agent = ParserAgent(self.llm_service)
        self.search_agent = SearchAgent(
            self.llm_service, self.search_service, self.vector_store,
            max_workers=self.config.max_workers
        )
        self.evaluator_agent = EvaluatorAgent(
            self.llm_service, self.vector_store,
            max_workers=self.config.max_workers,
            confidence_high=self.config.confidence_threshold_high,
            confidence_medium=self.config.confidence_threshold_medium
        )
        self.report_generator = ReportGenerator(output_dir=f"{self.config.storage_path}/reports")
    
    def upload_component_file(self, file_path: str, product_name: str, version: str, progress=gr.Progress()):
        """上传并解析组件清单 - 带进度条"""
        if not file_path:
            return "❌ 请选择文件"
        
        try:
            progress(0.3, desc="🔄 解析组件清单...")
            self.product_line = self.parser_agent.parse_component_excel(file_path, product_name, version)
            
            progress(0.7, desc="📚 构建知识库...")
            stats = self.search_agent.build_knowledge_base(self.product_line)
            
            progress(1.0, desc="✅ 完成!")
            
            components_info = "\n".join([f"• {c.name}" for c in self.product_line.components[:10]])
            if len(self.product_line.components) > 10:
                components_info += f"\n... 还有 {len(self.product_line.components) - 10} 个组件"
            
            return f"""✅ 组件清单解析成功！

📦 产品线：{product_name}
🏷️ 版本：{version}
📊 组件数量：{len(self.product_line.components)}

📚 知识库构建统计:
• 成功：{stats['successful']}
• 失败：{stats['failed']}

组件列表:
{components_info}
"""
        except Exception as e:
            return f"❌ 解析失败：{str(e)}"
    
    def upload_requirement_file(self, file_path: str):
        """上传并解析需求文档 - 无进度条"""
        if not file_path:
            return "❌ 请选择文件"
        
        try:
            if file_path.endswith('.xlsx') or file_path.endswith('.xls'):
                self.requirement = self.parser_agent.parse_requirement_excel(file_path)
            elif file_path.endswith('.docx') or file_path.endswith('.doc'):
                self.requirement = self.parser_agent.parse_requirement_word(file_path)
            else:
                return "❌ 不支持的文件格式"
            
            items_preview = "\n".join([f"• {item.title}" for item in self.requirement.items[:10]])
            if len(self.requirement.items) > 10:
                items_preview += f"\n... 还有 {len(self.requirement.items) - 10} 项需求"
            
            return f"""✅ 需求文档解析成功！

📄 文件类型：{self.requirement.source_type}
📝 需求项数量：{len(self.requirement.items)}

需求预览:
{items_preview}
"""
        except Exception as e:
            return f"❌ 解析失败：{str(e)}"
    
    def run_evaluation(self, progress=gr.Progress()):
        """执行评估 - 带进度条"""
        if not self.product_line:
            return "❌ 请先上传组件清单", None, None
        if not self.requirement:
            return "❌ 请先上传需求文档", None, None
        
        try:
            progress(0.1, desc="⚙️ 开始评估...")
            results = self.evaluator_agent.evaluate(self.product_line, self.requirement)
            
            progress(0.7, desc="📊 生成报告...")
            
            self.report = EvalReport(
                id=f"report_{uuid.uuid4().hex[:8]}",
                product_line_id=self.product_line.id,
                product_line_version=self.product_line.version,
                requirement_id=self.requirement.id,
                results=results
            )
            
            html_path = self.report_generator.generate_html(self.report)
            excel_path = self.report_generator.generate_excel(self.report)
            
            progress(1.0, desc="✅ 评估完成!")
            
            summary = self._calculate_summary(results)
            
            status = f"""✅ 评估完成！

📊 评估汇总:
• 总需求项：{summary['total']}
• ✅ 满足：{summary['satisfied']}
• ⚠️ 部分满足：{summary['partial']}
• ❌ 不满足：{summary['not_satisfied']}
• ❓ 无法判断：{summary['unknown']}

📁 报告已生成，请在下方下载
"""
            return status, html_path, excel_path
        except Exception as e:
            return f"❌ 评估失败：{str(e)}", None, None
    
    def _calculate_summary(self, results: list) -> dict:
        summary = {"total": len(results), "satisfied": 0, "partial": 0, "not_satisfied": 0, "unknown": 0}
        for r in results:
            if r.status.value == "satisfied":
                summary["satisfied"] += 1
            elif r.status.value == "partial":
                summary["partial"] += 1
            elif r.status.value == "not_satisfied":
                summary["not_satisfied"] += 1
            else:
                summary["unknown"] += 1
        return summary


def create_ui():
    """创建 Gradio 用户界面"""
    app = EvaluationApp()
    
    with gr.Blocks(title="产品需求智能评估系统", theme=gr.themes.Soft()) as ui:
        gr.Markdown("# 🤖 产品需求智能评估系统")
        gr.Markdown("自动分析产品组件是否满足招标需求，提供评估依据和证据引用")
        
        # 步骤 1
        gr.Markdown("### 📦 步骤 1: 产品组件清单")
        with gr.Row():
            with gr.Column(scale=1):
                product_name = gr.Textbox(label="产品线名称", placeholder="例如：云计算平台")
                version = gr.Textbox(label="产品版本", placeholder="例如：v2.0")
            component_file = gr.File(label="上传组件清单 Excel", file_types=[".xlsx", ".xls"])
        parse_component_btn = gr.Button("解析并学习", variant="primary")
        component_status = gr.Textbox(label="状态", lines=10, interactive=False)
        
        gr.Markdown("---")
        
        # 步骤 2
        gr.Markdown("### 📄 步骤 2: 招标需求文档")
        requirement_file = gr.File(label="上传需求文档 (Excel/Word)", file_types=[".xlsx", ".xls", ".docx", ".doc"])
        parse_requirement_btn = gr.Button("解析需求", variant="primary")
        requirement_status = gr.Textbox(label="状态", lines=10, interactive=False)
        
        gr.Markdown("---")
        
        # 步骤 3
        gr.Markdown("### ⚙️ 步骤 3: 执行评估")
        evaluate_btn = gr.Button("🚀 开始评估", variant="primary", size="lg")
        evaluation_status = gr.Textbox(label="评估结果", lines=15, interactive=False)
        
        # 报告下载区域（初始隐藏）
        with gr.Group(visible=False) as report_section:
            gr.Markdown("### 📥 评估报告下载")
            with gr.Row():
                with gr.Column(scale=1):
                    html_download = gr.File(label="📄 HTML 报告", interactive=False)
                with gr.Column(scale=1):
                    excel_download = gr.File(label="📊 Excel 报告", interactive=False)
        
        gr.Markdown("---")
        
        # 使用指南
        with gr.Accordion("💡 使用指南", open=False):
            gr.Markdown("""### 💡 快速使用指南

**3 步完成评估**

**📦 步骤 1: 上传并学习产品组件**
- 输入产品线名称和版本号
- 上传 Excel 格式组件清单（系统自动识别列结构）
- 点击"解析并学习"，系统自动：
  - ✅ 解析组件信息
  - ✅ 搜索组件官网文档
  - ✅ 构建产品知识库
- ⏱️ 预计耗时：2-5 分钟

**📄 步骤 2: 上传招标需求**
- 支持 Excel (.xlsx/.xls) 或 Word (.docx/.doc) 格式
- 系统自动提取需求项
- ⏱️ 预计耗时：30 秒 -1 分钟

**⚙️ 步骤 3: 执行评估**
- 点击"🚀 开始评估"
- 系统智能分析产品是否满足需求
- 自动生成评估报告
- ⏱️ 预计耗时：1-3 分钟

**📥 下载评估报告**
- ✅ 评估完成后，报告下载区域自动显示
- 📄 HTML 报告：在线查看，支持证据链接跳转
- 📊 Excel 报告：下载编辑，便于分享汇报
- 🔗 每条评估都附带官网文档依据

---
**💡 最佳实践**
- 组件清单确保包含"组件名称"列
- 需求文档尽量结构化，便于准确提取
- 评估结果置信度<60% 建议人工复核
""")
        
        gr.Markdown("🔧 **技术支持**: 系统基于 LLM 智能体技术，每条评估结果都附带官网文档依据")
        
        # 绑定事件
        parse_component_btn.click(
            fn=app.upload_component_file,
            inputs=[component_file, product_name, version],
            outputs=[component_status]
        )
        
        parse_requirement_btn.click(
            fn=app.upload_requirement_file,
            inputs=[requirement_file],
            outputs=[requirement_status]
        )
        
        evaluate_btn.click(
            fn=app.run_evaluation,
            outputs=[evaluation_status, html_download, excel_download]
        ).then(
            fn=lambda h, e: gr.update(visible=(h is not None)),
            inputs=[html_download],
            outputs=[report_section]
        )
    
    return ui


if __name__ == "__main__":
    ui = create_ui()
    ui.launch(server_name="0.0.0.0", server_port=7860)
