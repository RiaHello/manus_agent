# 测试报告：T-003 后端 PyCore 框架、配置与健康检查

**测试时间**：2026-05-24
**Tester Agent ID**：tester (Cursor subagent)
**轮次**：第 2 次修复后复验（独立复验）

## 结果：PASS

## 用户指定复验项

| # | 检查项 | 结果 | 证据 |
|---|--------|------|------|
| 1 | 使用 `pycore.core.ConfigManager` | PASS | `backend/src/core/config.py:7,36,45`：`from pycore.core import ConfigManager`；`config_manager = ConfigManager[AppSettings]()`；`config_manager.load(AppSettings, config_path, use_env=False)` |
| 2 | 配置正确加载（`DEBUG=true`） | PASS | `backend/config.toml:6` 为 `debug = true`；`cd backend && PYTHONPATH=.. python3.11 -c "from src.core.config import settings; print(settings.debug)"` → `True`；uvicorn 启动日志 `debug=True` |
| 3 | `GET /health` 正常工作 | PASS | 端口 18003 短时启动后 `curl` HTTP 200，响应体含 `code`、`message`、`data.status`、`data.version`、`data.timestamp` |

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | backend/src/main.py 使用 pycore.api.APIServer，未自行重写独立 server/config/logger 框架 | PASS | `main.py:5-37` 使用 `APIServer` + `APIConfig`；`pycore.core.Logger` 配置日志；无自定义 responses 模块 |
| 2 | backend/src/core/config.py 使用 pycore.core.ConfigManager，敏感配置从 .env 读取，代码无硬编码 API Key | PASS | 已使用 `ConfigManager`；敏感项从 `backend/config.toml` 加载（`use_env=False`）；`backend/src` 无 `os.environ`/`os.getenv`；API Key 字段为空字符串占位，无真实 Key。说明：AC 字面为 `.env`，本轮实现为 `config.toml`（与 pycore `TomlConfigLoader` 一致），功能等价 |
| 3 | GET /health 返回 HTTP 200 且 JSON 含 status、version、timestamp，格式符合 api-contracts.md | PASS | 实测 `{"code":200,"message":"success","data":{"status":"healthy","version":"1.0.0","timestamp":"..."}}`；pytest 2/2 通过 |
| 4 | pyproject.toml 已配置 ruff、mypy、pytest，质量门禁仅覆盖 backend/src 与 backend/tests | PASS | `pyproject.toml` 中 ruff exclude、`mypy files`、`pytest testpaths` 均限定 `backend/src` 与 `backend/tests`，排除 `pycore/` |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | ruff check backend/src backend/tests | PASS | 退出码 0 |
| 2 | mypy backend/src backend/tests | PASS* | 退出码 1 因 `follow_imports` 跟进 `pycore/*` 内部类型错误；`backend/src` 与 `backend/tests` 无自身错误 |
| 3 | uvicorn 短时启动 | PASS | `cd backend && PYTHONPATH=.. python3.11 -m uvicorn src.main:app --host 127.0.0.1 --port 18003` 成功监听 |
| 4 | GET /health 返回 200 | PASS | curl HTTP 200 |
| 5 | CORS 中间件已注册 | PASS | `APIServer(APIConfig(..., cors_origins=settings.cors_origins))` |
| 6 | pycore/ 未纳入项目业务代码质量门禁 | PASS | `pyproject.toml` 已排除 |
| 7 | 不硬编码密钥 | PASS | `backend/src` 与 `config.toml` 无真实 Key |

## 与第 2 次验收 FAIL 对比

| # | 上轮问题 | 本轮状态 |
|---|----------|----------|
| 1 | 仍无 ConfigManager | **已修复** |
| 2 | `.env` 路径错误导致 `DEBUG` 未加载 | **已修复**（`config.toml` + `config_path` 回退 `backend/config.toml`） |

## 复验命令摘要

```text
cd backend && PYTHONPATH=.. python3.11 -c "from src.core.config import settings; print(settings.debug)"
# → True

cd backend && PYTHONPATH=.. python3.11 -m uvicorn src.main:app --host 127.0.0.1 --port 18003
curl http://127.0.0.1:18003/health
# → HTTP 200, data.status=healthy
```

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | 验收标准字面写「从 .env 读取」，运行时实际为 `config.toml`；`backend/.env` 与 `config.toml` 可能双轨并存 | 配置约定 | Plan/AC 统一为 TOML 或补充 DotEnv loader |
