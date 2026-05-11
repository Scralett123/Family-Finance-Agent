# 数据模型设计文档（Data Model）

> **Document Version**: v1.0
> **Last Updated**: 2026-05-09
> **Project**: Family Finance Agent
> **Companion Documents**: [PRD.md](./PRD.md) · [TECH_STACK.md](./TECH_STACK.md) · [ARCHITECTURE.md](./ARCHITECTURE.md)

---

## 文档说明

本文档系统性记录所有数据模型决策——**表结构、字段类型、约束、索引、关系、迁移策略**。它服务于以下目的：

- **开发期参考**：写 ORM 模型时的权威依据
- **决策追溯**：未来回顾"当初为什么这么建表"
- **求职展示**：展示金融系统数据建模能力（Senior 必备）
- **协作 Onboarding**：未来若有协作者，可快速理解数据全貌

**核心原则**：

- 每张表都附带"为什么这么设计"的工程权衡
- 每个字段的类型都显式（避免默认推导）
- 业务约束尽量在数据库层（CheckConstraint、UNIQUE）
- 索引按高频查询模式设计，避免冗余

---

## 目录

1. [建模原则](#1-建模原则)
2. [实体清单](#2-实体清单)
3. [ER 关系图](#3-er-关系图)
4. [域 1：身份与权限](#4-域-1身份与权限)
5. [域 2：账本与交易](#5-域-2账本与交易)
6. [域 3：预算](#6-域-3预算)
7. [域 4：愿望与储蓄](#7-域-4愿望与储蓄)
8. [域 5：分析与报告](#8-域-5分析与报告)
9. [域 6：通知与调度](#9-域-6通知与调度)
10. [域 7：可观测性](#10-域-7可观测性)
11. [域 8：记忆系统](#11-域-8记忆系统)
12. [索引策略汇总](#12-索引策略汇总)
13. [迁移策略](#13-迁移策略)
14. [决策日志](#14-决策日志)

---

## 1. 建模原则

5 个核心原则贯穿所有表设计。这些原则在 Phase 3 Part 1 已锁定。

### 1.1 主键策略：UUID v7

**选用**：UUID v7（时间序 UUID）

**理由**：
- **隐私性**：家庭财务数据高敏感，主键不应暴露顺序信息
- **索引性能**：UUID v7 内嵌毫秒时间戳，B-tree 插入性能接近自增 BIGINT
- **PG 16 原生支持**：可通过 PG SQL 函数或 Python `uuid_extensions` 库生成
- **业界趋势**：2024-2026 新项目首选

**实现**：

```python
# 应用层（推荐，无需 PG 16+）
from uuid_extensions import uuid7

class Transaction(Base):
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
```

**简历价值**：能讲"采用 UUID v7 兼顾隐私性与索引性能"——业界前沿设计。

### 1.2 金额存储：NUMERIC(15, 2)

**选用**：PostgreSQL NUMERIC(15, 2)

**理由**：
- **15 位精度**：最大 ¥9,999,999,999,999.99（约 10 万亿），覆盖任何家庭场景
- **2 位小数**：人民币最小单位"分"
- **避免浮点陷阱**：FLOAT/REAL 在金融系统中绝对禁用（0.1 + 0.2 ≠ 0.3）
- **聚合直接用**：`SUM(amount)` 不丢精度
- **Pydantic v2 兼容**：自动映射到 Python `Decimal`

**统一约定**：所有金额字段（amount / balance / target_amount / cost 等）一律 NUMERIC(15, 2)。

### 1.3 时间存储：TIMESTAMPTZ + UTC

**选用**：PostgreSQL TIMESTAMPTZ，应用层全部用 UTC 存储

**理由**：
- **业界唯一正确答案**：避免时区混用 bug
- **PG 自动转换**：TIMESTAMPTZ 内部存 UTC，按客户端时区显示
- **跨时区无返工**：MVP 中国时区，V2 商用化跨时区零修改

**约定**：
- 数据库 schema：所有时间字段用 `TIMESTAMPTZ`
- API 输入输出：ISO 8601 with timezone（如 `"2026-05-09T14:23:00+08:00"`）
- 前端：用 date-fns 渲染为用户本地时间
- Python：所有 datetime 必须带时区（`datetime.now(UTC)`）

### 1.4 删除策略：混合软硬删除

**选用**：业务核心数据软删除，辅助数据硬删除

**软删除表**（业务核心 + 用户期望可恢复）：

| 表 | 理由 |
|---|---|
| transactions | 误删可恢复 |
| goals | 误删可恢复 |
| accounts | 关联历史交易需保留 |
| families | 注销时保留 30 天供恢复 |
| users | GDPR 注销前 30 天可恢复 |
| categories | 关联历史交易 |
| budgets | 历史预算追溯 |
| monthly_reports | 报告历史保留 |
| chat_threads | 对话历史 |
| family_members | 退出家庭记录保留 |
| perceptual_traces | 媒体文件保留 |

**硬删除表**（无恢复价值）：

| 表 | 理由 |
|---|---|
| dedup_decisions | 审计性质，过期清理 |
| notifications | 已读后无价值 |
| auth_sessions | 撤销/过期直接删 |
| agent_traces | 30 天后归档清理 |
| invitations | 过期后无价值 |
| transaction_tags | 与 transaction 级联 |
| insights | 与 report 级联 |
| advice | 与 report 级联 |
| chat_messages | 与 thread 级联 |
| advice_feedback | 与 advice 级联 |
| audit_logs | 90 天后归档冷存储 |

**实现**：软删除字段 `deleted_at: Optional[datetime]`，全表自动 partial index。

**注销时彻底清理**（PRD P0-11）：定时任务 30 天后真正 DELETE 软删除数据。

### 1.5 多租户隔离：应用层 + Repository 封装

**选用**：应用层强制 family_id 过滤 + Repository 模式封装

**理由**：
- **YAGNI**：MVP 阶段 RLS 学习成本不值
- **Repository 模式封装**：所有查询通过 Repository 接口，避免裸 SQL
- **NL2SQL 安全沙箱已强制 family_id**（架构决策 3.3.4），双重保障
- **V1.5 升级路径**：商用化敏感场景可加 RLS 兜底

**实现**：

```python
# src/infrastructure/persistence/repositories/transaction_repository.py
class TransactionRepositoryImpl(TransactionRepository):
    async def list_by_family(self, family_id: UUID, ...) -> list[Transaction]:
        stmt = select(TransactionModel).where(
            TransactionModel.family_id == family_id,  # ← 强制
            TransactionModel.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return [t.to_domain() for t in result.scalars()]

    # 关键：不暴露不带 family_id 的查询方法
```

**关键好处**：通过 Repository 接口设计，逼迫调用方必须传 family_id。

---

## 2. 实体清单

### 2.1 31 张表全清单

| # | 表名 | 域 | 启用状态 |
|---|---|---|---|
| 1 | users | 1 身份 | ✅ MVP |
| 2 | families | 1 身份 | ✅ MVP |
| 3 | family_members | 1 身份 | ✅ MVP |
| 4 | invitations | 1 身份 | ✅ MVP |
| 5 | auth_sessions | 1 身份 | ✅ MVP |
| 6 | categories | 2 账本 | ✅ MVP |
| 7 | accounts | 2 账本 | ✅ MVP |
| 8 | transactions | 2 账本 | ✅ MVP |
| 9 | transaction_tags | 2 账本 | ✅ MVP |
| 10 | category_corrections | 2 账本 | ✅ MVP |
| 11 | dedup_decisions | 2 账本 | ✅ MVP |
| 12 | (transactions 的 merchant embedding 字段) | 2 账本 | 📋 V1.5 加字段 |
| 13 | budgets | 3 预算 | ✅ MVP |
| 14 | goals | 4 储蓄 | ✅ MVP |
| 15 | goal_allocations | 4 储蓄 | ✅ MVP |
| 16 | goal_contributions | 4 储蓄 | ✅ MVP |
| 17 | monthly_reports | 5 分析 | ✅ MVP |
| 18 | insights | 5 分析 | ✅ MVP |
| 19 | advice | 5 分析 | ✅ MVP |
| 20 | advice_feedback | 5 分析 | ✅ MVP |
| 21 | chat_threads | 5 分析 | ✅ MVP |
| 22 | chat_messages | 5 分析 | ✅ MVP |
| 23 | notification_preferences | 6 通知 | ✅ MVP |
| 24 | notifications | 6 通知 | ✅ MVP |
| 25 | apscheduler_jobs | 6 通知 | ✅ MVP（APScheduler 自管）|
| 26 | audit_logs | 7 可观测 | ✅ MVP |
| 27 | agent_traces | 7 可观测 | ✅ MVP |
| 28 | langgraph_checkpoints | 8 记忆 | ✅ MVP（LangGraph 自管）|
| 29 | memory_events | 8 记忆 | 📋 V1.5（schema 预留）|
| 30 | user_profiles | 8 记忆 | 📋 V1.5（schema 预留）|
| 31 | perceptual_traces | 8 记忆 | 📋 V1.5（schema 预留）|

**统计**：

| 类别 | 数量 |
|---|---|
| MVP 启用业务表 | 25 |
| 自管框架表（APScheduler/LangGraph）| 2 |
| V1.5 schema 预留表 | 3 |
| **合计** | **30 张表 + 1 个字段预留** |

### 2.2 实体补充说明

**补充表**（PRD 未显式提但工程必需）：

| 表 | PRD 来源 | 必需理由 |
|---|---|---|
| auth_sessions | P0-14 | JWT refresh token 持久化 |
| category_corrections | 决策 3.3.1 | 反馈学习闭环数据基础 |
| apscheduler_jobs | P0-5a | 定时任务持久化 |

**预留扩展**（V1.5 启用）：

| 表 | 用途 |
|---|---|
| memory_events | Episodic Memory（决策 3.3.2 简化版扩展）|
| user_profiles | Semantic Memory（用户画像）|
| perceptual_traces | Perceptual Memory（多模态痕迹）|

---

## 3. ER 关系图

### 3.1 核心域关系

```
                    ┌─────────────────────────┐
                    │       User              │
                    │  (用户账号)              │
                    └────────────┬────────────┘
                                 │
                                 │ 1..n
                                 ↓
                    ┌─────────────────────────┐
                    │    FamilyMember         │
                    │  (User × Family)        │
                    │  + role (owner/member)  │
                    └────────────┬────────────┘
                                 │
                                 │ n..1
                                 ↓
                    ┌─────────────────────────┐
                    │       Family            │
                    │  (家庭，多租户边界)      │
                    └─┬───────┬─────┬─────┬───┘
                      │       │     │     │
              ┌───────┘       │     │     └─────────────┐
              │ 1..n          │ 1..n│ 1..n              │
              ↓               │     ↓                   ↓
      ┌──────────────┐        │  ┌──────────┐    ┌──────────┐
      │   Account    │        │  │  Budget  │    │   Goal   │
      │ 个人/家庭账户 │        │  │  月度预算 │    │ 目标统一  │
      └──────┬───────┘        │  └──────────┘    └────┬─────┘
             │                │                        │
             │ 1..n           │                        │ 1..n
             ↓                │                        ↓
      ┌──────────────────────────┐               ┌──────────────────┐
      │      Transaction          │               │ GoalContribution │
      │   ╔══════════════╗       │               │   单笔存入流水    │
      │   ║ 核心实体       ║       │               └──────────┬───────┘
      │   ║ amount        ║       │                          │
      │   ║ category_id   ║───────┼─────────────────────────┘
      │   ║ scope         ║       │
      │   ║ is_internal   ║       │
      │   ║ owner_user_id ║       │      ┌──────────────────────┐
      │   ║ family_id     ║       │      │ GoalAllocation       │
      │   ╚══════════════╝       │      │ 单次分配（一笔节省  │
      └──┬─────────────┬─────────┘      │  → 多个 Goal 加多少）│
         │             │                 └──────────────────────┘
         │ n..1        │ n..1
         ↓             ↓
   ┌──────────┐   ┌─────────────────┐
   │ Category │   │ DedupDecision   │
   │ 分类     │   │ 去重决策审计     │
   └──────────┘   └─────────────────┘
```

### 3.2 分析与报告域

```
      ┌──────────────────┐         ┌──────────────────┐
      │  MonthlyReport   │         │   ChatThread     │
      │  (月报，P0-5a)   │         │ (对话会话, P0-5b)│
      └────────┬─────────┘         └────────┬─────────┘
               │                            │
       ┌───────┴───────┐                   │ 1..n
       │ 1..n          │ 1..n              ↓
       ↓               ↓             ┌──────────────┐
   ┌──────────┐  ┌──────────┐       │ ChatMessage  │
   │ Insight  │  │  Advice  │       └──────────────┘
   └──────────┘  └────┬─────┘
                      │
                      │ 1..1 (用户反馈)
                      ↓
                ┌──────────────────┐
                │ AdviceFeedback   │
                │ + 30 天回测       │
                └──────────────────┘
```

### 3.3 通知与调度域

```
      ┌──────────────────────────┐         ┌──────────────────┐
      │ NotificationPreference   │         │ ScheduledJob     │
      │ 用户通知偏好              │         │ APScheduler 自管 │
      └──────────────────────────┘         └──────────────────┘

      ┌──────────────────┐
      │  Notification    │
      │  应用内通知       │
      └──────────────────┘
```

### 3.4 可观测与记忆域

```
      ┌──────────────────┐  ┌──────────────────┐
      │   AuditLog       │  │  AgentTrace      │
      │   关键操作审计    │  │  Agent 调用轨迹  │
      └──────────────────┘  └──────────────────┘

      ┌──────────────────┐  📋 = MVP schema 预留
      │ langgraph_checkpoint│ ← LangGraph 自管
      └──────────────────┘
      ┌──────────────────┐
      │ 📋 MemoryEvent   │ ← Episodic Memory (V1.5)
      └──────────────────┘
      ┌──────────────────┐
      │ 📋 UserProfile   │ ← Semantic Memory (V1.5)
      └──────────────────┘
      ┌──────────────────┐
      │ 📋PerceptualTrace│ ← Perceptual Memory (V1.5)
      └──────────────────┘
```

### 3.5 关键关系澄清

#### 澄清 1：User × Family × FamilyMember 三角关系

```
User      ┌──── 一个用户可以是 0 个或 1 个家庭的成员（V2 才支持多家庭）
   ↓
FamilyMember  ┌── 中间表：User × Family + role
   ↓
Family    ┌──── 一个家庭可以有 N 个成员
```

**为什么用中间表**：
- 关系语义上是 N:M（虽然 MVP 限制 1:N，数据模型支持 V2 多家庭）
- `role` 字段是关系上的属性，不属于 User 也不属于 Family

#### 澄清 2：Transaction 的 scope 字段

```
Transaction.scope = "personal" | "family"
Transaction.owner_user_id = 哪个用户的（personal 时必填）
Transaction.family_id = 属于哪个家庭

视图规则：
- 个人账本: WHERE owner_user_id = current_user
- 家庭账本: WHERE scope = "family" AND family_id = current_family
            AND is_internal_transfer = false
```

#### 澄清 3：Goal 与 GoalContribution 与 Transaction 的三角

```
Goal (相机基金 ¥3000)
   │
   │ 1..n
   ↓
GoalContribution (5/3 存入 ¥200)
   │
   │ 1..1 (可选)
   ↓
Transaction (与之对应的"虚拟支出"交易)
```

**为什么要有 GoalContribution 而不是直接用 Transaction**：

1. Transaction 是用户对外的真实交易；GoalContribution 是用户对内的"心理账户"分配
2. 一笔 GoalAllocation（"今天省 50 → 5 个目标各加 10/15/..."）会产生 5 条 GoalContribution，但只有 0 或 1 笔真实 Transaction 关联
3. 简历价值：能讲"心理账户与现实账户的双层建模"——金融行为学的工程实现

#### 澄清 4：Budget 没有显式的 Execution 表

预算执行情况（"已花 ¥1234 / 总 ¥2000"）通过对 Transaction 的实时聚合查询得出，**不需要额外的 BudgetExecution 表**。可选用物化视图（Materialized View）做性能优化，但 MVP 阶段直接查询即可。

---

## 4. 域 1：身份与权限

5 张表：users / families / family_members / invitations / auth_sessions

### 4.1 users

**用途**：用户账号。multi_tenant 模式下含邮箱密码，single_family 模式下可能仅含 display_name。

```python
# src/infrastructure/persistence/models/user.py
from datetime import datetime
from typing import Optional
from uuid import UUID
from sqlalchemy import String, Boolean, DateTime, Index, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from .base import Base, uuid7_default

class UserModel(Base):
    """用户账号"""
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    # 认证字段（multi_tenant 模式下使用）
    email: Mapped[Optional[str]] = mapped_column(
        String(255), unique=True, nullable=True,
    )
    password_hash: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
    )

    # 显示信息
    display_name: Mapped[str] = mapped_column(String(100))
    avatar_url: Mapped[Optional[str]] = mapped_column(String(512), default=None)

    # 状态
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    email_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None
    )

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        Index(
            "ix_users_email_active",
            "email", "is_active",
            postgresql_where="deleted_at IS NULL",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| email/password 可空 | single_family 模式下不强制 |
| display_name 必填 | "爸爸"、"妈妈"等家庭成员标识 |
| Partial index | 仅对未删除用户的 email 建索引 |
| 软删除 | 业务核心数据，遵循混合删除策略 |

---

### 4.2 families

**用途**：家庭实体（多租户边界）。所有家庭级数据通过 family_id 隔离。

```python
class FamilyModel(Base):
    """家庭（多租户边界）"""
    __tablename__ = "families"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    name: Mapped[str] = mapped_column(String(100))
    icon: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    color: Mapped[Optional[str]] = mapped_column(String(20), default=None)

    # 业务设置（JSONB 灵活扩展）
    settings: Mapped[dict] = mapped_column(
        JSONB, default={}, server_default="{}",
    )

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )
```

**`settings` JSONB 示例**：

```json
{
  "default_currency": "CNY",
  "default_categories": ["餐饮", "交通", ...],
  "fiscal_month_start_day": 1
}
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| settings JSONB | 家庭级配置灵活扩展，避免频繁 schema 迁移 |
| 不存 member_count | 通过 FamilyMember 表实时计算，避免冗余不一致 |

---

### 4.3 family_members

**用途**：User × Family 中间表，含角色（owner/member）。

```python
class FamilyMemberModel(Base):
    """User × Family 关系（含角色）"""
    __tablename__ = "family_members"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(String(20), nullable=False)
    # role: "owner" | "member"

    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('owner', 'member')",
            name="ck_family_member_role",
        ),
        # 业务约束: 一个用户在一个家庭中最多有一条活跃记录
        Index(
            "ix_family_member_unique_active",
            "user_id", "family_id",
            unique=True,
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_family_member_family", "family_id",
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_family_member_user", "user_id",
            postgresql_where="deleted_at IS NULL",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| CASCADE | 用户/家庭硬删时级联（实际不会触发，因为软删除）|
| CheckConstraint | 数据库层强制 role 只能是 owner/member |
| Unique partial index | 一个用户在一个家庭只能有一个活跃身份 |
| 双向索引 | family_id 和 user_id 各自建索引 |

---

### 4.4 invitations

**用途**：家庭邀请记录，支持邀请码 + 邀请链接两种方式。

```python
class InvitationModel(Base):
    """家庭邀请（邀请码 + 邀请链接）"""
    __tablename__ = "invitations"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False,
    )
    invited_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # 邀请凭证
    invite_code: Mapped[str] = mapped_column(
        String(8), unique=True, nullable=False, index=True,
    )
    invite_token: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True,
    )

    # 状态机
    status: Mapped[str] = mapped_column(
        String(20), default="pending", nullable=False,
    )
    # status: "pending" | "accepted" | "expired" | "revoked"

    # 期限
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    accepted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )
    accepted_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'accepted', 'expired', 'revoked')",
            name="ck_invitation_status",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| invite_code + invite_token 同存 | 短码（面对面输入）+ 长链接（远程分享） |
| 6 位字母数字混合 invite_code | 决策 P3-1.1 |
| 7 天有效期 | 决策 P3-1.2 |
| 状态机 | pending → (accepted/expired/revoked) |
| 不软删除 | 审计性质，过期记录保留 |

---

### 4.5 auth_sessions

**用途**：JWT refresh token 持久化。Access token 是无状态 JWT，无需存储。

```python
class AuthSessionModel(Base):
    """JWT refresh token 会话"""
    __tablename__ = "auth_sessions"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Refresh token (存哈希,不存原文)
    refresh_token_hash: Mapped[str] = mapped_column(
        String(64),  # SHA256 hex
        unique=True, nullable=False,
    )

    # 客户端元数据
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), default=None)
    user_agent: Mapped[Optional[str]] = mapped_column(String(500), default=None)

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    last_used_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    __table_args__ = (
        Index(
            "ix_auth_session_user_active",
            "user_id",
            postgresql_where="revoked_at IS NULL",
        ),
        Index("ix_auth_session_expires", "expires_at"),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| 存 hash 不存原文 | 安全基本功，数据库泄露不会直接泄露 token |
| 30 天有效期 | 决策 DM-009 |
| last_used_at | "登出所有设备"时识别哪些 session 在用 |
| 硬删除 | 辅助数据无恢复价值 |

---

## 5. 域 2：账本与交易

7 张表：categories / accounts / transactions / transaction_tags / category_corrections / dedup_decisions

这是项目的**核心域**，每张表都很重要。

### 5.1 categories

**用途**：交易分类。系统预设 + 家庭自定义两级。

```python
from pgvector.sqlalchemy import Vector

class CategoryModel(Base):
    """交易分类"""
    __tablename__ = "categories"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    # 多租户（NULL 表示系统预设，所有家庭共享）
    family_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )

    name: Mapped[str] = mapped_column(String(50), nullable=False)
    icon: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    color: Mapped[Optional[str]] = mapped_column(String(20), default=None)

    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    # kind: "expense" | "income" | "transfer"

    # 多级标签预留（MVP 不强制）
    parent_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )

    is_system: Mapped[bool] = mapped_column(Boolean, default=False)

    # Embedding（智能分类去重，决策 3.3.1）
    name_embedding: Mapped[Optional[list[float]]] = mapped_column(
        Vector(1024), nullable=True,
    )

    display_order: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "kind IN ('expense', 'income', 'transfer')",
            name="ck_category_kind",
        ),
        Index(
            "ix_category_unique_name_per_family",
            "family_id", "name", "kind",
            unique=True,
            postgresql_where="deleted_at IS NULL",
        ),
        # HNSW 向量索引（决策 3.3.1 embedding 去重）
        Index(
            "ix_category_name_embedding",
            "name_embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"name_embedding": "vector_cosine_ops"},
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| family_id 可空 | NULL = 系统预设，所有家庭共享，避免每家复制 |
| name_embedding | 决策 3.3.1：新建分类时通过余弦相似度查重 |
| HNSW 索引 | pgvector 0.5+ 性能最强（M=16, ef_construction=64） |

**业务规则**：
- 创建新分类时先做 embedding 检索（阈值 0.85），相似则提示归入已有
- 系统级分类（is_system=true）不可删除

---

### 5.2 accounts

**用途**：账户实体（个人/家庭，可能映射到现实银行卡或虚拟账户）。

```python
class AccountModel(Base):
    """账户"""
    __tablename__ = "accounts"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    # scope: "personal" | "family"

    owner_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    account_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # account_type: "cash" | "bank" | "credit_card" | "alipay" | "wechat" | "other"

    currency: Mapped[str] = mapped_column(String(10), default="CNY", nullable=False)

    # 加密存储（PRD P0-11 数据加密）
    account_identifier: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
    )

    # 余额缓存（避免每次 SUM 交易求和）
    cached_balance: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    cached_balance_updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )

    icon: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    color: Mapped[Optional[str]] = mapped_column(String(20), default=None)
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "scope IN ('personal', 'family')",
            name="ck_account_scope",
        ),
        CheckConstraint(
            "account_type IN ('cash', 'bank', 'credit_card', "
            "'alipay', 'wechat', 'other')",
            name="ck_account_type",
        ),
        CheckConstraint(
            "(scope = 'family') OR "
            "(scope = 'personal' AND owner_user_id IS NOT NULL)",
            name="ck_account_personal_must_have_owner",
        ),
        Index(
            "ix_account_family_scope",
            "family_id", "scope",
            postgresql_where="deleted_at IS NULL",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| scope + owner_user_id 组合 | personal 必须有 owner（CheckConstraint 强制） |
| account_identifier 加密字段 | 银行卡尾号等敏感信息 AES-256 加密 |
| cached_balance 字段 | 决策 DM-010：避免每次 SUM 交易，每次创建/修改交易后同步更新 |
| is_archived 而非删除 | 用户停用账户但保留历史交易关联 |

**业务规则**：
- 创建 Transaction 时同步更新 cached_balance
- 后台定时任务每日对账一次

---

### 5.3 transactions ⭐

**用途**：核心交易表。整个系统最重要的表。

```python
class TransactionModel(Base):
    """核心交易表"""
    __tablename__ = "transactions"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    # scope: "personal" | "family"

    owner_user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )

    account_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )

    # 核心金融字段
    amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False,
    )
    # amount 符号约定:
    # - expense: 负数 (-38.00)
    # - income:  正数 (+5000.00)

    currency: Mapped[str] = mapped_column(String(10), default="CNY", nullable=False)

    category_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )

    # 业务时间（用户输入的"今天"、截图时间）
    transaction_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True,
    )

    description: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    merchant: Mapped[Optional[str]] = mapped_column(
        String(200), default=None, index=True,
    )

    # 内部转账标记（家庭内部转账不计入家庭总收支）
    is_internal_transfer: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False,
    )

    # 转账目标账户（仅 transfer 时有效）
    transfer_to_account_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=True,
    )

    # 输入来源
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    # source: "text" | "voice" | "image" | "csv_import" | "manual"

    # Agent 抽取置信度（HITL 触发）
    extraction_confidence: Mapped[Optional[float]] = mapped_column(
        Float, default=None,
    )
    user_confirmed: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False,
    )

    # 截图来源
    source_image_path: Mapped[Optional[str]] = mapped_column(
        String(512), default=None,
    )

    # 元数据（VLM raw response 等）
    metadata_json: Mapped[dict] = mapped_column(
        JSONB, default={}, server_default="{}",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "scope IN ('personal', 'family')",
            name="ck_transaction_scope",
        ),
        CheckConstraint(
            "source IN ('text', 'voice', 'image', 'csv_import', 'manual')",
            name="ck_transaction_source",
        ),
        CheckConstraint(
            "(transfer_to_account_id IS NULL) OR "
            "(transfer_to_account_id != account_id)",
            name="ck_transaction_transfer_different_account",
        ),
        CheckConstraint(
            "extraction_confidence IS NULL OR "
            "(extraction_confidence >= 0 AND extraction_confidence <= 1)",
            name="ck_transaction_confidence_range",
        ),

        # 5 个关键索引（性能命脉）
        Index(
            "ix_transaction_family_time",
            "family_id", "transaction_time",
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_transaction_owner_time",
            "owner_user_id", "transaction_time",
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_transaction_family_aggregable",
            "family_id", "transaction_time", "category_id",
            postgresql_where=(
                "deleted_at IS NULL AND is_internal_transfer = false"
            ),
        ),
        Index(
            "ix_transaction_dedup_lookup",
            "family_id", "amount", "transaction_time",
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_transaction_merchant",
            "family_id", "merchant", "transaction_time",
            postgresql_where=(
                "deleted_at IS NULL AND merchant IS NOT NULL"
            ),
        ),
    )
