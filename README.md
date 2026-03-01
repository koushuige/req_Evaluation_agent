# 🤖 产品需求智能评估系统

> 基于 LLM 多智能体的自动化评估系统，智能分析产品组件是否满足招标需求，提供可追溯的评估依据和证据引用。

---

## ✨ 功能特性

- **📊 智能解析** - LLM 自动识别不固定格式 Excel，支持任意列结构
- **📄 多格式支持** - Excel/Word 招标需求文档，智能提取需求项
- **🔍 官网搜索** - 自动搜索组件官方文档和技术规格，构建知识图谱
- **📚 版本管理** - 知识库按产品版本隔离，支持产品迭代管理
- **🤖 智能评估** - 3 大智能体协同工作，LLM 驱动的需求匹配与分析
- **🔗 证据追溯** - 每条判断附带官网文档链接和原文引用，确保可信度
- **📁 报告导出** - HTML/Excel 双格式评估报告，支持在线查看和下载
- **⚙️ 可配置** - 大模型服务商、并发数、置信度阈值均可配置

---

## 🏗️ 智能体架构

| 智能体 | 职责 | 核心能力 |
|--------|------|----------|
| **ParserAgent** | 文档解析 | LLM 识别 Excel 列结构、提取组件/需求信息 |
| **SearchAgent** | 知识构建 | 搜索官网、爬取文档、向量化存储 |
| **EvaluatorAgent** | 评估分析 | 需求匹配、置信度评分、证据引用 |

### 工作流程

```
1. 组件学习阶段
   上传 Excel → LLM 识别结构 → 提取组件 → 搜索官网 → 构建知识库

2. 需求评估阶段
   上传需求 → 提取需求项 → 检索知识库 → 匹配分析 → 生成报告
```

---

## 🚀 快速开始

### Docker 部署（推荐）

```bash
# 1. 配置 API Key
cp config.json.example config.json
# 编辑 config.json，填入你的 API Key

# 2. 启动服务
docker compose up -d

# 3. 访问界面
# 浏览器打开 http://localhost:80
```

### 本地运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 安装浏览器
playwright install chromium

# 3. 配置并启动
cp config.json.example config.json
python app.py

