#!/bin/bash

# manus_agent 项目状态检查脚本
# 功能：检查前后端服务运行状态

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[!]${NC} $1"
}

log_header() {
    echo -e "${CYAN}$1${NC}"
}

# 检查端口状态
check_port() {
    local port=$1
    local service=$2
    
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        local pid=$(lsof -ti:$port)
        local cmd=$(ps -p $pid -o comm= 2>/dev/null)
        log_success "$service 运行中 (端口: $port, PID: $pid, 进程: $cmd)"
        return 0
    else
        log_error "$service 未运行 (端口: $port)"
        return 1
    fi
}

# 检查 HTTP 服务
check_http() {
    local url=$1
    local service=$2
    
    if curl -s -o /dev/null -w "%{http_code}" "$url" | grep -q "200\|301\|302"; then
        log_success "$service HTTP 响应正常"
        return 0
    else
        log_error "$service HTTP 响应异常"
        return 1
    fi
}

# 检查 WebSocket
check_websocket() {
    local url=$1
    
    # 简单检查 WebSocket 端点是否可访问
    if curl -s -o /dev/null "$url"; then
        log_success "WebSocket 端点可访问"
        return 0
    else
        log_error "WebSocket 端点不可访问"
        return 1
    fi
}

# 查看最近日志
show_recent_logs() {
    local logfile=$1
    local service=$2
    local lines=${3:-10}
    
    if [ -f "$logfile" ]; then
        log_header "\n最近 $lines 条 $service 日志:"
        echo "----------------------------------------"
        tail -n $lines "$logfile"
        echo "----------------------------------------"
    else
        log_warn "$service 日志文件不存在: $logfile"
    fi
}

# 主函数
main() {
    echo ""
    log_header "=========================================="
    log_header "  manus_agent 项目状态"
    log_header "=========================================="
    echo ""
    
    # 检查后端
    log_header "【后端服务】"
    BACKEND_RUNNING=0
    check_port 8099 "后端服务" && BACKEND_RUNNING=1
    
    if [ $BACKEND_RUNNING -eq 1 ]; then
        check_http "http://127.0.0.1:8099/health" "后端健康检查"
        check_websocket "http://127.0.0.1:8099/ws" 
    fi
    
    echo ""
    
    # 检查前端
    log_header "【前端服务】"
    FRONTEND_RUNNING=0
    check_port 5175 "前端服务" && FRONTEND_RUNNING=1
    
    if [ $FRONTEND_RUNNING -eq 0 ]; then
        # 尝试检查其他可能的端口
        check_port 5176 "前端服务" && FRONTEND_RUNNING=1 || true
        check_port 5177 "前端服务" && FRONTEND_RUNNING=1 || true
    fi
    
    if [ $FRONTEND_RUNNING -eq 1 ]; then
        check_http "http://localhost:5175" "前端页面"
    fi
    
    echo ""
    
    # 日志文件状态
    log_header "【日志文件】"
    if [ -f "$PROJECT_ROOT/backend.log" ]; then
        local backend_size=$(du -h "$PROJECT_ROOT/backend.log" | cut -f1)
        log_info "后端日志: $PROJECT_ROOT/backend.log ($backend_size)"
    else
        log_warn "后端日志文件不存在"
    fi
    
    if [ -f "$PROJECT_ROOT/frontend.log" ]; then
        local frontend_size=$(du -h "$PROJECT_ROOT/frontend.log" | cut -f1)
        log_info "前端日志: $PROJECT_ROOT/frontend.log ($frontend_size)"
    else
        log_warn "前端日志文件不存在"
    fi
    
    # 显示最近日志（如果指定 --logs 参数）
    if [ "$1" == "--logs" ]; then
        local lines=${2:-20}
        echo ""
        show_recent_logs "$PROJECT_ROOT/backend.log" "后端" "$lines"
        show_recent_logs "$PROJECT_ROOT/frontend.log" "前端" "$lines"
    fi
    
    echo ""
    log_header "=========================================="
    
    if [ $BACKEND_RUNNING -eq 1 ] && [ $FRONTEND_RUNNING -eq 1 ]; then
        log_success "所有服务运行正常"
        echo ""
        log_info "访问地址: http://localhost:5175"
    else
        log_error "部分服务未运行"
        echo ""
        log_info "启动服务: ./start.sh"
    fi
    
    log_header "=========================================="
    echo ""
    log_info "实用命令:"
    echo "  - 查看状态: ./status.sh"
    echo "  - 查看日志: ./status.sh --logs [行数]"
    echo "  - 实时后端日志: tail -f backend.log"
    echo "  - 实时前端日志: tail -f frontend.log"
    echo "  - 停止服务: ./stop.sh"
    echo ""
}

# 执行主函数
main "$@"