```

**关键设计点**：

| 设计点 | 说明 |
|---|---|
| amount NUMERIC(15,2) | 决策 DM-002，避免浮点 |
| amount 符号约定 | 支出负数、收入正数。SUM 直接得净收支 |
| transaction_time vs created_at | 业务时间 vs 系统时间分离 |
| source 字段 | 评估 Agent 抽取效果时按 source 分组 |
| extraction_confidence | HITL 触发条件 |
| is_internal_transfer | 家庭聚合时通过 partial index 直接过滤 |
| metadata_json | VLM raw response 等，便于评估 |
| 5 个关键索引 | 每个对应一类高频查询模式 |

**业务规则**（应用层 + CheckConstraint）：

1. 转账类必须有 `transfer_to_account_id`
2. 收入 amount > 0，支出 amount < 0
3. personal scope 的交易，account.scope 也应为 personal
4. confidence < 0.7 时 user_confirmed = false（HITL）

---

### 5.4 transaction_tags

**用途**：交易标签的多对多关系。

```python
class TransactionTagModel(Base):
    """交易标签（多对多）"""
    __tablename__ = "transaction_tags"

    transaction_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag: Mapped[str] = mapped_column(String(50), primary_key=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    __table_args__ = (
        Index("ix_transaction_tag_lookup", "tag"),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| 复合主键 | (transaction_id + tag) |
| 不存 family_id | 通过 transaction 间接隔离 |
| 极简 | MVP 不强用，schema 预留 |

---

### 5.5 category_corrections

**用途**：用户对 Agent 分类的修正记录（决策 3.3.1 反馈学习闭环）。

```python
class CategoryCorrectionModel(Base):
    """用户分类修正记录"""
    __tablename__ = "category_corrections"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    transaction_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    corrected_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    original_category_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    corrected_category_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )

    # Agent 上下文（用于离线分析）
    original_input: Mapped[str] = mapped_column(String(500), nullable=False)
    original_confidence: Mapped[Optional[float]] = mapped_column(
        Float, default=None,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    # 不软删除——审计性质
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| 不软删除 | 审计性质，保留所有反馈数据用于 V1.5 模型迭代 |
| original_input 冗余 | 即使原 Transaction 被删，反馈数据仍可分析 |

**用途**（决策 3.3.1 反馈闭环）：
- 离线脚本每周分析高频修正模式
- V1.5 升级时这些数据可直接用于 prompt 优化

---

### 5.6 dedup_decisions

**用途**：去重决策审计（P0-12）。仅记录"触发了去重对话框"的场景。

```python
class DedupDecisionModel(Base):
    """去重决策审计"""
    __tablename__ = "dedup_decisions"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    triggered_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # 候选交易
    candidate_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False,
    )
    candidate_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    candidate_merchant: Mapped[Optional[str]] = mapped_column(
        String(200), default=None,
    )

    # 命中的"原交易"
    matched_transaction_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
    )

    # 用户决策
    user_decision: Mapped[str] = mapped_column(String(30), nullable=False)
    # user_decision: "skip" | "add_anyway" | "mark_internal_transfer"

    # 创建结果
    resulting_transaction_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "user_decision IN ('skip', 'add_anyway', 'mark_internal_transfer')",
            name="ck_dedup_decision",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| 仅记录触发场景 | 静默通过的交易不记录（节省存储）|
