#!/bin/bash
# ==========================================
# 日报管理系统 一键部署/升级脚本
# 用法: ./deploy.sh
# ==========================================

set -e

echo "=========================================="
echo "  日报管理系统 - 部署/升级"
echo "=========================================="

# ���查 .env 文件
if [ ! -f .env ]; then
    echo "❌ 未找到 .env 文件，请先复制并配置："
    echo "   cp .env.example .env"
    echo "   vim .env"
    exit 1
fi

# 拉取最新代码（如果是 git 仓库）
if [ -d .git ]; then
    echo "📥 拉取最新代码..."
    git pull origin main
fi

# 构建并启动 Docker 服务（前端在 Docker 内构建）
echo "🐳 构建并启动服务..."
docker compose up -d --build

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 8

# 健康检查
if curl -sf http://localhost/api/health > /dev/null 2>&1; then
    echo "✅ 部署成功！"
    echo "   访问地址: http://$(hostname -I | awk '{print $1}')"
else
    echo "⚠️  服务可能仍在启动中，请稍后检查"
    echo "   ��看日志: docker compose logs -f backend"
fi

echo ""
echo "=========================================="
echo "  常用命令："
echo "  查看日志:   docker compose logs -f backend"
echo "  重启服务:   docker compose restart"
echo "  停止服务:   docker compose down"
echo "=========================================="
