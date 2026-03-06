#!/bin/bash

# BSC Scanner - 攻击流水线启动脚本

set -e

echo "🚀 BSC Scanner - 攻击流水线"
echo "================================"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查依赖
check_dependencies() {
    echo -e "${YELLOW}检查依赖...${NC}"
    
    # 检查 Python
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}❌ Python 3 未安装${NC}"
        exit 1
    fi
    
    # 检查 Foundry
    if ! command -v forge &> /dev/null; then
        echo -e "${YELLOW}⚠️ Foundry 未安装，PoC 测试将被禁用${NC}"
    fi
    
    # 检查 Redis
    if ! pgrep -x "redis-server" > /dev/null; then
        echo -e "${YELLOW}⚠️ Redis 未运行，缓存将被禁用${NC}"
    fi
    
    echo -e "${GREEN}✅ 依赖检查完成${NC}"
}

# 启动 MLX 模型
start_models() {
    echo -e "${YELLOW}检查 MLX 模型...${NC}"
    
    # 检查 122B 模型
    if curl -s http://127.0.0.1:1234/v1/models > /dev/null 2>&1; then
        echo -e "${GREEN}✅ 122B 模型已运行${NC}"
    else
        echo -e "${RED}❌ 122B 模型未运行${NC}"
        echo "请先启动模型: python -m mlx_lm.server --model <path> --port 1234"
        exit 1
    fi
    
    # 检查 9B 模型
    if curl -s http://127.0.0.1:1237/v1/models > /dev/null 2>&1; then
        echo -e "${GREEN}✅ 9B 模型已运行${NC}"
    else
        echo -e "${YELLOW}⚠️ 9B 模型未运行 (可选)${NC}"
    fi
}

# 初始化 Foundry 项目
init_foundry() {
    if [ ! -d "exploits/foundry" ]; then
        echo -e "${YELLOW}初始化 Foundry 项目...${NC}"
        mkdir -p exploits/foundry
        cd exploits/foundry
        forge init --no-git
        cd ../..
        echo -e "${GREEN}✅ Foundry 项目已初始化${NC}"
    fi
}

# 启动实时监控
start_monitor() {
    echo -e "${GREEN}🔥 启动实时监控器...${NC}"
    echo -e "${YELLOW}⚠️ 实时监控已迁移，请使用主监控系统${NC}"
    python3 -c "print('Legacy monitor moved to legacy/src/offensive_monitor.py')"
}

# 启动 Dashboard
start_dashboard() {
    echo -e "${GREEN}🎯 启动 Dashboard...${NC}"
    streamlit run src/dashboard.py --server.port 8502 --server.headless true
}

# 运行压力测试
run_stress_test() {
    echo -e "${GREEN}🧪 运行压力测试...${NC}"
    python3 tests/stress_test.py --scans 50 --workers 5
}

# 主菜单
show_menu() {
    echo ""
    echo "请选择操作:"
    echo "1) 启动实时监控 (推荐)"
    echo "2) 启动攻击 Dashboard"
    echo "3) 运行压力测试"
    echo "4) 全部启动 (监控 + Dashboard)"
    echo "5) 退出"
    echo ""
    read -p "选择 [1-5]: " choice
    
    case $choice in
        1)
            start_monitor
            ;;
        2)
            start_dashboard
            ;;
        3)
            run_stress_test
            ;;
        4)
            # 后台启动 Dashboard
            nohup streamlit run src/dashboard.py --server.port 8502 --server.headless true > logs/dashboard.log 2>&1 &
            echo -e "${GREEN}✅ Dashboard 已启动 (http://localhost:8502)${NC}"

            # 前台启动监控
            start_monitor
            ;;
        5)
            echo "退出"
            exit 0
            ;;
        *)
            echo -e "${RED}无效选择${NC}"
            show_menu
            ;;
    esac
}

# 主流程
main() {
    check_dependencies
    start_models
    init_foundry
    show_menu
}

main