| user_decision 三态 | 对应 PRD 4.1.3 用户选项 |
| 双向关联 | 原交易 + 新交易，便于 V1.5 改进算法 |
| 不软删除 | 审计性质 |

---

## 6. 域 3：预算

1 张表：budgets

### 6.1 budgets

**用途**：月度预算（按分类或总预算）。

```python
class BudgetModel(Base):
    """月度预算"""
    __tablename__ = "budgets"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    # scope: "personal" | "family"

    owner_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )

    # 预算分类（NULL 表示总预算）
    category_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=True, index=True,
    )

    period_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # period_type: "monthly" | "weekly"  (MVP 仅 monthly)

    period_year: Mapped[int] = mapped_column(Integer, nullable=False)
    period_month: Mapped[int] = mapped_column(Integer, nullable=False)

    amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False,
    )

    source: Mapped[str] = mapped_column(
        String(20), default="manual", nullable=False,
    )
    # source: "manual" | "rolled_over" | "agent_suggested"

    notes: Mapped[Optional[str]] = mapped_column(String(500), default=None)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "scope IN ('personal', 'family')",
            name="ck_budget_scope",
        ),
        CheckConstraint(
            "period_type IN ('monthly', 'weekly')",
            name="ck_budget_period_type",
        ),
        CheckConstraint(
            "source IN ('manual', 'rolled_over', 'agent_suggested')",
            name="ck_budget_source",
        ),
        CheckConstraint(
            "amount > 0", name="ck_budget_amount_positive",
        ),
        CheckConstraint(
            "(scope = 'family') OR "
            "(scope = 'personal' AND owner_user_id IS NOT NULL)",
            name="ck_budget_personal_must_have_owner",
        ),
        CheckConstraint(
            "period_month >= 1 AND period_month <= 12",
            name="ck_budget_month_range",
        ),
        Index(
            "ix_budget_unique_per_period",
            "family_id", "scope", "owner_user_id", "category_id",
            "period_year", "period_month",
            unique=True,
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_budget_period_lookup",
            "family_id", "period_year", "period_month",
            postgresql_where="deleted_at IS NULL",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| category_id 可空 | NULL = 总预算，非 NULL = 分类预算 |
| period_year + period_month 拆分 | 不存日期，便于按月查询 |
| source 字段 | 区分用户手动 / 上月滚动 / Agent 建议 |
| 唯一约束 | 防止同周期同分类重复 |

**业务规则**：
- 预算执行（已花多少）通过 Transaction 实时聚合，不存入 Budget 表
- 月初自动 rollover 任务

---

## 7. 域 4：愿望与储蓄

3 张表：goals / goal_allocations / goal_contributions

### 7.1 Goal 系统的领域建模

Goal 三表是 Planner Agent 的数据基础。关系如下：

```
Goal (静态目标定义)
   │  - target_amount: 目标金额
   │  - current_amount: 当前已存（缓存）
   │  - allocation_weight: 分配权重
   │
   │ 1..n
   ↓
