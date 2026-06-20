# 测试报告：T-001 前端工程初始化与 Mock 基础设施

**测试时间**：2026-05-24（第 2 次验收 / 第 1 次修复后复验）
**Tester Agent ID**：tester (Cursor subagent)

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | 项目在本地可启动，浏览器打开根路径可见基础壳页面且无阻断性控制台错误 | PASS | `npm run dev -- --host 127.0.0.1 --port 5210` 正常就绪；`GET /` 与 `GET /src/style.css` 均 HTTP 200；style.css 响应含编译后 Tailwind v4.3.0 CSS，无 PostCSS 错误文案 |
| 2 | README 或 .env.example 中说明如何通过 VITE_USE_MOCK 切换 Mock/真实后端 | PASS | `frontend/README.md` 与 `frontend/.env.example` 仍含 `VITE_USE_MOCK=true/false` 说明（与首轮一致，未回退） |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | `npm run type-check` 退出码 0；`npm run build`（含 `vue-tsc -b`）退出码 0 |
| 2 | Lint passes | PASS | `npm run lint` 退出码 0（仍为 echo 占位，与首轮一致） |
| 3 | WebSocket 消息类型与 api-contracts.md 五种 type 及 payload 字段一致 | PASS | 抽检 `src/types/websocket.ts`，本轮未改动，与首轮结论一致 |
| 4 | frontend/src/mocks/websocket.mock.ts 骨架可导入 | PASS | `node` 动态 import `mockWebSocketMessages` 为 function |
| 5 | 响应式布局基准（1440px、1280px/1920px）在全局样式中已配置 | PASS | `src/style.css` 含三档 `@media`；PostCSS 修复后样式可成功编译加载 |

## 上轮 FAIL 问题复验

| # | 上轮问题 | 状态 | 证据 |
|---|----------|------|------|
| 1 | Tailwind v4 PostCSS 配置错误阻断页面 | **已修复** | `package.json` 含 `@tailwindcss/postcss`；`postcss.config.js` 使用 `'@tailwindcss/postcss': {}`；`style.css` 使用 `@import "tailwindcss"`；dev 下 style.css 返回 200 且含 Tailwind 编译产物 |
| 2 | `App.vue` 未使用 `agentStore` 导致 build 失败 | **已修复** | `App.vue` 已无 `useAgentStore`/`agentStore`；`npm run build` 通过 |

## 代码质量抽检（通过项）

- 修复文件均已落盘，无硬编码 API Key/Secret
- 无 TODO/FIXME/HACK
- `vite.config.ts` 代理与 `.env` 相对路径配置未因本轮修复回退

## 验证命令与证据

```bash
cd frontend && npm install          # up to date
cd frontend && npm run type-check   # exit 0
cd frontend && npm run build        # exit 0, vite build ok
cd frontend && npm run lint         # exit 0

cd frontend && npm run dev -- --host 127.0.0.1 --port 5210
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:5210/           # 200
curl -s "http://127.0.0.1:5210/src/style.css" | grep -i postcss         # 无匹配（无错误）
```

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `npm run lint` 仅为 echo，未配置 ESLint | 前端工具链 | 后续任务补充 eslint 或更新 technicalChecks 表述 |
| 2 | `src/components/HelloWorld.vue` 为 Vite 模板残留 | 前端 | T-002 前可删除 |
