# PROGRESS.md

> Sprint 进度追踪文件，由 sprint-driver skill 维护。
> 不要手动修改 Task 状态——通过触发 sprint-driver 来更新。

## Current Phase
- Sprint: 0
- Milestone: M0 · 工程基础

---

## Sprint 0 (M0 · 工程基础) 🚧 In Progress

> 目标：`docker-compose up` 一键启动，`/health` 返回 200，31 张表建好，Spike 产出迁移完成。

- [x] Task 0.1: 仓库初始化（目录结构 / .gitignore / .env.example / README 骨架）(2026-05-10)
- [x] Task 0.2: Backend 骨架（DDD 四层目录 + 31 张 SQLAlchemy ORM + 9 个 Alembic migration）(2026-05-11)
- [x] Task 0.3: Frontend 骨架（Next.js 15 App Router + Tailwind + shadcn/ui + auth-store）(2026-05-11)
- [x] Task 0.4: Docker Compose（postgres pgvector + redis + langfuse + backend + frontend）(2026-05-11)
- [x] Task 0.5: JWT 认证骨架（jwt_service + auth 中间件 + login/refresh 端点签名）(2026-05-11)
- [x] Task 0.6: Spike 产出物迁移（VLM prompt / 文字 prompt / NL2SQL 沙箱 / 阈值 / 测试集）(2026-05-11)

---

## Sprint 1 (M1 · 记账闭环) ⏳ Not Started

> 目标：新用户能完整走完"注册 → 创建家庭 → 文字记账 → 账本可见"端到端流程。

- [ ] Task 1.1: 完整 JWT 认证流（register / login / refresh / single-family-login + 前端 token 管理）
- [ ] Task 1.2: 家庭管理（创建家庭 / 邀请成员 / 接受邀请 + 前端 onboarding）
- [ ] Task 1.3: Bookkeeper Agent 骨架（LangGraph 图 + extract / dedup_check / confidence_gate / create 节点）
- [ ] Task 1.4: 文字记账端到端（POST /transactions/from-text + 前端快捷输入框 + 确认对话框）
- [ ] Task 1.5: 账本视图（GET /transactions 个人/家庭双视图 + 前端交易列表 + 过滤栏）
- [ ] Task 1.6: 基础测试（use case 单测 ≥ 70% + 认证/记账 API 集成测试 + 50 条文字回归）

---

## Sprint 2 (M1 · 记账闭环) ⏳ Not Started

> 目标：截图记账可用，家庭账本视图有图表，M1 完整闭环演示视频录制完成。

- [ ] Task 2.1: VLM 截图记账（AnthropicVLMAdapter + RecordFromImageUseCase + 前端上传页 + VLM 失败降级）
- [ ] Task 2.2: HITL 修正流程（置信度 < 0.7 弹表单 / 去重命中弹三按钮 + category_corrections 写入）
- [ ] Task 2.3: 家庭账本视图增强（分类聚合 API + 分类饼图 + 30 天趋势线 + 账户卡片 + dashboard 升级）
- [ ] Task 2.4: 分类管理（CRUD + DashScopeEmbeddingAdapter + embedding 去重阈值 0.83 + 前端设置页）
- [ ] Task 2.5: 测试与回归（S1 30 张截图回归 ≥ 85% + HITL E2E 测试 + M1 演示视频 5 分钟）

---

## Sprint 3 (M2 · 分析能力) ⏳ Not Started

> 目标：用户能创建预算看执行进度，月初自动生成月报并推送。

- [ ] Task 3.1: 预算 CRUD + 执行视图（Budget entity + 4 图表聚合 API + 前端预算页 + dashboard 升级）
- [ ] Task 3.2: APScheduler 调度系统（AsyncIOScheduler + SQLAlchemyJobStore + FastAPI lifespan 集成）
- [ ] Task 3.3: Analyst Agent · 月报模式（8 节点 LangGraph 图 + AnomalyDetectionService z-score + PatternRecognitionService + 分步 LLM 生成 + Langfuse trace）
- [ ] Task 3.4: 通知中心（CRUD 端点 + 未读数轮询 + 前端铃铛抽屉）
- [ ] Task 3.5: 邮件推送（smtplib EmailService + markdown→HTML + 月报触发）

---

## Sprint 4 (M2 · 分析能力) ⏳ Not Started

> 目标：用户能和 Analyst Agent 对话查询财务问题，体验 SSE token 级流式 + 多轮记忆。

- [ ] Task 4.1: NL2SQL 工具（基于 S4 重构 + sqlglot 三层沙箱 + 只读连接 + 5s 超时）
- [ ] Task 4.2: Analyst Agent · 对话模式（ChatGraph LangGraph + 意图路由 + PostgresSaver 多轮记忆）
- [ ] Task 4.3: SSE 流式响应基础设施（sse-starlette EventSourceResponse + 8 种事件类型 + 前端 useChatStream hook）
- [ ] Task 4.4: 对话 UI（chat 页面 + 消息列表 / 气泡 / 流式指示器 / 内嵌图表 + thread 列表）
- [ ] Task 4.5: 会话管理（ChatThread / ChatMessage CRUD + thread 切换加载历史）

---

## Sprint 5 (M3 · 储蓄智能) ⏳ Not Started