GoalAllocation (单次分配批次)
   │  - source_amount: 50.00
   │  - allocation_strategy: "proportional"
   │  - 关联 N 条 Contribution
   │
   │ 1..n
   ↓
GoalContribution (单条目标存入流水)
   - amount: 10.00
   - allocation_id: 来自哪次分配（可空：手动直接存入）
   - transaction_id: 关联的真实交易（可空：心理账户分配）
```

**为什么三表分开**：

| 不分会出什么问题 | 三表分开的好处 |
|---|---|
| 用户问"这个 50 元怎么分的" | 直接查 GoalAllocation 看 N 条 Contribution |
| 用户问"相机基金的所有存入" | 直接查 Goal → Contributions 时间序 |
| 一笔分配回滚 | 撤销 Allocation 自动级联 Contribution |
| 单独存入不要 Allocation | Contribution.allocation_id 可空 |

---

### 7.2 goals

**用途**：目标统一抽象（愿望/短期储蓄/长期储蓄/应急金）。

```python
class GoalModel(Base):
    """目标（统一抽象愿望/储蓄/应急金）"""
    __tablename__ = "goals"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    owner_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(
        String(1000), default=None,
    )

    goal_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # goal_type: "wish" | "short_term_saving" | "long_term_saving" | "emergency_fund"

    target_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False,
    )

    # 当前已存（缓存字段）
    current_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    current_amount_updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )

    target_date: Mapped[Optional[date]] = mapped_column(Date, default=None)

    # 优先级（用于 priority 分配策略）
    priority: Mapped[int] = mapped_column(Integer, default=3, nullable=False)

    # 分配权重（用于 proportional 分配策略）
    allocation_weight: Mapped[int] = mapped_column(
        Integer, default=10, nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False,
    )
    # status: "active" | "paused" | "completed" | "abandoned"

    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )

    icon: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    color: Mapped[Optional[str]] = mapped_column(String(20), default=None)
    display_order: Mapped[int] = mapped_column(Integer, default=0)

    # 元数据（应急金等扩展字段）
    metadata_json: Mapped[dict] = mapped_column(
        JSONB, default={}, server_default="{}",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "scope IN ('personal', 'family')",
            name="ck_goal_scope",
        ),
        CheckConstraint(
            "goal_type IN ('wish', 'short_term_saving', "
            "'long_term_saving', 'emergency_fund')",
            name="ck_goal_type",
        ),
        CheckConstraint(
            "status IN ('active', 'paused', 'completed', 'abandoned')",
            name="ck_goal_status",
        ),
        CheckConstraint(
            "target_amount > 0", name="ck_goal_target_positive",
        ),
        CheckConstraint(
            "current_amount >= 0", name="ck_goal_current_non_negative",
        ),
        CheckConstraint(
            "priority BETWEEN 1 AND 5", name="ck_goal_priority_range",
        ),
        CheckConstraint(
            "allocation_weight > 0", name="ck_goal_weight_positive",
        ),
        CheckConstraint(
            "(scope = 'family') OR "
            "(scope = 'personal' AND owner_user_id IS NOT NULL)",
            name="ck_goal_personal_must_have_owner",
        ),
        Index(
            "ix_goal_family_active",
            "family_id", "status",
            postgresql_where=(
                "deleted_at IS NULL AND status = 'active'"
            ),
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| current_amount 缓存 | 避免每次 SUM contributions |
| priority + allocation_weight 同存 | MVP 仅 proportional，V1.5 加 priority/date_driven |
| metadata_json 扩展 | 应急金 target_months 等动态字段 |
| emergency_fund 特殊 | target_amount 由月均支出 × target_months 动态计算（V1.5 启用）|

---

### 7.3 goal_allocations

**用途**：单次资金分配批次（一笔节省 → 多个 Goal）。

```python
class GoalAllocationModel(Base):
    """单次资金分配批次"""
    __tablename__ = "goal_allocations"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    triggered_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    source_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False,
    )

    source_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # source_type: "manual" | "budget_surplus" | "income" | "windfall"

    source_transaction_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
    )

    strategy: Mapped[str] = mapped_column(String(30), nullable=False)
    # strategy: "proportional" | "priority" | "date_driven" | "manual_override"

    strategy_snapshot: Mapped[dict] = mapped_column(
        JSONB, default={}, server_default="{}",
    )

    notes: Mapped[Optional[str]] = mapped_column(String(500), default=None)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    # 软撤销（不真删）
    reverted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )
    reverted_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint(
            "source_type IN ('manual', 'budget_surplus', 'income', 'windfall')",
            name="ck_allocation_source_type",
        ),
        CheckConstraint(
            "strategy IN ('proportional', 'priority', "
            "'date_driven', 'manual_override')",
            name="ck_allocation_strategy",
        ),
        CheckConstraint(
            "source_amount > 0", name="ck_allocation_amount_positive",
        ),
        Index(
            "ix_allocation_family_time",
            "family_id", "created_at",
            postgresql_where="reverted_at IS NULL",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| source_type 4 种 | PRD 决策：主动存入/预算结余/收入/意外 |
| strategy_snapshot JSONB | 记录分配时的权重快照，复现历史分配 |
| reverted_at 软撤销 | 不真删，记录保留 |

**业务规则**：
- 创建 Allocation 同时事务性创建多条 Contribution
- 撤销 Allocation: 标记 reverted_at + 删除关联 Contribution + 反向更新 Goal.current_amount

---

### 7.4 goal_contributions

**用途**：单条目标存入流水。每次 Goal.current_amount 增加，必有一条 Contribution。

```python
class GoalContributionModel(Base):
    """单条目标存入流水"""
    __tablename__ = "goal_contributions"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    goal_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("goals.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    # 多租户冗余（避免 JOIN）
    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    allocation_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("goal_allocations.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )

    transaction_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False,
    )

    contribution_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # contribution_type: "deposit" | "withdraw" | "adjustment" | "completion_release"

    notes: Mapped[Optional[str]] = mapped_column(String(500), default=None)

    created_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "contribution_type IN ('deposit', 'withdraw', "
            "'adjustment', 'completion_release')",
            name="ck_contribution_type",
        ),
        Index(
            "ix_contribution_goal_time",
            "goal_id", "created_at",
        ),
        Index(
            "ix_contribution_family_time",
            "family_id", "created_at",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| amount 可正可负 | 配合 contribution_type 表达不同操作 |
| family_id 冗余 | 避免每次 JOIN goals（性能优化）|
| allocation_id 可空 | 用户单独存入某 Goal 时为空 |
| transaction_id 可空 | 心理账户分配无真实交易 |
| 不软删除 | 历史流水永久保留，撤销通过反向 contribution |
| completion_release | Goal 完成后剩余资金的释放记录 |

---

## 8. 域 5：分析与报告

6 张表：monthly_reports / insights / advice / advice_feedback / chat_threads / chat_messages

### 8.1 报告三层拆分

```
┌──────────────────────────────────────────────────┐
│              MonthlyReport                        │
│  报告主体（5 月月报）                              │
└──────────────────────────────────────────────────┘
        │                          │
        │ 1..n (Top 3 异常)         │ 1..n (1-3 条建议)
        ↓                          ↓
┌──────────────┐            ┌──────────────┐
│   Insight    │            │   Advice     │
└──────────────┘            └──────┬───────┘
                                   │
                                   │ 1..1
                                   ↓
                            ┌──────────────────┐
                            │ AdviceFeedback   │
                            │ + 30 天回测       │
                            └──────────────────┘
```

### 8.2 monthly_reports

```python
class MonthlyReportModel(Base):
    """月度报告主体"""
    __tablename__ = "monthly_reports"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    owner_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )

    period_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # period_type: "weekly" | "monthly" | "quarterly" | "yearly"

    period_year: Mapped[int] = mapped_column(Integer, nullable=False)
    period_month: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # 关键数字（缓存）
    total_income: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"),
    )
    total_expense: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"),
    )
    net_savings: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"),
    )
    saving_rate: Mapped[Optional[float]] = mapped_column(Float, default=None)

    # 完整报告
    markdown_content: Mapped[str] = mapped_column(Text, nullable=False)

    chart_specs: Mapped[list[dict]] = mapped_column(
        JSONB, default=list, server_default="[]",
    )

    generation_metadata: Mapped[dict] = mapped_column(
        JSONB, default={}, server_default="{}",
    )

    status: Mapped[str] = mapped_column(
        String(20), default="generated", nullable=False,
    )
    # status: "generating" | "generated" | "published" | "failed"

    notified_in_app_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )
    notified_email_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )
    first_read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "scope IN ('personal', 'family')",
            name="ck_report_scope",
        ),
        CheckConstraint(
            "period_type IN ('weekly', 'monthly', 'quarterly', 'yearly')",
            name="ck_report_period_type",
        ),
        CheckConstraint(
            "status IN ('generating', 'generated', 'published', 'failed')",
            name="ck_report_status",
        ),
        Index(
            "ix_report_unique_per_period",
            "family_id", "scope", "owner_user_id",
            "period_type", "period_year", "period_month",
            unique=True,
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_report_family_time",
            "family_id", "period_year", "period_month",
            postgresql_where="deleted_at IS NULL",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| 缓存关键数字 | total_income/expense/savings 直接存，首页摘要不解析 markdown |
| markdown_content | Agent 生成的最终文本 |
| chart_specs JSONB | 图表配置（前端按需渲染） |
| generation_metadata | tokens/模型/langfuse_trace_id |
| first_read_at | 产品指标：报告打开率 |
| 多渠道推送时间分开 | 排查"邮件没收到"问题 |

---

### 8.3 insights

```python
class InsightModel(Base):
    """报告中的单条洞察"""
    __tablename__ = "insights"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    report_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("monthly_reports.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    insight_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # insight_type: "category_anomaly" | "merchant_anomaly" |
    #               "trend_change" | "goal_progress" | "saving_pattern"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    severity: Mapped[str] = mapped_column(
        String(20), default="info", nullable=False,
    )
    # severity: "info" | "warning" | "alert"

    significance_score: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False,
    )

    related_data: Mapped[dict] = mapped_column(
        JSONB, default={}, server_default="{}",
    )

    display_order: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "insight_type IN ('category_anomaly', 'merchant_anomaly', "
            "'trend_change', 'goal_progress', 'saving_pattern')",
            name="ck_insight_type",
        ),
        CheckConstraint(
            "severity IN ('info', 'warning', 'alert')",
            name="ck_insight_severity",
        ),
        Index(
            "ix_insight_report_order",
            "report_id", "display_order",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| insight_type 5 类 | 聚合分析"哪类洞察对用户最有价值" |
| severity 三态 | 前端按色彩区分 |
| significance_score | 显著性评分排序 |
| related_data JSONB | 结构化数据，便于 drill-down |

---

### 8.4 advice

```python
class AdviceModel(Base):
    """报告中的单条建议"""
    __tablename__ = "advice"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    report_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("monthly_reports.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    advice_type: Mapped[str] = mapped_column(String(40), nullable=False)
    # advice_type: 7 种枚举值

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    expected_impact: Mapped[Optional[str]] = mapped_column(
        String(500), default=None,
    )
    expected_amount_impact: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), default=None,
    )

    # 结构化行动（一键执行）
    action: Mapped[Optional[dict]] = mapped_column(JSONB, default=None)

    priority: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "advice_type IN ('reduce_category_spending', 'set_budget', "
            "'increase_saving_rate', 'review_goal_priority', "
            "'build_emergency_fund', 'diversify_investment', 'general')",
            name="ck_advice_type",
        ),
        CheckConstraint(
            "priority BETWEEN 1 AND 5",
            name="ck_advice_priority_range",
        ),
        Index(
            "ix_advice_report_order",
            "report_id", "display_order",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| advice_type 7 类 | 聚合分析哪类建议最受欢迎 |
| expected_amount_impact | 数值化预期，30 天后对比实际效果 |
| action JSONB | 结构化行动，前端可生成"一键执行"按钮 |

---

### 8.5 advice_feedback

```python
class AdviceFeedbackModel(Base):
    """用户对建议的反馈 + 30 天回测"""
    __tablename__ = "advice_feedback"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    advice_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("advice.id", ondelete="CASCADE"),
        nullable=False, unique=True,  # 一对一
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    feedback_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    # decision: "accepted" | "ignored" | "dismissed"

    decision_made_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    user_notes: Mapped[Optional[str]] = mapped_column(
        String(500), default=None,
    )

    # 30 天回测
    backtest_completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )
    actual_amount_impact: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), default=None,
    )
    effectiveness_score: Mapped[Optional[float]] = mapped_column(
        Float, default=None,
    )
    backtest_metadata: Mapped[dict] = mapped_column(
        JSONB, default={}, server_default="{}",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "decision IN ('accepted', 'ignored', 'dismissed')",
            name="ck_feedback_decision",
        ),
        CheckConstraint(
            "effectiveness_score IS NULL OR "
            "(effectiveness_score >= 0 AND effectiveness_score <= 1)",
            name="ck_feedback_score_range",
        ),
        Index(
            "ix_feedback_pending_backtest",
            "decision_made_at",
            postgresql_where=(
                "decision = 'accepted' AND backtest_completed_at IS NULL"
            ),
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| advice_id UNIQUE | 一对一，最新反馈覆盖 |
| decision 三态 | accepted/ignored/dismissed 驱动 Self-Improving 学习 |
| Partial index | 定时任务高效找出"已采纳但未回测"的反馈 |

**业务流程**：

1. 月报推送 → 用户点"采纳" → `decision='accepted'`
2. 30 天后定时任务扫描 `decision='accepted' AND backtest_completed_at IS NULL`
3. 计算实际效果（对比 expected vs actual）
4. 写入 `effectiveness_score` 并 push 到 Langfuse trace

---

### 8.6 chat_threads

```python
class ChatThreadModel(Base):
    """对话会话"""
    __tablename__ = "chat_threads"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    # LangGraph 整合
    langgraph_thread_id: Mapped[str] = mapped_column(
        String(128),
        nullable=False, unique=True, index=True,
    )

    session_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # session_type: "analyst" | "bookkeeper" | "planner"

    title: Mapped[Optional[str]] = mapped_column(String(200), default=None)

    # 统计字段（缓存）
    message_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
    )
    last_message_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "session_type IN ('analyst', 'bookkeeper', 'planner')",
            name="ck_thread_session_type",
        ),
        Index(
            "ix_thread_user_recent",
            "user_id", "last_message_at",
            postgresql_where="deleted_at IS NULL",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| langgraph_thread_id | 与 LangGraph PostgresSaver 对齐，可双向查询 |
| message_count + last_message_at 缓存 | 列表展示无需查 ChatMessage |
| title 可空 | 首次创建空，首条消息后用 LLM 生成（类似 ChatGPT） |

---

### 8.7 chat_messages

```python
class ChatMessageModel(Base):
    """对话消息（应用层友好版本）"""
    __tablename__ = "chat_messages"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    thread_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("chat_threads.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    role: Mapped[str] = mapped_column(String(20), nullable=False)
    # role: "user" | "assistant" | "tool"

    content: Mapped[str] = mapped_column(Text, nullable=False)

    attachments: Mapped[list[dict]] = mapped_column(
        JSONB, default=list, server_default="[]",
    )

    metadata_json: Mapped[dict] = mapped_column(
        JSONB, default={}, server_default="{}",
    )

    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'assistant', 'tool')",
            name="ck_message_role",
        ),
        Index(
            "ix_message_thread_sequence",
            "thread_id", "sequence_number",
            unique=True,
        ),
        Index(
            "ix_message_thread_time",
            "thread_id", "created_at",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| role 三态 | user/assistant 标准对话；tool 单独标记便于 UI 折叠 |
| attachments JSONB | 图表、tool 输出等结构化附加 |
| metadata_json 含 langfuse_trace_id | 每条消息可追溯到 Langfuse |
| sequence_number | 比 created_at 更可靠的排序 |
| 30 天清理 | 决策 DM-012 |

---

## 9. 域 6：通知与调度

3 张表：notification_preferences / notifications / apscheduler_jobs

### 9.1 notification_preferences

```python
class NotificationPreferenceModel(Base):
    """用户通知偏好"""
    __tablename__ = "notification_preferences"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, unique=True,  # 一对一
    )

    # 通知渠道开关
    enabled_channels: Mapped[dict] = mapped_column(
        JSONB,
        default=lambda: {"in_app": True, "email": True},
        server_default='{"in_app": true, "email": true}',
    )

    # 报告 cron 配置
    report_schedules: Mapped[dict] = mapped_column(
        JSONB,
        default=lambda: {
            "weekly_report": {"enabled": True, "cron": "0 8 * * 1"},
            "monthly_report": {"enabled": True, "cron": "0 8 1 * *"},
        },
        server_default=(
            '{"weekly_report": {"enabled": true, "cron": "0 8 * * 1"}, '
            '"monthly_report": {"enabled": true, "cron": "0 8 1 * *"}}'
        ),
    )

    notification_email: Mapped[Optional[str]] = mapped_column(
        String(255), default=None,
    )

    timezone: Mapped[str] = mapped_column(
        String(50), default="Asia/Shanghai", nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| enabled_channels JSONB | 灵活添加渠道（V1.5 加 Telegram/微信） |
| report_schedules JSONB | 每个报告独立 cron（用户可自定义时间） |
| timezone 显式存 | APScheduler 触发时按用户时区转换 |

---

### 9.2 notifications

```python
class NotificationModel(Base):
    """应用内通知"""
    __tablename__ = "notifications"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    notification_type: Mapped[str] = mapped_column(String(40), nullable=False)
    # 8 种类型见前文

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    related_resource_type: Mapped[Optional[str]] = mapped_column(
        String(40), default=None,
    )
    related_resource_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True), default=None,
    )

    action_url: Mapped[Optional[str]] = mapped_column(
        String(512), default=None,
    )

    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "notification_type IN ('monthly_report_ready', "
            "'weekly_report_ready', 'anomaly_detected', "
            "'goal_milestone', 'goal_completed', 'budget_warning', "
            "'family_invitation', 'system')",
            name="ck_notification_type",
        ),
        Index(
            "ix_notification_unread",
            "user_id", "created_at",
            postgresql_where="read_at IS NULL",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| notification_type 8 类 | 覆盖 MVP 所有通知场景 |
| related_resource_type + id | 通用引用，避免每种类型一个外键 |
| read_at 时间戳 | 同时记录已读时间，产品分析用 |
| Partial index | 高频查询"未读数"性能保障 |
| 硬删除 | 已读 90 天后自动清理 |

---

### 9.3 apscheduler_jobs（自管表）

由 APScheduler 自动管理，不在 Alembic 中创建：

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore

jobstores = {"default": SQLAlchemyJobStore(url=DATABASE_URL)}
scheduler = AsyncIOScheduler(jobstores=jobstores)
```

| 字段 | 含义 |
|---|---|
| id | 任务 ID |
| next_run_time | 下次执行时间 |
| job_state | 序列化的任务状态（pickle） |

**业务规则**：
- 应用层不直接读写
- 通过 APScheduler API 添加/删除任务
- Alembic 迁移时跳过这张表（include_object 过滤）

---

## 10. 域 7：可观测性

2 张表：audit_logs / agent_traces

### 10.1 audit_logs

```python
class AuditLogModel(Base):
    """关键操作审计日志"""
    __tablename__ = "audit_logs"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    actor_user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )

    family_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )

    action: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
    )
    # action: "{resource}.{verb}" 命名规范
    # 例: "transaction.created" / "transaction.deleted" / "data.exported"

    resource_type: Mapped[Optional[str]] = mapped_column(
        String(40), default=None, index=True,
    )
    resource_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True), default=None, index=True,
    )

    details: Mapped[dict] = mapped_column(
        JSONB, default={}, server_default="{}",
    )

    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45), default=None,
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        String(500), default=None,
    )

    status: Mapped[str] = mapped_column(
        String(20), default="success", nullable=False,
    )
    # status: "success" | "failed"

    error_message: Mapped[Optional[str]] = mapped_column(Text, default=None)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('success', 'failed')",
            name="ck_audit_status",
        ),
        Index("ix_audit_actor_time", "actor_user_id", "created_at"),
        Index("ix_audit_family_time", "family_id", "created_at"),
        Index(
            "ix_audit_resource",
            "resource_type", "resource_id", "created_at",
        ),
    )
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| action 命名规范 | `{resource}.{verb}` 清晰可搜 |
| details JSONB | 含 before/after，支持变更追溯 |
| ip_address + user_agent | 异常行为检测 |
| failed 状态 | 同时记录失败操作 |
| 90 天后归档 | 审计法律要求，但避免无限增长 |

