#!/bin/bash

# manus_agent 项目启动脚本
# 功能：自动启动后端和前端，优雅停止服务

set -e  # 遇到错误立即退出

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 清理函数
cleanup() {
    log_warn "正在停止所有服务..."
    
    if [ ! -z "$BACKEND_PID" ]; then
        log_info "停止后端服务 (PID: $BACKEND_PID)..."
        kill -TERM $BACKEND_PID 2>/dev/null || true
        wait $BACKEND_PID 2>/dev/null || true
    fi
    
    if [ ! -z "$FRONTEND_PID" ]; then
        log_info "停止前端服务 (PID: $FRONTEND_PID)..."
        kill -TERM $FRONTEND_PID 2>/dev/null || true
        wait $FRONTEND_PID 2>/dev/null || true
    fi
    
    log_success "所有服务已停止"
    exit 0
}

# 捕获退出信号
trap cleanup SIGINT SIGTERM

# 检查端口是否被占用
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1 ; then
        log_error "端口 $port 已被占用！"
        log_info "请运行以下命令查看占用进程："
        echo "  lsof -i :$port"
        return 1
    fi
    return 0
}

# 检查 Python 和依赖
check_backend_deps() {
    log_info "检查后端环境..."
    
    # 检查 Python 3.11
    if ! command -v python3.11 &> /dev/null; then
        log_error "Python 3.11 未安装！"
        log_info "请先安装 Python 3.11"
        return 1
    fi
    
    # 检查 requirements.txt 中的关键依赖
    if ! python3.11 -c "import fastapi" 2>/dev/null; then
        log_warn "后端依赖未安装或不完整"
        log_info "正在安装后端依赖..."
        cd "$BACKEND_DIR"
        pip3.11 install -r requirements.txt || {
            log_error "依赖安装失败！"
            return 1
        }
        log_success "后端依赖安装完成"
    else
        log_success "后端依赖检查通过"
    fi
    
    return 0
}

# 检查 Node 和依赖
check_frontend_deps() {
    log_info "检查前端环境..."
    
    # 检查 Node.js
    if ! command -v node &> /dev/null; then
        log_error "Node.js 未安装！"
        log_info "请先安装 Node.js (建议 v18+)"
        return 1
    fi
    
    # 检查 npm
    if ! command -v npm &> /dev/null; then
        log_error "npm 未安装！"
        return 1
    fi
    
    # 检查 node_modules
    if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
        log_warn "前端依赖未安装"
        log_info "正在安装前端依赖（可能需要几分钟）..."
        cd "$FRONTEND_DIR"
        npm install || {
            log_error "依赖安装失败！"
            return 1
        }
        log_success "前端依赖安装完成"
    else
        log_success "前端依赖检查通过"
    fi
    
    return 0
}

# 启动后端
start_backend() {
    log_info "启动后端服务..."
    
    cd "$BACKEND_DIR"
    
    # 使用 nohup 在后台运行，输出重定向到日志文件
    nohup env PYTHONPATH=.. python3.11 -m uvicorn src.main:app \
        --host 127.0.0.1 \
        --port 8099 \
        --reload \
        > "$PROJECT_ROOT/backend.log" 2>&1 &
    
    BACKEND_PID=$!
    
    # 等待后端启动
    log_info "等待后端启动（最多 10 秒）..."
    for i in {1..20}; do
        if curl -s http://127.0.0.1:8099/health > /dev/null 2>&1; then
            log_success "后端服务启动成功！(PID: $BACKEND_PID)"
            log_info "后端地址: http://127.0.0.1:8099"
            log_info "后端日志: $PROJECT_ROOT/backend.log"
            return 0
        fi
        sleep 0.5
    done
    
    log_error "后端启动超时或失败"
    log_info "查看日志: tail -f $PROJECT_ROOT/backend.log"
    return 1
}

# 启动前端
start_frontend() {
    log_info "启动前端服务..."
    
    cd "$FRONTEND_DIR"
    
    # 使用 nohup 在后台运行，输出重定向到日志文件
    nohup npm run dev > "$PROJECT_ROOT/frontend.log" 2>&1 &
    
    FRONTEND_PID=$!
    
    # 等待前端启动
    log_info "等待前端启动（最多 15 秒）..."
    for i in {1..30}; do
        if curl -s http://localhost:5175 > /dev/null 2>&1; then
            log_success "前端服务启动成功！(PID: $FRONTEND_PID)"
            log_info "前端地址: http://localhost:5175"
            log_info "前端日志: $PROJECT_ROOT/frontend.log"
            return 0
        fi
        sleep 0.5
    done
    
    log_warn "前端启动可能需要更长时间，请稍候..."
    log_success "前端服务已在后台启动 (PID: $FRONTEND_PID)"
    log_info "查看日志: tail -f $PROJECT_ROOT/frontend.log"
    return 0
}

# 主函数
main() {
    echo ""
    log_info "=================================="
    log_info "  manus_agent 项目启动脚本"
    log_info "=================================="
    echo ""
    
    # 检查端口
    log_info "检查端口占用..."
    check_port 8099 || exit 1
    check_port 5175 || log_warn "前端端口 5175 被占用，Vite 将自动使用其他端口"
    
    # 检查依赖
    check_backend_deps || exit 1
    check_frontend_deps || exit 1
    
    echo ""
    log_info "开始启动服务..."
    echo ""
    
    # 启动后端
    start_backend || {
        log_error "后端启动失败，退出"
        exit 1
    }
    
    echo ""
    
    # 启动前端
    start_frontend || {
        log_error "前端启动失败，清理并退出"
        cleanup
        exit 1
    }
    
    echo ""
    log_success "=================================="
    log_success "  所有服务启动成功！"
    log_success "=================================="
    echo ""
    log_info "访问地址:"
    echo "  - 前端: http://localhost:5175"
    echo "  - 后端: http://127.0.0.1:8099"
    echo "  - 后端健康检查: http://127.0.0.1:8099/health"
    echo ""
    log_info "日志文件:"
    echo "  - 后端: $PROJECT_ROOT/backend.log"
    echo "  - 前端: $PROJECT_ROOT/frontend.log"
    echo ""
    log_info "实时查看日志:"
    echo "  - 后端: tail -f $PROJECT_ROOT/backend.log"
    echo "  - 前端: tail -f $PROJECT_ROOT/frontend.log"
    echo ""
    log_warn "按 Ctrl+C 停止所有服务"
    echo ""
    
    # 等待用户中断
    wait
}

# 执行主函数
main
