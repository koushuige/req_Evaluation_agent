# 产品需求智能评估系统 - 快速启动指南

## 🚀 方式一：Docker 启动（推荐）

### 启动命令
```bash
cd /Users/cms/cms_project/req_Evaluation_agent
./start.sh
```

### 或手动启动
```bash
cd /Users/cms/cms_project/req_Evaluation_agent
docker compose up -d
```

### 访问地址
http://localhost:7860

### 常用命令
```bash
# 查看日志
docker compose logs -f

# 停止服务
docker compose down

# 重启服务
docker compose restart

# 重新构建
docker compose build --no-cache
```

---

## 🐍 方式二：本地 Python 运行

### 1. 安装依赖
```bash
cd /Users/cms/cms_project/req_Evaluation_agent
pip3 install -r requirements.txt
```

### 2. 安装浏览器
```bash
python3 -m playwright install chromium
```

### 3. 启动应用
```bash
python3 app.py
```

### 4. 访问
http://localhost:7860

---

## ⚙️ 配置说明

### 配置 API Key
编辑 `config.json`：
```json
{
  "llm_providers": {
    "dashscope": {
      "baseURL": "https://coding.dashscope.aliyuncs.com/v1",
      "apiKey": "sk-你的 API_KEY"
    }
  },
  "max_workers": 2,  // 2C2G 建议设为 2
  "tavily_api_key": ""  // 可选，用于搜索官网
}
```

### 2C2G 配置优化
```json
{
  "max_workers": 2,
  "confidence_threshold_high": 0.75,
  "confidence_threshold_medium": 0.5
}
```

---

## 📊 资源需求

| 配置 | 最低 | 推荐 |
|------|------|------|
| CPU | 2 核 | 4 核 |
| 内存 | 2GB | 4GB+ |
| 磁盘 | 10GB | 20GB+ |

### 2C2G 使用建议
1. 添加 Swap（建议 2GB）
2. 设置 `max_workers: 2`
3. 避免同时处理大文件（>100 组件）

---

## 📁 目录结构
```
req_Evaluation_agent/
├── config.json          # 配置文件
├── app.py               # 主程序
├── start.sh             # 启动脚本
├── docker-compose.yml   # Docker 配置
├── storage/             # 数据存储
│   ├── chroma_db/       # 向量库
│   └── reports/         # 生成的报告
└── ...
```

---

## 🔧 故障排查

### Docker 构建慢
使用国内镜像源：
```bash
# 创建 /etc/docker/daemon.json
{
  "registry-mirrors": [
    "https://docker.m.daocloud.io",
    "https://huecker.io"
  ]
}
```

### 内存不足
```bash
# 查看内存使用
docker stats

# 限制容器内存
# 编辑 docker-compose.yml，添加：
deploy:
  resources:
    limits:
      memory: 2G
```

### 端口被占用
```bash
# 修改端口
# docker-compose.yml: ports:
#   - "自定义端口:7860"
```

---

## 📞 使用流程

1. **启动服务** → `./start.sh`
2. **打开浏览器** → http://localhost:7860
3. **上传组件清单** → Excel 格式，输入产品线和版本
4. **系统学习** → 自动搜索官网、构建知识库
5. **上传需求文档** → Excel 或 Word
6. **开始评估** → 查看 HTML 报告或下载 Excel

---

## 🎯 最佳实践

### 组件清单 Excel
- 确保包含"组件名称"列
- 可包含：类别、版本、描述、官网链接等
- 系统会自动识别列结构

### 需求文档
- Excel：结构化的需求列表
- Word：招标文件、技术规格书
- 支持混合格式

### 评估报告
- HTML：在线查看，带证据链接
- Excel：可编辑，便于分享
- 每条评估都有依据引用