**MVP 阶段记录哪些操作**：

| 类别 | 操作 |
|---|---|
| 用户身份 | login / logout / password_changed |
| 家庭管理 | family.created / member_invited / member_joined / member_removed |
| 关键数据变更 | transaction.deleted / goal.deleted / family.deleted |
| 数据导出 | data.exported (P0-11) |
| 配置变更 | notification_preference.updated |

**不记录**：CRUD 中的常规创建/查询。

---

### 10.2 agent_traces

```python
class AgentTraceModel(Base):
    """Agent 调用轻量副本（主体在 Langfuse）"""
    __tablename__ = "agent_traces"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    langfuse_trace_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False, unique=True, index=True,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )

    agent_name: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
    )
    # agent_name: "supervisor" | "bookkeeper" | "analyst" | "planner"

    trigger_type: Mapped[str] = mapped_column(String(40), nullable=False)
    # trigger_type: "user_message" | "scheduled_job" | "webhook" ...

    related_resource_type: Mapped[Optional[str]] = mapped_column(
        String(40), default=None,
    )
    related_resource_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True), default=None,
    )

    # 性能指标
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None,
    )
    latency_ms: Mapped[Optional[int]] = mapped_column(Integer, default=None)

    # Token 使用
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_cost_cny: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 4), default=None,
    )

    llm_provider: Mapped[Optional[str]] = mapped_column(
        String(30), default=None,
    )
    llm_model: Mapped[Optional[str]] = mapped_column(
        String(100), default=None,
    )

    status: Mapped[str] = mapped_column(
        String(20), default="running", nullable=False,
    )
    # status: "running" | "success" | "failed" | "timeout"

    error_message: Mapped[Optional[str]] = mapped_column(Text, default=None)

    tools_called: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default="[]",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "agent_name IN ('supervisor', 'bookkeeper', 'analyst', 'planner')",
            name="ck_trace_agent_name",
        ),
        CheckConstraint(
            "status IN ('running', 'success', 'failed', 'timeout')",
            name="ck_trace_status",
        ),
        Index(
            "ix_trace_family_agent_time",
            "family_id", "agent_name", "created_at",
        ),
    )
```