# 4. 访问 http://localhost:7860
```

---

## 📖 使用指南

### 3 步完成评估

#### 📦 步骤 1: 上传并学习产品组件

1. 输入产品线名称和版本号
2. 上传 Excel 格式组件清单（系统自动识别列结构）
3. 点击"解析并学习"，系统自动：
   - ✅ 解析组件信息
   - ✅ 搜索组件官网文档
   - ✅ 构建产品知识库

**预计耗时**: 2-5 分钟

**Excel 格式要求**:
- 必须包含"组件名称"列
- 可选：类别、版本、描述、官网链接等
- 系统自动识别列结构，无需固定格式

#### 📄 步骤 2: 上传招标需求

1. 上传 Excel 或 Word 格式的需求文档
2. 系统自动提取需求项

**支持格式**:
- Excel (.xlsx, .xls): 结构化的需求列表
- Word (.docx, .doc): 招标文件、技术规格书

**预计耗时**: 30 秒 -1 分钟

#### ⚙️ 步骤 3: 执行评估

1. 点击"🚀 开始评估"
2. 系统智能分析产品是否满足需求
3. 自动生成评估报告

**预计耗时**: 1-3 分钟

#### 📥 下载评估报告

- ✅ 评估完成后，报告下载区域自动显示
- 📄 HTML 报告：在线查看，支持证据链接跳转
- 📊 Excel 报告：下载编辑，便于分享汇报
- 🔗 每条评估都附带官网文档依据

---

## 📊 评估结果说明

### 评估状态

| 状态 | 标识 | 说明 |
|------|------|------|
| 满足 | ✅ | 完全满足需求，有明确文档依据 |
| 部分满足 | ⚠️ | 部分满足，存在差距 |
| 不满足 | ❌ | 明确不满足需求 |
| 无法判断 | ❓ | 信息不足，需人工复核 |

### 置信度级别

| 级别 | 分数 | 说明 |
|------|------|------|
| 高 | >80% | 强烈推荐采信 |
| 中 | 60-80% | 建议参考 |
| 低 | <60% | 需人工复核 |

---

## ⚙️ 配置说明

### config.json

```json
{
  "llm_providers": {
    "dashscope": {
      "baseURL": "https://coding.dashscope.aliyuncs.com/v1",
      "apiKey": "sk-your-api-key",
      "models": {
        "qwen3.5-plus": {
          "name": "Qwen3.5 Plus",
          "options": {
            "thinking": {
              "type": "enabled",
              "budgetTokens": 1024
            }
          }
        }
      }
    }
  },
  "default_provider": "dashscope",
  "default_model": "qwen3.5-plus",
  "max_workers": 4,
  "tavily_api_key": "your-tavily-key",
  "storage_path": "./storage",
  "confidence_threshold_high": 0.8,
  "confidence_threshold_medium": 0.6
}
```

### 关键配置说明

| 配置项 | 说明 | 默认值 | 建议值 |
|--------|------|--------|--------|
| `max_workers` | 并发工作线程数 | 4 | 2C2G 设为 2，4C4G 设为 4 |
| `tavily_api_key` | Tavily 搜索 API Key | 空 | 建议配置，用于搜索官网 |
| `confidence_threshold_high` | 高置信度阈值 | 0.8 | 0.7-0.9 |
| `confidence_threshold_medium` | 中置信度阈值 | 0.6 | 0.5-0.7 |

### 支持的 LLM 服务商

- ✅ **阿里云 DashScope** (通义千问)
- ✅ **DeepSeek** (深度求索)
- ✅ **OpenAI 兼容接口**
- ✅ **Ollama** (本地模型)

---

## 🛠️ 项目结构

```
req_Evaluation_agent/
├── app.py                      # Gradio GUI 入口
├── config.py                   # 配置管理
├── config.json                 # 运行时配置
├── requirements.txt            # Python 依赖
├── Dockerfile                  # Docker 镜像
├── docker-compose.yml          # Docker 编排
├── README.md                   # 项目文档
├── agents/                     # 智能体层
│   ├── parser_agent.py         # 文档解析智能体
│   ├── search_agent.py         # 搜索爬取智能体
│   └── evaluator_agent.py      # 评估分析智能体
├── services/                   # 核心服务
│   ├── llm_service.py          # 大模型调用
│   ├── search_service.py       # 搜索/爬取
│   └── vector_store.py         # 向量数据库
├── models/                     # 数据模型
│   ├── component.py            # 组件模型
│   └── requirement.py          # 需求模型
└── utils/                      # 工具函数
    ├── excel_parser.py         # Excel 解析
    ├── word_parser.py          # Word 解析
    └── report_generator.py     # 报告生成
```

---

## 🔍 故障排查

### Docker 启动失败

```bash
# 检查 Docker 状态
docker compose ps

# 查看日志
docker compose logs -f

# 重新构建
docker compose down
docker compose build --no-cache
docker compose up -d
```

### LLM API 调用失败

```bash
# 检查 API Key 配置
cat config.json | grep apiKey

# 测试连接
curl -X POST https://your-api-url/v1/chat/completions \
  -H "Authorization: Bearer YOUR_KEY" \
  -H "Content-Type: application/json"
```

### 内存不足 (2C2G 服务器)

```json
// config.json
{
  "max_workers": 2  // 降低并发数
}
```

### 报告无法下载

```bash
# 检查存储目录权限
ls -la storage/reports/

# 确保目录存在
mkdir -p storage/reports
```

---

## 📄 许可证

MIT License

---

## 🙏 致谢

感谢以下开源项目:

- [Gradio](https://gradio.app) - UI 框架
- [LangChain](https://langchain.com) - LLM 编排
- [ChromaDB](https://trychroma.com) - 向量数据库
- [Playwright](https://playwright.dev) - 网页爬取
- [Tavily](https://tavily.com) - 搜索 API

---

<div align="center">

**🌟 如果这个项目对你有帮助，请给一个 Star!**

Made with ❤️

</div>
