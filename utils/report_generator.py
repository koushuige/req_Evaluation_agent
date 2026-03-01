"""
报告生成器 - 支持 HTML/Excel/PDF 格式
"""

from datetime import datetime
from pathlib import Path
import pandas as pd
from models.requirement import EvalReport, EvalResult, EvalStatus, ConfidenceLevel


class ReportGenerator:
    """评估报告生成器"""

    def __init__(self, output_dir: str = "./storage/reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_html(self, report: EvalReport) -> str:
        """生成 HTML 报告"""
        # 汇总统计
        summary = self._calculate_summary(report.results)

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>产品需求评估报告</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 40px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 3px solid #1890ff; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 30px; }}
        .summary {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin: 20px 0; }}
        .stat-card {{ background: #f9f9f9; padding: 20px; border-radius: 8px; text-align: center; }}
        .stat-number {{ font-size: 32px; font-weight: bold; color: #1890ff; }}
        .stat-label {{ color: #666; margin-top: 8px; }}
        .status-satisfied {{ color: #52c41a; }}
        .status-partial {{ color: #faad14; }}
        .status-not_satisfied {{ color: #f5222d; }}
        .status-unknown {{ color: #999; }}
        .confidence-high {{ color: #52c41a; }}
        .confidence-medium {{ color: #faad14; }}
        .confidence-low {{ color: #f5222d; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #fafafa; font-weight: 600; }}
        tr:hover {{ background: #f5f5f5; }}
        .evidence {{ background: #f0f7ff; padding: 10px; border-radius: 4px; margin: 8px 0; font-size: 12px; }}
        .evidence a {{ color: #1890ff; }}
        .gaps {{ color: #f5222d; }}
        .meta {{ color: #999; font-size: 14px; margin-bottom: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📋 产品需求评估报告</h1>
        
        <div class="meta">
            <p><strong>产品线:</strong> {report.product_line_id} (版本：{report.product_line_version})</p>
            <p><strong>需求文档:</strong> {report.requirement_id}</p>
            <p><strong>生成时间:</strong> {report.generated_at.strftime("%Y-%m-%d %H:%M:%S")}</p>
        </div>
        
        <h2>📊 评估汇总</h2>
        <div class="summary">
            <div class="stat-card">
                <div class="stat-number">{summary["total"]}</div>
                <div class="stat-label">总需求项</div>
            </div>
            <div class="stat-card">
                <div class="stat-number status-satisfied">{summary["satisfied"]}</div>
                <div class="stat-label">满足</div>
            </div>
            <div class="stat-card">
                <div class="stat-number status-partial">{summary["partial"]}</div>
                <div class="stat-label">部分满足</div>
            </div>
            <div class="stat-card">
                <div class="stat-number status-not_satisfied">{summary["not_satisfied"]}</div>
                <div class="stat-label">不满足</div>
            </div>
        </div>
        
        <h2>📝 详细评估结果</h2>
        <table>
            <thead>
                <tr>
                    <th>需求项</th>
                    <th>状态</th>
                    <th>置信度</th>
                    <th>匹配组件</th>
                    <th>分析说明</th>
                    <th>证据</th>
                </tr>
            </thead>
            <tbody>
{self._format_results_table(report.results)}
            </tbody>
        </table>
    </div>
</body>
</html>
"""

        # 保存文件
        file_path = self.output_dir / f"report_{report.id}.html"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(html)

        report.export_path = str(file_path)
        return str(file_path)

    def generate_excel(self, report: EvalReport) -> str:
        """生成 Excel 报告"""
        data = []

        for result in report.results:
            data.append(
                {
                    "需求项 ID": result.requirement_id,
                    "评估状态": self._status_to_cn(result.status),
                    "置信度": result.confidence.value,
                    "置信度分数": f"{result.confidence_score:.0%}",
                    "匹配组件": result.matched_component_name or "-",
                    "匹配版本": result.matched_version or "-",
                    "分析说明": result.analysis,
                    "差距": "; ".join(result.gaps) if result.gaps else "-",
                    "建议": "; ".join(result.recommendations)
                    if result.recommendations
                    else "-",
                    "证据数量": len(result.evidence_list),
                    "证据链接": "; ".join(
                        [e.source_url for e in result.evidence_list[:3]]
                    ),
                }
            )

        df = pd.DataFrame(data)

        # 保存
        file_path = self.output_dir / f"report_{report.id}.xlsx"
        df.to_excel(file_path, index=False, sheet_name="评估结果")

        return str(file_path)

    def _calculate_summary(self, results: list[EvalResult]) -> dict:
        """计算汇总统计"""
        summary = {
            "total": len(results),
            "satisfied": 0,
            "partial": 0,
            "not_satisfied": 0,
            "unknown": 0,
            "high_confidence": 0,
            "medium_confidence": 0,
            "low_confidence": 0,
        }

        for r in results:
            if r.status == EvalStatus.SATISFIED:
                summary["satisfied"] += 1
            elif r.status == EvalStatus.PARTIALLY_SATISFIED:
                summary["partial"] += 1
            elif r.status == EvalStatus.NOT_SATISFIED:
                summary["not_satisfied"] += 1
            else:
                summary["unknown"] += 1

            if r.confidence == ConfidenceLevel.HIGH:
                summary["high_confidence"] += 1
            elif r.confidence == ConfidenceLevel.MEDIUM:
                summary["medium_confidence"] += 1
            else:
                summary["low_confidence"] += 1

        return summary

    def _format_results_table(self, results: list[EvalResult]) -> str:
        """格式化结果表格"""
        rows = []

        for r in results:
            status_class = f"status-{r.status.value}"
            confidence_class = f"confidence-{r.confidence.value}"

            evidence_html = ""
            for e in r.evidence_list[:2]:
                evidence_html += f'''<div class="evidence">
                    <a href="{e.source_url}" target="_blank">📄 {e.source_url[:50]}...</a>
                </div>'''

            gaps_html = ""
            if r.gaps:
                gaps_html = f'<div class="gaps">⚠️ {"; ".join(r.gaps)}</div>'

            row = f"""<tr>
                <td>{r.requirement_id}</td>
                <td class="{status_class}">{self._status_to_cn(r.status)}</td>
                <td class="{confidence_class}">{r.confidence.value} ({r.confidence_score:.0%})</td>
                <td>{r.matched_component_name or "-"}</td>
                <td>{r.analysis[:200]}{"..." if len(r.analysis) > 200 else ""}</td>
                <td>{evidence_html}</td>
            </tr>"""
            rows.append(row)

        return "\n".join(rows)

    def _status_to_cn(self, status: EvalStatus) -> str:
        """状态转中文"""
        mapping = {
            EvalStatus.SATISFIED: "✅ 满足",
            EvalStatus.PARTIALLY_SATISFIED: "⚠️ 部分满足",
            EvalStatus.NOT_SATISFIED: "❌ 不满足",
            EvalStatus.UNKNOWN: "❓ 无法判断",
        }
        return mapping.get(status, status.value)