**AgentTrace vs Langfuse 分工**：

| 需求 | Langfuse | AgentTrace |
|---|---|---|
| 详细 prompt/response 查看 | ✅ | ❌ |
| 评估指标聚合 | ✅ | ❌ |
| 应用层 SQL 查询（家庭月度成本）| ❌ | ✅ |
| 关联业务数据（advice 对应 trace）| ❌ | ✅ |

**关键设计**：

| 设计点 | 说明 |
|---|---|
| langfuse_trace_id | 外部主键，跳转 Langfuse Web UI |
| total_cost_cny Numeric(10, 4) | 4 位小数，统计成本 |
| tools_called JSONB list | 快速查询"哪些 Agent 用了哪些工具" |
| 30 天清理 | 详细数据 Langfuse 已存 |

---

## 11. 域 8：记忆系统

4 张表：langgraph_checkpoints（自管）+ memory_events / user_profiles / perceptual_traces（V1.5 预留）

### 11.1 langgraph_checkpoints（自管）

LangGraph PostgresSaver 自动创建：

```python
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

async with AsyncPostgresSaver.from_conn_string(POSTGRES_URL) as checkpointer:
    await checkpointer.setup()
```

| 表名 | 用途 |
|---|---|
| `checkpoints` | Agent 执行状态快照 |
| `checkpoint_writes` | 中间写入记录 |
| `checkpoint_blobs` | 大对象存储 |

