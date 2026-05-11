# 系统架构设计文档（Architecture）

> **Document Version**: v0.1
> **Last Updated**: 2026-05-06
> **Document Owner**: 工程负责人
> **Status**: Locked for MVP
> **Related Documents**: [PRD.md](./PRD.md), [TECH_STACK.md](./TECH_STACK.md)

---

## 文档说明

本文档是项目系统架构设计的**单一信息源**。它回答以下问题：

- 代码怎么组织成模块？
- 模块之间怎么交互？
- 业务逻辑放在哪里？
- 一次用户请求怎么穿过系统的各层？
- 哪里允许写业务代码，哪里只能写技术代码？

**这些问题决定了项目的可维护性**。架构错误的项目，3 个月后会变成"屎山"——加任何功能都要在 10 个文件里改代码。

---

## 目录

1. [架构总览](#1-架构总览)
2. [四层架构详解](#2-四层架构详解)
3. [六边形架构与 Provider Pattern](#3-六边形架构与-provider-pattern)
4. [代码目录结构](#4-代码目录结构)
5. [关键流程时序图](#5-关键流程时序图)
6. [LangGraph Agent 设计](#6-langgraph-agent-设计)
7. [数据流与状态管理](#7-数据流与状态管理)
8. [错误处理与降级策略](#8-错误处理与降级策略)
9. [部署架构](#9-部署架构)
10. [关键设计决策汇总](#10-关键设计决策汇总)

---

## 1. 架构总览

### 1.1 核心架构理念

系统遵循 **DDD 四层架构 + Hexagonal Architecture** 的混合范式：

```
┌────────────────────────────────────────────────────┐
│ Layer 1 · Presentation                             │
│   职责：HTTP/WS 边界，将外部世界翻译为内部用例调用      │
└────────────────────────────────────────────────────┘
                       ↓
┌────────────────────────────────────────────────────┐
│ Layer 2 · Application                              │
│   职责：用例编排、Agent 协作、Workflow                │
└────────────────────────────────────────────────────┘
                       ↓
┌────────────────────────────────────────────────────┐
│ Layer 3 · Domain  ⭐ 系统的灵魂                     │
│   职责：纯业务规则，零外部依赖                         │
│   Ports（六边形接口）声明在此层                       │
└────────────────────────────────────────────────────┘
                       ↑
┌────────────────────────────────────────────────────┐
│ Layer 4 · Infrastructure                           │
│   职责：实现 Domain 层的 ports，技术细节屏蔽于此       │
└────────────────────────────────────────────────────┘
                       ↓
┌────────────────────────────────────────────────────┐
│ External: PostgreSQL · Redis · Anthropic · ...     │
└────────────────────────────────────────────────────┘
```

### 1.2 三个核心理念

#### 理念 1：依赖方向严格从外向内

**关键规则**：**外层依赖内层，内层不知道外层存在**。

```
Presentation → Application → Domain ← Infrastructure
                              ↑
                    所有依赖箭头都指向这里
```

**翻译成代码就是**：
- `domain/` 文件**绝对不能** `import` `infrastructure/` / `langchain` / `sqlalchemy`
- `domain/` 只 `import` 标准库 + Pydantic

**为什么这条规则如此重要**：

| 没有这个规则 | 有这个规则 |
|---|---|
| 业务规则和技术细节混在一起 | 业务规则纯粹、可测试 |
| 换 LLM Provider 要改业务代码 | 只改 adapter，业务零修改 |
| 单元测试需要起整个数据库 | domain 测试用 mock，毫秒级 |
| 项目老化后无法重构 | 可独立替换任何外层 |

---

#### 理念 2：Domain 层声明 Ports，Infrastructure 层实现 Adapters

这是六边形架构（Hexagonal Architecture，又称 Ports and Adapters）的核心：

```
              Presentation (HTTP)
                      ↓
      ┌───────────────────────────┐
      │       Application Layer    │
      ├──PORT─┐ DOMAIN  ┌─PORT────┤
      │ LLM   │  CORE   │TxnRepo  │  ← Ports = Protocol（在 domain 层声明）
      │       │         │         │
      ├──PORT─┘         └─PORT────┤
      └───────────────────────────┘
              ↑              ↑
       Adapter (Anthropic)  Adapter (SQL)  ← Adapters（在 infrastructure 实现）
```

详见 [3. 六边形架构与 Provider Pattern](#3-六边形架构与-provider-pattern)。

---

#### 理念 3：Application 层是"协调者"，不是"思考者"

业务规则在 Domain，Application 只负责按顺序调用：

```python
# ❌ 错误示例：业务规则混在 application 层
class RecordTransactionUseCase:
    async def execute(self, raw_input: str):
        # 这是业务规则，不该在这里
        if amount < 0 and category != "退款":
            raise ValueError("负数交易必须是退款")
        ...

# ✅ 正确示例：application 层只编排
class RecordTransactionUseCase:
    async def execute(self, raw_input: str):
        # 1. 调 LLM 抽取
        extracted = await self._llm_provider.extract_transaction(raw_input)

        # 2. 调用 domain 实体（业务规则在 Transaction.create()）
        transaction = Transaction.create(
            amount=extracted.amount,
            category=extracted.category,
            # ...
        )  # ← Transaction.create() 内部校验业务规则

        # 3. 持久化
        await self._txn_repo.save(transaction)

        return transaction
```

---

## 2. 四层架构详解

### 2.1 Layer 1 · Presentation

**职责**：HTTP / WebSocket / SSE 边界。

**包含**：
- FastAPI Routers（API endpoints）
- WebSocket / SSE handlers
- Request / Response Pydantic schemas
- Middleware（认证、CORS、日志）
- 依赖注入配置（dependency injection wiring）

**约束**：
- ❌ 不写业务规则
- ❌ 不直接调数据库或 LLM
- ✅ 仅调用 Application 层的 use cases
- ✅ 处理 HTTP 协议层关心的事（状态码、headers、序列化）

**简化示例**：

```python
# src/presentation/api/v1/transactions.py
from fastapi import APIRouter, Depends, status
from src.application.use_cases.record_transaction import RecordTransactionUseCase

router = APIRouter(prefix="/transactions", tags=["transactions"])

@router.post("/from-text", status_code=status.HTTP_201_CREATED)
async def create_from_text(
    request: CreateTransactionFromTextRequest,
    current_user: User = Depends(get_current_user),
    use_case: RecordTransactionUseCase = Depends(get_record_transaction_use_case),
) -> TransactionResponse:
    transaction = await use_case.execute(
        text=request.text,
        user_id=current_user.id,
        family_id=current_user.family_id,
    )
    return TransactionResponse.from_domain(transaction)
```

---

### 2.2 Layer 2 · Application

**职责**：用例编排、Agent 协作、Workflow。

**包含**：
- Use Cases（一个用例 = 一个用户故事）
- Agent 编排（LangGraph state machines）
- 跨实体的工作流（如"分配储蓄"涉及多个 Goal）

**约束**：
- ❌ 不实现核心业务规则（那是 Domain 的职责）
- ❌ 不直接接触数据库或 LLM API（通过 Domain 的 ports）
- ✅ 编排 Domain 实体 + Repository + Provider 的调用顺序
- ✅ 处理事务边界

**Use Case 命名规范**：动词 + 名词 + UseCase
- `RecordTransactionUseCase`
- `GenerateMonthlyReportUseCase`
- `AllocateSavingsUseCase`
- `ChatWithAnalystUseCase`

---

### 2.3 Layer 3 · Domain ⭐

**职责**：核心业务规则。**这是系统的"心脏"**。

**包含**：
- **Entities（实体）**：有标识的业务对象（Transaction, Account, Goal, Family）
- **Value Objects（值对象）**：无标识的不可变对象（Money, DateRange, AllocationWeight）
- **Domain Services（领域服务）**：跨实体的业务逻辑（AllocationStrategy, BudgetEvaluator）
- **Ports（端口）**：Protocol 接口定义

**约束**：
- ❌ 零外部依赖（无 SQLAlchemy、无 LangChain、无 httpx）
- ❌ 不接触 IO（数据库、文件、网络）
- ✅ 仅 import 标准库 + Pydantic + 自身模块
- ✅ 100% 可单元测试（毫秒级）

**例子：Transaction 实体**

```python
# src/domain/entities/transaction.py
from datetime import datetime
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict
from src.domain.value_objects.money import Money

class Transaction(BaseModel):
    """A financial transaction in the family ledger."""
    model_config = ConfigDict(frozen=True)

    id: UUID
    family_id: UUID
    owner_user_id: UUID
    amount: Money
    category: str
    transaction_time: datetime
    merchant: str | None
    payment_method: str | None
    scope: str  # "personal" | "family"
    is_internal_transfer: bool
    created_at: datetime
    confidence: float

    @classmethod
    def create(
        cls,
        family_id: UUID,
        owner_user_id: UUID,
        amount: Money,
        category: str,
        transaction_time: datetime,
        scope: str = "personal",
        is_internal_transfer: bool = False,
        merchant: str | None = None,
        payment_method: str | None = None,
        confidence: float = 1.0,
    ) -> "Transaction":
        # 业务规则校验
        if amount.value == 0:
            raise ValueError("Transaction amount cannot be zero")
        if scope not in ("personal", "family"):
            raise ValueError(f"Invalid scope: {scope}")
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("Confidence must be between 0 and 1")
        if transaction_time > datetime.now():
            raise ValueError("Transaction time cannot be in the future")

        return cls(
            id=uuid4(),
            family_id=family_id,
            owner_user_id=owner_user_id,
            amount=amount,
            category=category,
            transaction_time=transaction_time,
            merchant=merchant,
            payment_method=payment_method,
            scope=scope,
            is_internal_transfer=is_internal_transfer,
            created_at=datetime.now(),
            confidence=confidence,
        )

    def is_low_confidence(self) -> bool:
        """Returns True if extraction confidence is below threshold."""
        return self.confidence < 0.7
```

注意：
- 没有 `import sqlalchemy` 或 `import anthropic`
- 业务规则（金额非零、scope 合法、日期不能未来）封装在 `create()` 中
- `Money` 是值对象（封装 amount + currency）
- 全部 immutable（`frozen=True`）

---

### 2.4 Layer 4 · Infrastructure

**职责**：实现 Domain 层声明的 Ports，将外部世界封装。

**包含**：
- **Repository Adapters**：实现 `TransactionRepository` 等数据访问接口
- **LLM/VLM/Embedding Adapters**：实现 `LLMProvider` 等 AI 接口
- **External Service Adapters**：邮件、通知、第三方 API
- **Configuration**：Pydantic Settings、环境变量加载
- **Database Connection**：SQLAlchemy engine、Redis client

**约束**：
- ✅ 实现 Domain 声明的 Protocol
- ✅ 处理外部技术细节（事务、重试、限流）
- ❌ 不写业务规则

---

## 3. 六边形架构与 Provider Pattern

### 3.1 5 个 Provider Ports

5 个核心组件通过 Provider Pattern 实现可插拔：

| Port（在 domain 层声明） | Adapters（在 infrastructure 实现） |
|---|---|
| `LLMProvider` | AnthropicAdapter, DeepSeekAdapter |
| `VLMProvider` | AnthropicVLMAdapter |
| `EmbeddingProvider` | QwenEmbeddingAdapter |
| `VectorStore` | PgvectorAdapter |
| `ObservabilityProvider` | LangfuseAdapter |

### 3.2 LLMProvider Port 完整示例

```python
# src/domain/ports/llm_provider.py
from typing import Protocol, AsyncIterator
from pydantic import BaseModel

class LLMMessage(BaseModel):
    role: str  # "system" | "user" | "assistant"
    content: str

class LLMResponse(BaseModel):
    content: str
    tokens_input: int
    tokens_output: int
    cost_cny: float
    model: str

class LLMProvider(Protocol):
    """All LLM providers implement this protocol."""

    @property
    def provider_name(self) -> str: ...

    async def chat(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse: ...

    async def chat_stream(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
    ) -> AsyncIterator[str]: ...

    async def chat_with_tools(
        self,
        messages: list[LLMMessage],
        tools: list[dict],
        model: str | None = None,
    ) -> LLMResponse: ...
```

### 3.3 Adapter 实现示例

```python
# src/infrastructure/adapters/llm/anthropic_adapter.py
from anthropic import AsyncAnthropic
from src.domain.ports.llm_provider import LLMProvider, LLMMessage, LLMResponse

class AnthropicAdapter:
    """Adapter for Anthropic Claude models."""

    PRICING = {
        "claude-sonnet-4-5": {"input": 3.0, "output": 15.0},  # USD per 1M tokens
    }

    def __init__(
        self,
        api_key: str,
        default_model: str = "claude-sonnet-4-5",
        usd_to_cny: float = 7.2,
    ):
        self._client = AsyncAnthropic(api_key=api_key)
        self._default_model = default_model
        self._usd_to_cny = usd_to_cny

    @property
    def provider_name(self) -> str:
        return "anthropic"

    async def chat(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        model_to_use = model or self._default_model

        response = await self._client.messages.create(
            model=model_to_use,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            temperature=temperature,
            max_tokens=max_tokens or 4096,
        )

        cost_cny = self._calculate_cost(
            model_to_use,
            response.usage.input_tokens,
            response.usage.output_tokens,
        )

        return LLMResponse(
            content=response.content[0].text,
            tokens_input=response.usage.input_tokens,
            tokens_output=response.usage.output_tokens,
            cost_cny=cost_cny,
            model=model_to_use,
        )

    def _calculate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        pricing = self.PRICING[model]
        cost_usd = (input_tokens / 1_000_000) * pricing["input"] + \
                   (output_tokens / 1_000_000) * pricing["output"]
        return cost_usd * self._usd_to_cny
```

### 3.4 Provider Registry

```python
# src/infrastructure/adapters/llm/registry.py
from typing import Type
from src.domain.ports.llm_provider import LLMProvider

_PROVIDER_REGISTRY: dict[str, Type[LLMProvider]] = {}

def register_provider(name: str):
    """Decorator to register a provider in the registry."""
    def decorator(cls: Type[LLMProvider]) -> Type[LLMProvider]:
        _PROVIDER_REGISTRY[name] = cls
        return cls
    return decorator

def create_provider(name: str, **config) -> LLMProvider:
    """Factory function to create a provider by name."""
    if name not in _PROVIDER_REGISTRY:
        raise ValueError(
            f"Unknown LLM provider: {name}. "
            f"Available: {list(_PROVIDER_REGISTRY.keys())}"
        )
    return _PROVIDER_REGISTRY[name](**config)


# 使用方式
@register_provider("anthropic")
class AnthropicAdapter:
    ...

@register_provider("deepseek")
class DeepSeekAdapter:
    ...

# 业务层根据配置创建
llm = create_provider("anthropic", api_key=settings.anthropic_api_key)
```

### 3.5 多 LLM 路由策略

基于任务复杂度路由到不同 Provider（PRD 决策 1.3.2）：

```python
# src/application/services/llm_router.py
from enum import Enum
from src.domain.ports.llm_provider import LLMProvider

class TaskComplexity(str, Enum):
    SIMPLE = "simple"    # 意图分类、字段抽取
    COMPLEX = "complex"  # NL2SQL、长文生成、对话

class LLMRouter:
    """Routes LLM tasks to appropriate provider based on complexity."""

    def __init__(
        self,
        complex_provider: LLMProvider,  # Claude Sonnet 4.5
        simple_provider: LLMProvider,   # DeepSeek V3
    ):
        self._complex = complex_provider
        self._simple = simple_provider

    def get_provider(self, complexity: TaskComplexity) -> LLMProvider:
        if complexity == TaskComplexity.COMPLEX:
            return self._complex
        return self._simple
```

---

## 4. 代码目录结构

### 4.1 仓库总体结构（Monorepo）

```
family-finance-agent/
├── README.md
├── docker-compose.yml          # 本地开发环境
├── docs/                       # 项目文档
│   ├── PRD.md
│   ├── TECH_STACK.md
│   ├── ARCHITECTURE.md         # 本文档
│   ├── DECISIONS.md            # 决策日志
│   └── SPRINT_PLAN.md          # （后续添加）
├── backend/                    # Python FastAPI
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/                # 数据库迁移
│   │   └── versions/
│   ├── src/
│   │   ├── domain/             # Layer 3
│   │   ├── application/        # Layer 2
│   │   ├── infrastructure/     # Layer 4
│   │   ├── presentation/       # Layer 1
│   │   └── core/               # 跨层共用
│   └── tests/
└── frontend/                   # Next.js 15
    ├── package.json
    ├── next.config.js
    ├── src/
    │   ├── app/                # Next.js App Router
    │   ├── components/         # React 组件
    │   ├── lib/                # 工具函数
    │   ├── hooks/              # Custom hooks
    │   └── stores/             # Zustand stores
    └── public/
```

### 4.2 Backend 详细目录

```
backend/src/
├── domain/                          # Layer 3 ⭐
│   ├── entities/
│   │   ├── transaction.py
│   │   ├── account.py
│   │   ├── goal.py
│   │   ├── budget.py
│   │   ├── family.py
│   │   ├── user.py
│   │   └── user_profile.py          # 预留 V1.5
│   ├── value_objects/
│   │   ├── money.py
│   │   ├── date_range.py
│   │   └── allocation_weight.py
│   ├── services/                    # 跨实体业务规则
│   │   ├── allocation_strategy.py
│   │   ├── budget_evaluator.py
│   │   ├── emergency_fund_evaluator.py
│   │   ├── anomaly_detector.py
│   │   └── deduplication_service.py
│   └── ports/                       # ⭐ Hexagonal Ports
│       ├── llm_provider.py
│       ├── vlm_provider.py
│       ├── embedding_provider.py
│       ├── vector_store.py
│       ├── observability_provider.py
│       ├── notification_provider.py
│       └── repositories/
│           ├── transaction_repository.py
│           ├── goal_repository.py
│           ├── account_repository.py
│           ├── user_repository.py
│           └── family_repository.py
│
├── application/                     # Layer 2
│   ├── use_cases/
│   │   ├── record_transaction.py    # P0-1, P0-2
│   │   ├── deduplicate_transaction.py  # P0-12
│   │   ├── generate_monthly_report.py  # P0-5a
│   │   ├── chat_with_analyst.py     # P0-5b
│   │   ├── allocate_savings.py      # P0-7
│   │   ├── create_goal.py
│   │   ├── update_goal_progress.py
│   │   └── manage_family.py
│   ├── agents/                      # LangGraph orchestration
│   │   ├── supervisor.py
│   │   ├── bookkeeper_agent.py
│   │   ├── analyst_agent.py
│   │   ├── planner_agent.py
│   │   ├── intent_router.py         # 决策 3.3.3
│   │   ├── state.py                 # GlobalState 定义
│   │   └── tools/
│   │       ├── transaction_tools.py
│   │       ├── nl2sql_tool.py       # 决策 3.3.4
│   │       ├── chart_tool.py
│   │       └── notification_tools.py
│   └── services/
│       ├── llm_router.py            # 多 LLM 路由
│       └── sql_safety_validator.py  # NL2SQL 安全校验
│
├── infrastructure/                  # Layer 4
│   ├── adapters/                    # ⭐ Hexagonal Adapters
│   │   ├── llm/
│   │   │   ├── anthropic_adapter.py
│   │   │   ├── deepseek_adapter.py
│   │   │   └── registry.py
│   │   ├── vlm/
│   │   │   └── anthropic_vlm_adapter.py
│   │   ├── embedding/
│   │   │   └── qwen_embedding_adapter.py
│   │   ├── vector_store/
│   │   │   └── pgvector_adapter.py
│   │   ├── observability/
│   │   │   ├── langfuse_adapter.py
│   │   │   └── sentry_adapter.py
│   │   ├── notification/
│   │   │   ├── email_adapter.py
│   │   │   └── inapp_adapter.py
│   │   └── persistence/
│   │       ├── models.py            # SQLAlchemy ORM models
│   │       ├── transaction_repository.py
│   │       ├── goal_repository.py
│   │       ├── account_repository.py
│   │       ├── user_repository.py
│   │       └── family_repository.py
│   ├── database.py                  # AsyncEngine, sessionmaker
│   ├── cache.py                     # Redis client
│   ├── scheduler.py                 # APScheduler setup
│   └── config.py                    # Settings (pydantic-settings)
│
├── presentation/                    # Layer 1
│   ├── api/
│   │   ├── v1/
│   │   │   ├── auth.py
│   │   │   ├── transactions.py
│   │   │   ├── goals.py
│   │   │   ├── reports.py
│   │   │   ├── chat.py              # SSE streaming
│   │   │   ├── budgets.py
│   │   │   └── families.py
│   │   └── deps.py                  # Dependency injection
│   ├── schemas/                     # Pydantic request/response
│   │   ├── transaction_schemas.py
│   │   ├── goal_schemas.py
│   │   ├── report_schemas.py
│   │   └── chat_schemas.py
│   ├── middleware/
│   │   ├── auth_middleware.py
│   │   ├── logging_middleware.py
│   │   └── error_middleware.py
│   └── main.py                      # FastAPI app entrypoint
│
└── core/                            # 跨层共用
    ├── logging.py                   # structlog config
    ├── exceptions.py                # 自定义异常
    └── types.py                     # 共用 type aliases
```

### 4.3 Frontend 详细目录

```
frontend/src/
├── app/                             # Next.js App Router
│   ├── (auth)/                      # Route group
│   │   ├── login/
│   │   │   └── page.tsx
│   │   └── register/
│   │       └── page.tsx
│   ├── (dashboard)/
│   │   ├── layout.tsx
│   │   ├── page.tsx                 # 首页（4 核心图表）
│   │   ├── transactions/
│   │   │   └── page.tsx
│   │   ├── goals/
│   │   │   └── page.tsx
│   │   ├── reports/
│   │   │   ├── page.tsx
│   │   │   └── [id]/
│   │   │       └── page.tsx
│   │   ├── chat/
│   │   │   └── page.tsx             # 对话式分析
│   │   ├── agent-console/
│   │   │   └── page.tsx             # P0-9 Agent 协作展示页
│   │   └── settings/
│   │       └── page.tsx
│   ├── api/                         # Next.js API routes（仅 BFF 转发）
│   ├── layout.tsx
│   └── globals.css
│
├── components/
│   ├── ui/                          # shadcn/ui 组件
│   ├── layout/                      # 布局组件
│   ├── transactions/                # 业务组件
│   ├── goals/
│   ├── reports/
│   ├── chat/
│   └── charts/                      # Recharts 包装
│
├── lib/
│   ├── api-client.ts                # API 调用层
│   ├── auth.ts                      # 认证逻辑
│   └── utils.ts                     # cn() 等工具
│
├── hooks/                           # Custom hooks
│   ├── use-transactions.ts          # TanStack Query hooks
│   ├── use-goals.ts
│   ├── use-chat-stream.ts           # SSE 流式 hook
│   └── use-auth.ts
│
├── stores/                          # Zustand stores
│   ├── chat-store.ts
│   └── ui-store.ts
│
└── types/                           # TypeScript types
    ├── api.ts                       # 由 OpenAPI 自动生成
    └── domain.ts
```


---

## 5. 关键流程时序图

下面三个场景覆盖了系统的核心交互模式。**这些是面试时最容易被问到细节的部分**。

### 5.1 场景一：VLM 截图记账（多模态 + HITL + 去重）

#### 5.1.1 用户故事

> 用户在手机上打开支付宝，截图了一笔"星巴克 38 元"的账单，上传到产品。

#### 5.1.2 完整时序

```
[User: 上传截图]
   │
   ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 1 · Presentation                                  │
│ POST /api/v1/transactions/from-image                    │
│ - 校验 JWT，获取 user + family                          │
│ - 接收 multipart/form-data 图片文件                      │
│ - 调用 use case                                          │
└─────────────────────────────────────────────────────────┘
   │
   ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 2 · Application                                   │
│ RecordTransactionFromImageUseCase.execute()             │
│                                                         │
│  Step 1: 调 VLMProvider 抽取                            │
│    └─► Layer 4: AnthropicVLMAdapter                     │
│        └─► Anthropic API (vision)                       │
│        ← 返回结构化 JSON                                 │
│        { amount: 38, merchant: "星巴克",                │
│          time: "10:23", confidence: 0.95 }              │
│                                                         │
│  Step 2: 调 LLMRouter.simple → DeepSeekAdapter 智能分类 │
│        ← { category: "餐饮", confidence: 0.92 }         │
│                                                         │
│  Step 3: 调 DeduplicationService.check_duplicate()      │
│    └─► Layer 4: TransactionRepositoryImpl              │
│        └─► PostgreSQL: 查询 ±10 分钟内同金额            │
│        ← 命中或未命中                                    │
│                                                         │
│    ┌─ 命中 → 返回 NeedsConfirmation                     │
│    │       (用户决定 [跳过/添加/标记内部转账])           │
│    │                                                    │
│    └─ 未命中 → Step 4                                   │
│                                                         │
│  Step 4: 检查整体置信度                                 │
│    ┌─ confidence < 0.7 → NeedsConfirmation              │
│    │   (用户检查并修正字段)                              │
│    │                                                    │
│    └─ confidence ≥ 0.7 → Step 5                         │
│                                                         │
│  Step 5: 创建 Transaction domain entity                 │
│    └─► Layer 3: Transaction.create(...)                 │
│        - 业务规则校验 (金额>0, 日期合法等)               │
│        ← 返回 Transaction 实体                          │
│                                                         │
│  Step 6: 持久化                                         │
│    └─► Layer 4: TransactionRepositoryImpl.save()        │
│        └─► PostgreSQL INSERT                            │
│                                                         │
│  Step 7: Langfuse trace 记录                            │
│    └─► Layer 4: LangfuseAdapter.log_trace()             │
└─────────────────────────────────────────────────────────┘
   │
   ↓
[Layer 1 → User: 200 OK + Transaction]
   或
[Layer 1 → User: 202 + ConfirmationRequired]
```

#### 5.1.3 关键设计点

**1. 为什么 VLM 和分类用不同 Provider？**

VLM 只能用支持视觉的模型（Claude Sonnet 4.5 / GPT-4o），但**分类任务很简单**，DeepSeek 完全够用。这是 PRD 决策 1.3.2 多 LLM 路由策略的具体体现——**该用贵的就用贵的，能省钱就省钱**。

**2. 去重时机为什么在创建之前？**

Pre-create 拦截 vs Post-create 清理是两种典型设计。Pre-create 的优势：
- 用户能立即看到"可能重复"提示，体验好
- 数据库不会有脏数据被记进去再删
- 简历可讲："基于事前防护策略的去重设计"

**3. Human-in-the-Loop 的两个触发点**

| 触发点 | 原因 |
|---|---|
| 去重命中 | 用户决定怎么处理可疑重复 |
| 置信度 < 0.7 | 用户检查/修正抽取字段 |

这是 PRD 6.2.1 节"置信度门控"原则的实施。

**4. 错误处理（详见第 8 节降级策略）**

| 失败点 | 降级策略 |
|---|---|
| VLM API 失败 | 降级提示用户手动输入文字 |
| LLM 分类失败 | 降级到规则字典分类（"星巴克" → "餐饮"）|
| 数据库失败 | 返回 5xx，前端展示 "稍后重试" |

#### 5.1.4 简历叙事

> "实现了多模态记账 use case 的完整链路：VLM 视觉抽取 → LLM 智能分类 → 去重检查 → Human-in-the-Loop 置信度门控 → 业务规则校验 → 持久化 → 全链路 Langfuse trace。每个环节都有降级策略：VLM 失败降级文字输入、LLM 失败降级规则字典。"

---

### 5.2 场景二：对话式分析（意图路由 + NL2SQL + SSE）

#### 5.2.1 用户故事

> 用户输入：**"我这个月外卖花了多少？和上个月比怎么样？"**
> 期望系统在 5 秒内流式返回答案 + 自动生成对比图表。

#### 5.2.2 完整时序

```
[User: 在前端输入消息]
   │
   ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 1 · Presentation                                  │
│ POST /api/v1/chat/messages                              │
│ Content-Type: text/event-stream (SSE)                  │
│ - 返回 SSE 长连接，立即 flush 200 header                │
│ - 调用 use case，作为 async generator                   │
└─────────────────────────────────────────────────────────┘
   │
   ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 2 · Application                                   │
│ ChatWithAnalystUseCase.execute_stream(message, ctx)     │
│                                                         │
│  Step 1: 加载 Working Memory (会话历史)                 │
│    └─► LangGraph PostgresSaver.get_thread()             │
│        thread_id = f"{family_id}:{user_id}:analyst"     │
│        ← 返回前 N 轮对话                                 │
│                                                         │
│  Step 2: 启动 LangGraph Supervisor                      │
│    │                                                    │
│    ├─► IntentRouter (决策 3.3.3)                       │
│    │   ├─ 第一层: 关键词匹配                            │
│    │   │  ("多少"、"对比" → analyst_query)              │
│    │   │  命中! confidence = 0.85                       │
│    │   │                                                │
│    │   └─ 第二层: 略 (高置信度直接通过)                  │
│    │                                                    │
│    └─► 路由到 AnalystAgent                              │
│                                                         │
│  Step 3: AnalystAgent 工作流 (LangGraph 子图)           │
│    │                                                    │
│    ├─► [Node 1] 解析问题语义                           │
│    │   - 时间范围: "这个月"、"上个月"                    │
│    │   - 维度: "外卖" (subcategory under 餐饮)          │
│    │   - 操作: 求和 + 对比                               │
│    │                                                    │
│    ├─► [Node 2] 决定使用 NL2SQL Tool                   │
│    │                                                    │
│    ├─► [Tool Call] NL2SQLTool.execute(question, family) │
│    │   │                                                │
│    │   ├─ LLMRouter.complex → ClaudeAdapter 生成 SQL    │
│    │   │  WITH this_month AS (...                       │
│    │   │    WHERE family_id = 'fam_xxx'                 │
│    │   │      AND category = '餐饮'                     │
│    │   │      AND merchant LIKE '%外卖%'                │
│    │   │      AND date >= '2026-05-01'                  │
│    │   │  ),                                            │
│    │   │  last_month AS (...)                           │
│    │   │  SELECT * FROM this_month, last_month          │
│    │   │                                                │
│    │   ├─ SQLSafetyValidator.validate() (决策 3.3.4)    │
│    │   │  ✓ SELECT only                                 │
│    │   │  ✓ family_id filter present                    │
│    │   │  ✓ LIMIT injected                              │
│    │   │                                                │
│    │   └─ 在只读连接上执行                               │
│    │      ← {本月: 580, 上月: 420}                      │
│    │                                                    │
│    ├─► [Node 3] 决定是否需要图表                        │
│    │   - 包含"对比" → 生成对比图                         │
│    │                                                    │
│    ├─► [Node 4] 调用 ChartTool 生成图表 spec           │
│    │   ← Recharts JSON spec                             │
│    │                                                    │
│    └─► [Node 5] LLM 流式生成自然语言回答                │
│        ┌─ Token: "这"                                   │
│        ├─ Token: "个"  ──┐                              │
│        ├─ Token: "月"    ├─► SSE event 1                │
│        ├─ Token: "你"  ──┘                              │
│        ├─ Token: "外"                                   │
│        ├─ Token: "卖"  ──┐                              │
│        ├─ Token: "花"    ├─► SSE event 2                │
│        ├─ Token: "了"  ──┘                              │
│        ├─ ...                                           │
│        └─ 完成时发送图表 SSE event                       │
│                                                         │
│  Step 4: 持久化对话到 Working Memory                    │
│    └─► PostgresSaver.update_thread()                    │
│                                                         │
│  Step 5: Langfuse 全链路 trace                          │
└─────────────────────────────────────────────────────────┘
   │
   ↓ (SSE Stream throughout)
┌─────────────────────────────────────────────────────────┐
│ Layer 1 · Presentation                                  │
│ 持续 yield SSE events                                   │
│   data: {"type": "token", "content": "这个月"}          │
│   data: {"type": "token", "content": "你外卖"}          │
│   data: {"type": "tool_use", "tool": "nl2sql"}          │
│   data: {"type": "chart", "spec": {...}}                │
│   data: {"type": "done"}                                │
└─────────────────────────────────────────────────────────┘
   │
   ↓
[User 在前端看到流式回答 + 图表]
```

#### 5.2.3 关键设计点

**1. 为什么要流式？**

参考 PRD 5.1 节性能要求：**首字节延迟 < 1 秒**。如果等 LLM 生成完整回答再返回，会让用户看到 5-8 秒的"加载中"——糟糕体验。SSE 流式让用户在 1 秒内看到第一批 token，**心理感受快 10 倍**。

**2. 为什么 NL2SQL 在 Tool Call 而不是直接生成？**

LangGraph 的 Tool Call 设计有 3 个好处：
- **可观测**：每次 tool 调用都是独立 trace
- **可回退**：tool 失败时 Agent 可选择其他路径
- **可缓存**：相同 SQL 可缓存结果

**3. 多轮记忆怎么生效？**

下一轮用户问"那其中冷饮占多少？"——

```
LangGraph 会自动从 thread 加载前 N 轮 messages，
LLM 看到完整上下文：
  [user] 我这个月外卖花了多少？和上个月比怎么样？
  [assistant] 这个月你外卖花了 580 元，比上月增加 38%...
  [user] 那其中冷饮占多少？  ← "那" 在上下文中明确指代"外卖"
```

无需任何额外代码——这是 PostgresSaver 自动处理的。

**4. 为什么 SSE 而不是 WebSocket？**

SSE 是单向的（服务器 → 客户端），LLM 流式响应天然适合。WebSocket 双向通信，对此场景过度。

#### 5.2.4 NL2SQL 安全沙箱实现（决策 3.3.4 简化版）

```python
# src/application/services/sql_safety_validator.py
import re
from pydantic import BaseModel

class ValidationResult(BaseModel):
    valid: bool
    reason: str | None = None
    sql: str | None = None  # Possibly auto-modified SQL

class SQLSafetyValidator:
    """3-layer safety check on LLM-generated SQL (MVP version)."""

    async def validate(self, sql: str, family_id: str) -> ValidationResult:
        sql_clean = sql.strip()

        # Layer 1: Only SELECT allowed
        if not sql_clean.upper().startswith("SELECT"):
            return ValidationResult(
                valid=False,
                reason="Only SELECT statements are allowed",
            )

        # Layer 2: Forced family_id filter
        family_filter_pattern = (
            rf"family_id\s*=\s*['\"]?{re.escape(family_id)}['\"]?"
        )
        if not re.search(family_filter_pattern, sql_clean, re.IGNORECASE):
            return ValidationResult(
                valid=False,
                reason="Missing family_id filter (cross-tenant protection)",
            )

        # Layer 3: Inject LIMIT if missing
        if not re.search(r"\bLIMIT\b", sql_clean, re.IGNORECASE):
            sql_clean = f"{sql_clean.rstrip(';')} LIMIT 1000"

        return ValidationResult(valid=True, sql=sql_clean)
```

V1.5 升级方向：使用 sqlglot 完整解析 + 禁用函数检测。

#### 5.2.5 简历叙事

> "实现对话式财务分析 Agent，集成意图路由（关键词 + 小模型）→ NL2SQL（含 3 层安全沙箱）→ 图表自动生成 → SSE token 级流式响应的完整链路。基于 LangGraph PostgresSaver 实现多轮对话记忆，支持代词指代理解。首字节延迟 < 1s，单次对话端到端 < 5s。"

---

### 5.3 场景三：月度报告生成（异步调度 + 反馈闭环）

#### 5.3.1 用户故事

> 5 月 1 日 0 点，APScheduler 触发为所有家庭生成 4 月月报。

#### 5.3.2 完整时序

```
[APScheduler 定时触发]
  Cron: "0 0 1 * *" (每月 1 日 0 点)
   │
   ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 4 · Infrastructure (Scheduler)                    │
│ MonthlyReportScheduler.run()                            │
│ - 查询 user_notification_preferences                   │
│   找出所有 enabled=true 的用户                          │
│ - 为每个用户分别 enqueue 报告生成任务                   │
└─────────────────────────────────────────────────────────┘
   │
   ↓ (per user, async)
┌─────────────────────────────────────────────────────────┐
│ Layer 2 · Application                                   │
│ GenerateMonthlyReportUseCase.execute(user, month)       │
│                                                         │
│  Step 1: 数据感知 (并行)                                │
│    ┌─► 查询本月所有交易                                  │
│    ├─► 查询上月所有交易（基线）                         │
│    ├─► 查询去年同月交易（对比）                         │
│    └─► 查询所有 Goal 的进度变化                         │
│                                                         │
│  Step 2: 异常检测 (Domain Service)                      │
│    └─► AnomalyDetectionService.find_top_3()             │
│        - 计算各分类的 z-score                            │
│        - 标记 |z| > 2 的分类                             │
│        - 检测新出现的高频商家                            │
│        ← Top 3 显著变化                                  │
│                                                         │
│  Step 3: 模式识别 (Domain Service)                      │
│    └─► PatternRecognitionService.analyze()              │
│        - 周期性消费识别                                  │
│        - 趋势变化判断                                    │
│        ← Patterns                                       │
│                                                         │
│  Step 4: 启动 LangGraph AnalystAgent (报告模式)         │
│    │                                                    │
│    ├─► [Node 1] 加载用户上下文                          │
│    │   - 历史 Goals                                      │
│    │   - 上月报告（如果存在）                            │
│    │                                                    │
│    ├─► [Node 2] LLM 生成洞察                            │
│    │   Input: 数据 + 异常 + 模式                         │
│    │   Output: 3 段洞察文字                              │
│    │                                                    │
│    ├─► [Node 3] LLM 生成建议                            │
│    │   Input: 洞察 + 用户历史采纳记录                    │
│    │   Output: 1-3 条可执行建议                          │
│    │                                                    │
│    └─► [Node 4] LLM 组装报告                            │
│        Output: Markdown 格式的完整月报                   │
│                                                         │
│  Step 5: 渲染图表附件                                   │
│    └─► ChartRenderer.generate_monthly_charts()          │
│        - 收支对比图                                      │
│        - 分类分布图                                      │
│        - 趋势图                                          │
│                                                         │
│  Step 6: 持久化报告 (Domain entity)                     │
│    └─► MonthlyReport.create(...) → save                 │
│                                                         │
│  Step 7: 多渠道推送                                     │
│    ├─► 应用内通知 (写 notifications 表)                 │
│    └─► 邮件 (调 Email Adapter)                          │
│                                                         │
│  Step 8: Langfuse 记录                                  │
└─────────────────────────────────────────────────────────┘
   │
   ↓
[用户次日打开应用看到月报]
   │
   ↓ (后续: 反馈闭环)
[用户对每条建议点 "采纳" / "忽略"]
   │
   ↓
┌─────────────────────────────────────────────────────────┐
│ ProvideAdviceFeedbackUseCase.execute()                  │
│ - 写入 advice_feedback 表                               │
│ - 30 天后由另一个调度任务回测：                         │
│   "采纳的建议是否真的让用户省了钱？"                    │
└─────────────────────────────────────────────────────────┘
   │
   ↓
[Langfuse Score: advice_acceptance_rate, advice_effectiveness]
```

#### 5.3.3 关键设计点

**1. 为什么不让 LLM 一步生成报告？**

LLM 一次性生成 3000 字报告会有几个问题：
- 容易跳过数据细节，编故事
- 难以保证结构（哪段是洞察、哪段是建议）
- token 成本高

**分步生成**（数据 → 异常 → 洞察 → 建议 → 组装）的好处：
- 每步可独立验证
- 每步可独立优化 prompt
- 数据准确性由 Domain Service 保证，LLM 只做"翻译人话"

**2. 反馈闭环如何与"评估"挂钩？**

```
用户采纳建议 → 30 天后回测：用户实际行为是否变化？
   ↓
正向变化 → 该 prompt / 建议模板 score 提升
负向变化 → 该模板被标记需优化
   ↓
下次月报生成时，Agent 优先选择高 score 模板
```

这是 **Self-Improving Agent** 的雏形。

**3. 为什么用 APScheduler 而不是 Celery？**

参考 PRD 决策——MVP 单进程嵌入 FastAPI 即可。月报生成虽然耗时（每用户 1-2 分钟），但**频率极低（每月一次）**，单进程异步执行完全够。商用化时再切 Celery。

#### 5.3.4 简历叙事

> "实现财务月报生成的完整闭环：APScheduler 定时调度 → 数据感知（并行查询）→ Domain Service 异常检测/模式识别 → LangGraph 分步 LLM 生成（洞察 → 建议 → 组装）→ 图表渲染 → 多渠道推送 → 用户反馈采集 → 30 天效果回测 → Langfuse 评分回写。形成 Self-Improving Agent 的初步形态。"

---

## 6. LangGraph Agent 设计

### 6.1 整体拓扑

MVP 阶段的 Agent 拓扑：Supervisor + 3 专员（PRD 6.2.1）。

```
              ┌────────────────┐
              │  Supervisor    │
              │  (意图分类)     │
              └───────┬────────┘
                      │
          ┌───────────┼───────────┐
          │           │           │
     ┌────▼────┐ ┌────▼────┐ ┌────▼────┐
     │Bookkeeper│ │Analyst │ │Planner  │
     │ (记账)   │ │(分析)  │ │(储蓄)   │
     └────┬────┘ └────┬────┘ └────┬────┘
          │           │           │
     ┌────▼───────────▼───────────▼────┐
     │         Tool Layer               │
     │  (DB / VLM / NL2SQL / Charts)    │
     └──────────────────────────────────┘
```

### 6.2 GlobalState 设计（决策 3.3.1）

采用**单一 GlobalState + messages 用 reducer** 的简化方案：

```python
# src/application/agents/state.py
from typing import Annotated, Literal
from typing_extensions import TypedDict
from langgraph.graph import add_messages
from uuid import UUID

class GlobalState(TypedDict):
    """Shared state across all agents."""
    messages: Annotated[list, add_messages]  # Reducer for safe append

    # Identity context
    family_id: UUID
    user_id: UUID

    # Routing
    intent: Literal["bookkeeping", "analyst_query", "planning"] | None
    current_agent: str | None

    # Cross-agent shared data
    extracted_data: dict | None  # Bookkeeper output
    analysis_result: dict | None  # Analyst output

    # Output
    needs_user_confirmation: bool
    confirmation_message: str | None
```

### 6.3 Supervisor 实现

```python
# src/application/agents/supervisor.py
from langgraph.graph import StateGraph, END
from src.application.agents.state import GlobalState
from src.application.agents.intent_router import IntentRouter

def build_supervisor_graph(
    intent_router: IntentRouter,
    bookkeeper_subgraph,
    analyst_subgraph,
    planner_subgraph,
) -> StateGraph:
    """Build the top-level supervisor state graph."""
    builder = StateGraph(GlobalState)

    # Nodes
    builder.add_node("classify_intent", _classify_intent_node(intent_router))
    builder.add_node("bookkeeper", bookkeeper_subgraph)
    builder.add_node("analyst", analyst_subgraph)
    builder.add_node("planner", planner_subgraph)

    # Entry
    builder.set_entry_point("classify_intent")

    # Conditional routing based on intent
    builder.add_conditional_edges(
        "classify_intent",
        lambda state: state["intent"],
        {
            "bookkeeping": "bookkeeper",
            "analyst_query": "analyst",
            "planning": "planner",
        },
    )

    # All agents end the flow
    builder.add_edge("bookkeeper", END)
    builder.add_edge("analyst", END)
    builder.add_edge("planner", END)

    return builder.compile()


def _classify_intent_node(router: IntentRouter):
    async def node(state: GlobalState) -> GlobalState:
        last_message = state["messages"][-1]
        intent_result = await router.classify(last_message.content)
        return {"intent": intent_result.intent}
    return node
```

### 6.4 IntentRouter 实现（决策 3.3.3）

两层混合策略：关键词路由（80% 命中）+ DeepSeek 兜底。

```python
# src/application/agents/intent_router.py
from pydantic import BaseModel
from src.domain.ports.llm_provider import LLMProvider, LLMMessage

class IntentResult(BaseModel):
    intent: str  # "bookkeeping" | "analyst_query" | "planning"
    confidence: float
    method: str  # "rule" | "llm"

class IntentRouter:
    KEYWORD_RULES = {
        "bookkeeping": ["花了", "买了", "付了", "收到", "工资", "转账", "充值"],
        "analyst_query": ["多少", "占比", "分析", "对比", "趋势", "为什么"],
        "planning": ["存", "目标", "愿望", "应急金", "攒"],
    }

    def __init__(self, llm: LLMProvider):
        self._llm = llm  # DeepSeek for fallback

    async def classify(self, user_input: str) -> IntentResult:
        # Layer 1: Keyword rules
        rule_result = self._rule_based_classify(user_input)
        if rule_result.confidence > 0.8:
            return rule_result

        # Layer 2: LLM fallback
        return await self._llm_classify(user_input)

    def _rule_based_classify(self, text: str) -> IntentResult:
        scores = {}
        for intent, keywords in self.KEYWORD_RULES.items():
            hits = sum(1 for kw in keywords if kw in text)
            scores[intent] = hits / len(keywords) if hits > 0 else 0

        best_intent = max(scores, key=scores.get)
        confidence = min(scores[best_intent] * 2, 1.0)

        return IntentResult(
            intent=best_intent,
            confidence=confidence,
            method="rule",
        )

    async def _llm_classify(self, text: str) -> IntentResult:
        prompt = f"""Classify this user input into ONE of:
- bookkeeping (recording a transaction)
- analyst_query (asking about finance data)
- planning (managing savings goals)

Input: {text}

Output JSON: {{"intent": "...", "confidence": 0.0-1.0}}
"""
        response = await self._llm.chat([
            LLMMessage(role="system", content="You are a finance intent classifier."),
            LLMMessage(role="user", content=prompt),
        ])

        # Parse and return
        import json
        result = json.loads(response.content)
        return IntentResult(
            intent=result["intent"],
            confidence=result["confidence"],
            method="llm",
        )
```

### 6.5 Working Memory（短期记忆）

LangGraph 的 PostgresSaver 自动处理：

```python
# src/application/agents/factory.py
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

async def create_supervisor_graph_with_memory(connection_pool):
    checkpointer = AsyncPostgresSaver(connection_pool)
    await checkpointer.setup()  # Creates required tables

    builder = build_supervisor_graph(...)
    graph = builder.compile(checkpointer=checkpointer)

    return graph

# Invocation with thread context:
config = {
    "configurable": {
        "thread_id": f"{family_id}:{user_id}:analyst",
    }
}
result = await graph.ainvoke(initial_state, config=config)
```

`thread_id` 命名规范：`{family_id}:{user_id}:{session_type}`，确保多租户隔离。

---

## 7. 数据流与状态管理

### 7.1 后端数据流

```
HTTP Request
   │
   ↓
Pydantic Schema (Layer 1) ──validate──→ raise 422 on error
   │
   ↓
Use Case (Layer 2)
   │
   ├──► Domain Entity (Layer 3) ──validate──→ raise DomainError
   │
   ├──► Repository Port (Layer 3) ──implemented by──→ SQLAlchemy Adapter (Layer 4)
   │                                                      │
   │                                                      ↓
   │                                                   PostgreSQL
   │
   └──► LLM Provider Port (Layer 3) ──implemented by──→ Anthropic Adapter (Layer 4)
                                                          │
                                                          ↓
                                                       Anthropic API

Response Schema (Layer 1) ←──domain entity to schema──── Use Case
   │
   ↓
HTTP Response
```

### 7.2 前端状态管理

**Zustand 管 UI 状态**：
- 弹窗开关、当前 tab、表单临时数据
- 跨组件需要共享但不需要持久化的状态

**TanStack Query 管 Server 状态**：
- 所有从后端 API 获取的数据
- 自动缓存、自动重试、自动失效

**Zustand vs Server State 边界示例**：

```typescript
// ❌ 不要把 server data 放 Zustand
interface BadStore {
  transactions: Transaction[];  // Don't do this
  setTransactions: (txns: Transaction[]) => void;
}

// ✅ Server state 用 TanStack Query
function TransactionList() {
  const { data: transactions } = useQuery({
    queryKey: ['transactions'],
    queryFn: fetchTransactions,
  });
  // ...
}

// ✅ UI state 用 Zustand
interface UIStore {
  isFilterOpen: boolean;
  selectedMonth: string;
  toggleFilter: () => void;
  setSelectedMonth: (m: string) => void;
}
```

---

## 8. 错误处理与降级策略

**决策 5.6.1**：B 关键路径降级。覆盖用户最常遇到的失败点。

### 8.1 错误分类与处理矩阵

| 错误类型 | 处理策略 | 示例 |
|---|---|---|
| **领域错误**（业务规则违反） | 抛 `DomainError`，4xx 返回 | 金额为负数 |
| **认证错误** | 抛 `AuthError`，401 返回 | JWT 失效 |
| **权限错误** | 抛 `PermissionError`，403 返回 | 跨家庭访问 |
| **资源不存在** | 抛 `NotFoundError`，404 返回 | 查询不存在的 Goal |
| **校验错误**（Pydantic） | 自动 422 返回 | 请求 body 字段缺失 |
| **外部服务可降级** | 降级处理（见下） | LLM API 失败 |
| **外部服务不可降级** | 5xx + Sentry 告警 | 数据库失败 |
| **未捕获异常** | 5xx + Sentry 告警 | 编程错误 |

### 8.2 降级策略详细

#### 8.2.1 VLM 失败降级

```python
class RecordTransactionFromImageUseCase:
    async def execute(self, image_bytes: bytes, ...) -> RecordResult:
        try:
            extracted = await self._vlm_provider.extract_from_image(image_bytes)
        except VLMServiceError as e:
            logger.warning("vlm.failed_falling_back_to_manual", error=str(e))
            return RecordResult(
                status="needs_manual_input",
                message="无法识别截图，请手动输入交易信息",
            )
        # ... continue
```

#### 8.2.2 LLM 抽取失败降级

```python
class RecordTransactionFromTextUseCase:
    async def execute(self, text: str, ...) -> RecordResult:
        try:
            extracted = await self._llm_provider.extract_transaction(text)
        except LLMServiceError:
            # Fallback to rule-based extraction
            extracted = self._rule_based_extract(text)
            if not extracted:
                return RecordResult(
                    status="needs_manual_input",
                    message="无法理解描述，请填写表单",
                )
        # ... continue
```

#### 8.2.3 LLM 分类失败降级

```python
async def classify_with_fallback(text: str, llm: LLMProvider) -> str:
    try:
        return await llm.classify_category(text)
    except LLMServiceError:
        # Fallback to keyword dictionary
        for category, keywords in CATEGORY_KEYWORDS.items():
            if any(kw in text for kw in keywords):
                return category
        return "其他"  # Final fallback
```

#### 8.2.4 第三方 API 限流处理

```python
from tenacity import retry, stop_after_attempt, wait_exponential

class AnthropicAdapter:
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def chat(self, messages, ...) -> LLMResponse:
        # Auto-retry on 429 / 500
        ...
```

### 8.3 自定义异常类

```python
# src/core/exceptions.py
class AppError(Exception):
    """Base for all application errors."""
    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

class DomainError(AppError):
    """Business rule violation."""
    status_code = 400
    error_code = "DOMAIN_ERROR"

class AuthError(AppError):
    status_code = 401
    error_code = "AUTH_ERROR"

class PermissionError(AppError):
    status_code = 403
    error_code = "PERMISSION_ERROR"

class NotFoundError(AppError):
    status_code = 404
    error_code = "NOT_FOUND"

class ServiceUnavailableError(AppError):
    """External service failed without fallback."""
    status_code = 503
    error_code = "SERVICE_UNAVAILABLE"
```

### 8.4 全局错误处理器

```python
# src/presentation/middleware/error_middleware.py
from fastapi import Request
from fastapi.responses import JSONResponse
import sentry_sdk
from src.core.exceptions import AppError

async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": str(exc),
        },
    )

async def unhandled_exception_handler(request: Request, exc: Exception):
    sentry_sdk.capture_exception(exc)
    logger.exception("unhandled_exception", path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": "INTERNAL_ERROR", "message": "Server error"},
    )
```

---

## 9. 部署架构

遵循 **Local-First, Cloud-Ready** 原则（PRD 6.2.4）。

### 9.1 Phase A · 本地部署（自用）

```
┌─────────────────────────────────────────────────┐
│ 家用 PC / Mac (用户的开发机)                     │
│                                                 │
│  ┌─────────────────────────────────────────┐   │
│  │ Docker Compose                          │   │
│  │                                         │   │
│  │  ┌─────────────┐  ┌──────────────┐    │   │
│  │  │ Frontend    │  │ Backend      │    │   │
│  │  │ Next.js     │  │ FastAPI      │    │   │
│  │  │ :3000       │  │ :8000        │    │   │
│  │  └─────────────┘  └──────┬───────┘    │   │
│  │                          │             │   │
│  │  ┌──────────────┐ ┌─────▼────────┐    │   │
│  │  │ Langfuse     │ │ PostgreSQL   │    │   │
│  │  │ :3001        │ │ :5432        │    │   │
│  │  └──────────────┘ └──────────────┘    │   │
│  │                                         │   │
│  │  ┌──────────────┐                       │   │
│  │  │ Redis        │                       │   │
│  │  │ :6379        │                       │   │
│  │  └──────────────┘                       │   │
│  └─────────────────────────────────────────┘   │
│                                                 │
│  局域网访问: http://192.168.x.x:3000            │
└─────────────────────────────────────────────────┘
              │
              ↓ (通过外网代理)
   ┌──────────────────────────┐
   │ Anthropic / DeepSeek /   │
   │ 阿里通义 (LLM/VLM/Embed) │
   └──────────────────────────┘
```

### 9.2 docker-compose.yml 草案

```yaml
version: "3.9"

services:
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"

  langfuse:
    image: langfuse/langfuse:latest
    environment:
      DATABASE_URL: postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/langfuse
      NEXTAUTH_SECRET: ${LANGFUSE_SECRET}
      NEXTAUTH_URL: http://localhost:3001
    ports:
      - "3001:3000"
    depends_on:
      - postgres

  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      REDIS_URL: redis://redis:6379/0
      DEPLOYMENT_MODE: single_family
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}
      DEEPSEEK_API_KEY: ${DEEPSEEK_API_KEY}
      DASHSCOPE_API_KEY: ${DASHSCOPE_API_KEY}
      LANGFUSE_PUBLIC_KEY: ${LANGFUSE_PUBLIC_KEY}
      LANGFUSE_SECRET_KEY: ${LANGFUSE_SECRET_KEY}
      LANGFUSE_HOST: http://langfuse:3000
      SENTRY_DSN: ${SENTRY_DSN}
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis
      - langfuse

  frontend:
    build: ./frontend
    environment:
      NEXT_PUBLIC_API_URL: http://localhost:8000
    ports:
      - "3000:3000"
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
```

### 9.3 Phase B · 云部署（求职演示）

切换到单台云服务器，docker-compose.yml 几乎不变，仅：
- 替换 `DEPLOYMENT_MODE` 为 `multi_tenant`
- 配置 HTTPS（Caddy 反向代理 + Let's Encrypt 免费证书）
- 配置域名解析

### 9.4 Phase C · 商用部署

未来 V2+ 阶段：拆分服务到 Kubernetes、多区域部署、CDN、WAF 等。MVP 不考虑。

---

## 10. 关键设计决策汇总

本节汇总本文档涉及的所有架构层面决策，与 [TECH_STACK.md](./TECH_STACK.md) 互补。

| # | 决策 | 选择 | 理由 |
|---|---|---|---|
| AR-001 | 整体架构范式 | DDD 四层 + Hexagonal | 简历价值高 + 长期可维护 |
| AR-002 | 依赖方向 | 严格从外向内 | 业务可独立测试 |
| AR-003 | 5 个 Provider 抽象 | 全部 Port + Adapter | 可插拔 + 商用化零返工 |
| AR-004 | LangGraph State 设计 | 单一 GlobalState + reducer | YAGNI，subgraph 用时再加 |
| AR-005 | 短期记忆 | LangGraph PostgresSaver | 自带，零成本 |
| AR-006 | 长期记忆 | MVP 不做，数据模型预留 | YAGNI |
| AR-007 | 意图路由 | 关键词 + 小模型兜底 | 80% 高频 0 延迟 |
| AR-008 | NL2SQL 安全 | 3 层校验（MVP）| YAGNI，5 层放 V1.5 |
| AR-009 | 评估框架 | 手动脚本 + 30-50 样本 | YAGNI，CI 集成放 V1.5 |
| AR-010 | 模块组织 | 完整 DDD 四层 | 简历叙事最强 |
| AR-011 | 仓库结构 | Monorepo 单仓库 | 简单 + 同步成本低 |
| AR-012 | 错误降级 | 关键路径降级 | 性价比最高 |
| AR-013 | 部署模式 | Local-First, Cloud-Ready | 自用零成本，未来无返工 |

---

**文档结束**


