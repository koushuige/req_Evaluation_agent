#!/bin/bash
# 产品需求智能评估系统 - Docker 启动脚本

set -e

echo "🚀 产品需求智能评估系统 - Docker 启动"
echo ""

# 检查 Docker
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker 未运行，请先启动 Docker Desktop"
    exit 1
fi

echo "✅ Docker 已就绪"

# 检查配置文件
if [ ! -f "config.json" ]; then
    echo "⚠️  config.json 不存在，使用默认配置"
    cp config.json.example config.json
    echo "📝 请编辑 config.json 配置 API Key"
fi

# 创建存储目录
mkdir -p storage/chroma_db storage/reports

# 停止旧容器
echo "⏹️  停止旧容器..."
docker compose down > /dev/null 2>&1 || true

# 构建并启动
echo "🔨 构建 Docker 镜像（首次需要 10-20 分钟）..."
docker compose build

echo "🚀 启动服务..."
docker compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 15

# 检查状态
if docker compose ps | grep -q "Up"; then
    echo ""
    echo "✅ 服务启动成功！"
    echo ""
    echo "🌐 访问地址：http://localhost:7860"
    echo ""
    echo "📋 使用步骤:"
    echo "  1. 浏览器打开 http://localhost:7860"
    echo "  2. 上传组件清单 Excel"
    echo "  3. 上传招标需求文档"
    echo "  4. 点击开始评估"
    echo ""
    echo "📁 查看日志：docker compose logs -f"
    echo "⏹️  停止服务：docker compose down"
else
    echo "❌ 服务启动失败，请查看日志："
    docker compose logs
fi
