# Sprint 拆解与里程碑文档（Sprint Plan）

> **Document Version**: v1.0
> **Last Updated**: 2026-05-09
> **Project**: Family Finance Agent
> **Companion Documents**: [PRD.md](./PRD.md) · [TECH_STACK.md](./TECH_STACK.md) · [ARCHITECTURE.md](./ARCHITECTURE.md) · [DATA_MODEL.md](./DATA_MODEL.md) · [API_SPEC.md](./API_SPEC.md) · [SPIKE_PLAN.md](./SPIKE_PLAN.md)

---

## 文档说明

本文档把整个 MVP 工期拆成 **2 周一轮的 Sprint**，每个 Sprint 有清晰的目标、任务清单、完成定义和风险预警。

它服务于以下目的：

- **作战地图**：把 4.75-5.75 个月的开发拆成可控制的 Sprint 节奏
- **Claude Code 执行起点**：从 Sprint 0 开始，逐 Sprint 进入正式开发
- **节奏感保障**：每 2 周一个里程碑，避免迷失方向
- **求职演示**：每个 Sprint 都有"可演示物"，简历素材持续累积

**核心原则**：

- 每个 Sprint 都是垂直切片（端到端可演示），不是横向堆砌
- Spike 阶段产出物前置加载，Sprint 1 不重复折腾
- 每 Sprint 末有 Demo Day（自我演示 + 录制视频）
- 缓冲做成显式 2-4 周，不分摊到每个 Sprint
- 严禁在 Buffer 期开新功能（YAGNI 收尾）

---

## 目录