> 目标：用户能创建 4 类目标，Planner Agent 按权重比例自动分配，支持撤销。

- [ ] Task 5.1: Goal 实体 + CRUD（Goal domain entity + 4 类型 + 7 个端点 + goal_contribution repo）
- [ ] Task 5.2: Planner Agent · 自动分配引擎（AllocationGraph + ProportionalAllocationStrategy Decimal 精确分配 + strategy_snapshot）
- [ ] Task 5.3: 分配 UI（目标列表页 / 详情页 / 创建向导 + 首页快捷分配按钮 + 分配结果弹窗 + 权重编辑器）
- [ ] Task 5.4: 撤销分配（POST /goals/allocations/{id}/revert + 反向 Contribution 模式 + reverted_at 标记）
- [ ] Task 5.5: 测试与回归（分配算法单测 + 撤销 E2E + 压力测试 100 次分配一致性）

---

## Sprint 6 (M3 · 储蓄智能) ⏳ Not Started

> 目标：目标进度可视化升级，里程碑庆祝动画，应急金动态计算，4 类分配触发源全部支持。

- [ ] Task 6.1: 进度可视化升级（SVG 圆形进度条 + 预计完成日期预测 + 30 天 sparkline + 目标详情升级）
- [ ] Task 6.2: 里程碑庆祝（milestone_check_node + 25/50/75/100% 通知 + Framer Motion confetti / 全屏动画）
- [ ] Task 6.3: 应急金动态计算（EmergencyFundService 月均支出 × 6 + 创建时建议浮层 + metadata_json 存参数）
- [ ] Task 6.4: 自动分配触发源扩展（budget_surplus 月初定时 + income/windfall 收入时弹分配提示）
- [ ] Task 6.5: 测试与回归（里程碑边界测试 + 4 类触发源 E2E + 预测算法低数据量稳定性）

---

## Sprint 7 (M4 · 求职演示) ⏳ Not Started

> 目标：Agent Console 实时演示 + Demo 模式 + Langfuse 全集成 + 部署上线 + 演示视频。

- [ ] Task 7.1: Agent Console 后端（WebSocket 端点 + AgentTracePublisher Redis Pub/Sub + LangGraph 节点埋点 + trace 历史 API）
- [ ] Task 7.2: Agent Console 前端（仿 LangSmith 双栏布局 + 实时流虚拟列表 + trace 详情 + 成本监控 + 断线重连）
- [ ] Task 7.3: Demo 模式（DemoDataSeeder 示范家庭 + 2 月 200 条数据 + 5 个目标 + demo reset 端点 + 每日凌晨 reset）
- [ ] Task 7.4: Langfuse 集成（LangfuseObservabilityAdapter + 8 个自定义 metric + 全链路 trace 覆盖所有 Agent）
- [ ] Task 7.5: 数据导出 + 隐私保障（异步 CSV/JSON 导出 + 24h 下载链接 + audit_logs 写入）
- [ ] Task 7.6: README + 部署文档终版（Mermaid 架构图 + Spike 叙事 + 快速启动 + 在线演示链接）
- [ ] Task 7.7: 上线 + 演示视频（VPS 部署 + Caddy HTTPS + 5 分钟产品视频 + 3 分钟 Agent Console 视频）

---

## Buffer Sprint (第 16-19 周) ⏳ Not Started

> 严禁在 Buffer 期开新功能。新想法记入 V1.5_ROADMAP.md。

- [ ] Buffer B.1: 演示路径 P0 bug 修复（以不影响演示为优先级）
- [ ] Buffer B.2: 性能优化（N+1 查询 / 慢 API profiling）
- [ ] Buffer B.3: UX 打磨（动画 / 文案 / 错误提示）
- [ ] Buffer B.4: 简历润色 + LinkedIn 项目描述 + 面试自述准备

---

## Completion Log

| Task | Completed | Notes |
|---|---|---|
| Task 0.1 | 2026-05-10 | Created .env.example, docker-compose.yml, spikes/ dirs, backend/ frontend/ stubs, expanded README |
| Task 0.2 | 2026-05-11 | DDD directory skeleton, 28 ORM models, 9 Alembic migrations (001-009), FastAPI /health endpoint, pytest smoke test |
| Task 0.3 | 2026-05-11 | Next.js 15 + Tailwind + shadcn/ui (button/input/label), Zustand auth-store, axios api-client, login page skeleton; pnpm build passes |
| Task 0.4 | 2026-05-11 | backend/Dockerfile (python:3.11-slim + uv multi-stage), frontend/Dockerfile (node:20-alpine + pnpm + standalone), next.config.ts output:standalone, docker-compose.yml BACKEND_URL wired; pnpm build passes with standalone output |
| Task 0.5 | 2026-05-11 | jwt_service (create_access/refresh_token + decode_token, python-jose HS256, iss/aud validation), AuthMiddleware (Bearer token + public-path whitelist), auth router (login/refresh/logout signatures, NotImplementedError), main.py wired; 8 tests pass |
| Task 0.6 | 2026-05-11 | vlm_extraction.py + text_extraction.py prompts, nl2sql_tool.py 3-layer sandbox, thread_naming.py, llm_judge.py skeleton, 3 fixture JSON files (10+15+15 samples); 38 tests pass |