**业务规则**：
- 应用层不直接读写
- 通过 LangGraph API 间接管理（thread_id 命名规范由我们控制）
- 不进 Alembic 迁移（include_object 过滤）

### 11.2 memory_events（V1.5 启用）

```python
class MemoryEventModel(Base):
    """情景记忆 - V1.5 启用"""
    __tablename__ = "memory_events"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    user_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )

    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    # event_type: "milestone" | "anomaly" | "decision" | "preference_change"

    content: Mapped[str] = mapped_column(Text, nullable=False)

    embedding: Mapped[Optional[list[float]]] = mapped_column(
        Vector(1024), nullable=True,
    )

    importance: Mapped[float] = mapped_column(
        Float, default=1.0, nullable=False,
    )

    related_resource_type: Mapped[Optional[str]] = mapped_column(
        String(40), default=None,
    )
    related_resource_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True), default=None,
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "event_type IN ('milestone', 'anomaly', 'decision', "
            "'preference_change')",
            name="ck_memory_event_type",
        ),
        CheckConstraint(
            "importance >= 0 AND importance <= 1",
            name="ck_memory_importance_range",
        ),
        Index(
            "ix_memory_event_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index(
            "ix_memory_event_family_time",
            "family_id", "occurred_at",
        ),
    )
```

### 11.3 user_profiles（V1.5 启用）

```python
class UserProfileModel(Base):
    """语义记忆 - 用户画像，V1.5 启用"""
    __tablename__ = "user_profiles"

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )

    consumption_habits: Mapped[Optional[dict]] = mapped_column(
        JSONB, default=None,
    )

    saving_pattern: Mapped[Optional[dict]] = mapped_column(
        JSONB, default=None,
    )

    risk_preference: Mapped[Optional[str]] = mapped_column(
        String(30), default=None,
    )
    # risk_preference: "conservative" | "balanced" | "aggressive"

    preferred_communication: Mapped[Optional[dict]] = mapped_column(
        JSONB, default=None,
    )

    last_updated_by_agent: Mapped[Optional[str]] = mapped_column(
        String(50), default=None,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
```

**关键设计**：
- user_id 同时为主键 + FK（一对一）
- 全部 JSONB 灵活字段，V1.5 启用时按真实场景调整

### 11.4 perceptual_traces（V1.5 启用）

```python
class PerceptualTraceModel(Base):
    """感知记忆 - 多模态痕迹，V1.5 启用"""
    __tablename__ = "perceptual_traces"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid7_default,
    )

    family_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("families.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    media_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # media_type: "image" | "voice" | "document"

    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_hash: Mapped[Optional[str]] = mapped_column(String(64), default=None)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(
        Integer, default=None,
    )
    mime_type: Mapped[Optional[str]] = mapped_column(
        String(100), default=None,
    )

    description: Mapped[str] = mapped_column(Text, nullable=False)

    embedding: Mapped[Optional[list[float]]] = mapped_column(
        Vector(1024), nullable=True,
    )

    related_resource_type: Mapped[Optional[str]] = mapped_column(
        String(40), default=None,
    )
    related_resource_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True), default=None,
    )

    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )

    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=None, index=True,
    )

    __table_args__ = (
        CheckConstraint(
            "media_type IN ('image', 'voice', 'document')",
            name="ck_perceptual_media_type",
        ),
        Index(
            "ix_perceptual_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index(
            "ix_perceptual_hash",
            "family_id", "file_hash",
            postgresql_where="deleted_at IS NULL",
        ),
    )
```

---

## 12. 索引策略汇总

### 12.1 索引设计原则

| 原则 | 含义 |
|---|---|
| 覆盖高频查询 | 每个查询模式至少一个对应索引 |
| Partial Index 优先 | 软删除字段、状态字段都用 partial index 减少存储 |
| 复合索引按查询频率排序 | (family_id, time) 而非 (time, family_id) |
| 避免索引膨胀 | 同一组列只建一个最有用的索引 |

### 12.2 索引按业务场景分组

#### 场景组 A：多租户隔离索引

每张业务表至少有 1 个 family_id + 时间复合索引。

| 表 | 索引 |
|---|---|
| accounts | `family_id, scope` (partial: deleted_at IS NULL) |
| transactions | `family_id, transaction_time` (partial) |
| budgets | `family_id, period_year, period_month` (partial) |
| goals | `family_id, status` (partial: status='active') |
| monthly_reports | `family_id, period_year, period_month` (partial) |
| chat_threads | `user_id, last_message_at` (partial) |
| audit_logs | `family_id, created_at` |

#### 场景组 B：高频应用查询索引

| 业务场景 | 索引 |
|---|---|
| 个人账本视图 | `transactions.ix_transaction_owner_time` |
| 家庭聚合报表 | `transactions.ix_transaction_family_aggregable` (排除内部转账) |
| 去重查询 | `transactions.ix_transaction_dedup_lookup` |
| 商家维度查询 | `transactions.ix_transaction_merchant` |
| 未读通知数 | `notifications.ix_notification_unread` |
| 待回测建议 | `advice_feedback.ix_feedback_pending_backtest` |
| 用户最近会话 | `chat_threads.ix_thread_user_recent` |

#### 场景组 C：唯一约束索引

| 业务规则 | 索引 |
|---|---|
| 用户在一家庭只能一个活跃身份 | `family_members.ix_family_member_unique_active` |
| 同家庭同名分类不能重复 | `categories.ix_category_unique_name_per_family` |
| 同周期同分类预算不能重复 | `budgets.ix_budget_unique_per_period` |
| 同周期报告不能重复 | `monthly_reports.ix_report_unique_per_period` |
| 一条建议一条反馈 | `advice_feedback.advice_id` UNIQUE |
| ChatThread.langgraph_thread_id | UNIQUE |

#### 场景组 D：向量检索索引（HNSW）

| 表 | 用途 | MVP 启用 |
|---|---|---|
| categories.name_embedding | 分类去重（决策 3.3.1） | ✅ |
| memory_events.embedding | V1.5 情景检索 | 📋 |
| perceptual_traces.embedding | V1.5 多模态检索 | 📋 |

**HNSW 参数解读**：

```python
postgresql_with={"m": 16, "ef_construction": 64}
```

- **m=16**：每个节点的连接数（越大越准但越慢/越占空间）
- **ef_construction=64**：构建时的搜索宽度（越大越准但越慢）

这是 1024 维向量在 10K-100K 数据量的推荐参数（pgvector 官方）。

### 12.3 transactions 索引深入审视

**5 个索引清单**：

```
1. ix_transaction_family_time           (family_id, transaction_time)
2. ix_transaction_owner_time            (owner_user_id, transaction_time)
3. ix_transaction_family_aggregable     (family_id, transaction_time, category_id)
4. ix_transaction_dedup_lookup          (family_id, amount, transaction_time)
5. ix_transaction_merchant              (family_id, merchant, transaction_time)
```

**为什么不冗余**：

| 索引 | 何时用 | 列前缀差异 |
|---|---|---|
| 1 | 几乎所有查询都用（基线） | (family_id, time) |
| 2 | 个人账本视图 | (owner_user_id, time) ← 不同前缀 |
| 3 | 报表聚合时排除内部转账 | partial WHERE 不同 |
| 4 | 去重检查 (family, amount, time) 三元组 | amount 在前 |
| 5 | 商家维度查询 | merchant 在前 |

**关键判断**：每个索引的列前缀不同，B-tree 索引必须按前缀使用，无法互相替代。

**写入成本**：5 个索引意味着每次写入要更新 6 个 B-tree（含主键）。MVP 阶段交易写入频率低（日均几十次），完全 OK。

### 12.4 索引总数统计

| 分类 | 数量 |
|---|---|
| 主键索引（自动） | 31 |
| 外键索引（部分手动） | ~25 |
| Partial Index（软删除/状态） | ~20 |
| Unique 业务约束 | 8 |
| 复合索引（高频查询） | ~15 |
| 向量索引（HNSW） | 3 |
| **合计** | **~100 个索引** |

**100 个索引在 31 张表上不算多**——平均 3 个/表，符合工业级标准。

### 12.5 索引性能监控（V1.5 加入）

```sql
-- 找出从未使用过的索引（可删除）
SELECT * FROM pg_stat_user_indexes WHERE idx_scan = 0;

-- 找出索引膨胀严重的表
SELECT * FROM pg_stat_user_tables WHERE n_dead_tup > 1000;
```

---