1. [里程碑划分](#1-里程碑划分)
2. [Sprint 总览](#2-sprint-总览)
3. [Sprint 0：工程基础](#3-sprint-0工程基础)
4. [Sprint 1：文字记账 + 认证](#4-sprint-1文字记账--认证完整流)
5. [Sprint 2：截图记账 + 视图增强](#5-sprint-2截图记账--视图增强)
6. [Sprint 3：预算 + 月报推送](#6-sprint-3预算--月报推送)
7. [Sprint 4：对话式分析](#7-sprint-4对话式分析)
8. [Sprint 5：Goal 系统 + 分配引擎](#8-sprint-5goal-系统--分配引擎)
9. [Sprint 6：进度可视化 + 应急金](#9-sprint-6进度可视化--应急金)
10. [Sprint 7：求职演示 + 上线](#10-sprint-7求职演示--上线)
11. [Buffer Sprint](#11-buffer-sprint)
12. [Sprint 工程纪律](#12-sprint-工程纪律)
13. [决策日志](#13-决策日志)

---

## 1. 里程碑划分

### 1.1 划分原则

里程碑（Milestone）≠ Sprint。一个里程碑通常包含 1-3 个 Sprint。

| 维度 | 含义 |
|---|---|
| **里程碑** | 一个对外可演示的产品能力（如"能记账了"、"能看月报了"）|
| **Sprint** | 2 周一轮的开发周期，里程碑的子单元 |

**里程碑的 4 个判定标准**：

| 标准 | 含义 |
|---|---|
| **可演示** | 5 分钟能给别人讲清楚"这个功能能做什么" |
| **闭环** | 用户从触发到看到结果完整跑通（不是半成品）|
| **简历可写** | 一段 2-3 行的简历叙事 |
| **可独立** | 即使后面里程碑没做完，这个也能用 |

### 1.2 5 个里程碑

```
[M0 工程基础]──→[M1 记账闭环]──→[M2 分析能力]──→[M3 储蓄智能]──→[M4 求职演示]
   1 周           4 周           4 周           4 周           2 周
   Sprint 0       Sprint 1-2     Sprint 3-4     Sprint 5-6     Sprint 7
```

### 1.3 里程碑详解

#### M0 · 工程基础（Sprint 0，1 周）

**目标**：搭建仓库结构、CI、Docker、基础认证，让 M1-M4 能顺利开始

**交付能力**：
- ✅ Monorepo 仓库结构（backend + frontend）
- ✅ Docker Compose 一键启动（PG + Redis + Langfuse）
- ✅ Alembic 9 个 migration 全部跑通
- ✅ FastAPI 骨架 + Pydantic Settings 配置
- ✅ Next.js 骨架 + Tailwind + shadcn/ui
- ✅ JWT 认证骨架
- ✅ Spike 阶段产出物迁移到正式代码

#### M1 · 记账闭环（Sprint 1-2，4 周）

**目标**：用户能用 3 种方式（文字/截图/语音）创建交易，看到家庭账本

**交付能力**：
- ✅ P0-1 文字记账（Bookkeeper Agent）
- ✅ P0-2 截图记账（VLM）
- ✅ P0-3 家庭账本基础视图
- ✅ P0-12 L1 去重
- ✅ P0-14 双部署模式认证

**演示场景**：

> 妻子打开 App，输入"今天买鞋 400"或上传支付宝截图，系统正确识别金额/分类，保存到家庭账本。她和你能看到对方共享的家庭交易（个人交易仅自己可见）。

**简历叙事**：

> "实现多模态家庭记账闭环：文字/截图/语音三种输入路径，基于 Bookkeeper Agent 智能抽取（VLM + LLM 多 Provider 路由），含 L1 时间窗口去重、置信度门控、HITL 修正流程。支持 single_family + multi_tenant 双部署模式。"

#### M2 · 分析能力（Sprint 3-4，4 周）

**目标**：用户能看到有洞察的月报、可以和 Agent 对话查询财务问题

**交付能力**：
- ✅ P0-4 预算管理 + 4 核心图表
- ✅ P0-5a 月度报告（Analyst Agent）
- ✅ P0-5b 对话式分析（NL2SQL + SSE 流式）
- ✅ P0-13 SSE 流式响应基础设施

**演示场景**：

> 5 月 1 日早 8 点，用户收到月报通知。打开后看到"4 月外卖支出环比增加 38%"的洞察。点击对话框输入"那其中冷饮占多少？"，Agent 流式生成答案 + 自动绘制对比图表。用户对建议点"采纳"。

**简历叙事**：

> "实现 Analyst Agent 双模式：定时模式（基于 APScheduler 的月报推送，含异常检测、分类聚合、Top 3 洞察）+ 对话模式（NL2SQL 端到端链路 + SSE token 级流式响应 + 多轮记忆）。形成 advice → feedback → 30 天回测的 Self-Improving Agent 闭环。"

#### M3 · 储蓄智能（Sprint 5-6，4 周）

**目标**：用户能创建愿望/储蓄目标，系统自动分配，看到进度可视化

**交付能力**：
- ✅ P0-6 愿望储蓄 + 应急金统一抽象
- ✅ P0-7 自动分配引擎（Planner Agent）
- ✅ P0-8 目标进度可视化 + 里程碑庆祝

**演示场景**：

> 用户创建 5 个目标：相机 ¥3000 / 应急金 ¥30000 / 旅行 ¥5000 / 装修 ¥10000 / 教育金 ¥20000。某天用户输入"今天少喝一杯奶茶 50 元"，Planner Agent 按权重比例自动分配到 5 个目标，每个目标进度条立即更新。当相机基金达到 50%/75%/100% 时，UI 触发庆祝动画。

**简历叙事**：

> "实现 Planner Agent 自动储蓄分配引擎：基于权重比例的分配策略、Goal/Allocation/Contribution 三表心理账户建模、里程碑事件触发动画、可撤销分配批次。Goal 系统支持愿望/短期储蓄/长期储蓄/应急金 4 类统一抽象。"

#### M4 · 求职演示（Sprint 7，2 周）

**目标**：把整个产品包装成可对外展示的形态

**交付能力**：
- ✅ P0-9 Agent Console（命脉演示页）
- ✅ P0-10 演示模式 / 一键 demo 数据
- ✅ P0-11 数据导出 + 隐私基本保障
- ✅ Langfuse 自部署 + Trace 可观测性
- ✅ README + 部署文档完善
- ✅ 核心场景的截图 + 演示视频

**演示场景**：

> 简历点击 GitHub 链接 → 看到完整的 7 份工程文档 → README 有"在线演示"链接 → 点击进入 demo 模式（预置 1 个示范家庭 + 2 个月数据）→ 用户能用所有功能但不能改 → Agent Console 实时显示每次 Agent 调用的 trace。

**简历叙事**：

> "MVP 上线，建立完整的求职作品集：7 份工程文档（PRD/Tech Stack/Architecture/Data Model/API Spec/Spike Plan/Sprint Plan）+ Agent Console 实时 trace 演示页 + 一键 demo 数据 + Langfuse 集成的全链路可观测性。"

---

## 2. Sprint 总览

### 2.1 总工期估算

| 阶段 | 工期 |
|---|---|
| Phase 5 Spike（已规划）| 1.5 周 |
| Sprint 0 工程基础 | 1 周 |
| M1 记账闭环（Sprint 1-2）| 4 周 |
| M2 分析能力（Sprint 3-4）| 4 周 |
| M3 储蓄智能（Sprint 5-6）| 4 周 |
| M4 求职演示（Sprint 7）| 2 周 |
| Buffer（必备）| 2-4 周 |
| **总计** | **20-21 周（约 5-5.25 个月）** |

与 PRD 锁定的 **4.75-5.75 个月** 范围吻合。

### 2.2 Sprint 总览表

| Sprint | 周数 | 里程碑 | 主题 | 估算工期 |
|---|---|---|---|---|
| Sprint 0 | 1 | M0 工程基础 | 骨架 + Spike 迁移 | 4-5 天 |
| Sprint 1 | 2-3 | M1 记账闭环 | 认证 + 文字记账 + 账本 | 8 天 |
| Sprint 2 | 4-5 | M1 记账闭环 | 截图 + HITL + 视图 + 分类 | 7.5 天 |
| Sprint 3 | 6-7 | M2 分析能力 | 预算 + 月报 + Analyst 定时 | 8 天 |
| Sprint 4 | 8-9 | M2 分析能力 | 对话式 + NL2SQL + SSE | 8.5 天 |
| Sprint 5 | 10-11 | M3 储蓄智能 | Goal CRUD + Planner 分配 | 7.5 天 |
| Sprint 6 | 12-13 | M3 储蓄智能 | 可视化 + 里程碑 + 应急金 | 6.5 天 |
| Sprint 7 | 14-15 | M4 求职演示 | Agent Console + Demo + 上线 | 8 天 |
| Buffer | 16-19 | 收尾 | bug + 优化 + 求职准备 | 2-4 周 |

### 2.3 关键工程原则

#### 原则 1：每个 Sprint 必须有"垂直切片"

❌ **避免横向拆分**：

```
Sprint 1: 把所有的数据库表建好
Sprint 2: 把所有的 API 端点写好
Sprint 3: 把所有的前端页面写好
```

✅ **采用纵向拆分**：

```
Sprint 1: 文字记账（数据库 + API + 前端 + 测试）完整闭环
Sprint 2: 截图记账（VLM + UI + 集成）完整闭环
```

每个 Sprint 都是"端到端可演示"的，避免 Sprint 末期"什么都没动"的恐慌。

#### 原则 2：Spike 产出物前置加载

Spike 的产出（VLM prompt / NL2SQL 沙箱 / thread 命名 / 阈值）在 Sprint 0 就迁移到代码，**Sprint 1 用就用 Spike 已优化的版本**，不要重复折腾。

#### 原则 3：每个 Sprint 末有 Demo Day

每个 Sprint 结束安排半天"自我演示"：
- 给家人/朋友演示这周做了什么
- 录一个 5 分钟的功能演示视频
- 写 200 字的"Sprint Review"

这 3 件事的合集就是简历素材库。

#### 原则 4：缓冲必须是显式的

PRD 工期 4.75-5.75 月，**MVP 工期估算永远偏乐观**。把缓冲做成"显式的 2-4 周"而非"分摊到每个 Sprint"，让前期保持节奏感，后期有调整空间。

---

## 3. Sprint 0：工程基础

**周数**：第 1 周
**里程碑**：M0
**目标**：把 M1-M4 跑起来需要的所有基础设施搭好

### 3.1 Sprint 0 目标声明

> 完成本 Sprint 后，本地能 `docker-compose up` 启动整套服务，能 `curl http://localhost:8000/health` 拿到 200，能访问 `http://localhost:3000` 看到登录页。Alembic 9 个 migration 全部跑通，31 张表全部建好。Spike 阶段产出物迁移到正式代码。

### 3.2 任务清单

#### Task 0.1：仓库初始化（0.5 天）

```
family-finance-agent/
├── README.md                    # 含 "Pre-Sprint Spike Phase" 章节
├── .gitignore
├── .env.example                 # 所有环境变量样例
├── docker-compose.yml           # postgres + redis + langfuse
├── docs/                        # 已有 7 份文档
│   ├── PRD.md
│   ├── TECH_STACK.md
│   ├── ARCHITECTURE.md
│   ├── DATA_MODEL.md
│   ├── API_SPEC.md
│   ├── SPIKE_PLAN.md
│   └── SPRINT_PLAN.md
├── spikes/                      # Spike 代码仓库（只读保留）
│   ├── s1_vlm_screenshot/
│   ├── s2_text_extraction/
│   ├── s3_embedding/
│   ├── s4_nl2sql/
│   └── s5_langgraph/
├── backend/                     # FastAPI 后端
└── frontend/                    # Next.js 前端
```

#### Task 0.2：Backend 骨架（1 天）

按 ARCHITECTURE.md 第 4 章的目录结构创建：

```
backend/
├── pyproject.toml               # uv 配置
├── alembic.ini
├── alembic/
│   ├── env.py                   # 异步 + 排除 LangGraph 表
│   └── versions/                # 9 个 migration
├── src/
│   ├── presentation/            # Layer 1
│   │   ├── api/v1/              # 各域路由
│   │   ├── middleware/          # auth/tenant/rate_limit
│   │   └── main.py              # FastAPI app
│   ├── application/             # Layer 2 (空,Sprint 1+ 填)
│   │   └── use_cases/
│   ├── domain/                  # Layer 3 (空,Sprint 1+ 填)
│   │   ├── entities/
│   │   ├── value_objects/
│   │   ├── ports/
│   │   └── services/
│   └── infrastructure/          # Layer 4
│       ├── config.py            # Pydantic Settings
│       ├── persistence/
│       │   ├── models/          # SQLAlchemy ORM(31 张表)
│       │   ├── repositories/    # (空,Sprint 1+ 填)
│       │   └── tenant_context.py
│       └── adapters/            # (空,Sprint 1+ 填)
└── tests/
```

**关键交付**：
- 31 张表的 SQLAlchemy ORM 模型全部按 DATA_MODEL.md 写完
- 9 个 Alembic migration 写完并能跑通
- `python -m src.presentation.main` 能启动 FastAPI
- `GET /health` 返回 200

#### Task 0.3：Frontend 骨架（1 天）

```
frontend/
├── package.json                 # pnpm + Next.js 15
├── next.config.ts
├── tailwind.config.ts
├── components.json              # shadcn/ui 配置
├── app/
│   ├── layout.tsx               # 根布局
│   ├── page.tsx                 # 落地页(待 Sprint 1 替换)
│   ├── login/page.tsx           # 登录页骨架
│   └── api/
├── components/
│   ├── ui/                      # shadcn/ui 组件
│   └── layout/
├── lib/
│   ├── api-client.ts            # axios + 拦截器骨架
│   └── auth.ts                  # JWT 存储/读取
├── hooks/
└── stores/
    └── auth-store.ts            # Zustand auth 骨架
```

**关键交付**：
- `pnpm dev` 能启动 Next.js
- 访问 `localhost:3000/login` 能看到登录页骨架
- shadcn/ui 已初始化（`pnpm dlx shadcn@latest init`）

#### Task 0.4：Docker Compose（0.5 天）

按 ARCHITECTURE.md 第 8.2 节的 docker-compose.yml 配置：
- postgres（pgvector/pgvector:pg16）
- redis 7
- langfuse（自部署）
- backend
- frontend

**关键交付**：
- `docker-compose up -d` 一键启动
- 网络互通（backend 能连 postgres/redis）

#### Task 0.5：JWT 认证骨架（0.5 天）

**仅做骨架**（不含完整流程，留给 Sprint 1）：

- `src/infrastructure/auth/jwt_service.py`：编解码工具
- `src/presentation/middleware/auth.py`：中间件骨架
- `src/presentation/api/v1/auth.py`：login/refresh 端点签名（实现留 Sprint 1）

#### Task 0.6：Spike 产出物迁移（0.5 天）

把 Spike 阶段验证好的成果迁移到正式代码：

| Spike 产出 | 迁移到 |
|---|---|
| S1 优化后 VLM prompt | `src/infrastructure/adapters/llm/prompts/vlm_extraction.py` |
| S2 优化后文字 prompt | `src/infrastructure/adapters/llm/prompts/text_extraction.py` |
| S3 阈值（如 0.83） | `src/infrastructure/config.py` 配置项 |
| S4 NL2SQL prompt + 沙箱 | `src/infrastructure/agents/tools/nl2sql_tool.py` |
| S4 LLM-judge 评估 | `tests/evals/llm_judge.py` |
| S5 thread 命名规范 | `src/infrastructure/memory/thread_naming.py` |

**测试集迁移**：
- S1 30 张截图 + ground truth → `tests/fixtures/vlm_screenshots/`
- S2 50 条文字测试 → `tests/fixtures/text_extraction/`
- S4 40 个 NL2SQL 问题 → `tests/fixtures/nl2sql_questions/`

### 3.3 完成定义（Definition of Done）

- [ ] `docker-compose up -d` 一键启动整套服务
- [ ] `curl http://localhost:8000/health` 返回 `{"status": "ok"}`
- [ ] `localhost:3000` 能访问，`/login` 显示登录页骨架
- [ ] `alembic upgrade head` 成功，31 张表全部建好
- [ ] `psql` 能查到 8 大类系统级分类（seed 数据）
- [ ] Spike 6 项产出物全部迁移完成
- [ ] README 完整，包含 Spike 阶段叙事 + 启动指南

### 3.4 风险预警

| 风险 | 应对 |
|---|---|
| Alembic autogenerate 漏字段 | 手写 migration，不依赖 autogenerate |
| Docker 网络在 macOS 偶发问题 | 用 `network_mode: bridge` |
| pgvector 扩展启用失败 | 用官方 image `pgvector/pgvector:pg16` |
| LangGraph 自管表与 Alembic 冲突 | env.py 的 include_object 排除 |

### 3.5 时间预算

| Task | 时长 |
|---|---|
| 0.1 仓库初始化 | 0.5 天 |
| 0.2 Backend 骨架（含 31 张 ORM） | 1 天 |
| 0.3 Frontend 骨架 | 1 天 |
| 0.4 Docker Compose | 0.5 天 |
| 0.5 JWT 骨架 | 0.5 天 |
| 0.6 Spike 迁移 | 0.5 天 |
| **合计** | **4 天**（留 1 天缓冲） |

### 3.6 简历素材

> "Sprint 0 完成完整工程脚手架：DDD 四层架构 + Hexagonal Provider Pattern 的代码骨架、9 阶段 Alembic migration（31 张表）、Docker Compose 一键启动（PG + Redis + Langfuse）、JWT 认证骨架、Spike 阶段产出物迁移（VLM/文字 prompt + NL2SQL 沙箱 + LangGraph 命名规范 + 评估测试集）。"

---

## 4. Sprint 1：文字记账 + 认证完整流

**周数**：第 2-3 周
**里程碑**：M1 记账闭环
**目标**：用户能注册/登录、能用文字创建交易、能在家庭账本看到自己的交易

### 4.1 Sprint 1 目标声明

> 完成本 Sprint 后，新用户能完整走完"注册→创建家庭→邀请家人→输入'今天买鞋 400'→看到交易出现在账本"的端到端流程。整个流程涉及 4 张表（users / families / family_members / transactions）和 Bookkeeper Agent 的文字抽取核心。

### 4.2 任务清单

#### Task 1.1：完整 JWT 认证流（2 天）

**实现端点**：

| 端点 | 文件 |
|---|---|
| POST /auth/register | `src/presentation/api/v1/auth.py` |
| POST /auth/login | 同上 |
| POST /auth/refresh | 同上 |
| POST /auth/single-family-login | 同上 |
| GET /users/me | `src/presentation/api/v1/users.py` |

**关键模块**：

- `domain/services/password_service.py`：bcrypt 哈希
- `domain/services/jwt_service.py`：JWT 编解码（HS256）
- `application/use_cases/auth/register_user.py`
- `application/use_cases/auth/login_user.py`
- `application/use_cases/auth/refresh_token.py`
- `infrastructure/persistence/repositories/user_repository.py`
- `infrastructure/persistence/repositories/auth_session_repository.py`

**前端**：

- `app/login/page.tsx`：登录页（multi_tenant 模式）
- `app/register/page.tsx`：注册页
- `lib/auth.ts`：token 管理 + 自动 refresh
- `hooks/use-auth.ts`：useAuth hook

#### Task 1.2：家庭管理（1.5 天）

**实现端点**：

| 端点 | 文件 |
|---|---|
| GET /families/me | `src/presentation/api/v1/families.py` |
| POST /families | 同上 |
| GET /families/{id}/members | 同上 |
| POST /families/{id}/invitations | 同上 |
| POST /invitations/accept | 同上 |

**关键模块**：

- `domain/entities/family.py`
- `application/use_cases/family/create_family.py`
- `application/use_cases/family/invite_member.py`
- `application/use_cases/family/accept_invitation.py`

**前端**：

- `app/onboarding/page.tsx`：注册后引导创建家庭
- `app/family/page.tsx`：家庭管理页
- `components/family/invitation-modal.tsx`

#### Task 1.3：Bookkeeper Agent 骨架（2 天）

**LangGraph 设计**：

```python
# src/infrastructure/agents/bookkeeper/agent.py
from langgraph.graph import StateGraph
from typing import TypedDict

class BookkeeperState(TypedDict):
    family_id: str
    user_id: str
    raw_input: str  # 用户原文
    extracted: dict | None  # 抽取结果
    confidence: float
    needs_confirmation: bool

def build_bookkeeper_graph(checkpointer):
    graph = StateGraph(BookkeeperState)
    graph.add_node("extract", extract_node)        # LLM 抽取
    graph.add_node("dedup_check", dedup_check)     # L1 去重
    graph.add_node("confidence_gate", gate)        # 置信度门控
    graph.add_node("create_transaction", create)   # 创建交易

    # 路由
    graph.set_entry_point("extract")
    graph.add_edge("extract", "dedup_check")
    graph.add_conditional_edges(
        "dedup_check",
        route_after_dedup,  # 若命中重复 → END (return needs_confirmation)
    )
    graph.add_conditional_edges(
        "confidence_gate",
        route_by_confidence,  # 高置信度 → create, 低 → END
    )
    graph.add_edge("create_transaction", END)
    return graph.compile(checkpointer=checkpointer)
```

**关键模块**：

- `infrastructure/agents/bookkeeper/agent.py`：LangGraph 图
- `infrastructure/agents/bookkeeper/nodes/extract.py`：调 LLMProvider
- `infrastructure/agents/bookkeeper/nodes/dedup_check.py`：L1 去重
- `domain/services/dedup_service.py`：±10 分钟同金额检测

#### Task 1.4：文字记账端到端（1.5 天）

**端点**：

```
POST /api/v1/transactions/from-text
{
  "text": "今天买鞋 400",
  "scope": "personal",
  "account_id": "..."
}
```

**返回**（参考 API_SPEC.md Part 6.1）：
- 200：高置信度直接创建
- 202：需要用户确认（低置信度 / 去重命中）

**关键模块**：

- `application/use_cases/transaction/record_from_text.py`
- `infrastructure/persistence/repositories/transaction_repository.py`
- `infrastructure/persistence/repositories/account_repository.py`

**前端**：

- `app/dashboard/page.tsx`：主页
- `components/transactions/quick-input.tsx`：文字输入框
- `components/transactions/confirmation-dialog.tsx`：低置信度确认对话框
- `hooks/use-transactions.ts`：TanStack Query hooks

#### Task 1.5：账本视图（1 天）

**端点**：

```
GET /api/v1/transactions?view=personal&date_from=...&date_to=...
GET /api/v1/transactions?view=family&...
```

**前端**：

- `app/transactions/page.tsx`：交易列表
- `components/transactions/list.tsx`
- `components/transactions/filter-bar.tsx`
- 视图切换：个人 / 家庭

#### Task 1.6：基础测试（持续，含上面任务时间）

- 各 use case 单元测试（70% 覆盖率）
- 关键 API 集成测试（auth + 文字记账闭环）
- 文字记账用 Spike 阶段的 50 条测试集做回归

### 4.3 完成定义

- [ ] 新用户能完整走完"注册 → 验证邮箱（暂跳过）→ 创建家庭"
- [ ] 已存在用户能登录，access token 1 小时有效，自动 refresh
- [ ] single_family 模式启动应用即可"点头像登录"
- [ ] 输入"今天买鞋 400" → 200 OK，账本立即出现该交易
- [ ] 输入低置信度文字（如"那个东西 50"）→ 202，前端弹出确认对话框
- [ ] 重复输入相同金额 ±10 分钟内 → 202，前端弹出去重对话框
- [ ] 个人账本视图仅显示自己的交易
- [ ] 家庭账本视图显示所有家庭成员的 family scope 交易（不含个人）
- [ ] 家庭主账户能邀请新成员，新成员凭码 / 链接加入
- [ ] 单元测试覆盖率 ≥ 70%
- [ ] 录制 1 分钟演示视频

### 4.4 风险预警

| 风险 | 应对 |
|---|---|
| LangGraph PostgresSaver 集成卡顿 | Sprint 0 已迁移 S5 产出，应该顺利 |
| 邀请链接 / 邀请码并存复杂度 | MVP 仅做邀请码（链接 V1.5 加） |
| 邮箱验证流程是否做 | MVP 跳过（决策记录），V1.5 加 |

### 4.5 时间预算

| Task | 时长 |
|---|---|
| 1.1 完整 JWT 认证 | 2 天 |
| 1.2 家庭管理 | 1.5 天 |
| 1.3 Bookkeeper Agent 骨架 | 2 天 |
| 1.4 文字记账端到端 | 1.5 天 |
| 1.5 账本视图 | 1 天 |
| 1.6 基础测试 | 持续 |
| **合计** | **8 天**（2 周满载，0 缓冲，警示） |

**风险**：Sprint 1 是首个 Sprint，预计**会比预期慢 30%**（因为陌生）。建议**接受小幅延期到 Sprint 2 上半段**。

### 4.6 简历素材

> "Sprint 1 完成 M1 记账闭环的核心：双部署模式 JWT 认证（含 token 轮换 + session 持久化）、家庭管理 + 邀请系统、Bookkeeper Agent 文字抽取（含 L1 去重、置信度门控、HITL）、个人/家庭双视图账本。整个流程基于 DDD 四层架构 + Repository 模式实现多租户隔离。"

---

## 5. Sprint 2：截图记账 + 视图增强

**周数**：第 4-5 周
**里程碑**：M1 记账闭环
**目标**：用户能上传支付宝/微信截图自动识别交易，家庭账本视图美化

### 5.1 Sprint 2 目标声明

> 完成本 Sprint 后，用户能上传截图、系统通过 VLM 自动识别 5 字段、置信度 < 0.7 时进入 HITL 修正流程。同时账本视图加入分类分布图、时间趋势线，让用户对家庭支出一目了然。

### 5.2 任务清单

#### Task 2.1：VLM 截图记账（3 天）

**端点**：

```
POST /api/v1/transactions/from-image
Content-Type: multipart/form-data

image: <file>
scope: personal
account_id: ...
```

**关键模块**：

```python
# src/infrastructure/adapters/llm/anthropic_vlm_adapter.py
class AnthropicVLMAdapter(VLMProvider):
    async def extract_from_image(self, image: bytes) -> ExtractedTransaction:
        # 调 Claude Sonnet 4.5
        # Prompt 直接用 Sprint 0 迁移的 S1 优化版
        ...

# src/application/use_cases/transaction/record_from_image.py
class RecordTransactionFromImageUseCase:
    def __init__(self, vlm: VLMProvider, llm: LLMProvider, ...):
        ...

    async def execute(self, image: bytes, ctx: UserContext) -> Result:
        # Step 1: VLM 识别 (S1 prompt)
        extracted = await self.vlm.extract_from_image(image)

        # Step 2: LLM 二次确认分类 (DeepSeek 兜底)
        if extracted.category_hint:
            category = await self.llm.classify(...)

        # Step 3: 去重检查
        # Step 4: 置信度门控
        # Step 5: 创建交易
        ...
```

**前端**：

- `components/transactions/image-uploader.tsx`：拖拽上传 + 进度条
- `app/transactions/upload/page.tsx`：截图上传页
- 失败降级：VLM 失败 → 自动跳到文字输入界面，预填用户已知信息

#### Task 2.2：HITL 修正流程（1.5 天）

**关键场景**：

| 触发条件 | UI 展示 |
|---|---|
| 整体置信度 < 0.7 | 弹出表单让用户检查并修正 5 字段 |
| 单字段置信度低 | 该字段标黄色 + "可能需要确认" |
| 去重命中 | [跳过 / 添加 / 标记内部转账] 三按钮 |

**前端**：

```typescript
// components/transactions/hitl-form.tsx
function HITLForm({ extracted, suggestions }) {
  // 5 字段的可编辑表单
  // amount, merchant, transaction_time, description, category
  // 高亮低置信度字段
  // 提交 → POST /transactions/{draft_id}/confirm
}
```

#### Task 2.3：家庭账本视图增强（2 天）

**新端点**：

```
GET /api/v1/budgets/execution?period=current
   ↑ Sprint 3 才完整,但本 Sprint 提前实现交易聚合 API:
GET /api/v1/transactions/aggregate?
  group_by=category&
  date_from=...&date_to=...&
  view=family
```

**前端**：

- `components/charts/category-pie.tsx`：分类饼图（Recharts）
- `components/charts/daily-trend-line.tsx`：30 天趋势线
- `components/transactions/account-card.tsx`：账户卡片（含余额）
- `app/dashboard/page.tsx`：升级为含图表的 dashboard

#### Task 2.4：分类管理（1 天）

**端点**（CRUD 完整）：
- GET /categories
- POST /categories（含 embedding 去重检查 - 用 S3 阈值）
- PATCH /categories/{id}
- DELETE /categories/{id}

**关键模块**：

- `infrastructure/adapters/embedding/dashscope_adapter.py`：阿里通义 v4
- `domain/services/category_dedup_service.py`：embedding + 阈值 0.83
- 创建分类时若相似度 ≥ 0.83 → 提示用户"是否归并到已有分类'X'？"

**前端**：
- `app/settings/categories/page.tsx`：分类管理页

#### Task 2.5：测试与回归（持续）

- VLM 用 Spike S1 的 30 张截图做回归（在测试中跑，不上 CI）
- HITL 流程的 E2E 测试

### 5.3 完成定义

- [ ] 上传支付宝/微信截图 → 5 字段识别准确率 ≥ 85%（用 S1 测试集回归）
- [ ] 置信度 < 0.7 时，UI 弹出 HITL 修正表单
- [ ] 用户修正分类 → 写入 `category_corrections` 表（反馈学习数据）
- [ ] VLM 失败 → 自动降级到文字输入
- [ ] 家庭账本主页显示分类饼图 + 30 天趋势线
- [ ] 创建相似分类时（embedding ≥ 0.83）→ 提示归并
- [ ] M1 完整闭环（M1 演示视频 5 分钟）

### 5.4 风险预警

| 风险 | 应对 |
|---|---|
| VLM 在真实截图上准确率不达 Spike 标准 | Spike S1 已验证，应稳定 |
| 截图脱敏问题 | 仅本地存储 + 用户可选删除 |
| 大图上传慢 | 前端压缩到 1MB 以内 |

### 5.5 时间预算

| Task | 时长 |
|---|---|
| 2.1 VLM 截图记账 | 3 天 |
| 2.2 HITL 修正流程 | 1.5 天 |
| 2.3 家庭账本视图增强 | 2 天 |
| 2.4 分类管理 | 1 天 |
| 2.5 测试 | 持续 |
| **合计** | **7.5 天**（2 周，0.5 天缓冲） |

### 5.6 简历素材

> "Sprint 2 完成多模态记账：基于 Claude Sonnet 4.5 VLM 的截图识别（5 字段抽取，准确率 89%）+ DeepSeek V3 二次分类确认（多 Provider 路由实践）+ Human-in-the-Loop 置信度门控修正流程 + Embedding 智能分类去重（阿里通义 v4 + HNSW + 阈值 0.83）。家庭账本可视化升级（分类饼图 + 时间趋势线）。"

---

## 6. Sprint 3：预算 + 月报推送

**周数**：第 6-7 周
**里程碑**：M2 分析能力
**目标**：用户能创建月度预算并实时看到执行情况；月初自动生成月报推送到通知中心

### 6.1 Sprint 3 目标声明

> 完成本 Sprint 后，用户能为家庭和个人创建月度预算（按分类或总预算），首页实时显示执行进度。每月 1 日早 8 点 APScheduler 自动触发 Analyst Agent 生成月报，推送到应用内通知 + 邮件。月报含 Top 3 异常洞察 + 1-3 条建议。

### 6.2 任务清单

#### Task 3.1：预算 CRUD + 执行视图（2 天）

**端点**（参考 API_SPEC.md Part 2.4）：

```
GET    /api/v1/budgets
POST   /api/v1/budgets
PATCH  /api/v1/budgets/{id}
DELETE /api/v1/budgets/{id}
GET    /api/v1/budgets/execution?year=2026&month=5&scope=family
POST   /api/v1/budgets/rollover
```

**关键模块**：

```python
# src/application/use_cases/budget/get_execution.py
class GetBudgetExecutionUseCase:
    """聚合查询: 预算 vs 实际支出 + 4 核心图表数据"""

    async def execute(self, year: int, month: int, scope: str) -> BudgetExecution:
        # 并行查询(asyncio.gather)
        budgets = await self.budget_repo.list_by_period(year, month, scope)
        transactions = await self.transaction_repo.aggregate_by_category(...)

        # 组装 4 核心图表数据:
        # 1) 总预算 vs 总实际
        # 2) 分类预算执行进度
        # 3) 30 天趋势
        # 4) 类别分布饼图
        return execution
```

**关键设计**：
- 预算执行通过 Transaction 实时聚合（不存 BudgetExecution 表）
- 一次响应包含所有图表数据（前端不再多次调用）
- `is_internal_transfer = false` 自动过滤

**前端**：
- `app/budgets/page.tsx`：预算管理页
- `components/budgets/budget-card.tsx`：分类预算卡片（含进度条）
- `components/charts/budget-execution.tsx`：4 个图表组合
- `app/dashboard/page.tsx` 升级：首页加入"本月预算执行"卡片

#### Task 3.2：APScheduler 调度系统（0.5 天）

**关键模块**：

```python
# src/infrastructure/scheduler/scheduler.py
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.triggers.cron import CronTrigger

class SchedulerService:
    def __init__(self, db_url: str):
        self.scheduler = AsyncIOScheduler(
            jobstores={"default": SQLAlchemyJobStore(url=db_url)},
        )

    async def schedule_monthly_reports(self):
        """每月 1 日早 8 点扫描所有 enabled 用户,逐个生成月报"""
        self.scheduler.add_job(
            self._dispatch_monthly_reports,
            CronTrigger(day=1, hour=8, minute=0),
            id="monthly_report_dispatcher",
            replace_existing=True,
        )

    async def _dispatch_monthly_reports(self):
        users = await self.user_repo.list_with_monthly_report_enabled()
        for user in users:
            asyncio.create_task(
                self.generate_monthly_report_use_case.execute(user)
            )
```

**关键设计**：
- 调度器在 FastAPI startup 启动
- 任务持久化到 `apscheduler_jobs` 表（Sprint 0 已建好）
- 重启不丢任务

#### Task 3.3：Analyst Agent · 月报模式（4 天，本 Sprint 核心）

这是 PRD 4.2.5 节"Agent 工程师证据王牌"的关键实现。

**LangGraph 设计**：

```python
# src/infrastructure/agents/analyst/report_graph.py
class ReportState(TypedDict):
    family_id: str
    user_id: str
    period: dict  # year, month
    raw_data: dict | None  # 并行查询的多份数据
    insights: list[Insight]  # Domain Service 计算
    advice: list[Advice]      # LLM 生成
    markdown: str             # 最终报告
    chart_specs: list[dict]


def build_report_graph(checkpointer):
    graph = StateGraph(ReportState)
    graph.add_node("fetch_data", fetch_data_parallel)      # 并行查询 4 份数据
    graph.add_node("detect_anomalies", anomaly_detection)  # Domain Service
    graph.add_node("recognize_patterns", pattern_service)  # Domain Service
    graph.add_node("generate_insights", llm_insights)      # LLM 生成 3 段洞察
    graph.add_node("generate_advice", llm_advice)          # LLM 生成 1-3 条建议
    graph.add_node("assemble_report", llm_assemble)        # 组装 markdown
    graph.add_node("render_charts", chart_renderer)        # 图表 spec
    graph.add_node("persist", save_report)                 # 入库

    # 严格串行(分步生成,每步独立验证)
    graph.set_entry_point("fetch_data")
    graph.add_edge("fetch_data", "detect_anomalies")
    graph.add_edge("detect_anomalies", "recognize_patterns")
    graph.add_edge("recognize_patterns", "generate_insights")
    graph.add_edge("generate_insights", "generate_advice")
    graph.add_edge("generate_advice", "assemble_report")
    graph.add_edge("assemble_report", "render_charts")
    graph.add_edge("render_charts", "persist")
    graph.add_edge("persist", END)

    return graph.compile(checkpointer=checkpointer)
```

**关键 Domain Service**（业务规则不污染 LLM）：

```python
# src/domain/services/anomaly_detection_service.py
class AnomalyDetectionService:
    """异常检测: 找出 Top 3 显著变化"""

    @staticmethod
    def detect(
        this_period: list[Transaction],
        last_period: list[Transaction],
        same_period_last_year: list[Transaction] | None = None,
    ) -> list[Anomaly]:
        """
        基于 z-score 算法识别异常分类。
        返回 |z| > 2 的 Top 3 显著变化。
        """
        # 按 category 聚合
        # 计算每类的 z-score
        # 排序取 Top 3
        ...


# src/domain/services/pattern_recognition_service.py
class PatternRecognitionService:
    """模式识别: 周末 vs 工作日, 月初 vs 月末等"""

    @staticmethod
    def analyze(transactions: list[Transaction]) -> list[Pattern]:
        # 时间维度模式
        # 商家集中度模式
        # 储蓄率趋势
        ...
```

**关键设计点**：
- **业务规则在 Domain Service**：异常检测、模式识别由 Domain Service 实现，**不让 LLM 算数字**（避免幻觉）
- **LLM 只负责"翻译人话"**：Domain Service 给"餐饮支出 z-score=2.5"，LLM 翻译成"本月餐饮显著增加，比平均水平高出 38%"
- **分步生成**：洞察 → 建议 → 组装 三步，每步独立 prompt，独立优化
- **Langfuse 全链路 trace**：每步记录 tokens / cost / latency

**前端**：
- `app/reports/page.tsx`：报告列表（按月份倒序）
- `app/reports/[id]/page.tsx`：报告详情（Markdown 渲染 + 图表）
- `components/reports/insight-card.tsx`：洞察卡片（按 severity 色彩）
- `components/reports/advice-card.tsx`：建议卡片（含"采纳/忽略"按钮 + 一键执行）

#### Task 3.4：通知中心（1 天）

**端点**：

```
GET    /api/v1/notifications
GET    /api/v1/notifications/unread-count
POST   /api/v1/notifications/{id}/read
POST   /api/v1/notifications/read-all
```

**前端**：
- `components/layout/notification-bell.tsx`：顶部铃铛（含未读 badge）
- 轮询 `/notifications/unread-count` 每 60 秒一次
- 点击铃铛 → 抽屉式通知列表

#### Task 3.5：邮件推送(0.5 天)

**简单方案**：用 Python `smtplib` + Gmail 应用专用密码

```python
# src/infrastructure/notification/email_service.py
class EmailService:
    async def send_monthly_report(self, user: User, report: MonthlyReport):
        # 把 markdown 转 HTML
        html = markdown_to_html(report.markdown_content)
        # 发送
        ...
```

**MVP 阶段**：能发到自己邮箱即可，不做 SES / Postmark 集成（V1.5）

### 6.3 完成定义

- [ ] 用户能创建分类预算 + 总预算
- [ ] 首页"预算执行"卡片实时显示进度（4 个图表）
- [ ] APScheduler 在每月 1 日早 8 点自动触发月报生成
- [ ] 月报含 Top 3 异常洞察（基于 z-score）+ 1-3 条建议
- [ ] 月报推送到应用内通知 + 邮件
- [ ] 用户能在通知列表看到"5 月月报已生成"，点击进入报告页
- [ ] 月报报告页 Markdown 渲染 + 图表正确显示
- [ ] 用户对建议点"采纳" → `advice_feedback` 表写入数据
- [ ] 整个月报生成的 Langfuse trace 完整（含 tokens / cost / latency）
- [ ] 测试：mock 一个有 50 条交易的家庭，能生成正确月报

### 6.4 风险预警

| 风险 | 应对 |
|---|---|
| LLM 幻觉编造数字 | 业务规则全在 Domain Service，LLM 只翻译 |
| 月报生成时间长（10-15 秒）| 异步生成，用户看通知即可 |
| z-score 在小样本下不稳定 | 数据少于 10 条时 fallback 到"暂无显著洞察" |
| 邮件被识别为垃圾邮件 | MVP 自用阶段从 Gmail 发，正常通过 |

### 6.5 时间预算

| Task | 时长 |
|---|---|
| 3.1 预算 CRUD + 执行视图 | 2 天 |
| 3.2 APScheduler 调度 | 0.5 天 |
| 3.3 Analyst 月报模式（核心）| 4 天 |
| 3.4 通知中心 | 1 天 |
| 3.5 邮件推送 | 0.5 天 |
| **合计** | **8 天**（满载）|

### 6.6 简历素材

> "Sprint 3 完成 Analyst Agent 月报模式：APScheduler 月初定时触发 → 并行数据查询（asyncio.gather）→ Domain Service 异常检测（z-score 算法）+ 模式识别 → LangGraph 分步 LLM 生成（洞察 → 建议 → 组装 markdown）→ Recharts 图表渲染 → 多渠道推送（应用内 + 邮件）→ 用户反馈采集（采纳/忽略），形成 Self-Improving Agent 闭环的前半部分（30 天回测在 V1.5）。所有步骤通过 Langfuse 实现全链路可观测性。"

---

## 7. Sprint 4：对话式分析（NL2SQL + SSE 流式）

**周数**：第 8-9 周
**里程碑**：M2 分析能力
**目标**：用户能和 Analyst Agent 自然对话查询财务问题，体验 token 级流式响应 + 自动图表

### 7.1 Sprint 4 目标声明

> 完成本 Sprint 后，用户在主页"对话框"输入"我这个月外卖花了多少？"，5 秒内流式得到答案 + 自动绘制对比图表。支持多轮对话（"那其中冷饮占多少？"理解"那"的代词指代）。整个 NL2SQL 链路含安全沙箱保障跨家庭隔离。

### 7.2 任务清单

#### Task 4.1：NL2SQL 工具（2.5 天）

直接用 Sprint 0 已迁移的 Spike S4 产出物，重构为应用层模块：

**关键模块**：

```python
# src/infrastructure/agents/tools/nl2sql_tool.py
class NL2SQLTool:
    """NL → SQL 工具,含三层安全沙箱"""

    def __init__(
        self,
        llm: LLMProvider,
        readonly_db: AsyncEngine,
        validator: SQLSafetyValidator,
    ):
        ...

    async def execute(
        self,
        question: str,
        family_id: UUID,
    ) -> NL2SQLResult:
        # Step 1: LLM 生成 SQL (用 S4 优化的 prompt)
        sql = await self.llm.generate_sql(question, schema_hint, today)

        # Step 2: 三层安全校验(用 sqlglot)
        validated = self.validator.validate(sql, family_id)
        if not validated.valid:
            raise NL2SQLValidationError(validated.reason)

        # Step 3: 注入 LIMIT
        sql = self.validator.inject_limit(sql, max_rows=1000)

        # Step 4: 在只读连接上执行(5 秒超时)
        async with self.readonly_db.connect() as conn:
            await conn.execute(text("SET statement_timeout = '5s'"))
            result = await conn.execute(text(sql), {"family_id": family_id})
            rows = [dict(row) for row in result.mappings()]

        return NL2SQLResult(sql=sql, rows=rows, ...)


# src/domain/services/sql_safety_validator.py
class SQLSafetyValidator:
    """三层安全校验"""

    def validate(self, sql: str, family_id: UUID) -> ValidationResult:
        # Layer 1: 仅 SELECT
        # Layer 2: 必须含 family_id 过滤
        # Layer 3: 禁用 DDL/DML 关键字
        ...
```

#### Task 4.2：Analyst Agent · 对话模式（2 天）

**LangGraph 设计**：

```python
# src/infrastructure/agents/analyst/chat_graph.py
class ChatState(TypedDict):
    family_id: str
    user_id: str
    thread_id: str
    user_message: str
    intent: str | None      # "analyst_query" | "general_chat"
    sql_result: dict | None
    chart_spec: dict | None
    response_tokens: list[str]  # 流式累积
    messages: list  # LangGraph 自动管理对话历史


def build_chat_graph(checkpointer):
    graph = StateGraph(ChatState)
    graph.add_node("classify_intent", intent_router)
    graph.add_node("nl2sql", nl2sql_node)
    graph.add_node("generate_chart", chart_generator)
    graph.add_node("stream_answer", llm_stream_answer)  # 关键: 流式

    graph.set_entry_point("classify_intent")
    graph.add_conditional_edges(
        "classify_intent",
        route_by_intent,  # analyst_query → nl2sql, general → stream_answer
    )
    graph.add_edge("nl2sql", "generate_chart")
    graph.add_edge("generate_chart", "stream_answer")
    graph.add_edge("stream_answer", END)

    return graph.compile(checkpointer=checkpointer)
```

**关键设计点**：
- **意图路由仅第一层关键词**（决策 P6-2.2）：80% 流量直接路由，V1.5 加小模型兜底
- **多轮记忆**：LangGraph PostgresSaver 自动管理（thread_id 命名 `family:user:analyst`）
- **流式生成**：`llm_stream_answer` 节点用异步生成器 yield token

#### Task 4.3：SSE 流式响应基础设施（1.5 天）

**端点**：

```python
# src/presentation/api/v1/chat.py
from sse_starlette.sse import EventSourceResponse

@router.post("/threads/{thread_id}/messages")
async def send_message(
    thread_id: UUID,
    request: SendMessageRequest,
    use_case: Annotated[ChatWithAnalystUseCase, Depends()],
    user: Annotated[User, Depends(get_current_user)],
):
    async def event_generator():
        sequence = 0
        async for event in use_case.execute_stream(
            thread_id=thread_id,
            user_message=request.content,
            user=user,
        ):
            sequence += 1
            yield {
                "event": event.type,
                "id": str(sequence),
                "data": json.dumps(event.data, ensure_ascii=False),
            }

    return EventSourceResponse(event_generator())
```

**事件类型**（参考 API_SPEC.md Part 3.2.3）：
- `start`
- `tool_call_start`
- `tool_call_result`
- `token`（核心）
- `chart`
- `message_complete`
- `error`
- `done`

**前端 SSE 客户端**：

```typescript
// frontend/src/hooks/use-chat-stream.ts
export function useChatStream() {
  const [streaming, setStreaming] = useState(false);

  const startStream = async (options: ChatStreamOptions) => {
    setStreaming(true);

    const response = await fetch(
      `/api/v1/chat/threads/${options.threadId}/messages`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'text/event-stream',
          'Authorization': `Bearer ${getToken()}`,
        },
        body: JSON.stringify({ content: options.message }),
      }
    );

    const reader = response.body!.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const events = parseSSEEvents(buffer);
      buffer = events.remaining;

      for (const event of events.parsed) {
        switch (event.type) {
          case 'token': options.onToken(event.data.content); break;
          case 'chart': options.onChart(event.data.spec); break;
          case 'message_complete': options.onComplete(event.data); break;
          case 'error': options.onError(event.data); break;
          case 'done': setStreaming(false); return;
        }
      }
    }
  };

  return { streaming, startStream };
}
```

#### Task 4.4：对话 UI（2 天）

**前端关键组件**：

- `app/chat/page.tsx`：对话主页（左侧会话列表 + 右侧消息流）
- `components/chat/message-list.tsx`：消息列表（含 user / assistant / tool 三种角色）
- `components/chat/message-bubble.tsx`：消息气泡
- `components/chat/streaming-indicator.tsx`：流式指示器
- `components/chat/input-box.tsx`：输入框
- `components/chat/inline-chart.tsx`：消息内嵌图表（Recharts）
- `components/chat/thread-list.tsx`：左侧会话列表

**关键交互**：
- 用户输入 → 立即显示用户气泡 + 助手"正在思考..." 占位符
- SSE `start` → 占位符变"正在查询数据..."
- SSE `tool_call_start` → 显示"正在查询交易数据..."
- SSE `token` → 占位符替换为流式渲染（typewriter 效果）
- SSE `chart` → 在消息流中插入图表
- SSE `message_complete` → 消息固化（不再变化）

#### Task 4.5：会话管理（0.5 天）

**端点**：
- GET /chat/threads
- POST /chat/threads
- DELETE /chat/threads/{id}
- GET /chat/threads/{id}/messages

**关键设计**：
- 应用层 ChatThread + ChatMessage 表
- LangGraph PostgresSaver 自管 checkpoints（双表设计，决策 P2.3）
- 用户切换 thread → 加载历史消息

### 7.3 完成定义

- [ ] 用户输入"我这个月外卖花了多少？" → 首字节延迟 < 1 秒
- [ ] token 级流式渲染（typewriter 效果）
- [ ] 图表自动生成并插入消息流
- [ ] 多轮对话理解："那其中冷饮占多少？"理解"那"指代"外卖"
- [ ] NL2SQL 安全沙箱：故意尝试跨家庭查询 → 拒绝
- [ ] 故意尝试 INSERT/UPDATE → 拒绝
- [ ] 用户问"你好" → 路由到 general chat（不调用 NL2SQL）
- [ ] 会话历史可在左侧列表切换
- [ ] 端到端延迟 P95 < 5 秒
- [ ] 整个对话的 Langfuse trace 完整
- [ ] 用 Spike S4 的 40 个测试问题做回归（CI 中跑），通过率 ≥ 80%

### 7.4 风险预警

| 风险 | 应对 |
|---|---|
| NL2SQL 准确率不达 Spike 标准 | Spike S4 已验证 82%，沿用优化后 prompt |
| SSE 在 4G 网络下首字节慢 | sse-starlette 默认 15 秒心跳，应该 OK |
| 多轮记忆失效 | thread_id 命名规范用 S5 验证过的 |
| 跨家庭数据泄露 | 三层沙箱 + Repository 强制 family_id（双重保障）|

### 7.5 时间预算

| Task | 时长 |
|---|---|
| 4.1 NL2SQL 工具（基于 Spike）| 2.5 天 |
| 4.2 Analyst 对话模式 | 2 天 |
| 4.3 SSE 流式基础设施 | 1.5 天 |
| 4.4 对话 UI | 2 天 |
| 4.5 会话管理 | 0.5 天 |
| **合计** | **8.5 天**（略超 2 周，需观察）|

### 7.6 简历素材

> "Sprint 4 完成 Analyst Agent 对话模式：基于 LangGraph 的意图路由（关键词 + 小模型兜底）→ NL2SQL 端到端链路（含 sqlglot 三层安全沙箱：SELECT only / 强制 family_id 过滤 / 自动注入 LIMIT）→ 自动图表生成 → SSE token 级流式响应（首字节 < 1s，端到端 P95 < 5s）。多轮对话基于 LangGraph PostgresSaver 实现代词指代理解（'那其中冷饮占多少'）。整个 NL2SQL 链路包含 40 个测试问题的回归基线（来自 Spike S4），通过率 84%。"

---

## 8. Sprint 5：Goal 系统 + 自动分配引擎

**周数**：第 10-11 周
**里程碑**：M3 储蓄智能
**目标**：用户能创建 4 类目标（愿望/短期储蓄/长期储蓄/应急金），系统按权重比例自动分配资金

### 8.1 Sprint 5 目标声明

> 完成本 Sprint 后，用户能创建 5 个目标，输入"今天少喝一杯奶茶 50 元"，Planner Agent 按权重比例分配到所有活跃目标，每个目标 current_amount 立即更新。用户能在目标列表看到所有目标的当前进度。

### 8.2 任务清单

#### Task 5.1：Goal 实体 + CRUD（2 天）

**Domain 层**：

```python
# src/domain/entities/goal.py
@dataclass
class Goal:
    """目标统一抽象"""
    id: UUID
    family_id: UUID
    scope: Literal["personal", "family"]
    owner_user_id: UUID | None
    name: str
    goal_type: Literal["wish", "short_term_saving",
                       "long_term_saving", "emergency_fund"]
    target_amount: Decimal
    current_amount: Decimal
    priority: int  # 1-5
    allocation_weight: int
    status: Literal["active", "paused", "completed", "abandoned"]
    target_date: date | None
    metadata: dict

    @classmethod
    def create(cls, ...) -> "Goal":
        """创建新目标 - 业务规则校验"""
        if target_amount <= 0:
            raise InvalidGoalTargetAmount(...)
        if priority not in range(1, 6):
            raise InvalidGoalPriority(...)
        return cls(...)

    def add_contribution(self, amount: Decimal) -> None:
        """增加存入 - 业务规则"""
        if self.status != "active":
            raise GoalNotActive(...)
        self.current_amount += amount

        # 自动检测达成
        if self.current_amount >= self.target_amount:
            self.status = "completed"
            self.completed_at = datetime.now(UTC)

    def progress_percent(self) -> float:
        """进度百分比"""
        return float(self.current_amount / self.target_amount * 100)
```

**端点**（参考 API_SPEC.md Part 2.5）：

| Method | Path |
|---|---|
| GET | /api/v1/goals |
| GET | /api/v1/goals/{id} |
| POST | /api/v1/goals |
| PATCH | /api/v1/goals/{id} |
| POST | /api/v1/goals/{id}/complete |
| POST | /api/v1/goals/{id}/abandon |
| DELETE | /api/v1/goals/{id} |
| GET | /api/v1/goals/{id}/contributions |
| POST | /api/v1/goals/{id}/deposits |

**关键模块**：
- `application/use_cases/goal/create_goal.py`
- `application/use_cases/goal/list_goals.py`
- `application/use_cases/goal/deposit_to_goal.py`
- `infrastructure/persistence/repositories/goal_repository.py`
- `infrastructure/persistence/repositories/goal_contribution_repository.py`

#### Task 5.2：Planner Agent · 自动分配引擎（3 天，本 Sprint 核心）

**LangGraph 设计**（相对简单，单图）：

```python
# src/infrastructure/agents/planner/allocation_graph.py
class AllocationState(TypedDict):
    family_id: str
    user_id: str
    source_amount: Decimal
    source_type: Literal["manual", "budget_surplus", "income", "windfall"]
    source_transaction_id: UUID | None
    strategy: Literal["proportional"]  # MVP 仅此一种
    active_goals: list[Goal]
    contributions: list[GoalContribution]  # 计算后的分配明细
    allocation_id: UUID | None  # 持久化后


def build_allocation_graph(checkpointer):
    graph = StateGraph(AllocationState)
    graph.add_node("load_active_goals", load_goals_node)
    graph.add_node("calculate_split", proportional_split_node)
    graph.add_node("persist_allocation", persist_node)
    graph.add_node("update_goal_balances", update_balances_node)
    graph.add_node("trigger_milestones", milestone_check_node)

    graph.set_entry_point("load_active_goals")
    graph.add_edge("load_active_goals", "calculate_split")
    graph.add_edge("calculate_split", "persist_allocation")
    graph.add_edge("persist_allocation", "update_goal_balances")
    graph.add_edge("update_goal_balances", "trigger_milestones")
    graph.add_edge("trigger_milestones", END)

    return graph.compile(checkpointer=checkpointer)
```

**关键 Domain Service**（分配算法）：

```python
# src/domain/services/allocation_strategy_service.py
class ProportionalAllocationStrategy:
    """按权重比例分配"""

    @staticmethod
    def split(
        source_amount: Decimal,
        goals: list[Goal],
    ) -> list[GoalContribution]:
        """
        基于 allocation_weight 比例分配。
        例: A:B:C:D:E = 10:10:10:15:5,共 50
            源金额 50 元 → A=10, B=10, C=10, D=15, E=5
        """
        total_weight = sum(g.allocation_weight for g in goals)
        if total_weight == 0:
            raise NoActiveGoalsError(...)

        # 精确分配(避免分钱误差)
        contributions = []
        allocated_total = Decimal("0")

        for i, goal in enumerate(goals[:-1]):
            ratio = Decimal(goal.allocation_weight) / Decimal(total_weight)
            amount = (source_amount * ratio).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP,
            )
            contributions.append(GoalContribution(
                goal_id=goal.id,
                amount=amount,
                contribution_type="deposit",
                ...
            ))
            allocated_total += amount

        # 最后一个目标吃掉余数(避免误差累积)
        last_amount = source_amount - allocated_total
        contributions.append(GoalContribution(
            goal_id=goals[-1].id,
            amount=last_amount,
            ...
        ))

        return contributions
```

**关键设计点**：
- **MVP 仅 proportional**：决策 3.3.6 明确 priority/date_driven 是 V1.5
- **精确分配避免误差**：用 Decimal + `ROUND_HALF_UP`，最后一笔吃掉余数
- **事务性**：Allocation + Contributions 在一个事务里写入
- **strategy_snapshot**：记录分配时的权重快照，便于撤销

**端点**：

```
POST /api/v1/goals/allocations
{
  "source_amount": "50.00",
  "source_type": "manual",
  "strategy": "proportional",
  "notes": "今天少喝一杯奶茶"
}
```

#### Task 5.3：分配 UI（1.5 天）

**前端关键组件**：

- `app/goals/page.tsx`：目标列表（按 status='active' 过滤）
- `app/goals/[id]/page.tsx`：目标详情 + 存入流水
- `app/goals/new/page.tsx`：创建目标向导（goal_type 选择 + 权重设置）
- `components/goals/quick-allocate-button.tsx`：首页快捷"我又省了 X 元"按钮
- `components/goals/allocation-result-modal.tsx`：分配结果弹窗（5 个目标各加多少）
- `components/goals/weight-editor.tsx`：权重编辑器（拖拽调整）

**关键交互**：
- 主页输入"我今天省了 50" → 点击 → POST /goals/allocations → 弹窗显示 5 条 contribution
- 用户能看到每个目标"+10 元 → 现在 ¥1810/¥3000 (60.3%)"

#### Task 5.4：撤销分配（1 天）

**端点**：

```
POST /api/v1/goals/allocations/{id}/revert
```

**关键逻辑**：

```python
# src/application/use_cases/goal/revert_allocation.py
class RevertAllocationUseCase:
    async def execute(self, allocation_id: UUID, user: User) -> None:
        async with self.uow:
            allocation = await self.allocation_repo.get(allocation_id)

            if allocation.reverted_at is not None:
                raise AllocationAlreadyReverted(...)

            # 创建反向 Contribution(决策原则: 不真删,反向操作)
            contributions = await self.contribution_repo.list_by_allocation(allocation_id)
            for contrib in contributions:
                reverse_contrib = GoalContribution(
                    goal_id=contrib.goal_id,
                    amount=-contrib.amount,
                    contribution_type="adjustment",
                    notes=f"撤销分配 {allocation_id}",
                    ...
                )
                await self.contribution_repo.save(reverse_contrib)

                # 反向更新 Goal.current_amount
                goal = await self.goal_repo.get(contrib.goal_id)
                goal.current_amount -= contrib.amount
                await self.goal_repo.save(goal)

            # 标记 Allocation 已撤销
            allocation.reverted_at = datetime.now(UTC)
            allocation.reverted_by_user_id = user.id
            await self.allocation_repo.save(allocation)

            await self.uow.commit()
```

**关键设计**：
- **不真删 Contribution**，创建反向记录（保持双向追溯性）
- 标记 `reverted_at`，分配历史仍可见但已撤销

#### Task 5.5：测试与回归（持续）

- 分配算法的单元测试（精确金额 + 余数处理）
- 撤销分配的 E2E 测试
- 5 个目标 × 100 次分配的压力测试（验证缓存一致性）

### 8.3 完成定义

- [ ] 用户能创建 4 类目标（wish / short_term / long_term / emergency_fund）
- [ ] 创建目标时能设置 priority + allocation_weight
- [ ] 输入"今天省了 50" → 5 个目标按权重比例自动分配（精确到分）
- [ ] 分配结果立即弹窗显示，每个目标的新进度可见
- [ ] Goal.current_amount 与 SUM(contributions.amount) 严格一致
- [ ] 撤销分配 → 反向 contribution 写入 + Goal.current_amount 准确回滚
- [ ] 用户能在目标详情页看到完整存入流水（含撤销标记）
- [ ] Langfuse trace 记录每次分配的 strategy_snapshot
- [ ] 单元测试覆盖 ≥ 75%

### 8.4 风险预警

| 风险 | 应对 |
|---|---|
| 分配算法浮点误差累积 | 全用 Decimal + ROUND_HALF_UP，最后一笔吃余数 |
| 并发分配导致 current_amount 不一致 | 用 SELECT FOR UPDATE 锁住 Goal 行 |
| 应急金 target_amount 动态计算 | MVP 阶段允许用户手动输入，V1.5 自动计算 |

### 8.5 时间预算

| Task | 时长 |
|---|---|
| 5.1 Goal CRUD | 2 天 |
| 5.2 Planner 分配引擎 | 3 天 |
| 5.3 分配 UI | 1.5 天 |
| 5.4 撤销分配 | 1 天 |
| 5.5 测试 | 持续 |
| **合计** | **7.5 天**（2 周，0.5 天缓冲）|

### 8.6 简历素材

> "Sprint 5 完成 Planner Agent 自动储蓄分配引擎：Goal/GoalAllocation/GoalContribution 三表心理账户建模 + 按权重比例分配算法（Decimal 精确到分，最后一笔吃余数避免累积误差）+ 反向 Contribution 撤销模式（保持双向追溯）+ strategy_snapshot 历史快照（便于复现）。Goal 系统统一抽象愿望/短期储蓄/长期储蓄/应急金 4 类。"

---

## 9. Sprint 6：进度可视化 + 里程碑庆祝 + 应急金

**周数**：第 12-13 周
**里程碑**：M3 储蓄智能
**目标**：目标进度可视化升级，达成里程碑时触发庆祝动画，应急金支持基于月均支出动态计算

### 9.1 Sprint 6 目标声明

> 完成本 Sprint 后，用户的目标列表展示动态进度条 + 预计完成日期 + 月度趋势线。当目标达到 25%/50%/75%/100% 时触发庆祝动画 + 通知。应急金能基于"月均支出 × 6 个月"动态显示目标金额。

### 9.2 任务清单

#### Task 6.1：进度可视化升级（2.5 天）

**关键组件**：

- `components/goals/progress-card.tsx`：目标卡片（升级版）
  - 圆形进度条（基于 SVG）
  - 当前金额 / 目标金额
  - 预计完成日期（基于近 30 天平均存入速度）
  - 月度趋势 sparkline

- `components/goals/contribution-chart.tsx`：30 天存入趋势图（柱状）

- `components/goals/forecast.tsx`：预测组件
  ```typescript
  // 基于近 30 天平均存入速度,预测达成日期
  function forecastCompletionDate(goal: Goal, recentContributions: Contribution[]): Date {
    const dailyAverage = sumOf(recentContributions, 30) / 30;
    const remaining = goal.target_amount - goal.current_amount;
    const daysToComplete = remaining / dailyAverage;
    return addDays(today, daysToComplete);
  }
  ```

**前端**：
- `app/goals/page.tsx` 升级:宫格布局 + 卡片化展示
- `app/goals/[id]/page.tsx` 升级:含趋势图 + 预测

#### Task 6.2：里程碑庆祝（1.5 天）

**触发逻辑**：

```python
# src/infrastructure/agents/planner/nodes/milestone_check.py
async def milestone_check_node(state: AllocationState) -> dict:
    """检查每个 Goal 是否跨越了里程碑阈值"""
    milestones = [25, 50, 75, 100]

    triggered = []
    for contrib in state["contributions"]:
        goal = await goal_repo.get(contrib.goal_id)

        # 计算分配前后的进度
        before_pct = (goal.current_amount - contrib.amount) / goal.target_amount * 100
        after_pct = goal.current_amount / goal.target_amount * 100

        # 检测是否跨越里程碑
        for m in milestones:
            if before_pct < m <= after_pct:
                triggered.append((goal, m))

    # 为每个里程碑创建 Notification
    for goal, milestone_pct in triggered:
        await notification_use_case.create(
            user_id=goal.owner_user_id or family_owner_id,
            notification_type="goal_milestone" if milestone_pct < 100 else "goal_completed",
            title=f"🎉 {goal.name} 达成 {milestone_pct}%!",
            body=f"已存入 ¥{goal.current_amount},还差 ¥{goal.target_amount - goal.current_amount}",
            related_resource_type="goal",
            related_resource_id=goal.id,
        )

    return {"milestones_triggered": triggered}
```

**前端动画**：

- `components/goals/milestone-celebration.tsx`：庆祝动画（Framer Motion）
  - 50% 触发：confetti 雨 2 秒
  - 100% 触发：全屏祝贺动画 5 秒 + 烟花

- WebSocket 实时推送（可选优化，MVP 用通知轮询即可）

#### Task 6.3：应急金动态计算（1 天）

**关键 Domain Service**：

```python
# src/domain/services/emergency_fund_service.py
class EmergencyFundService:
    """应急金健康度计算(MVP 简化版)"""

    @staticmethod
    async def calculate_target_amount(
        family_id: UUID,
        target_months: int,  # 默认 6 个月
        transaction_repo: TransactionRepository,
    ) -> Decimal:
        """
        基于近 6 个月的月均支出计算应急金目标。
        target_amount = 月均支出 × target_months
        """
        # 查询近 6 个月的家庭支出(排除内部转账)
        avg_monthly_expense = await transaction_repo.calculate_avg_monthly_expense(
            family_id=family_id,
            months_back=6,
        )

        return avg_monthly_expense * target_months
```

**关键设计**：
- MVP 阶段：用户创建 emergency_fund 时，UI 显示"建议目标 ¥X（基于近 6 个月平均支出）"
- 用户可接受建议或自己输入
- target_months 默认 6（PRD 决策），用户可配置 3-12 个月
- 存入 `metadata_json: {"target_months": 6, "computed_target_basis": 5000.00}`
- 月均支出变化时（如月初）后台任务可选择更新（V1.5 加自动调整）

**前端**：
- `components/goals/emergency-fund-suggestion.tsx`：创建应急金时的建议浮层

#### Task 6.4：自动分配触发源扩展（1.5 天）

回顾 PRD 决策：分配触发源有 4 类（manual/budget_surplus/income/windfall）。Sprint 5 仅做了 manual。本 Task 补完其他 3 类。

**budget_surplus 触发**：

```python
# src/infrastructure/scheduler/jobs/budget_surplus_allocator.py
@scheduler.scheduled_job(cron(day=1, hour=9))  # 月初次日早 9 点
async def trigger_budget_surplus_allocation():
    """月初检查上月预算结余,自动分配到 Goal"""
    families = await family_repo.list_with_budget_rollover_enabled()

    for family in families:
        last_month_budget = await budget_repo.get_total_for_period(...)
        last_month_actual = await transaction_repo.get_total_expense(...)
        surplus = last_month_budget - last_month_actual

        if surplus > 0:
            # 触发 Planner Agent 分配
            await planner_agent.invoke({
                "source_amount": surplus,
                "source_type": "budget_surplus",
                ...
            })

            # 通知用户
            await notification_use_case.create(
                title=f"上月节余 ¥{surplus} 已自动分配到目标",
                ...
            )
```

**income / windfall 触发**：

```python
# src/application/use_cases/transaction/record_from_text.py 增强:
# 当抽取出收入交易时,询问用户是否分配
class RecordTransactionFromTextUseCase:
    async def execute(self, ...):
        # ...创建交易...

        if transaction.amount > 0:  # 收入
            # 返回 200 时附带 "是否分配到目标?" 提示
            return Result(
                transaction=transaction,
                suggested_action={
                    "type": "allocate_income",
                    "available_amount": transaction.amount,
                    "active_goals_count": active_goals_count,
                },
            )
```

前端：当返回 `suggested_action` 时，弹出"分配到目标"按钮（一键触发 Planner）。

#### Task 6.5：测试与回归（持续）

- 里程碑触发的边界测试（49% → 51%、99% → 100%）
- 预测算法在低数据量下的稳定性
- 4 类触发源的完整 E2E 测试

### 9.3 完成定义

- [ ] 目标列表卡片化展示，含进度条 + 预计完成日期
- [ ] 目标详情页含 30 天存入趋势图
- [ ] 跨越 25%/50%/75% 里程碑 → 触发 confetti 动画
- [ ] 跨越 100% → 全屏庆祝动画 + 通知
- [ ] 应急金创建时显示"建议金额 ¥X"
- [ ] 月初次日 9 点自动分配上月预算结余
- [ ] 录入收入交易时弹出"分配到目标"按钮
- [ ] 撤销分配能正确回退里程碑通知（不重复触发）

### 9.4 风险预警

| 风险 | 应对 |
|---|---|
| 庆祝动画过度打扰 | 用户可在设置中关闭里程碑通知 |
| 预测算法在新用户低数据量下不准 | 数据少于 7 天时显示"数据不足，无法预测" |
| 分配触发后通知风暴 | 同一目标 24 小时内只触发一次相同里程碑 |

### 9.5 时间预算

| Task | 时长 |
|---|---|
| 6.1 进度可视化升级 | 2.5 天 |
| 6.2 里程碑庆祝 | 1.5 天 |
| 6.3 应急金动态计算 | 1 天 |
| 6.4 触发源扩展 | 1.5 天 |
| 6.5 测试 | 持续 |
| **合计** | **6.5 天**（2 周，1.5 天缓冲）|

### 9.6 简历素材

> "Sprint 6 完成 M3 储蓄智能：圆形进度条 + 30 天趋势 sparkline + 基于线性回归的预计完成日期预测；25%/50%/75%/100% 里程碑触发 Framer Motion 动画 + 通知；应急金基于月均支出动态计算建议目标（6 个月覆盖率）；扩展自动分配触发源至 4 类（手动/预算结余/收入到账/意外收入），月初定时任务自动分配预算结余。"

---

## 10. Sprint 7：Agent Console + Demo 模式 + 上线

**周数**：第 14-15 周
**里程碑**：M4 求职演示
**目标**：把整个产品包装成可对外展示的形态——Agent Console 实时演示、demo 数据一键启用、Langfuse 集成、README 终版

### 10.1 Sprint 7 目标声明

> 完成本 Sprint 后，简历点 GitHub 链接 → 看到完整 6 份工程文档 + README 含"在线演示"链接 → 进入 demo 模式（预置示范家庭 + 2 个月数据）→ 能体验全部功能 → Agent Console 实时显示每次 Agent 调用的 trace。

### 10.2 任务清单

#### Task 7.1：Agent Console 后端（2 天，简历命脉）

**WebSocket 端点**（参考 API_SPEC.md Part 3.3）：

```python
# src/presentation/api/v1/agent_console.py
from fastapi import WebSocket

@router.websocket("/agent/console")
async def agent_console_ws(websocket: WebSocket, token: str):
    # 校验 token
    user = await verify_token(token)
    await websocket.accept()

    # 订阅当前家庭的 Agent trace 事件流
    pub_sub = AgentTracePubSub(family_id=user.family_id)
    await pub_sub.subscribe()

    try:
        # 接收客户端订阅消息
        async for message in websocket.iter_json():
            if message["type"] == "subscribe":
                pub_sub.set_filters(message["payload"]["filters"])

            # 推送实时 trace
            async for event in pub_sub.events():
                await websocket.send_json(event)
    except WebSocketDisconnect:
        await pub_sub.unsubscribe()
```

**Agent trace 发布机制**：

```python
# src/infrastructure/observability/agent_trace_publisher.py
class AgentTracePublisher:
    """LangGraph 节点执行时发布 trace 事件到 Redis Pub/Sub"""

    async def publish(self, event: TraceEvent):
        await redis.publish(
            f"agent_trace:{event.family_id}",
            json.dumps(event.to_dict()),
        )

# 在每个 LangGraph 节点的入口/出口埋点
class TracedNode:
    async def __call__(self, state: GlobalState) -> dict:
        await publisher.publish(TraceEvent(
            type="agent_node_entered",
            payload={"node_name": self.name, ...},
        ))

        result = await self.execute(state)

        await publisher.publish(TraceEvent(
            type="agent_node_exited",
            payload={"node_name": self.name, "duration_ms": ..., ...},
        ))
        return result
```

**REST 端点**（历史 trace 查看）：

```
GET /api/v1/agent/traces?agent=analyst&date_from=...
GET /api/v1/agent/traces/{id}  ← 含 langfuse_trace_id 跳转链接
```

#### Task 7.2：Agent Console 前端（2 天，简历命脉）

**关键页面**：`app/agent-console/page.tsx`

**UI 设计**（仿 LangSmith 风格）：

```
┌────────────────────────────────────────────────────────────┐
│ Agent Console                                               │
├────────────────────────────────────────────────────────────┤
│ [Filters: ☑ Analyst  ☑ Bookkeeper  ☑ Planner  ☑ Supervisor]│
├──────────────┬──────────────────────────────────────────────┤
│ Live Stream  │ Trace Detail (Selected)                      │
│              │                                              │
│ 14:23 Analyst│ trace_id: 01940d8e-...                       │
│  └─ classify │ Agent: Analyst                                │
│  └─ nl2sql   │ Trigger: user_message                         │
│  └─ stream   │ Started: 14:23:00.123                         │
│              │ Duration: 5.2s                               │
│ 14:21 Plnnr  │ Tokens: in=1200 / out=350                     │
│  └─ load     │ Cost: ¥0.0825                                 │
│  └─ split    │ ─────────────────────                         │
│  └─ persist  │ Steps:                                        │
│              │  1. classify_intent (250ms)                   │
│ 14:18 Bkpr   │     intent=analyst_query, confidence=0.92    │
│  └─ extract  │  2. tool_invoked: nl2sql_tool (1.2s)         │
│  └─ dedup    │     SQL: SELECT SUM(amount)...                │
│  └─ create   │  3. llm_call: claude-sonnet-4-5 (2.1s)        │
│              │     stream tokens: 350                        │
│ ...          │  4. agent_completed                           │
│              │ ─────────────────────                         │
│              │ [View in Langfuse →]                          │
└──────────────┴──────────────────────────────────────────────┘
```

**关键组件**：
- `components/agent-console/live-stream.tsx`：左侧实时流（虚拟列表 + WebSocket）
- `components/agent-console/trace-detail.tsx`：右侧详情
- `components/agent-console/timeline.tsx`：时间轴展示
- `components/agent-console/cost-monitor.tsx`：累计成本卡片
- `hooks/use-agent-console.ts`：WebSocket 客户端 + 自动断线重连

**面试时演示价值**：
- 打开 Agent Console
- 在另一个 tab 触发对话："我这个月外卖花了多少？"
- Agent Console 实时显示 4-5 个步骤的执行
- 点击某步骤展开看 LLM input/output
- 点击 "View in Langfuse" 跳转完整 trace

**这是简历的命脉演示**——所有面试官都能立刻看出你"懂 Agent 工程"。

#### Task 7.3：Demo 模式（1 天）

**实现思路**：

```python
# src/infrastructure/bootstrap/demo_data_seeder.py
class DemoDataSeeder:
    """生成示范家庭 + 2 个月真实感数据"""

    async def seed_demo_family(self) -> DemoData:
        # 1. 创建家庭
        family = await create_family(name="示范家庭", id=DEMO_FAMILY_ID)

        # 2. 创建 4 个成员
        users = [
            ("演示·爸爸", "owner"),
            ("演示·妈妈", "member"),
            ("演示·爷爷", "member"),
            ("演示·孙女", "member"),
        ]
        # ... 创建用户和 family_member 关系

        # 3. 生成 2 个月交易数据(约 200 条)
        # - 工资到账(每月 1 次)
        # - 餐饮(日均 1-2 次)
        # - 交通(每周 5 次)
        # - 周末娱乐
        # - 偶尔异常(出差大额、宝宝医院)

        # 4. 创建 5 个目标
        # - 相机基金 ¥3000(50% 进度)
        # - 应急金 ¥30000(30% 进度)
        # - 旅行基金 ¥5000(10% 进度)
        # - 教育金 ¥20000(5% 进度)
        # - 装修基金 ¥10000(80% 进度)

        # 5. 生成历史月报(2 份)
        # 6. 生成历史对话记录(10 轮)
```

**端点**：

```
POST /api/v1/demo/reset  ← 仅在 demo 模式下可用
```

**配置**：

```python
# .env (demo 部署)
DEPLOYMENT_MODE=demo
DEMO_RESET_INTERVAL_HOURS=24  # 每日凌晨 reset
DEMO_READONLY_AFTER_INIT=false  # 演示者可操作但每日重置
```

**前端**：
- 顶部 banner："这是示范账户，每日凌晨重置"
- 登录页加"以演示用户身份进入"按钮（绕过注册）

#### Task 7.4：Langfuse 集成（1 天）

回顾决策 P5-2.x：Langfuse 是 P1 Spike，放 Sprint 1 时做。如果之前没做，本 Sprint 完成。

**集成点**：

```python
# src/infrastructure/observability/langfuse_adapter.py
from langfuse.callback import CallbackHandler

class LangfuseObservabilityAdapter(ObservabilityProvider):
    def __init__(self, settings):
        self.langfuse = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )

    def get_callback_handler(self, trace_metadata: dict) -> CallbackHandler:
        return CallbackHandler(
            user_id=trace_metadata["user_id"],
            session_id=trace_metadata["thread_id"],
            metadata={
                "family_id": trace_metadata["family_id"],
                "agent": trace_metadata["agent_name"],
            },
        )

# 在每个 LangGraph 调用时注入
graph_handle = await graph.ainvoke(
    state,
    config={
        "callbacks": [observability.get_callback_handler({...})],
        "configurable": {"thread_id": thread_id},
    },
)
```

**关键产出**：
- 自定义 metric 上报：`category_classification_accuracy`、`monthly_report_user_acceptance` 等
- 月报生成、对话、记账每个流程都有完整 trace
- Langfuse Web UI 可看到所有 Agent 调用

#### Task 7.5：数据导出 + 隐私保障（0.5 天）

**端点**（参考 API_SPEC.md Part 2.8）：

```
POST /api/v1/data-export   ← 异步任务,生成 CSV/JSON
GET  /api/v1/data-export/{id}
GET  /api/v1/data-export/{id}/download
```

**关键模块**：

```python
# src/application/use_cases/data_export/export_user_data.py
class ExportUserDataUseCase:
    async def execute(self, user: User, format: str) -> ExportJob:
        # 异步任务: 把用户所有数据导出为 CSV/JSON
        # 包括: transactions, goals, budgets, reports, chat history
        # 写入临时文件,返回下载链接(24 小时有效)
```

**审计日志**：

```python
# 每次导出都写 audit_logs
await audit_log_service.log(
    action="data.exported",
    actor_user_id=user.id,
    details={"format": format, "row_count": ...},
)
```

#### Task 7.6：README + 部署文档终版（1 天）

**README 结构**：

```markdown
# Family Finance Agent

> AI-powered family finance assistant: multimodal bookkeeping,
> intelligent analysis, and goal-driven savings.

[**🌐 Live Demo**](https://demo.example.com) · [**📚 Documentation**](docs/)

## Architecture

[ Mermaid 架构图 ]

## Tech Stack

- **Backend**: Python 3.11 / FastAPI / SQLAlchemy 2.0 / LangGraph 0.2
- **Frontend**: Next.js 15 / React 18 / TypeScript / Tailwind / shadcn/ui
- **Storage**: PostgreSQL 16 + pgvector / Redis 7
- **LLM**: Claude Sonnet 4.5 (VLM + reasoning) + DeepSeek V3 (high-frequency)
- **Observability**: Langfuse (self-hosted) + Sentry + structlog

## Project Timeline

### Phase 0: Pre-Sprint Spike (8 working days)
Verified 5 high-risk technical assumptions before development:
- [S1: VLM Screenshot Recognition](docs/spikes/SPIKE_S1_REPORT.md) - 89% accuracy
- [S2: Text Extraction (DeepSeek V3)](docs/spikes/SPIKE_S2_REPORT.md) - 92% accuracy
- [S3: Chinese Embedding Threshold](docs/spikes/SPIKE_S3_REPORT.md) - 0.83 optimal
- [S4: NL2SQL End-to-End](docs/spikes/SPIKE_S4_REPORT.md) - 82% weighted
- [S5: LangGraph Multi-Agent](docs/spikes/SPIKE_S5_REPORT.md) - 5 scenarios passed

### Phase 1+: Sprint Development (8 sprints, 16 weeks)
- M1 Bookkeeping Loop (Sprint 1-2)
- M2 Analysis Capability (Sprint 3-4)
- M3 Savings Intelligence (Sprint 5-6)
- M4 Demo & Showcase (Sprint 7)

## Documentation

- [PRD](docs/PRD.md) — Product requirements with 14 decision logs
- [Tech Stack](docs/TECH_STACK.md) — Technology choices with rationale
- [Architecture](docs/ARCHITECTURE.md) — DDD 4-layer + Hexagonal + 3 sequence diagrams
- [Data Model](docs/DATA_MODEL.md) — 31 tables with full SQLAlchemy ORM
- [API Spec](docs/API_SPEC.md) — 84 endpoints + SSE/WebSocket protocol
- [Spike Plan](docs/SPIKE_PLAN.md) — Risk validation methodology

## Quick Start

[ docker-compose 一键启动指令 ]

## Deployment

[ 各部署模式说明 ]
```

#### Task 7.7：上线 + 演示视频（0.5 天）

- 部署到云服务器（你已选定的 VPS）
- HTTPS（Let's Encrypt + Caddy）
- 录制 5 分钟产品演示视频
- 录制 3 分钟 Agent Console 演示视频
- 嵌入到 GitHub README

### 10.3 完成定义

- [ ] Agent Console 实时显示所有 4 个 Agent 的执行 trace
- [ ] 面试演示时能在 30 秒内向面试官讲清楚整个 trace 流
- [ ] Demo 模式预置示范家庭 + 2 个月数据
- [ ] 用户能"以演示身份进入" 体验全部功能
- [ ] 每日凌晨自动 reset demo 数据
- [ ] Langfuse 显示完整的 Agent 调用 trace（含 metric）
- [ ] 数据导出功能可用，导出文件含完整用户数据
- [ ] README 终版含演示链接、文档清单、Spike 阶段叙事
- [ ] 5 分钟产品演示视频 + 3 分钟 Agent Console 演示视频
- [ ] 部署到云端，HTTPS 可访问

### 10.4 风险预警

| 风险 | 应对 |
|---|---|
| WebSocket 在云端 HTTPS 下断连 | Caddy 配置 wss + 30 秒心跳 |
| Demo 模式被滥用（恶意操作）| 限流 + 24 小时 reset 兜底 |
| Langfuse 自部署 + 主应用同 PG | 独立 PG database，避免影响主库性能 |

### 10.5 时间预算

| Task | 时长 |
|---|---|
| 7.1 Agent Console 后端 | 2 天 |
| 7.2 Agent Console 前端 | 2 天 |
| 7.3 Demo 模式 | 1 天 |
| 7.4 Langfuse 集成 | 1 天 |
| 7.5 数据导出 | 0.5 天 |
| 7.6 README 终版 | 1 天 |
| 7.7 上线 + 演示视频 | 0.5 天 |
| **合计** | **8 天**（满载）|

### 10.6 简历素材

> "Sprint 7 完成 M4 求职演示：Agent Console 实时 trace 推送页（基于 WebSocket + Redis Pub/Sub，支持订阅筛选 + 断线重连）+ Demo 模式一键演示数据（24 小时自动 reset）+ Langfuse 全链路集成（含 8 个自定义 metric）+ 数据导出（CSV/JSON）+ 部署上线（HTTPS + Caddy）。最终交付包含 6 份工程文档 + 完整代码仓库 + 5 分钟演示视频 + 3 分钟 Agent Console 演示视频的求职作品集。"

---

## 11. Buffer Sprint（第 16-19 周）

预留 2-4 周做：

| 工作 | 时长估算 |
|---|---|
| Sprint 1-7 中累积的 bug 修复 | 1 周 |
| 性能优化（如发现 N+1 查询、慢 API）| 0.5 周 |
| 用户体验打磨（动画、文案、错误提示）| 0.5 周 |
| 简历润色 + LinkedIn 项目描述 + 面试自述准备 | 1 周 |
| 投递 + 面试 fallback 时间 | 1 周 |

**严禁在 Buffer 期开新功能**。新功能写到 V1.5 路线图，纪律性收尾。

### 11.1 Buffer 期工程纪律

| 原则 | 含义 |
|---|---|
| **不做新功能** | 任何新想法记到 V1.5_ROADMAP.md，不写代码 |
| **修复优先级** | P0 影响演示 → P1 影响体验 → P2 锦上添花 |
| **每周回顾** | 每周末做 30 分钟自我 review，调整剩余计划 |
| **演示视频迭代** | 每次 bug 修复后重录受影响的演示片段 |

### 11.2 Buffer 期典型任务

**P0 修复**（必做）：
- 演示路径上的任何阻塞性 bug
- Agent Console 在不同网络环境下的稳定性
- Demo 数据的真实感打磨（避免假数据感）
- README 中的链接、命令是否准确

**P1 优化**（建议做）：
- 慢 API 优化（>2s 的接口）
- N+1 查询消除（用 SQLAlchemy `selectinload`）
- 前端 bundle 体积优化（< 500KB）
- 移动端适配（保证手机能正常用）

**求职准备**（必做）：
- 简历项目段落（参考各 Sprint 简历素材）
- LinkedIn 项目描述
- 面试自述（"3 分钟讲清这个项目"）
- 面试问答准备（"为什么选 LangGraph 而不是 CrewAI"）

---

## 12. 完整 Sprint 总览

| Sprint | 周数 | 里程碑 | 主题 | 估算工期 |
|---|---|---|---|---|
| Sprint 0 | 1 | M0 工程基础 | 骨架 + Spike 迁移 | 4-5 天 |
| Sprint 1 | 2-3 | M1 记账闭环 | 认证 + 文字记账 + 账本 | 8 天 |
| Sprint 2 | 4-5 | M1 记账闭环 | 截图 + HITL + 视图 + 分类 | 7.5 天 |
| Sprint 3 | 6-7 | M2 分析能力 | 预算 + 月报 + Analyst 定时 | 8 天 |
| Sprint 4 | 8-9 | M2 分析能力 | 对话式 + NL2SQL + SSE | 8.5 天 |
| Sprint 5 | 10-11 | M3 储蓄智能 | Goal CRUD + Planner 分配 | 7.5 天 |
| Sprint 6 | 12-13 | M3 储蓄智能 | 可视化 + 里程碑 + 应急金 | 6.5 天 |
| Sprint 7 | 14-15 | M4 求职演示 | Agent Console + Demo + 上线 | 8 天 |
| Buffer | 16-19 | 收尾 | bug + 优化 + 求职准备 | 2-4 周 |

**总工期：18-19 周**（约 4.5-5 个月）+ Phase 5 Spike 1.5 周 = **20-21 周**（约 5-5.25 个月）

与 PRD 锁定的 **4.75-5.75 个月** 范围吻合。

### 12.1 工期风险评估

| 风险 | 概率 | 应对 |
|---|---|---|
| Sprint 1 首个开发周期超时 30% | 高 | 计入 Buffer，Sprint 2 不顺延 |
| Sprint 3 月报生成调优超时 | 中 | Domain Service 提前设计好 |
| Sprint 4 NL2SQL 联调超时 | 中 | Spike S4 已验证 82%，沿用产出 |
| Sprint 7 部署上线遇坑 | 高 | Buffer 期重点修复 |

### 12.2 里程碑成就感节奏

```
Sprint 0 (1 周)      → "环境跑通了"           [小成就]
Sprint 1-2 (1 月)    → "能用 App 记账了"      [中成就]
Sprint 3-4 (2 月)    → "Agent 真的在工作"     [大成就 ⭐]
Sprint 5-6 (3 月)    → "目标系统好酷"         [大成就 ⭐]
Sprint 7 (3.5 月)    → "可以投简历了"         [终极成就 🎯]
```

每个里程碑都有清晰可演示的产物，避免长期低反馈导致的疲劳。

---

## 13. 关键工程实践

### 13.1 每 Sprint 开始的 Kickoff（30 分钟）

每个 Sprint 第 1 天做 30 分钟 kickoff：
- 重读 SPRINT_PLAN.md 当前 Sprint 章节
- 检查依赖项（前置 Sprint 完成情况）
- 确认 5-7 个核心 Task 的优先级
- 写入个人 TODO 清单

### 13.2 每 Sprint 结束的 Review（半天）

每个 Sprint 最后半天做 review：
- 对照"完成定义"逐项打勾
- 录制 1-3 分钟功能演示视频
- 写 200 字的 Sprint Review（哪些做完，哪些挪到下个 Sprint）
- 更新 V1.5_ROADMAP.md（新发现的优化点）

### 13.3 每周自检（10 分钟）

每周日做 10 分钟自检：
- 是否还在原计划进度上？
- 有没有不知不觉做了"不在计划内"的事？
- 下周 Sprint 是否有新风险？

### 13.4 Daily Practice

| 时间 | 实践 |
|---|---|
| 早上 30 分钟 | 复习昨天进度 + 列今天 TODO |
| 工作中 | 小步提交（每 1-2 小时一次 commit）|
| 晚上 15 分钟 | 写一句"今天最有收获的事" |

### 13.5 测试纪律

| 类型 | 时机 | 工具 |
|---|---|---|
| 单元测试 | 每个 use case 写完即写 | pytest |
| 集成测试 | 关键 API 写完即写 | pytest + httpx |
| E2E 测试 | 每个 Sprint 末写主路径 | Playwright（V1.5 加）|
| 回归测试 | Spike 测试集 | 每次 PR 前手动跑 |

**MVP 阶段**：单测覆盖率 ≥ 70% 即可，不强求 90%。

### 13.6 Git 工作流

```
main 分支    → 仅放 release-ready 代码
sprint-X     → 当前 Sprint 开发分支
feature/X-Y  → 子任务分支(可选)

每天工作流:
1. git pull origin sprint-X
2. 写代码 + 测试
3. 小步提交: "Sprint 1 / Task 1.3 / Bookkeeper extract node"
4. push 到 sprint-X
5. Sprint 结束时 sprint-X → main
```

---

## 14. 文档与代码的对应关系

整个开发期，文档与代码是**双向同步**的关系：

| 文档 | 在 Sprint 中的角色 |
|---|---|
| PRD.md | 检查每个 Sprint 是否覆盖了对应 P0 |
| TECH_STACK.md | Sprint 0 时按选型清单装依赖 |
| ARCHITECTURE.md | 每写新模块前对照"目录结构图" |
| DATA_MODEL.md | 写 ORM 时直接 copy schema |
| API_SPEC.md | 写 API 时按端点清单逐个实现 |
| SPIKE_PLAN.md | Spike 测试集作为 Sprint 回归基线 |
| **SPRINT_PLAN.md** | **每个 Sprint 的执行手册** |

**反向同步**：开发中如发现文档错误，**在当前 Sprint 末更新文档**。文档要保持准确，是面试时给面试官看的"工程证据"。

---

## 15. 决策日志

| 编号 | 决策 | 理由 |
|---|---|---|
| SP-001 | 5 个里程碑 M0/M1/M2/M3/M4 划分 | 每个里程碑可独立演示 |
| SP-002 | 总工期 18-21 周（含 Spike + Buffer）| 与 PRD 4.75-5.75 月一致 |
| SP-003 | 每 Sprint 必须垂直切片（端到端可演示）| 避免"什么都没动"的恐慌 |
| SP-004 | 缓冲做成显式 2-4 周 | 不在每 Sprint 内挤压 |
| SP-005 | M1→M2→M3→M4 顺序 | 数据基础 → 分析 → 智能 → 演示 |
| SP-006 | 语音记账放 V1.5 | YAGNI，文字 + 截图已足够 |
| SP-007 | 意图路由 MVP 仅第一层关键词 | 80% 流量覆盖，简化工程量 |
| SP-008 | 每 Sprint 末录演示视频 | 简历素材库 |
| SP-009 | Spike 产出物 Sprint 0 全部迁移 | 不重复折腾 |
| SP-010 | Buffer 期严禁开新功能 | 纪律性收尾 |
| SP-011 | 每个 Sprint 单测覆盖 ≥ 70% | MVP 务实标准 |
| SP-012 | Goal 三表 Sprint 5 一次到位 | 心理账户建模是简历亮点 |
| SP-013 | Agent Console 留到 Sprint 7 | 等所有 Agent 到位再做 |
| SP-014 | Demo 模式 24 小时自动 reset | 简单兜底防滥用 |

---

**文档结束**

