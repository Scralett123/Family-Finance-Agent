# CLAUDE.md — Family Finance Agent

> 项目级常识手册。每次启动自动加载,只写"长期不变的红线"。
> 当前 Sprint 进度见 `PROGRESS.md`,详细规范见 `docs/`。

## 1. 项目身份

家庭财务 AI Agent · DDD 四层 + LangGraph 多 Agent 编排 + 多模态记账。
后端 Python/FastAPI,前端 Next.js 15。求职作品集项目。

## 2. 设计文档(动手前必读对应章节)

| 文档 | 何时读 |
|---|---|
| `docs/SPRINT_PLAN.md` | 每个 Task 实现前 |
| `docs/ARCHITECTURE.md` | 新建 src/ 文件前 |
| `docs/DATA_MODEL.md` | 写 ORM/migration 前 |
| `docs/API_SPEC.md` | 写 FastAPI 路由前 |
| `docs/SPIKE_PLAN.md` | 实现 AI 功能前 |
| `docs/TECH_STACK.md` / `docs/PRD.md` | 选型疑问 / 理解需求 |

## 3. 技术栈红线

**后端**: Python 3.11+ · FastAPI 0.115+ · SQLAlchemy 2.0 **AsyncSession**(禁用 1.x 同步) · asyncpg · Pydantic v2(`ConfigDict` 而非 `class Config`) · LangGraph 0.2.x(`AsyncPostgresSaver`)

**前端**: Next.js 15 **App Router** · TypeScript strict · Tailwind + shadcn/ui · TanStack Query (server state) · Zustand (仅 UI state) · React Hook Form + Zod

## 4. 架构红线

### 4.1 依赖方向(违反 = 必须返工)

```
Presentation → Application → Domain ← Infrastructure
```

- `domain/` **绝对禁止** import `sqlalchemy` / `anthropic` / `langchain` / 任何 IO 库
- `domain/` 只能 import: stdlib + Pydantic + 同层 domain
- `infrastructure/` 实现 `domain/ports/` Protocol,不写业务规则
- `presentation/` 只调用 use cases,不直接访问 DB/LLM

### 4.2 五个 Hexagonal Ports

所有外部依赖通过 `domain/ports/` 的 Protocol 接入:
`LLMProvider` / `VLMProvider` / `EmbeddingProvider` / `VectorStore` / `ObservabilityProvider`

新增 LLM 调用: **在 Port 加方法**,不直接在 use case 调 SDK。

### 4.3 多租户隔离(第一道防线)

Repository 所有读取方法**必须**接受 `family_id` 参数并强制 WHERE 过滤,**不暴露**无 `family_id` 的查询。

```python
# ✅ class TransactionRepository(Protocol):
async def list_by_family(self, session, family_id: UUID, ...) -> list[Transaction]: ...

# ❌ 禁止
async def list_all(self, session) -> list[Transaction]: ...
```

实现层同步加 `WHERE family_id = :fid AND deleted_at IS NULL`。

### 4.4 业务规则归属

业务规则放 Domain (`entity.create()` 或 `domain/services/`),Use Case 只做编排。

## 5. 数据约定(违反 = 数据错误)

| 字段 | DB | Python | 禁用 |
|---|---|---|---|
| 金额 | `NUMERIC(15,2)` | `Decimal` | `float` / `int` |
| 时间 | `TIMESTAMPTZ` | timezone-aware `datetime` | naive datetime |
| 主键 | `UUID v7` | `uuid_extensions.uuid7()` | 自增 int |

- 时间写法: `datetime.now(UTC)`,API 传 ISO 8601 含时区
- 软删除: `deleted_at: datetime \| None`,查询过滤在 Repository 层
- 不裸写 SQL,统一 Repository pattern

## 6. 编码规范

- **代码/文件名/注释/docstring/commit 全英文;沟通用中文**
- 每个新 Python 文件首行: `# src/path/to/file.py`
- 类型标注: `X | None` 而非 `Optional[X]`,所有函数签名完整
- 实体构造: `classmethod create()` 内做业务校验
- async/await 全链路,禁用同步 DB 调用
- TypeScript: 禁用 `any`,组件函数式 + 显式返回类型,Hook 文件名 `use-x.ts`

## 7. 工作流

通过 **sprint-driver skill** 驱动逐 Task 开发:
- 触发词: "继续开发" / "开始 Sprint X"
- 进度记录: `PROGRESS.md`(skill 维护,不手动乱改格式)
- skill 负责读文档 → 提计划 → 写代码 → 跑质检
- **用户负责**: 审批阶段 3 计划、review 代码、**手动 commit**(skill 不自动 commit)

Commit 格式: `type(scope): subject` (英文 < 72 字符,type: feat/fix/refactor/test/docs/chore)