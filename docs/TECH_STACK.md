# 技术栈选型文档（Tech Stack）

> **Document Version**: v0.1
> **Last Updated**: 2026-05-06
> **Document Owner**: 工程负责人
> **Status**: Locked for MVP
> **Related Documents**: [PRD.md](./PRD.md), [ARCHITECTURE.md](./ARCHITECTURE.md)

---

## 文档说明

本文档是项目所有技术组件选型的**单一信息源**（Single Source of Truth）。它服务于：

- **开发期**：明确每个组件的具体选型 + 版本号 + 安装方式 + 用途
- **面试场景**：作为"技术决策能力"的可展示证据
- **未来维护**：当团队扩大或需要替换组件时的决策追溯起点

文档遵循以下原则：

- **每个选型都有理由**：拒绝"because everyone uses it"
- **每个选型都有替代方案**：知道选 A，更要知道为什么不选 B
- **成本透明**：所有外部 API 都有月度成本估算
- **可追溯**：决策日志记录每次变更

---

## 目录

1. [选型总览](#1-选型总览)
2. [后端技术栈](#2-后端技术栈)
3. [前端技术栈](#3-前端技术栈)
4. [Agent 与 LLM 编排](#4-agent-与-llm-编排)
5. [架构原则](#5-架构原则)
6. [月度成本估算](#6-月度成本估算)
7. [完整依赖清单](#7-完整依赖清单)
8. [决策日志](#8-决策日志)

---

## 1. 选型总览

下表是项目所有关键技术组件的速查表。详细理由见后续章节。

| 类别 | 选型 | 版本（暂定） |
|---|---|---|
| **后端语言** | Python | 3.11+ |
| **后端框架** | FastAPI | 0.115+ |
| **ORM** | SQLAlchemy 2.0+ AsyncSession | 2.0.36+ |
| **DB 驱动** | asyncpg | 0.30+ |
| **数据校验** | Pydantic v2 | 2.9+ |
| **数据库迁移** | Alembic | 1.14+ |
| **关系数据库** | PostgreSQL | 16+ |
| **向量扩展** | pgvector | 0.7+（HNSW） |
| **缓存** | Redis | 7+ |
| **任务调度** | APScheduler | 3.10+ |
| **Python 包管理** | uv | 0.5+ |
| **代码质量** | Ruff + mypy | Ruff 0.7+, mypy 1.13+ |
| **测试** | pytest + pytest-asyncio + pytest-cov | latest |
| **日志** | structlog | 24+ |
| **错误监控** | Sentry SDK | latest |
| **Agent 编排** | LangGraph | 0.2.x |
| **LLM 主力（复杂任务）** | Claude Sonnet 4.5 | API |
| **LLM 备选（高频任务）** | DeepSeek V3 | API（OpenAI 兼容） |
| **VLM** | Claude Sonnet 4.5（vision） | API |
| **Embedding** | 阿里通义 text-embedding-v4 | API（1024 维） |
| **向量存储** | pgvector | 同上 |
| **Agent 可观测性** | Langfuse | 自部署 Docker |
| **前端框架** | React | 18+ |
| **前端 Meta** | Next.js | 15+ App Router |
| **样式** | Tailwind CSS | 3.4+ |
| **UI 组件** | shadcn/ui | latest |
| **状态管理（UI）** | Zustand | 5+ |
| **状态管理（Server）** | TanStack Query | 5+ |
| **表单** | React Hook Form + Zod | latest |
| **图表** | Recharts | 2.13+ |
| **动画** | Framer Motion | 11+ |
| **图标** | lucide-react | latest |
| **包管理（前端）** | pnpm | 9+ |
| **实时通信** | EventSource (SSE) | 浏览器原生 |

---

## 2. 后端技术栈

### 2.1 核心框架

#### 2.1.1 Python 3.11+

**选型理由**：
- 项目主要负责人的技术栈偏好（user preference）
- LangGraph、FastAPI、SQLAlchemy 2.0 的最佳支持版本
- Python 3.11 起性能显著提升（10-60% across benchmarks），且 type hints 体验更好
- AI/Agent 生态绝对主流

**为什么不选 3.12+**：兼容性边际效益低，部分依赖（如某些 LangChain 集成）尚在适配。3.11 是 2026 年的 sweet spot。

**为什么不选其他语言**：
- TypeScript：Agent 生态薄弱（LangGraph TS 版功能滞后）
- Go：缺乏 LLM 工程生态
- Rust：开发效率差，且不必要

---

#### 2.1.2 FastAPI 0.115+

**选型理由**：
- user preference 已锁定
- 异步原生（与 SQLAlchemy AsyncSession、httpx 完美配合）
- 自动生成 OpenAPI 文档（与 Pydantic v2 集成）
- 支持 SSE / WebSocket 流式（P0-13 必需）
- 业界事实标准（2024-2026 年新 Python API 项目 90%+ 选 FastAPI）

**关键特性使用**：
- `Depends()` 依赖注入：实现 Layer 4 → Layer 1 的 ports/adapters 注入
- `BackgroundTasks` / `Lifespan`：APScheduler 嵌入
- `StreamingResponse` + SSE：对话式分析流式响应

**替代方案**：
- Django / Flask：同步框架，与异步 LLM 调用不匹配
- Litestar：年轻框架，生态不如 FastAPI
- Starlette：FastAPI 底层，过于底层不便用

---

#### 2.1.3 SQLAlchemy 2.0+ AsyncSession

**选型理由**：
- user preference 已锁定
- 2.0 是大版本重构，type hints 一流
- AsyncSession 支持完整异步事务
- pgvector 扩展支持

**关键特性**：
- `mapped_column`：现代化的字段声明
- `relationship` with `lazy="selectin"`：避免 N+1 查询
- `async with session.begin()`：自动事务管理

**搭配的 DB 驱动**：**asyncpg 0.30+**

asyncpg 选型理由：
- 比 psycopg3 异步性能快 30-50%
- FastAPI 生态首选
- 原生支持 PostgreSQL 高级特性

**替代方案**：
- psycopg3：性能稍弱，但更成熟稳定
- Tortoise ORM / Piccolo：年轻 ORM，生态不如 SQLAlchemy

---

#### 2.1.4 Pydantic v2 (2.9+)

**选型理由**：
- FastAPI 内置依赖
- v2 性能比 v1 快 5-50x（Rust 内核）
- 与 LangGraph State 完美兼容
- 与 LLM Function Calling Schema 天然契合

**关键用法**：
- API request/response schemas
- Domain entity validation
- LLM tool call schemas
- Configuration management（pydantic-settings）

---

### 2.2 数据存储

#### 2.2.1 PostgreSQL 16+

**选型理由**：
- 与 Python + SQLAlchemy 生态最匹配
- 自带 JSONB 字段（用户画像存储）
- 自带向量扩展 pgvector（向量存储）
- 自带全文检索（中文需配 zhparser，但 MVP 不必）
- 时间序列查询性能强（月报场景）
- LangGraph PostgresSaver 官方支持

**关键扩展**：
- `pgvector` 0.7+：向量相似度搜索（HNSW 索引）
- `pg_trgm`：模糊文本匹配（去重场景的商家名称匹配，V1.5 启用）

**版本要求 16+**：HNSW 索引在 pgvector 0.5+ 引入，PostgreSQL 16 性能优化显著。

**替代方案**：
- MySQL：JSONB 支持弱、向量扩展生态差
- SQLite：单文件简单，但不支持并发，自用都够呛
- MongoDB：文档库，但财务场景需要强事务（ACID），不适合

---

#### 2.2.2 Redis 7+

**选型理由**：
- LLM 响应缓存（同义请求复用结果）
- 行情数据多级缓存（PRD 5.2 节明确要求）
- 速率限制器实现
- LangGraph 短期记忆备选（虽然主要用 PostgresSaver）

**关键用法**：
- `aioredis` 异步客户端
- TTL 自动过期（行情数据按更新频率分桶）
- `INCR` 原子计数（速率限制）

**替代方案**：
- Memcached：功能更弱
- 纯内存缓存（lru_cache）：进程内，跨实例不共享

---

### 2.3 任务调度

#### 2.3.1 APScheduler 3.10+

**选型理由**：
- 轻量级，单进程嵌入 FastAPI 即可
- 支持 cron 表达式（用户可配置时间）
- 月度报告、每日预算结算等周期任务的标准选择
- PRD 4.2.4 节明确提到

**关键用法**：
- `AsyncIOScheduler`：异步调度器
- `CronTrigger`：cron 表达式触发
- `JobStore`：将任务持久化到 PostgreSQL

**替代方案**：
- **Celery + Celery Beat**：太重，需要单独 worker 进程，自用阶段杀鸡用牛刀。商用化时可平滑迁移。
- **Temporal**：企业级工作流引擎，过度设计
- **Cron + 独立脚本**：缺乏可观测性，难以管理

**未来升级路径**：当用户数 > 100 时，可平滑迁移到 Celery + Redis broker。MVP 阶段无需考虑。

---

### 2.4 测试与代码质量

#### 2.4.1 pytest + pytest-asyncio + pytest-cov

**选型理由**：业界事实标准，FastAPI 官方推荐。

**关键插件**：
- `pytest-asyncio`：async 测试支持
- `pytest-cov`：覆盖率统计
- `pytest-mock`：mocking
- `httpx.AsyncClient`：API 集成测试
- `factory_boy`：测试数据工厂

**测试金字塔**：
```
        E2E (10%)
      ───────────────
      Integration (30%)
   ────────────────────
   Unit Tests (60%)
─────────────────────────
```

- **Unit Tests**：仅 `domain/` 层，毫秒级
- **Integration Tests**：`adapters/` 层 + 真实 PostgreSQL（testcontainers）
- **E2E Tests**：完整 API 流程，少量关键场景

---

#### 2.4.2 Ruff 0.7+

**选型理由**：
- Rust 实现，比 flake8 快 100x
- 集成 isort、bugbear、flake8 等数十个规则集
- 2024-2026 年 Python 圈最热门工具
- 与 mypy 互补（Ruff 静态规则 + mypy 类型检查）

**配置示例**（`pyproject.toml`）：
```toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = [
    "E", "F", "W",   # pycodestyle, pyflakes
    "I",             # isort
    "B",             # flake8-bugbear
    "UP",            # pyupgrade
    "RUF",           # Ruff-specific
    "ASYNC",         # async checks
    "S",             # bandit (security)
]
```

---

#### 2.4.3 mypy 1.13+

**选型理由**：
- 静态类型检查
- 配合 user preference "Mandatory use of Type Hints"
- 业界事实标准

**关键配置**：
```toml
[tool.mypy]
python_version = "3.11"
strict = true
plugins = ["pydantic.mypy"]
```

`strict = true` 启用所有严格检查，强制工程纪律。

---

### 2.5 包管理

#### 2.5.1 uv 0.5+

**选型理由**：
- 2024 年 Astral 公司（Ruff 同公司）出品
- Rust 实现，**比 pip 快 10-100 倍**
- 兼容 PEP 621 `pyproject.toml`
- 兼容 pip 工作流（`uv pip install ...`）
- 同时管理 Python 解释器、venv、依赖

**简单使用**：
```bash
# 创建项目
uv init

# 添加依赖
uv add fastapi sqlalchemy[asyncio] anthropic

# 添加开发依赖
uv add --dev pytest mypy ruff

# 同步依赖
uv sync

# 运行
uv run uvicorn src.presentation.main:app
```

**简历价值**：使用前沿工具体现技术敏感度。

**替代方案**：
- **Poetry**：成熟主流，但慢且不再活跃维护
- **pip + requirements.txt**：传统，缺乏 lock 机制
- **rye / pdm**：均不如 uv 主流

---

### 2.6 日志与可观测性

#### 2.6.1 structlog 24+

**选型理由**：
- 结构化日志（输出 JSON）
- 上下文绑定（family_id、user_id、trace_id 自动注入每条日志）
- 与可观测性平台天然集成
- 比标准 `logging` 模块现代化

**示例**：
```python
import structlog

logger = structlog.get_logger()

# 上下文绑定
log = logger.bind(
    family_id="fam_xxx",
    user_id="user_yyy",
    trace_id="trace_zzz",
)

log.info("transaction.created", amount=400, category="服饰")
# 输出: {"event": "transaction.created", "family_id": "fam_xxx",
#        "user_id": "user_yyy", "trace_id": "trace_zzz",
#        "amount": 400, "category": "服饰", "timestamp": "..."}
```

---

#### 2.6.2 Sentry SDK

**选型理由**：
- 个人项目免费额度足够（5K errors/month）
- Python SDK 一行接入
- 自动捕获未处理异常
- 业界事实标准

**接入示例**：
```python
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

sentry_sdk.init(
    dsn="https://...",
    integrations=[FastApiIntegration()],
    traces_sample_rate=0.1,
    environment="production",
)
```

---


## 3. 前端技术栈

### 3.1 核心框架

#### 3.1.1 Next.js 15+ (App Router)

**选型理由**：
- React 18+ 业界事实标准 Meta-framework
- App Router 是 13+ 官方推荐架构（Pages Router 已是 legacy）
- React Server Components 原生支持
- 流式渲染原生支持（对 P0-5b SSE 场景关键）
- 自带文件路由、API routes、middleware

**版本要求 15+**：Next.js 15 稳定了 React Server Actions、Turbopack（更快编译）、改进了缓存策略。

**渲染策略：混合务实（决策 2.3.1）**：
- 数据展示页（图表、报告）→ Server Component（零 client JS）
- 交互场景（记账输入、对话）→ Client Component
- shadcn/ui 大部分组件天然是 Client Component

**替代方案**：
- Vite + React Router：简单但缺少 Next.js 的 SSR / RSC
- Remix：好框架但生态不如 Next.js
- Astro：偏内容型站点，不适合应用

---

#### 3.1.2 TypeScript 5+

**选型理由**：
- React 项目业界事实标准
- 与 Pydantic schema 通过 OpenAPI 共享类型定义
- IDE 支持极佳

**关键配置**：
```json
{
  "compilerOptions": {
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "moduleResolution": "bundler",
    "module": "esnext"
  }
}
```

---

#### 3.1.3 Tailwind CSS 3.4+

**选型理由**：
- user preference 已锁定
- shadcn/ui 一等公民
- 响应式设计天然支持（决策 2.3.2 移动端策略基础）
- 与 dark mode 完美配合（决策 2.3.3）

**关键配置**：
- `darkMode: "class"`：配合 next-themes
- 自定义 design tokens 在 `globals.css` 中通过 CSS 变量定义

---

### 3.2 UI 与交互

#### 3.2.1 shadcn/ui

**选型理由**：
- **不是传统组件库**——组件代码进入仓库，完全可控
- 基于 Radix UI（可访问性原语）+ Tailwind
- 设计审美一流，2024-2026 年最热门
- PRD 6.1 节已提到

**关键组件**：
- Form + Input + Select：表单
- Dialog + Popover：弹窗
- Toast：通知
- Chart（包装 Recharts）：图表
- Calendar + DatePicker：日期选择

---

#### 3.2.2 lucide-react

**选型理由**：
- shadcn/ui 官方搭档
- 1000+ 图标，全部 tree-shakeable
- 设计统一

---

#### 3.2.3 Framer Motion 11+

**选型理由**：
- React 动画事实标准
- PRD 4.3.3 节里程碑动画必需
- 声明式 API，与 React 风格一致

**关键用法**：
- 进度条动画
- 里程碑庆祝动画（25% / 50% / 75% / 100%）
- 页面切换动画

---

### 3.3 状态管理

#### 3.3.1 Zustand 5+

**选型理由**：
- 比 Redux 简单 10 倍，比 Context 强大 10 倍
- 异步友好
- 200 字节核心库
- 2024-2026 年 React 项目首选

**用途**：UI 状态（弹窗状态、当前 tab、表单临时数据等）

**示例**：
```typescript
import { create } from 'zustand';

interface ChatStore {
  isOpen: boolean;
  messages: Message[];
  open: () => void;
  addMessage: (msg: Message) => void;
}

export const useChatStore = create<ChatStore>((set) => ({
  isOpen: false,
  messages: [],
  open: () => set({ isOpen: true }),
  addMessage: (msg) => set((state) => ({
    messages: [...state.messages, msg],
  })),
}));
```

---

#### 3.3.2 TanStack Query 5+ (React Query)

**选型理由**：
- 服务端状态管理事实标准
- 缓存、重试、轮询、无效化全自动
- 与 Zustand 配合：Zustand 管 UI 状态，TanStack Query 管 API 状态

**用途**：所有从后端 API 获取的数据

**示例**：
```typescript
import { useQuery } from '@tanstack/react-query';

export function useTransactions(month: string) {
  return useQuery({
    queryKey: ['transactions', month],
    queryFn: () => fetch(`/api/transactions?month=${month}`).then(r => r.json()),
    staleTime: 5 * 60 * 1000,  // 5 分钟内不重新请求
  });
}
```

---

### 3.4 表单与校验

#### 3.4.1 React Hook Form + Zod

**选型理由**：
- React Hook Form：性能最好的 React 表单库（不每次输入都重渲染）
- Zod：TypeScript-first schema 校验，可与后端 Pydantic 共享类型
- shadcn/ui 官方搭档

**示例**：
```typescript
import { z } from 'zod';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';

const TransactionSchema = z.object({
  amount: z.number().positive(),
  category: z.string().min(1),
  date: z.string().datetime(),
});

const form = useForm<z.infer<typeof TransactionSchema>>({
  resolver: zodResolver(TransactionSchema),
});
```

---

### 3.5 数据可视化

#### 3.5.1 Recharts 2.13+

**选型理由**：
- 基于 D3 但提供 React 组件抽象
- 4 个核心图表（折线、柱状、饼图、进度条）全覆盖
- shadcn/ui 有 Chart 组件官方包装
- 中等复杂度（适合记账场景）

**替代方案**：
- Chart.js：偏 imperative，与 React 风格不合
- Visx：自由度高但工作量大
- ECharts：功能全但 bundle 大，过度配置

---

### 3.6 移动端策略

#### 3.6.1 响应式 Web + PWA

**决策 2.3.2**：A + C 组合

**响应式 Web 实现**：
- Tailwind 响应式断点（`sm:` `md:` `lg:`）
- 移动优先（mobile-first）布局

**PWA 实现**：
- `next-pwa` 插件
- `manifest.json`：可安装到桌面
- Service Worker：基础离线缓存

**简历价值**：
> "采用响应式 Web + PWA 双模式，覆盖 PC 与移动场景。PWA 实现可安装到桌面、离线缓存。"

---

### 3.7 主题

#### 3.7.1 next-themes

**决策 2.3.3**：B 浅色 + 深色 + 系统跟随

**实现**：零成本（next-themes + Tailwind 一行配置）

---

### 3.8 包管理与构建

#### 3.8.1 pnpm 9+

**选型理由**：
- 比 npm 快 2-3 倍
- 磁盘占用少 70%（content-addressable storage）
- 2024-2026 年业界推荐

**替代方案**：
- npm：慢、磁盘占用大
- yarn：更新慢、不再主流
- bun：年轻，生态有兼容性问题

---

## 4. Agent 与 LLM 编排

### 4.1 编排框架

#### 4.1.1 LangGraph 0.2.x

**选型理由**：
- PRD 6.1 节锁定
- 图状态机模型适合 Agent 协作（Supervisor + 专员模式）
- 官方支持 PostgresSaver（短期记忆）
- 与 LangChain 生态深度集成
- 业界 2024-2026 年事实标准

**关键特性使用**：
- `StateGraph`：状态图定义
- `add_node` / `add_edge`：节点与转移
- `add_conditional_edges`：意图路由
- `interrupt_before`：Human-in-the-Loop
- `PostgresSaver`：短期记忆持久化

**版本固定 0.2.x**：0.3 尚未稳定，0.2.x 是当前生产级版本。

**替代方案**：
- **CrewAI**：偏 role-playing，工业级生产应用弱
- **AutoGen**：偏对话式，不适合结构化任务
- **裸 LangChain**：缺少状态机抽象，需自己手搓
- **LlamaIndex**：偏 RAG 不偏 Agent

---

#### 4.1.2 LangChain 0.3+

**选型理由**：
- LangGraph 的依赖
- 仅使用其 message types、callback 系统、provider integrations
- **不使用**其 LLM 包装层（如 `langchain_anthropic`）——直接用官方 SDK 配合自己的 Adapter，更干净可控

---

### 4.2 LLM Provider 选型（多 Provider 路由）

**决策 1.3.2 锁定**：基于任务复杂度的多 Provider 路由策略。

#### 4.2.1 Claude Sonnet 4.5（主力）

**用途**：
- VLM 截图识别（P0-2）
- NL2SQL SQL 生成（P0-13 子能力）
- 月度报告长文生成（P0-5a）
- 对话式分析（P0-5b）

**为什么选**：
- Function Calling 一流
- 中文能力强
- 视觉能力强（VLM 同 SDK）
- Anthropic 是 Agent 领域旗手，简历价值高

**SDK**：`anthropic` 官方 SDK

**成本**：$3 / 1M input tokens, $15 / 1M output tokens

---

#### 4.2.2 DeepSeek V3（高频低成本）

**用途**：
- 意图分类（决策 3.3.3 第二层兜底）
- 文字记账字段抽取（高频）
- 简单分类任务

**为什么选**：
- 中文能力极强（母语级）
- 成本极低（约为 Claude 的 1/20）
- API 完全兼容 OpenAI 协议

**SDK**：`openai` 官方 SDK（兼容协议）

**成本**：约 ¥1 / 1M input tokens, ¥4 / 1M output tokens

---

### 4.3 VLM（视觉模型）

#### 4.3.1 Claude Sonnet 4.5（vision）

**选型理由**：
- 与 LLM 主力统一（同 SDK，工程简单）
- 中文截图识别质量极高
- 单张成本约 ¥0.05-0.10，符合 PRD 5.2 节预算

**用法**：传入 base64 图片或 URL，返回结构化 JSON。

---

### 4.4 Embedding

#### 4.4.1 阿里通义 text-embedding-v4

**决策 1.3.4 锁定**。

**选型理由**：
- 中文场景质量一流
- 成本极低（处理 100K 个交易描述约 ¥1）
- 维度可调（256/512/1024/1536/2048），项目用 1024
- 通过阿里云 API 调用，不需自部署

**SDK**：`dashscope` 官方 SDK

**用途**：
- 智能分类去重（embedding 相似度 > 0.85 触发去重提示）
- V1.5 研报 RAG

---

### 4.5 向量存储

#### 4.5.1 pgvector 0.7+ (HNSW)

**决策 1.3.1 锁定**。

**选型理由**：
- 与 PostgreSQL 同库，零额外组件
- HNSW 索引在 100K 向量级别性能足够
- 事务一致性天然保证（与业务表同事务）

**关键索引配置**：
```sql
CREATE INDEX ON embeddings
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
```

**未来升级路径**：当向量数 > 1M 或查询延迟成为瓶颈时，通过 VectorStore Provider Pattern 平滑切换到 Qdrant，业务代码零修改。

---

### 4.6 可观测性

#### 4.6.1 Langfuse（自部署 Docker）

**决策 1.3.5 锁定**。

**选型理由**：
- 完全免费（自部署 Docker）
- 数据完全在自己手里（家庭财务数据高敏感）
- 功能完整：trace、metrics、prompt 管理、评估
- 开源加分

**自部署方式**：
```yaml
# docker-compose.yml 片段
langfuse:
  image: langfuse/langfuse:latest
  environment:
    - DATABASE_URL=postgresql://...
    - NEXTAUTH_SECRET=...
  ports:
    - "3001:3000"
```

**接入方式**：通过 `langfuse` Python SDK 的 `@observe` decorator + LangChain Callback。

---

#### 4.6.2 三层可观测性体系

| 层 | 工具 | 用途 |
|---|---|---|
| Agent trace | Langfuse | LLM 调用链路、token、成本、评估 |
| 应用日志 | structlog | 结构化业务日志 |
| 错误监控 | Sentry | 未捕获异常、性能问题 |

---

## 5. 架构原则

### 5.1 Hexagonal Architecture（六边形架构）

**决策 1.3.6 锁定**。详见 [ARCHITECTURE.md](./ARCHITECTURE.md)。

5 个核心组件通过 Provider Pattern 实现可插拔：

| Port（在 domain 层声明） | Adapters（在 infrastructure 实现） |
|---|---|
| `LLMProvider` | AnthropicAdapter, DeepSeekAdapter |
| `VLMProvider` | AnthropicVLMAdapter |
| `EmbeddingProvider` | QwenEmbeddingAdapter |
| `VectorStore` | PgvectorAdapter |
| `ObservabilityProvider` | LangfuseAdapter |

**简历可讲性**：
> "采用六边形架构（Hexagonal Architecture）实现核心能力的提供商解耦——LLM、VLM、Embedding、向量库、可观测性 5 个关键组件均通过 Protocol 抽象 + Adapter 模式实现可插拔。新增 provider 仅需实现 ~150 行 adapter 代码，零业务侵入。"

---

### 5.2 Local-First, Cloud-Ready

**决策 1.3.7 锁定**。详见 PRD 6.2.4 节。

| 阶段 | 部署方式 | 月成本 |
|---|---|---|
| Phase A | 家用 PC + Docker Compose | ¥0 |
| Phase B | 单台云服务器 | ¥30-100 |
| Phase C | 完整云架构 | 按规模 |

---

## 6. 月度成本估算

### 6.1 LLM API 成本（4 人家庭）

基于 PRD 中预期使用频率（每人日均 5 次记账 + 每周 1 次对话查询）。

| 任务 | LLM | 月调用量 | 月成本 |
|---|---|---|---|
| 意图分类 | DeepSeek V3 | ~600 | < ¥3 |
| 文字记账抽取 | DeepSeek V3 | ~600 | < ¥5 |
| VLM 截图识别 | Claude Sonnet 4.5 | ~300 | ¥10-20 |
| NL2SQL 生成 | Claude Sonnet 4.5 | ~50 | ¥5-10 |
| 月报生成 | Claude Sonnet 4.5 | ~20 | ¥5-10 |
| 对话式分析 | Claude Sonnet 4.5 | ~100 | ¥10-20 |
| **小计** | | | **¥40-70** |

### 6.2 其他外部服务

| 服务 | 计费 | 月成本 |
|---|---|---|
| 阿里通义 Embedding | 按 token | < ¥5 |
| Sentry | 免费版 | ¥0 |
| Langfuse | 自部署 | ¥0 |
| **小计** | | **< ¥5** |

### 6.3 基础设施（Phase A · 本地部署）

| 项 | 月成本 |
|---|---|
| 域名 | ¥0（Phase A 不买） |
| 服务器 | ¥0（家用 PC） |

### 6.4 合计

**Phase A（自用）月度成本**：**¥45-75**

PRD 5.2 节预算：< ¥200（含服务器 ¥100，但 Phase A 不需要）。**实际成本远低于预算**。

---

## 7. 完整依赖清单

### 7.1 后端 `pyproject.toml` 草案

```toml
[project]
name = "family-finance-agent-backend"
version = "0.1.0"
description = "Backend for family finance agent system"
requires-python = ">=3.11"

dependencies = [
    # Web framework
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.32.0",
    "python-multipart>=0.0.12",  # multipart/form-data for file upload

    # Database
    "sqlalchemy[asyncio]>=2.0.36",
    "asyncpg>=0.30.0",
    "alembic>=1.14.0",
    "pgvector>=0.3.0",  # Python client for pgvector

    # Validation & settings
    "pydantic>=2.9.0",
    "pydantic-settings>=2.6.0",

    # Cache
    "redis[hiredis]>=5.2.0",

    # Scheduler
    "apscheduler>=3.10.0",

    # Auth
    "passlib[bcrypt]>=1.7.4",
    "python-jose[cryptography]>=3.3.0",  # JWT

    # LLM SDKs (Provider Pattern adapters)
    "anthropic>=0.40.0",
    "openai>=1.55.0",  # used for DeepSeek (OpenAI-compatible)
    "dashscope>=1.20.0",  # 阿里通义

    # Agent orchestration
    "langgraph>=0.2.50",
    "langchain-core>=0.3.0",
    "langfuse>=2.50.0",

    # SQL safety
    "sqlglot>=25.0.0",

    # Observability
    "structlog>=24.4.0",
    "sentry-sdk[fastapi]>=2.18.0",

    # HTTP client
    "httpx>=0.27.0",

    # SSE streaming
    "sse-starlette>=2.1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "pytest-cov>=6.0.0",
    "pytest-mock>=3.14.0",
    "factory-boy>=3.3.0",
    "testcontainers[postgres]>=4.8.0",

    "ruff>=0.7.0",
    "mypy>=1.13.0",
    "types-passlib",
    "types-python-jose",
]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP", "RUF", "ASYNC", "S"]
ignore = ["S101"]  # allow assert in tests

[tool.mypy]
python_version = "3.11"
strict = true
plugins = ["pydantic.mypy"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

---

### 7.2 前端 `package.json` 草案

```json
{
  "name": "family-finance-agent-frontend",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev --turbo",
    "build": "next build",
    "start": "next start",
    "lint": "next lint",
    "type-check": "tsc --noEmit"
  },
  "dependencies": {
    "next": "^15.0.0",
    "react": "^18.3.0",
    "react-dom": "^18.3.0",

    "tailwindcss": "^3.4.0",
    "tailwindcss-animate": "^1.0.7",
    "clsx": "^2.1.0",
    "tailwind-merge": "^2.5.0",

    "@radix-ui/react-dialog": "^1.1.0",
    "@radix-ui/react-popover": "^1.1.0",
    "@radix-ui/react-select": "^2.1.0",
    "@radix-ui/react-toast": "^1.2.0",
    "lucide-react": "^0.460.0",

    "zustand": "^5.0.0",
    "@tanstack/react-query": "^5.60.0",
    "@tanstack/react-query-devtools": "^5.60.0",

    "react-hook-form": "^7.53.0",
    "@hookform/resolvers": "^3.9.0",
    "zod": "^3.23.0",

    "recharts": "^2.13.0",
    "framer-motion": "^11.11.0",

    "next-themes": "^0.4.0",
    "next-pwa": "^5.6.0"
  },
  "devDependencies": {
    "typescript": "^5.6.0",
    "@types/node": "^22.9.0",
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0",

    "eslint": "^9.14.0",
    "eslint-config-next": "^15.0.0",
    "prettier": "^3.3.0",
    "prettier-plugin-tailwindcss": "^0.6.0"
  },
  "packageManager": "pnpm@9.12.0"
}
```

---

## 8. 决策日志

| # | 决策 | 选型 | 理由 |
|---|---|---|---|
| TS-001 | 后端语言 | Python 3.11+ | user preference + Agent 生态 |
| TS-002 | 后端框架 | FastAPI 0.115+ | user preference + 异步原生 |
| TS-003 | 关系数据库 | PostgreSQL 16+ | JSONB + pgvector + 事务一致 |
| TS-004 | 缓存 | Redis 7+ | 业界标准 |
| TS-005 | 任务调度 | APScheduler | 轻量级，单进程嵌入 |
| TS-006 | Python 包管理 | uv | 速度极快 + 现代化 |
| TS-007 | Lint | Ruff | 速度极快 |
| TS-008 | 类型检查 | mypy | 业界标准 |
| TS-009 | 日志 | structlog | 结构化 + 上下文绑定 |
| TS-010 | 错误监控 | Sentry | 免费 + 业界标准 |
| TS-011 | Agent 编排 | LangGraph | 业界事实标准 |
| TS-012 | LLM 主力 | Claude Sonnet 4.5 | Function Calling 一流 + Anthropic 旗手 |
| TS-013 | LLM 备选 | DeepSeek V3 | 中文 + 极低成本 |
| TS-014 | VLM | Claude Sonnet 4.5 | 与 LLM 统一 |
| TS-015 | Embedding | 阿里通义 v4 | 中文质量一流 + 成本极低 |
| TS-016 | 向量存储 | pgvector | 与 PG 同库 + 简化架构 |
| TS-017 | Agent 可观测性 | Langfuse 自部署 | 隐私 + 免费 + 功能完整 |
| TS-018 | 前端框架 | Next.js 15+ | App Router + RSC + SSE |
| TS-019 | UI 库 | shadcn/ui | 可控代码 + Tailwind 集成 |
| TS-020 | UI 状态 | Zustand 5 | 轻量级 |
| TS-021 | 服务端状态 | TanStack Query 5 | 业界标准 |
| TS-022 | 表单 | React Hook Form + Zod | 性能 + Type 安全 |
| TS-023 | 图表 | Recharts | shadcn/ui 官方搭档 |
| TS-024 | 动画 | Framer Motion | React 动画事实标准 |
| TS-025 | 前端包管理 | pnpm | 速度 + 磁盘高效 |
| TS-026 | 移动端策略 | 响应式 + PWA | 务实组合 |
| TS-027 | 主题 | next-themes | 浅色 + 深色 + 跟随 |

---

**文档结束**

