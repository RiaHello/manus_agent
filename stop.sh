#!/bin/bash

# manus_agent 项目停止脚本
# 功能：停止所有正在运行的前后端服务

set -e

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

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

# 停止指定端口的进程
kill_port() {
    local port=$1
    local service=$2
    
    local pids=$(lsof -ti:$port 2>/dev/null)
    
    if [ -z "$pids" ]; then
        log_info "$service (端口 $port): 没有运行中的进程"
        return 0
    fi
    
    log_info "停止 $service (端口 $port, PID: $pids)..."
    
    for pid in $pids; do
        kill -TERM $pid 2>/dev/null || kill -9 $pid 2>/dev/null || true
    done
    
    # 等待进程结束
    sleep 1
    
    # 验证是否停止
    if lsof -ti:$port >/dev/null 2>&1; then
        log_warn "$service 进程可能未完全停止，尝试强制杀死..."
        kill -9 $(lsof -ti:$port 2>/dev/null) 2>/dev/null || true
    fi
    
    log_success "$service 已停止"
}

# 清理日志文件（可选）
cleanup_logs() {
    if [ "$1" == "--clean-logs" ]; then
        log_info "清理日志文件..."
        rm -f "$PROJECT_ROOT/backend.log"
        rm -f "$PROJECT_ROOT/frontend.log"
        log_success "日志文件已清理"
    fi
}

# 主函数
main() {
    echo ""
    log_info "=================================="
    log_info "  停止 manus_agent 项目"
    log_info "=================================="
    echo ""
    
    # 停止后端（端口 8099）
    kill_port 8099 "后端服务"
    
    # 停止前端（端口 5175 及可能的其他端口）
    kill_port 5175 "前端服务"
    kill_port 5176 "前端服务（备用端口）" 2>/dev/null || true
    kill_port 5177 "前端服务（备用端口）" 2>/dev/null || true
    
    # 清理日志（如果指定）
    cleanup_logs "$1"
    
    echo ""
    log_success "=================================="
    log_success "  所有服务已停止"
    log_success "=================================="
    echo ""
}

# 执行主函数
main "$@"