## 13. 迁移策略

### 13.1 Alembic 配置

```bash
# 在 backend/ 目录初始化
cd backend
uv run alembic init alembic
```

**alembic/env.py 关键配置**：

```python
import asyncio
from sqlalchemy.ext.asyncio import async_engine_from_config
from src.infrastructure.persistence.models import Base
from src.infrastructure.config import settings

target_metadata = Base.metadata

async def run_migrations_online():
    config = context.config
    config.set_main_option("sqlalchemy.url", settings.database_url)
    connectable = async_engine_from_config(...)

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)


def do_run_migrations(connection):
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        include_object=should_include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def should_include_object(object, name, type_, reflected, compare_to):
    """排除 LangGraph 和 APScheduler 自管表"""
    excluded_tables = {
        "checkpoints",
        "checkpoint_writes",
        "checkpoint_blobs",
        "apscheduler_jobs",
    }
    if type_ == "table" and name in excluded_tables:
        return False
    return True
```

### 13.2 迁移分批策略

按业务域分批，便于回滚和复查：

| Migration | 内容 | 估计行数 |
|---|---|---|
| `001_init_postgres_extensions` | 启用 pgvector + uuid-ossp | 20 |
| `002_identity_domain` | 域 1：5 张表 | 200 |
| `003_ledger_domain` | 域 2：6 张表 | 400 |
| `004_budget_and_goal_domain` | 域 3+4：4 张表 | 250 |
| `005_analysis_domain` | 域 5：6 张表 | 400 |
| `006_notification_domain` | 域 6：2 张表 | 100 |
| `007_observability_domain` | 域 7：2 张表 | 150 |
| `008_memory_domain` | 域 8：3 张表（V1.5 预留）| 200 |
| `009_seed_system_data` | 系统级分类、默认数据 | 50 |

**总计 9 个 migration，约 1700 行 DDL**。

### 13.3 第一个 Migration: PG 扩展启用

```python
# alembic/versions/001_init_postgres_extensions.py
"""init postgres extensions"""
from alembic import op

revision = "001_init_extensions"
down_revision = None

def upgrade():
    # UUID 函数
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")

    # pgvector
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # UUID v7 函数（PG 16 + SQL 实现）
    op.execute("""
        CREATE OR REPLACE FUNCTION uuid_generate_v7()
        RETURNS uuid AS $$
        DECLARE
            unix_ts_ms bigint;
            uuid_bytes bytea;
        BEGIN
            unix_ts_ms = EXTRACT(EPOCH FROM clock_timestamp()) * 1000;
            uuid_bytes = SET_BYTE(gen_random_bytes(16), 6,
                (B'0111' || GET_BYTE(gen_random_bytes(16), 6)::bit(4))::bit(8)::int);
            uuid_bytes = SET_BYTE(uuid_bytes, 0, (unix_ts_ms >> 40)::bit(8)::int);
            uuid_bytes = SET_BYTE(uuid_bytes, 1, (unix_ts_ms >> 32)::bit(8)::int);
            uuid_bytes = SET_BYTE(uuid_bytes, 2, (unix_ts_ms >> 24)::bit(8)::int);
            uuid_bytes = SET_BYTE(uuid_bytes, 3, (unix_ts_ms >> 16)::bit(8)::int);
            uuid_bytes = SET_BYTE(uuid_bytes, 4, (unix_ts_ms >> 8)::bit(8)::int);
            uuid_bytes = SET_BYTE(uuid_bytes, 5, unix_ts_ms::bit(8)::int);
            RETURN encode(uuid_bytes, 'hex')::uuid;
        END;
        $$ LANGUAGE plpgsql;
    """)


def downgrade():
    op.execute("DROP FUNCTION IF EXISTS uuid_generate_v7()")
    op.execute("DROP EXTENSION IF EXISTS vector")
    op.execute("DROP EXTENSION IF EXISTS \"uuid-ossp\"")
```

### 13.4 系统级 Seed 数据（009 migration）

```python
# alembic/versions/009_seed_system_data.py
"""seed system data: default categories"""

def upgrade():
    op.execute("""
        INSERT INTO categories (id, family_id, name, kind, icon, color, is_system, display_order)
        VALUES
            (uuid_generate_v7(), NULL, '餐饮', 'expense', '🍽️', '#FF6B6B', true, 1),
            (uuid_generate_v7(), NULL, '交通', 'expense', '🚗', '#4ECDC4', true, 2),
            (uuid_generate_v7(), NULL, '服饰', 'expense', '👕', '#FFE66D', true, 3),
            (uuid_generate_v7(), NULL, '居家', 'expense', '🏠', '#95E1D3', true, 4),
            (uuid_generate_v7(), NULL, '娱乐', 'expense', '🎮', '#C4B5FD', true, 5),
            (uuid_generate_v7(), NULL, '医疗', 'expense', '🏥', '#FCA5A5', true, 6),
            (uuid_generate_v7(), NULL, '教育', 'expense', '📚', '#93C5FD', true, 7),
            (uuid_generate_v7(), NULL, '其他', 'expense', '📦', '#D1D5DB', true, 99),

            (uuid_generate_v7(), NULL, '工资', 'income', '💰', '#10B981', true, 101),
            (uuid_generate_v7(), NULL, '奖金', 'income', '🎁', '#34D399', true, 102),
            (uuid_generate_v7(), NULL, '理财收益', 'income', '📈', '#6EE7B7', true, 103),
            (uuid_generate_v7(), NULL, '其他收入', 'income', '💵', '#A7F3D0', true, 199),

            (uuid_generate_v7(), NULL, '账户转账', 'transfer', '🔄', '#9CA3AF', true, 201);
    """)


def downgrade():
    op.execute("DELETE FROM categories WHERE is_system = true")
```

**关键点**：
- 系统级分类用 family_id = NULL，所有家庭共享
- is_system = true 标记，不可删除
- 8 个支出类 + 4 个收入类 + 1 个转账类（PRD 决策 6-8 大类）

### 13.5 数据库初始化流程

```bash
# 1. 启动 PostgreSQL + Redis
docker-compose up -d postgres redis

# 2. 运行 Alembic 迁移
cd backend
uv run alembic upgrade head

# 3. （可选）seed 测试数据
uv run python -m scripts.seed_dev_data

# 4. 启动应用
uv run uvicorn src.presentation.main:app --reload
```

### 13.6 迁移最佳实践

#### 实践 1：开发期生成 migration

```bash
# 修改 ORM 模型后自动生成
uv run alembic revision --autogenerate -m "add user notification email field"

# 检查生成的 migration（autogenerate 不完美，要审核）
uv run alembic upgrade head
```

#### 实践 2：生产环境回滚

```bash
# 回滚最近一次 migration
uv run alembic downgrade -1

# 回滚到特定 revision
uv run alembic downgrade 003_ledger_domain
```

#### 实践 3：破坏性变更处理

| 场景 | 安全做法 |
|---|---|
| 删除列 | 先停止写入(代码改) → 下次 migration DROP |
| 重命名列 | ADD 新列 → backfill → 切流量 → DROP 旧列（3 次 migration）|
| 改类型 | ADD 新列 → backfill → 切流量 → DROP（3 次 migration）|
| 加 NOT NULL | 先 ADD 带默认值 → backfill → ALTER NOT NULL（2 次）|

**MVP 阶段**：自用项目，可接受短暂停服迁移。商用化时严格遵守。

### 13.7 测试数据 Seed（开发期辅助）

```python
# scripts/seed_dev_data.py
"""开发环境快速创建测试数据"""

async def seed_dev_data():
    # 创建用户
    user = await create_user(email="dev@local", password="dev123", name="开发者")

    # 创建家庭
    family = await create_family(name="开发测试家庭", owner=user)

    # 添加测试交易
    for i in range(50):
        await create_transaction(
            family_id=family.id,
            owner_user_id=user.id,
            amount=Decimal(f"-{random.randint(20, 500)}.00"),
            category_id=random.choice(default_categories).id,
            merchant=random.choice(["星巴克", "麦当劳", "便利店"]),
            ...
        )

    print(f"✅ Created family {family.name} with 50 transactions")
```

---

## 14. 决策日志

| 编号 | 决策 | 理由 |
|---|---|---|
| DM-001 | 主键 UUID v7 | 隐私性 + 索引性能（业界前沿） |
| DM-002 | 金额 NUMERIC(15, 2) | 避免浮点陷阱，金融系统基本功 |
| DM-003 | 时间 TIMESTAMPTZ + UTC | 业界唯一正确答案 |
| DM-004 | 删除混合策略（业务表软删，辅助表硬删）| 兼顾恢复 + 存储 |
| DM-005 | 多租户应用层过滤 + Repository 封装 | YAGNI，V1.5 加 RLS 兜底 |
| DM-006 | 31 张表清单（28 启用 + 3 V1.5 预留）| 一次设计，逐步启用 |
| DM-007 | 邀请码 6 位字母数字 | 30 亿组合够安全 |
| DM-008 | 邀请有效期 7 天 | 平衡安全与体验 |
| DM-009 | refresh token 30 天 | 平衡安全与体验 |
| DM-010 | 余额用 cached_balance 字段 | 避免每次 SUM 交易，性能优先 |
| DM-011 | goal_contributions 不分区 | MVP 数据量低，YAGNI |
| DM-012 | ChatMessage 全部存 + 30 天清理 | 一致与精简的平衡 |
| DM-013 | V1.5 预留三表 schema 创建不写入 | 一步到位 schema，逐步启用 |
| DM-014 | 9 个 migration 分批 | 便于回滚和复查 |

---

**文档结束**
