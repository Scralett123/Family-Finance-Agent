# API 规范文档（API Specification）

> **Document Version**: v1.0
> **Last Updated**: 2026-05-09
> **Project**: Family Finance Agent
> **Companion Documents**: [PRD.md](./PRD.md) · [TECH_STACK.md](./TECH_STACK.md) · [ARCHITECTURE.md](./ARCHITECTURE.md) · [DATA_MODEL.md](./DATA_MODEL.md)

---

## 文档说明

本文档系统性记录所有 API 接口契约——**端点、请求/响应格式、认证、错误码、流式协议**。它服务于以下目的：

- **前后端契约**：开发期前后端对接的权威依据
- **OpenAPI 规范源**：FastAPI 据此自动生成 Swagger 文档
- **求职展示**：完整的 API 设计能力体现
- **上线前 review**:接口审计与安全审查的底稿

---

## 目录

1. [API 设计原则](#1-api-设计原则)
2. [REST 端点列表](#2-rest-端点列表)
3. [SSE/WebSocket 协议](#3-ssewebsocket-协议)
4. [认证与授权](#4-认证与授权)
5. [错误码规范](#5-错误码规范)
6. [关键端点详细示例](#6-关键端点详细示例)
7. [决策日志](#7-决策日志)

---

## 1. API 设计原则

### 1.1 整体范式：RESTful + 少量 RPC

**选用**：主体 RESTful，复杂动作用 RPC 风格

**理由**：
- FastAPI 自动生成 OpenAPI 文档，REST 友好
- 大多数操作可用 CRUD 表达（GET / POST / PATCH / DELETE）
- 复杂动作用 RPC 风格更清晰
- GraphQL 对个人项目过度，且与 OpenAPI 自动化工具链冲突

**核心约定**：

```
# REST 风格 - 资源 CRUD
GET    /api/v1/transactions              # 列表
POST   /api/v1/transactions              # 创建
GET    /api/v1/transactions/{id}         # 详情
PATCH  /api/v1/transactions/{id}         # 更新
DELETE /api/v1/transactions/{id}         # 删除（软删除）

# RPC 风格 - 复杂动作
POST   /api/v1/transactions/from-image           # 多模态记账
POST   /api/v1/goals/allocations                 # 分配储蓄
POST   /api/v1/goals/allocations/{id}/revert     # 撤销分配
POST   /api/v1/chat/threads/{id}/messages        # 发送消息（流式）
```

### 1.2 URL 命名规范

| 元素 | 规范 |
|---|---|
| 路径 | kebab-case（如 `/auth-sessions`） |
| 查询参数 | snake_case（如 `?family_id=...`） |
| JSON 字段 | snake_case（与后端 Pydantic 一致） |
| URL 不含动词（CRUD 部分） | `GET /transactions` 而非 `/getTransactions` |
| 复数资源名 | `/transactions` 而非 `/transaction` |
| 嵌套资源 | `/families/{id}/members` |
| RPC 动作 | `/transactions/from-image`（动词在最后） |

**Anti-pattern**：

```
❌ /api/v1/getTransactions              # CRUD 不要动词
❌ /api/v1/transaction                  # 复数 vs 单数
❌ /api/v1/families/{id}/members/{id}/transactions  # 嵌套超过 2 层
```

### 1.3 版本化策略

**选用**：URL 版本（`/api/v1/...`）

**何时升级到 v2**：
- 破坏性变更（删字段、改语义、改 URL 结构）
- 维持双版本至少 6 个月

### 1.4 分页 / 过滤 / 排序

**分页**：

```
GET /api/v1/transactions?page=1&page_size=20

Response:
{
  "items": [...],
  "page": 1,
  "page_size": 20,
  "total": 145,
  "has_next": true
}
```

**过滤**：

```
GET /api/v1/transactions?
  scope=personal&
  category_id=xxx&
  date_from=2026-05-01&
  date_to=2026-05-31&
  amount_min=100&
  amount_max=1000
```

**排序**：

```
GET /api/v1/transactions?sort=-transaction_time
   # 减号表示降序
```

### 1.5 响应格式统一约定

#### 成功响应

```json
// 单个资源
{
  "data": {
    "id": "01940d8e-...",
    "amount": "38.00",
    "merchant": "星巴克"
  }
}

// 列表
{
  "items": [...],
  "page": 1,
  "page_size": 20,
  "total": 145,
  "has_next": true
}

// RPC 动作
{
  "success": true,
  "message": "已撤销分配",
  "data": { ... }
}
```

#### 错误响应

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "金额必须大于 0",
    "details": {
      "field": "amount",
      "reason": "must be positive"
    },
    "trace_id": "01H...",
    "fallback_action": null
  }
}
```

### 1.6 数据传输细节

#### 时间格式

**统一用 ISO 8601 with timezone**：

```
✅ "2026-05-09T14:23:00+08:00"
✅ "2026-05-09T06:23:00Z"           # UTC
❌ "2026-05-09 14:23:00"             # 缺时区
❌ "1715225380"                      # Unix timestamp（不直观）
```

#### 金额格式

**统一用字符串**（避免 JS 浮点丢精度）：

```json
✅ {"amount": "38.50"}
❌ {"amount": 38.5}
❌ {"amount": 3850, "unit": "cents"}
```

#### UUID 格式

```
✅ "01940d8e-4f3c-7a9b-8d2e-1f6c8e9a3b5d"
❌ "1940d8e..." (无连字符)
```

### 1.7 关键设计决策

#### 决策 1：幂等性策略

**选用**：数据库唯一约束兜底

通过去重 P0-12（金额 + 时间窗口 ±10 分钟检测）实现写操作幂等性，避免引入 Idempotency-Key header 的复杂度。

#### 决策 2：响应字段精简

**选用**：列表精简、详情完整

- 列表 API（如交易列表）只返回核心字段
- 详情 API 返回所有元数据
- 避免 GraphQL-lite 的 `fields=` 参数（增加文档维护成本）

---

## 2. REST 端点列表

### 2.1 端点总览

| 域 | 端点数 |
|---|---|
| 1. 身份与权限 | 20 |
| 2. 账本与交易 | 19 |
| 3. 预算 | 7 |
| 4. 愿望储蓄 | 13 |
| 5. 分析报告 | 12 |
| 6. 通知调度 | 6 |
| 7. 数据导出 | 4 |
| 8. Agent Console | 3 |
| **合计** | **84 个端点** |

中等规模 RESTful API（业界标准产品 50-150 个端点）。

### 2.2 域 1：身份与权限（20 个端点）

| Method | Path | 用途 | 对应功能 |
|---|---|---|---|
| POST | `/api/v1/auth/register` | 注册（multi_tenant） | P0-14 |
| POST | `/api/v1/auth/login` | 登录 | P0-14 |
| POST | `/api/v1/auth/logout` | 登出（撤销当前 session） | P0-14 |
| POST | `/api/v1/auth/refresh` | 刷新 access token | P0-14 |
| GET | `/api/v1/auth/sessions` | 列出当前用户的活跃会话 | P0-14 |
| DELETE | `/api/v1/auth/sessions/{id}` | 撤销指定会话 | P0-14 |
| POST | `/api/v1/auth/single-family-login` | single_family 登录 | P0-14 |
| GET | `/api/v1/users/me` | 当前用户信息 | P0-14 |
| PATCH | `/api/v1/users/me` | 更新当前用户 | P0-14 |
| POST | `/api/v1/users/me/change-password` | 修改密码 | P0-14 |
| GET | `/api/v1/families/me` | 当前用户所在家庭 | P0-3 |
| POST | `/api/v1/families` | 创建家庭 | P0-3 |
| PATCH | `/api/v1/families/{id}` | 更新家庭信息 | P0-3 |
| DELETE | `/api/v1/families/{id}` | 解散家庭（仅 owner） | P0-3 |
| GET | `/api/v1/families/{id}/members` | 列出家庭成员 | P0-3 |
| DELETE | `/api/v1/families/{id}/members/{user_id}` | 移除成员 | P0-3 |
| POST | `/api/v1/families/{id}/invitations` | 创建邀请 | P0-14 |
| GET | `/api/v1/families/{id}/invitations` | 列出邀请记录 | P0-14 |
| DELETE | `/api/v1/families/{id}/invitations/{id}` | 撤销邀请 | P0-14 |
| POST | `/api/v1/invitations/accept` | 接受邀请 | P0-14 |

### 2.3 域 2：账本与交易（19 个端点）

| Method | Path | 用途 | 对应功能 |
|---|---|---|---|
| GET | `/api/v1/accounts` | 列出账户 | P0-3 |
| POST | `/api/v1/accounts` | 创建账户 | P0-3 |
| GET | `/api/v1/accounts/{id}` | 账户详情 | P0-3 |
| PATCH | `/api/v1/accounts/{id}` | 更新账户 | P0-3 |
| DELETE | `/api/v1/accounts/{id}` | 删除/归档账户 | P0-3 |
| GET | `/api/v1/categories` | 列出分类 | P0-1 |
| POST | `/api/v1/categories` | 创建自定义分类 | P0-1 |
| PATCH | `/api/v1/categories/{id}` | 更新分类 | P0-1 |
| DELETE | `/api/v1/categories/{id}` | 删除分类 | P0-1 |
| GET | `/api/v1/transactions` | 列出交易 | P0-1 |
| GET | `/api/v1/transactions/{id}` | 交易详情 | P0-1 |
| POST | `/api/v1/transactions` | 创建交易（手动） | P0-1 |
| **POST** | **`/api/v1/transactions/from-text`** | **文字记账** | **P0-1** |
| **POST** | **`/api/v1/transactions/from-image`** | **截图记账** | **P0-2** |
| **POST** | **`/api/v1/transactions/from-voice`** | **语音记账** | **P0-1** |
| PATCH | `/api/v1/transactions/{id}` | 更新交易 | P0-1 |
| POST | `/api/v1/transactions/{id}/correct-category` | 修正分类（反馈学习）| P0-1 |
| DELETE | `/api/v1/transactions/{id}` | 删除交易 | P0-1 |
| POST | `/api/v1/transactions/{id}/dedup-decision` | 用户对去重的决策 | P0-12 |

### 2.4 域 3：预算（7 个端点）

| Method | Path | 用途 |
|---|---|---|
| GET | `/api/v1/budgets` | 列出当前周期预算 |
| GET | `/api/v1/budgets/{period}` | 指定周期预算 |
| POST | `/api/v1/budgets` | 创建预算 |
| PATCH | `/api/v1/budgets/{id}` | 更新预算 |
| DELETE | `/api/v1/budgets/{id}` | 删除预算 |
| GET | `/api/v1/budgets/execution` | 预算执行情况（含 4 核心图表数据） |
| POST | `/api/v1/budgets/rollover` | 滚动到下月 |

### 2.5 域 4：愿望与储蓄（13 个端点）

| Method | Path | 用途 |
|---|---|---|
| GET | `/api/v1/goals` | 列出目标 |
| GET | `/api/v1/goals/{id}` | 目标详情 |
| POST | `/api/v1/goals` | 创建目标 |
| PATCH | `/api/v1/goals/{id}` | 更新目标 |
| POST | `/api/v1/goals/{id}/complete` | 标记完成 |
| POST | `/api/v1/goals/{id}/abandon` | 放弃目标 |
| DELETE | `/api/v1/goals/{id}` | 删除目标 |
| GET | `/api/v1/goals/{id}/contributions` | 目标的存入流水 |
| POST | `/api/v1/goals/{id}/deposits` | 单独存入某目标 |
| **POST** | **`/api/v1/goals/allocations`** | **创建分配批次** |
| GET | `/api/v1/goals/allocations` | 列出分配历史 |
| GET | `/api/v1/goals/allocations/{id}` | 分配详情 |
| POST | `/api/v1/goals/allocations/{id}/revert` | 撤销分配 |

### 2.6 域 5：分析与报告（12 个端点）

| Method | Path | 用途 |
|---|---|---|
| GET | `/api/v1/reports` | 列出报告 |
| GET | `/api/v1/reports/{id}` | 报告详情 |
| POST | `/api/v1/reports/{id}/mark-read` | 标记已读 |
| GET | `/api/v1/reports/{id}/insights` | 报告的洞察列表 |
| GET | `/api/v1/reports/{id}/advice` | 报告的建议列表 |
| POST | `/api/v1/advice/{id}/feedback` | 用户对建议反馈 |
| GET | `/api/v1/chat/threads` | 列出会话 |
| GET | `/api/v1/chat/threads/{id}` | 会话详情 |
| POST | `/api/v1/chat/threads` | 创建会话 |
| DELETE | `/api/v1/chat/threads/{id}` | 删除会话 |
| GET | `/api/v1/chat/threads/{id}/messages` | 历史消息 |
| **POST** | **`/api/v1/chat/threads/{id}/messages`** | **发送消息（SSE 流式）** |

### 2.7 域 6：通知与调度（6 个端点）

| Method | Path | 用途 |
|---|---|---|
| GET | `/api/v1/notifications` | 通知列表 |
| GET | `/api/v1/notifications/unread-count` | 未读数 |
| POST | `/api/v1/notifications/{id}/read` | 标记已读 |
| POST | `/api/v1/notifications/read-all` | 全部已读 |
| GET | `/api/v1/notification-preferences` | 通知偏好 |
| PUT | `/api/v1/notification-preferences` | 更新通知偏好 |

### 2.8 域 7：数据导出（4 个端点）

| Method | Path | 用途 |
|---|---|---|
| POST | `/api/v1/data-export` | 申请数据导出（异步任务）|
| GET | `/api/v1/data-export/{id}` | 查询导出状态 |
| GET | `/api/v1/data-export/{id}/download` | 下载导出文件 |
| GET | `/api/v1/audit-logs` | 当前用户的审计日志 |

### 2.9 Agent Console（3 个端点）

| Method | Path | 用途 |
|---|---|---|
| **WebSocket** | **`/api/v1/agent/console`** | **实时 Agent trace 推送** |
| GET | `/api/v1/agent/traces` | 历史 trace 列表 |
| GET | `/api/v1/agent/traces/{id}` | trace 详情（含 langfuse_trace_id 跳转） |

---

## 3. SSE/WebSocket 协议

### 3.1 协议选型

| 协议 | 适用场景 | 选用理由 |
|---|---|---|
| **SSE** | 单向流式（LLM token / 事件推送） | 轻量、浏览器原生支持 |
| **WebSocket** | 双向实时通信（订阅式 trace） | 双向、多路复用 |

### 3.2 SSE 协议：对话流式

#### 3.2.1 端点

```
POST /api/v1/chat/threads/{thread_id}/messages
Content-Type: application/json
Accept: text/event-stream

{
  "content": "我这个月外卖花了多少？和上个月比怎么样？",
  "metadata": {
    "client_id": "web_v1.0",
    "request_id": "01940d8e-..."
  }
}
```

**关键点**：
- 用 POST 而非 GET（消息内容不应放 URL）
- `Accept: text/event-stream` 告诉服务器返回 SSE
- `request_id` 用于断线重连匹配

#### 3.2.2 SSE 事件格式（标准协议）

每个事件由几行组成：

```
event: <event_type>
data: <json_payload>
id: <event_id>

```

每个事件以**两个换行符**结尾。

#### 3.2.3 完整事件类型清单

| event_type | 触发时机 | 用途 |
|---|---|---|
| `start` | 流开始 | 告知前端会话已建立 |
| `intent_classified` | 意图分类完成 | 前端显示"理解为查询型问题..." |
| `tool_call_start` | Agent 开始调用工具 | 前端显示"正在查询数据..." |
| `tool_call_result` | 工具返回结果 | 前端可视化中间数据 |
| `token` | LLM token 流式生成 | 核心，前端逐 token 渲染 |
| `chart` | 图表生成完成 | 前端渲染 Recharts |
| `message_complete` | 完整消息生成完成 | 前端固化消息 |
| `error` | 出错 | 前端显示错误并提供降级 |
| `done` | 流结束 | 前端关闭连接 |

#### 3.2.4 事件示例（完整对话流）

**用户输入**: "我这个月外卖花了多少？"

**服务器返回 SSE 流**:

```
event: start
data: {"thread_id": "01940d8e-...", "message_id": "01940d8e-...", "agent": "analyst"}
id: 1

event: intent_classified
data: {"intent": "analyst_query", "confidence": 0.92, "router": "keyword"}
id: 2

event: tool_call_start
data: {"tool": "nl2sql_tool", "step": "generating_sql"}
id: 3

event: tool_call_result
data: {
  "tool": "nl2sql_tool",
  "step": "executed",
  "row_count": 12,
  "summary": {"total": "580.00", "count": 12}
}
id: 5

event: token
data: {"content": "这"}
id: 6

event: token
data: {"content": "个"}
id: 7

(... 更多 token ...)

event: chart
data: {
  "id": "chart_1",
  "type": "bar",
  "spec": {
    "title": "本月外卖支出 vs 上月",
    "data": [
      {"label": "上月", "value": 420},
      {"label": "本月", "value": 580}
    ]
  }
}
id: 99

event: message_complete
data: {
  "message_id": "01940d8e-...",
  "content": "这个月你外卖共支出 ¥580，比上月增加 38%...",
  "attachments": [{"type": "chart", "id": "chart_1"}],
  "metadata": {
    "tokens_used": 850,
    "latency_ms": 3200,
    "tools_called": ["nl2sql_tool"],
    "langfuse_trace_id": "..."
  }
}
id: 100

event: done
data: {"thread_id": "01940d8e-...", "status": "success"}
id: 101
```

**关键设计**：

| 设计点 | 说明 |
|---|---|
| `event: start` 立即推 | 让前端在 100ms 内得到反馈 |
| 中间步骤可见 | 前端显示"正在查询数据..."，提升感知速度 |
| `token` 极简 | 只含 content，避免每个 token 都带元数据膨胀 |
| `message_complete` 含完整内容 | 前端可丢弃所有 token 事件，只保存 complete |
| `chart` 与 `token` 异步 | 图表可在文字流中或流后到达 |
| `id` 单调递增 | 用于断线重连时的 `Last-Event-ID` |

#### 3.2.5 错误事件示例

**LLM API 失败**:

```
event: tool_call_start
data: {"tool": "nl2sql_tool"}
id: 3

event: error
data: {
  "code": "LLM_API_ERROR",
  "message": "AI 服务暂时不可用",
  "retryable": true,
  "fallback_action": "retry_in_seconds:5",
  "trace_id": "..."
}
id: 4

event: done
data: {"status": "failed"}
id: 5
```

**关键设计**：错误不一定是 `error` 事件——很多场景应降级为正常 `token` 输出（让 Agent 给用户友好回复），仅严重失败时用 `error` 事件。

#### 3.2.6 客户端实现（TypeScript）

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
          case 'token':
            options.onToken(event.data.content);
            break;
          case 'chart':
            options.onChart(event.data.spec);
            break;
          case 'message_complete':
            options.onComplete(event.data);
            break;
          case 'error':
            options.onError(event.data);
            break;
          case 'done':
            setStreaming(false);
            return;
        }
      }
    }
  };

  return { streaming, startStream };
}
```

**关键点**：
- 用 fetch + ReadableStream 而非 EventSource（EventSource 不支持 POST + 自定义 header）
- 增量解析 SSE buffer（事件可能跨 chunk）
- 各事件类型分发到不同 handler

#### 3.2.7 服务端实现（FastAPI）

```python
# src/presentation/api/v1/chat.py
from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse

router = APIRouter(prefix="/chat")

@router.post("/threads/{thread_id}/messages")
async def send_message(
    thread_id: UUID,
    request: SendMessageRequest,
    use_case: Annotated[ChatWithAnalystUseCase, Depends()],
    current_user: Annotated[User, Depends(get_current_user)],
):
    async def event_generator():
        async for event in use_case.execute_stream(
            thread_id=thread_id,
            user_message=request.content,
            user=current_user,
        ):
            yield {
                "event": event.type,
                "id": str(event.sequence),
                "data": json.dumps(event.data, ensure_ascii=False),
            }

    return EventSourceResponse(event_generator())
```

`sse_starlette` 自动处理：
- SSE 协议格式化
- 心跳保持（默认 15 秒一次）
- 客户端断开检测

### 3.3 WebSocket 协议：Agent Console

#### 3.3.1 端点

```
WebSocket: /api/v1/agent/console
Authorization: Bearer <jwt> (通过 query param 或 first message)
```

**为什么 Agent Console 用 WebSocket 而非 SSE**:
- **双向通信需求**：前端可暂停/继续/筛选 trace
- **多 Agent 并发**：多个 Agent 同时跑，复用一条连接
- **演示价值**：面试时打开 Agent Console 看实时 trace 是简历命脉

#### 3.3.2 消息格式

```typescript
interface AgentConsoleMessage {
  type: string;
  payload: any;
  timestamp: string;
  sequence: number;
}
```

#### 3.3.3 服务器 → 客户端事件

| type | 用途 |
|---|---|
| `agent_started` | 某 Agent 开始执行 |
| `agent_node_entered` | LangGraph 节点进入 |
| `agent_node_exited` | LangGraph 节点退出 |
| `tool_invoked` | 工具被调用 |
| `tool_returned` | 工具返回结果 |
| `llm_call_started` | LLM 调用开始 |
| `llm_call_completed` | LLM 调用完成（含 token + 成本） |
| `agent_completed` | Agent 执行完成 |
| `agent_failed` | Agent 失败 |
| `metric_update` | 累计指标更新 |

#### 3.3.4 客户端 → 服务器事件

| type | 用途 |
|---|---|
| `subscribe` | 订阅特定 trace（按 Agent / 用户筛选） |
| `unsubscribe` | 取消订阅 |
| `replay` | 回放历史 trace |

#### 3.3.5 事件示例

**客户端订阅**:

```json
{
  "type": "subscribe",
  "payload": {
    "filters": {
      "agents": ["analyst", "bookkeeper"],
      "include_tool_details": true,
      "include_llm_details": true
    }
  },
  "timestamp": "2026-05-09T15:30:00+08:00",
  "sequence": 1
}
```

**服务器推送 trace**:

```json
{
  "type": "agent_started",
  "payload": {
    "trace_id": "01940d8e-...",
    "agent": "analyst",
    "trigger": "user_message",
    "user_id": "01940d8e-...",
    "input_summary": "我这个月外卖花了多少？"
  },
  "timestamp": "2026-05-09T15:30:00.123+08:00",
  "sequence": 100
}
```

```json
{
  "type": "tool_invoked",
  "payload": {
    "trace_id": "01940d8e-...",
    "tool": "nl2sql_tool",
    "input": {
      "question": "我这个月外卖花了多少？",
      "family_id": "01940d8e-..."
    }
  },
  "timestamp": "2026-05-09T15:30:01.500+08:00",
  "sequence": 105
}
```

```json
{
  "type": "llm_call_completed",
  "payload": {
    "trace_id": "01940d8e-...",
    "provider": "anthropic",
    "model": "claude-sonnet-4-5",
    "input_tokens": 1200,
    "output_tokens": 350,
    "cost_cny": "0.0825",
    "duration_ms": 2100
  },
  "timestamp": "2026-05-09T15:30:04.840+08:00",
  "sequence": 110
}
```

#### 3.3.6 客户端实现要点

```typescript
class AgentConsoleClient {
  private ws: WebSocket | null = null;
  private reconnectAttempts = 0;

  connect() {
    const token = getToken();
    this.ws = new WebSocket(
      `wss://api.example.com/api/v1/agent/console?token=${token}`
    );

    this.ws.onopen = () => {
      this.reconnectAttempts = 0;
      this.subscribe(['analyst', 'bookkeeper', 'planner']);
    };

    this.ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      this.handleMessage(msg);
    };

    this.ws.onclose = () => {
      // 指数退避重连
      const delay = Math.min(
        1000 * Math.pow(2, this.reconnectAttempts),
        30000
      );
      setTimeout(() => this.connect(), delay);
      this.reconnectAttempts++;
    };
  }

  subscribe(agents: string[]) {
    this.send({ type: 'subscribe', payload: { agents } });
  }
}
```

**关键设计**：
- 自动断线重连（指数退避）
- 订阅式架构（前端可筛选感兴趣的 trace）
- query param 传 token（WebSocket 不支持自定义 header）

### 3.4 SSE vs WebSocket 选型对比

| 维度 | SSE（对话场景） | WebSocket（Agent Console） |
|---|---|---|
| 通信方向 | 单向（服务器 → 客户端） | 双向 |
| 协议复杂度 | 极简（文本） | 中（JSON 消息） |
| 重连机制 | 浏览器原生支持 + Last-Event-ID | 手动实现指数退避 |
| 多路复用 | 每个对话一个连接 | 一个连接多 trace 流 |
| 用户感知 | 立即（< 1s 首字节） | 实时（< 100ms 推送） |
| 前端实现 | fetch + ReadableStream | new WebSocket() |
| 后端实现 | sse-starlette | FastAPI WebSocket |

### 3.5 SSE 中间步骤事件粒度

**决策**：仅推关键步骤（不推内部细节）

**推送的事件**：
- `start`
- `tool_call_start`（前端显示进度）
- `tool_call_result`（可选）
- `token`（核心）
- `chart`（如有）
- `message_complete`
- `error`（如有）
- `done`

**不推送的**：`intent_classified`、`agent_node_entered/exited` 等内部细节（这些走 Agent Console WebSocket）。

---

## 4. 认证与授权

### 4.1 认证架构总览

```
┌─────────────────────────────────────────────────────────┐
│ 入口：根据 DEPLOYMENT_MODE 选择不同认证流                │
└─────────────────────────────────────────────────────────┘
                          ↓
        ┌─────────────────┴─────────────────┐
        ↓                                   ↓
┌─────────────────┐             ┌──────────────────────┐
│ single_family   │             │ multi_tenant         │
│ 简化登录         │             │ 完整注册+登录         │
└─────────────────┘             └──────────────────────┘
        ↓                                   ↓
        └─────────────────┬─────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ 共享: JWT 颁发 (access + refresh)                       │
│ 共享: 中间件 (auth + tenant + rate-limit)              │
│ 共享: 权限模型 (Owner / Member)                        │
└─────────────────────────────────────────────────────────┘
```

**核心思想**：双模式仅在"如何拿到 user 实体"上不同，拿到之后所有逻辑共享。

### 4.2 JWT 设计

#### 4.2.1 Access Token

**Claims 设计**：

```json
{
  "sub": "01940d8e-...",
  "family_id": "01940d8e-...",
  "role": "owner",
  "deployment_mode": "single_family",
  "iat": 1715225380,
  "exp": 1715228980,
  "iss": "ffa-backend",
  "aud": "ffa-frontend",
  "jti": "01940d8e-..."
}
```

| 字段 | 设计理由 |
|---|---|
| `family_id` | 嵌入 token 避免每次查 DB，多租户隔离的快速通道 |
| `role` | owner/member 嵌入 token，权限校验无 DB 查询 |
| `deployment_mode` | 部分中间件按部署模式调整行为 |
| `exp = 1 小时` | 短有效期降低泄露风险 |
| `jti` | 后续可加黑名单（V1.5）|

**算法**：HS256（共享密钥）。MVP 自用够，未来商用化可升级到 RS256。

#### 4.2.2 Refresh Token

- **存储**：哈希存入 `auth_sessions` 表
- **有效期**：30 天（决策 DM-009）
- **轮换策略**：每次 refresh 后生成新 refresh + 撤销旧的（防重放）

#### 4.2.3 Token 流程

```
┌─────────┐                                      ┌─────────┐
│ Client  │                                      │ Server  │
└─────────┘                                      └─────────┘
     │                                                │
     │ POST /auth/login                               │
     │ ────────────────────────────────────────────►  │
     │                                  ┌─────────────┴──────┐
     │                                  │ 1. 校验密码         │
     │                                  │ 2. 生成 access JWT  │
     │                                  │ 3. 生成 refresh     │
     │                                  │ 4. 存 auth_sessions │
     │                                  └─────────────┬──────┘
     │ 200 { access, refresh, expires_in }            │
     │ ◄────────────────────────────────────────────  │
     │                                                │
     │  (1 小时后,access 过期)                         │
     │                                                │
     │ POST /auth/refresh                             │
     │ ────────────────────────────────────────────►  │
     │                                  ┌─────────────┴──────┐
     │                                  │ 1. 校验 refresh     │
     │                                  │ 2. 撤销旧 refresh   │
     │                                  │ 3. 生成新 access    │
     │                                  │ 4. 生成新 refresh   │
     │                                  └─────────────┬──────┘
     │ 200 { access, refresh, expires_in }            │
     │ ◄────────────────────────────────────────────  │
```

### 4.3 双部署模式认证流

#### 4.3.1 single_family 模式

**初始化流程**（应用启动时一次性）：

```python
# src/infrastructure/bootstrap/single_family_init.py
async def initialize_single_family(settings: Settings):
    if settings.deployment_mode != "single_family":
        return

    if await family_already_exists():
        return

    # 创建家庭
    family = await create_family(name=settings.initial_family_name)

    # 创建成员（从配置读取）
    for idx, member_name in enumerate(settings.initial_members):
        user = await create_user(
            display_name=member_name,
            email=None,
            password_hash=None,
        )
        role = "owner" if idx == 0 else "member"
        await create_family_member(user.id, family.id, role=role)
```

**配置示例（.env）**：

```bash
DEPLOYMENT_MODE=single_family
INITIAL_FAMILY_NAME=我的家庭
INITIAL_MEMBERS=["爸爸","妈妈","宝宝"]
SINGLE_FAMILY_PIN_PROTECTION=optional
```

**登录端点**：

```
POST /api/v1/auth/single-family-login

{
  "user_id": "01940d8e-...",
  "pin": "1234"      // 可选，用户配置 pin_required: true 时必填
}
```

**响应**：

```json
{
  "access_token": "eyJ...",
  "refresh_token": "...",
  "expires_in": 3600,
  "user": {
    "id": "01940d8e-...",
    "display_name": "爸爸",
    "role": "owner"
  }
}
```

#### 4.3.2 multi_tenant 模式

**注册端点**：

```
POST /api/v1/auth/register

{
  "email": "user@example.com",
  "password": "secure_password",
  "display_name": "张三"
}
```

**响应**：

```json
{
  "user": {
    "id": "01940d8e-...",
    "email": "user@example.com",
    "display_name": "张三",
    "email_verified": false
  },
  "access_token": "eyJ...",
  "refresh_token": "...",
  "expires_in": 3600,
  "next_step": "create_or_join_family"
}
```

**关键设计**：注册后用户处于"无家庭"状态，引导用户创建或加入家庭。

**登录端点**：

```
POST /api/v1/auth/login

{
  "email": "user@example.com",
  "password": "secure_password"
}
```

### 4.4 中间件设计

按"洋葱模型"组织：

```
请求 → [1. CORS] → [2. Auth] → [3. Tenant] → [4. RateLimit]
     → [5. Logging] → [6. Sentry] → 业务逻辑
     → 响应 [反向]
```

#### 4.4.1 Auth 中间件

```python
# src/presentation/middleware/auth.py
async def auth_middleware(request: Request, call_next):
    if request.url.path in PUBLIC_PATHS:
        return await call_next(request)

    token = extract_bearer_token(request)
    if not token:
        raise HTTPException(401, "Missing token")

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            audience="ffa-frontend",
            issuer="ffa-backend",
        )
    except JWTError as e:
        raise HTTPException(401, f"Invalid token: {e}")

    request.state.user_id = payload["sub"]
    request.state.family_id = payload.get("family_id")
    request.state.role = payload.get("role")

    return await call_next(request)
```

**白名单端点**（不需要认证）：

```python
PUBLIC_PATHS = {
    "/",
    "/docs",
    "/openapi.json",
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/auth/single-family-login",
    "/api/v1/auth/refresh",
    "/api/v1/invitations/accept",
    "/health",
}
```

#### 4.4.2 Tenant 中间件

```python
# src/presentation/middleware/tenant.py
async def tenant_middleware(request: Request, call_next):
    if not getattr(request.state, "family_id", None):
        return await call_next(request)

    set_current_family_id(request.state.family_id)
    set_current_user_id(request.state.user_id)

    try:
        response = await call_next(request)
    finally:
        clear_tenant_context()

    return response
```

**用 contextvar 传递租户上下文**：

```python
# src/infrastructure/persistence/tenant_context.py
import contextvars

_current_family_id: contextvars.ContextVar[UUID | None] = (
    contextvars.ContextVar("family_id", default=None)
)

def get_current_family_id() -> UUID:
    fid = _current_family_id.get()
    if fid is None:
        raise RuntimeError("No tenant context")
    return fid


# Repository 内部自动获取
class TransactionRepositoryImpl:
    async def list_by_family(self, ...) -> list[Transaction]:
        family_id = get_current_family_id()  # 自动注入
        # 查询时强制带 family_id
```

**关键好处**：业务层调用时**不需要显式传 family_id**，避免漏传导致跨租户泄露。

#### 4.4.3 Rate Limit 中间件

```python
async def rate_limit_middleware(request: Request, call_next):
    if not should_rate_limit(request):
        return await call_next(request)

    key = f"rate:{request.state.user_id}:{request.url.path}"

    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, 60)

    if current > get_limit_for_endpoint(request.url.path):
        raise HTTPException(429, "Too Many Requests")

    return await call_next(request)
```

**限流策略**：

| 端点类型 | 限制 |
|---|---|
| 普通 CRUD | 100 次/分钟 |
| 文字记账 | 30 次/分钟（避免滥用 LLM）|
| 截图记账 | 10 次/分钟（VLM 成本高）|
| 对话流式 | 20 次/分钟（保护 LLM 成本）|
| 数据导出 | 1 次/小时（重操作）|

### 4.5 权限模型

#### 4.5.1 Owner / Member 权限矩阵

| 操作 | Owner | Member |
|---|---|---|
| 查看家庭账本 | ✅ | ✅ |
| 创建/编辑/删除自己的交易 | ✅ | ✅ |
| 编辑/删除他人的家庭交易 | ✅ | ❌ |
| 查看家庭报告 | ✅ | ✅ |
| 创建/编辑预算 | ✅ | ✅ |
| 创建/编辑目标（个人） | ✅ | ✅ |
| 创建/编辑目标（家庭） | ✅ | ✅ |
| 邀请新成员 | ✅ | ❌ |
| 移除成员 | ✅ | ❌ |
| 编辑家庭设置 | ✅ | ❌ |
| 解散家庭 | ✅ | ❌ |
| 数据导出（个人） | ✅ | ✅ |
| 数据导出（全家庭） | ✅ | ❌ |

#### 4.5.2 权限检查实现

```python
# src/presentation/api/deps.py
def require_role(required_role: str):
    """依赖注入: 要求当前用户是指定 role"""
    def dependency(request: Request):
        user_role = request.state.role
        if user_role != required_role and required_role == "owner":
            raise HTTPException(403, "Owner permission required")
        return True
    return dependency


# 使用示例
@router.delete(
    "/families/{family_id}/members/{user_id}",
    dependencies=[Depends(require_role("owner"))],
)
async def remove_member(family_id: UUID, user_id: UUID):
    ...
```

#### 4.5.3 数据级权限（Domain 层）

```python
# src/domain/services/permission_service.py
class TransactionPermissionService:
    @staticmethod
    def can_delete(
        transaction: Transaction,
        current_user: User,
        current_role: str,
    ) -> bool:
        # 个人交易: 只有所有者可删
        if transaction.scope == "personal":
            return transaction.owner_user_id == current_user.id

        # 家庭交易:
        # - 自己的可删
        # - owner 可删任何人的
        if transaction.owner_user_id == current_user.id:
            return True
        if current_role == "owner":
            return True
        return False
```

### 4.6 隐私保护：数据可见性

**核心规则**：个人交易仅自己可见，家庭账本是聚合视图。

```python
class TransactionRepositoryImpl:
    async def list_for_user_view(
        self,
        view_type: str,  # "personal" | "family_aggregate"
    ) -> list[Transaction]:
        family_id = get_current_family_id()
        user_id = get_current_user_id()

        if view_type == "personal":
            # 个人视图: 只看自己的（不管 scope）
            stmt = select(TransactionModel).where(
                TransactionModel.owner_user_id == user_id,
                TransactionModel.deleted_at.is_(None),
            )
        elif view_type == "family_aggregate":
            # 家庭聚合视图: 仅含 scope=family 的
            stmt = select(TransactionModel).where(
                TransactionModel.family_id == family_id,
                TransactionModel.scope == "family",
                TransactionModel.is_internal_transfer.is_(False),
                TransactionModel.deleted_at.is_(None),
            )

        result = await self.session.execute(stmt)
        return [t.to_domain() for t in result.scalars()]
```

**API 层强制**：

```
GET /api/v1/transactions?view=personal    # 仅自己的
GET /api/v1/transactions?view=family      # 家庭聚合（个人交易不显示）
```

**默认值**：`view=personal`（保守优先）。

### 4.7 安全细节

#### 4.7.1 密码存储

```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return pwd_context.verify(password, hashed)
```

bcrypt 是密码哈希事实标准，工作因子 12（默认）。

#### 4.7.2 JWT 密钥管理

```bash
# .env
JWT_SECRET=<openssl rand -hex 32 生成的 256 位密钥>
JWT_ALGORITHM=HS256
JWT_ACCESS_EXPIRE_MINUTES=60
JWT_REFRESH_EXPIRE_DAYS=30
```

#### 4.7.3 CORS 配置

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,  # 严格白名单
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=3600,
)
```

### 4.8 完整认证流（端到端）

multi_tenant 模式下首次注册并使用产品的完整流程：

```
1. 注册
   POST /api/v1/auth/register
   ← 200 + access_token (无 family_id)

2. 创建家庭
   POST /api/v1/families
   Authorization: Bearer <token>
   ← 201 + family_id

3. 重新获取 token（含新 family_id）
   POST /api/v1/auth/refresh
   ← 200 + new access_token (含 family_id)

4. 邀请家庭成员
   POST /api/v1/families/{id}/invitations
   ← 201 + invite_code + invite_url

5. 家庭成员接受邀请
   POST /api/v1/invitations/accept
   { "code": "A3F9X2" }
   ← 200 + 加入家庭

6. 开始正常使用
   POST /api/v1/transactions/from-text
   ...
```

### 4.9 single_family 模式 PIN 保护

**决策 P4-4.1**：可选 PIN（按用户配置）

- 用户设置中可开关"启用 PIN 保护"（user 扩展字段 `pin_required: bool`）
- 启用后登录需要输入 4 位 PIN
- 不启用就保持点头像即登录

**实现**：

```python
@router.post("/auth/single-family-login")
async def single_family_login(request: SingleFamilyLoginRequest):
    user = await user_repo.get(request.user_id)

    if user.pin_required:
        if not request.pin or not verify_pin(request.pin, user.pin_hash):
            raise AuthPinInvalid()

    return create_token_pair(user)
```

---

## 5. 错误码规范

### 5.1 HTTP 状态码使用约定

| 状态码 | 含义 | 何时用 |
|---|---|---|
| **2xx 成功** | | |
| 200 OK | 标准成功 | GET / PATCH / DELETE 成功 |
| 201 Created | 资源已创建 | POST 创建成功 |
| 202 Accepted | 已接受待处理 | 异步任务 / 需要后续确认 |
| 204 No Content | 成功无响应体 | DELETE 后无返回内容 |
| **4xx 客户端错误** | | |
| 400 Bad Request | 通用客户端错误 | 业务规则违反、参数无效 |
| 401 Unauthorized | 未认证 | token 无效或过期 |
| 403 Forbidden | 已认证但无权限 | 非 owner 调用 owner-only 端点 |
| 404 Not Found | 资源不存在 | id 不存在 |
| 409 Conflict | 资源冲突 | 唯一约束冲突 |
| 422 Unprocessable Entity | 数据格式错误 | Pydantic 校验失败（FastAPI 默认） |
| 429 Too Many Requests | 限流 | 触发 rate limit |
| **5xx 服务端错误** | | |
| 500 Internal Server Error | 通用服务端错误 | 未捕获异常 |
| 502 Bad Gateway | 上游服务错误 | LLM/VLM 不可降级失败 |
| 503 Service Unavailable | 服务暂不可用 | 数据库失败、限流保护 |
| 504 Gateway Timeout | 上游超时 | LLM 调用超时 |

**约定**：

| 场景 | 状态码 | 选择依据 |
|---|---|---|
| 字段不合法（如金额为负） | 400 | 业务规则违反 |
| 数据格式错误（如 amount 不是数字） | 422 | FastAPI/Pydantic 自动 |
| 用户已认证但无权操作 | 403 | 不是 401 |
| 已读未读状态切换冲突 | 409 | 状态机违反 |
| LLM 服务故障可降级 | 200 | 业务正常返回降级结果 |
| LLM 服务故障不可降级 | 502 | 明确告知前端 |

### 5.2 业务错误码体系

#### 5.2.1 命名规范

```
{DOMAIN}_{CONTEXT}_{REASON}
```

例：
- `AUTH_TOKEN_EXPIRED`
- `TRANSACTION_AMOUNT_INVALID`
- `GOAL_ALREADY_COMPLETED`

**规则**：
- 全大写 + 下划线
- 简洁可搜（grep 能直接定位）

#### 5.2.2 域 1 · 身份与权限（AUTH_*）

| 错误码 | HTTP | 含义 |
|---|---|---|
| `AUTH_TOKEN_MISSING` | 401 | 缺少 Authorization header |
| `AUTH_TOKEN_INVALID` | 401 | token 解析失败 |
| `AUTH_TOKEN_EXPIRED` | 401 | token 已过期 |
| `AUTH_REFRESH_TOKEN_INVALID` | 401 | refresh token 无效 |
| `AUTH_REFRESH_TOKEN_REVOKED` | 401 | refresh token 已撤销 |
| `AUTH_CREDENTIALS_INVALID` | 401 | 邮箱或密码错误 |
| `AUTH_PIN_REQUIRED` | 401 | 需要 PIN（single_family）|
| `AUTH_PIN_INVALID` | 401 | PIN 错误 |
| `AUTH_USER_NOT_FOUND` | 404 | 用户不存在 |
| `AUTH_USER_INACTIVE` | 403 | 用户已禁用 |
| `AUTH_EMAIL_ALREADY_EXISTS` | 409 | 邮箱已注册 |
| `AUTH_PERMISSION_DENIED` | 403 | 权限不足 |
| `AUTH_OWNER_REQUIRED` | 403 | 仅 owner 可操作 |
| `AUTH_DEPLOYMENT_MODE_MISMATCH` | 400 | 端点不适用当前部署模式 |

#### 5.2.3 家庭与邀请（FAMILY_*）

| 错误码 | HTTP | 含义 |
|---|---|---|
| `FAMILY_NOT_FOUND` | 404 | 家庭不存在 |
| `FAMILY_ACCESS_DENIED` | 403 | 不是该家庭成员 |
| `FAMILY_USER_ALREADY_HAS_FAMILY` | 409 | 用户已有家庭 |
| `FAMILY_MEMBER_NOT_FOUND` | 404 | 成员不存在 |
| `FAMILY_CANNOT_REMOVE_OWNER` | 400 | 不能移除 owner |
| `FAMILY_CANNOT_REMOVE_SELF` | 400 | 不能移除自己 |
| `INVITATION_INVALID` | 400 | 邀请码无效 |
| `INVITATION_EXPIRED` | 400 | 邀请已过期 |
| `INVITATION_ALREADY_ACCEPTED` | 409 | 邀请已被接受 |
| `INVITATION_REVOKED` | 400 | 邀请已撤销 |

#### 5.2.4 交易与账本（TRANSACTION_* / ACCOUNT_* / CATEGORY_*）

| 错误码 | HTTP | 含义 |
|---|---|---|
| `TRANSACTION_NOT_FOUND` | 404 | 交易不存在 |
| `TRANSACTION_AMOUNT_INVALID` | 400 | 金额非法 |
| `TRANSACTION_DATE_INVALID` | 400 | 日期非法 |
| `TRANSACTION_DELETE_FORBIDDEN` | 403 | 无权删除 |
| `TRANSACTION_DEDUP_DETECTED` | 202 | 检测到重复，需用户决策 |
| `TRANSACTION_EXTRACTION_LOW_CONFIDENCE` | 202 | 抽取置信度低，需确认 |
| `TRANSACTION_EXTRACTION_FAILED` | 502 | LLM/VLM 抽取失败 |
| `ACCOUNT_NOT_FOUND` | 404 | 账户不存在 |
| `ACCOUNT_ARCHIVED` | 400 | 账户已归档 |
| `ACCOUNT_TRANSFER_SAME_ACCOUNT` | 400 | 转账源和目标相同 |
| `CATEGORY_NOT_FOUND` | 404 | 分类不存在 |
| `CATEGORY_SYSTEM_CANNOT_DELETE` | 400 | 系统级分类不可删 |
| `CATEGORY_NAME_DUPLICATE` | 409 | 同家庭同名分类已存在 |

#### 5.2.5 预算与目标（BUDGET_* / GOAL_*）

| 错误码 | HTTP | 含义 |
|---|---|---|
| `BUDGET_NOT_FOUND` | 404 | 预算不存在 |
| `BUDGET_AMOUNT_INVALID` | 400 | 预算金额非法 |
| `BUDGET_PERIOD_INVALID` | 400 | 周期非法 |
| `BUDGET_DUPLICATE` | 409 | 同周期同分类预算已存在 |
| `GOAL_NOT_FOUND` | 404 | 目标不存在 |
| `GOAL_ALREADY_COMPLETED` | 409 | 目标已达成 |
| `GOAL_ALREADY_ABANDONED` | 409 | 目标已放弃 |
| `GOAL_TARGET_AMOUNT_INVALID` | 400 | 目标金额非法 |
| `ALLOCATION_NOT_FOUND` | 404 | 分配批次不存在 |
| `ALLOCATION_ALREADY_REVERTED` | 409 | 已撤销 |
| `ALLOCATION_NO_ACTIVE_GOALS` | 400 | 无活跃目标可分配 |

#### 5.2.6 报告与对话（REPORT_* / CHAT_*）

| 错误码 | HTTP | 含义 |
|---|---|---|
| `REPORT_NOT_FOUND` | 404 | 报告不存在 |
| `REPORT_GENERATING` | 202 | 报告正在生成中 |
| `REPORT_GENERATION_FAILED` | 502 | 报告生成失败 |
| `ADVICE_NOT_FOUND` | 404 | 建议不存在 |
| `CHAT_THREAD_NOT_FOUND` | 404 | 会话不存在 |
| `CHAT_MESSAGE_TOO_LONG` | 400 | 消息超长 |
| `NL2SQL_VALIDATION_FAILED` | 400 | SQL 安全校验失败 |
| `NL2SQL_EXECUTION_TIMEOUT` | 504 | SQL 执行超时 |
| `NL2SQL_GENERATION_FAILED` | 502 | LLM 生成 SQL 失败 |

#### 5.2.7 通知（NOTIFICATION_*）

| 错误码 | HTTP | 含义 |
|---|---|---|
| `NOTIFICATION_NOT_FOUND` | 404 | 通知不存在 |
| `NOTIFICATION_PREFERENCE_INVALID_CRON` | 400 | cron 表达式无效 |
| `NOTIFICATION_PREFERENCE_INVALID_TIMEZONE` | 400 | 时区非法 |

#### 5.2.8 通用（COMMON_*）

| 错误码 | HTTP | 含义 |
|---|---|---|
| `COMMON_VALIDATION_ERROR` | 422 | 数据格式错误（FastAPI 默认）|
| `COMMON_RATE_LIMIT_EXCEEDED` | 429 | 限流 |
| `COMMON_INTERNAL_ERROR` | 500 | 未捕获异常 |
| `COMMON_DATABASE_ERROR` | 503 | 数据库错误 |
| `COMMON_EXTERNAL_SERVICE_ERROR` | 502 | 上游服务错误 |
| `COMMON_TIMEOUT` | 504 | 请求超时 |

**总计约 60 个业务错误码** + FastAPI 自动的 422。

### 5.3 错误响应格式

#### 5.3.1 标准格式

```json
{
  "error": {
    "code": "TRANSACTION_AMOUNT_INVALID",
    "message": "金额必须大于 0",
    "details": {
      "field": "amount",
      "received": "-50.00",
      "constraint": "must_be_positive_for_income"
    },
    "trace_id": "01940d8e-...",
    "fallback_action": null
  }
}
```

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `code` | string | ✅ | 业务错误码（机器可读）|
| `message` | string | ✅ | 用户友好的错误描述（中文）|
| `details` | object | ❌ | 错误上下文 |
| `trace_id` | string | ✅ | 关联 Langfuse / Sentry trace |
| `fallback_action` | string | ❌ | 前端降级提示 |

#### 5.3.2 校验错误（FastAPI 422）

```json
{
  "error": {
    "code": "COMMON_VALIDATION_ERROR",
    "message": "请求数据格式错误",
    "details": {
      "errors": [
        {
          "field": "amount",
          "message": "Input should be a valid decimal",
          "type": "decimal_parsing"
        }
      ]
    },
    "trace_id": "..."
  }
}
```

通过自定义 exception handler 把 FastAPI 默认 422 格式转成统一格式。

#### 5.3.3 后端实现

```python
# src/core/exceptions.py
class DomainError(Exception):
    """所有业务错误的基类"""
    code: str = "COMMON_INTERNAL_ERROR"
    http_status: int = 500
    message: str = "Internal error"

    def __init__(
        self,
        message: str | None = None,
        details: dict | None = None,
        fallback_action: str | None = None,
    ):
        self.message = message or self.message
        self.details = details or {}
        self.fallback_action = fallback_action


class TransactionAmountInvalid(DomainError):
    code = "TRANSACTION_AMOUNT_INVALID"
    http_status = 400
    message = "金额非法"


class GoalAlreadyCompleted(DomainError):
    code = "GOAL_ALREADY_COMPLETED"
    http_status = 409
    message = "目标已达成"


# src/presentation/middleware/exception_handler.py
@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
                "trace_id": get_current_trace_id(),
                "fallback_action": exc.fallback_action,
            }
        },
    )
```

业务层抛异常即可：

```python
if amount > 0 and category.kind == "expense":
    raise TransactionAmountInvalid(
        message="支出交易金额必须为负数",
        details={"received": str(amount), "category_kind": "expense"},
    )
```

### 5.4 SSE 流式中的错误

对话流式中，错误以 `event: error` 推送（不改 HTTP 状态码——HTTP 200 已发送）：

```
event: error
data: {
  "code": "NL2SQL_VALIDATION_FAILED",
  "message": "无法生成安全的 SQL 查询",
  "retryable": false,
  "fallback_action": "rephrase_question",
  "trace_id": "..."
}
id: 5

event: done
data: {"status": "failed"}
id: 6
```

**关键点**：SSE 已经返回 200 + 流，不能再用 HTTP 状态码报错——必须用 `event: error` 推送。

### 5.5 错误码使用决策树

```
是否需要前端区分处理?
  │
  ├─ 否 → 用通用错误码（COMMON_*）
  │
  └─ 是 → 是否是常见业务规则违反?
            │
            ├─ 是 → 用具体业务错误码（TRANSACTION_* / GOAL_* 等）
            │      HTTP 4xx
            │
            └─ 否 → 是否是外部服务问题?
                    │
                    ├─ 是 → 用 EXTERNAL_SERVICE_ERROR
                    │      HTTP 5xx + retryable=true
                    │
                    └─ 否 → INTERNAL_ERROR
                           HTTP 500 + Sentry 报警
```

---

## 6. 关键端点详细示例

挑 5 个最有代表性的端点详细展开。

### 6.1 POST /api/v1/transactions/from-text（文字记账）

**Request**：

```json
POST /api/v1/transactions/from-text
Authorization: Bearer <jwt>
Content-Type: application/json

{
  "text": "今天买鞋 400",
  "scope": "personal",
  "account_id": "01940d8e-..."
}
```

**Response 200（高置信度直接创建）**：

```json
{
  "data": {
    "id": "01940d8e-...",
    "amount": "-400.00",
    "merchant": null,
    "category": {
      "id": "01940d8e-...",
      "name": "服饰"
    },
    "transaction_time": "2026-05-09T15:30:00+08:00",
    "scope": "personal",
    "description": "今天买鞋 400",
    "extraction_confidence": 0.92,
    "user_confirmed": true,
    "source": "text"
  },
  "extraction_metadata": {
    "agent_trace_id": "01940d8e-...",
    "tokens_used": 156,
    "latency_ms": 1240
  }
}
```

**Response 202（低置信度需要确认）**：

```json
{
  "data": {
    "draft_id": "01940d8e-...",
    "extracted": {
      "amount": "-400.00",
      "category_suggestions": [
        {"id": "...", "name": "服饰", "confidence": 0.65},
        {"id": "...", "name": "其他", "confidence": 0.55}
      ],
      "merchant": null
    },
    "status": "needs_confirmation",
    "reason": "low_category_confidence"
  }
}
```

**Response 202（去重命中）**：

```json
{
  "data": {
    "draft_id": "01940d8e-...",
    "extracted": { ... },
    "status": "needs_dedup_decision",
    "matched_transaction": {
      "id": "01940d8e-...",
      "amount": "-400.00",
      "transaction_time": "2026-05-09T15:25:00+08:00",
      "merchant": null
    },
    "available_actions": ["skip", "add_anyway", "mark_internal_transfer"]
  }
}
```

**关键设计**：
- 200 = 立即完成；202 = 需要用户后续操作
- 返回 `draft_id` 让前端可在确认后回调
- `extraction_metadata` 暴露 Agent 调用信息

### 6.2 GET /api/v1/transactions（列表 + 过滤）

**Request**：

```
GET /api/v1/transactions?
  scope=family&
  category_id=01940d8e-...&
  date_from=2026-05-01&
  date_to=2026-05-31&
  page=1&
  page_size=20&
  sort=-transaction_time
```

**Response**：

```json
{
  "items": [
    {
      "id": "01940d8e-...",
      "amount": "-38.00",
      "merchant": "星巴克",
      "category": {"id": "...", "name": "餐饮"},
      "transaction_time": "2026-05-09T10:23:00+08:00",
      "scope": "family",
      "owner": {"id": "...", "display_name": "妻子"}
    }
  ],
  "page": 1,
  "page_size": 20,
  "total": 145,
  "has_next": true
}
```

**注意**：列表精简（决策 P4-1.2）——不返回 `metadata_json` / `description` 等大字段。

### 6.3 POST /api/v1/goals/allocations（分配储蓄）

**Request**：

```json
POST /api/v1/goals/allocations
Authorization: Bearer <jwt>

{
  "source_amount": "50.00",
  "source_type": "manual",
  "strategy": "proportional",
  "notes": "今天少喝一杯奶茶"
}
```

**Response 200**：

```json
{
  "data": {
    "allocation_id": "01940d8e-...",
    "source_amount": "50.00",
    "strategy": "proportional",
    "contributions": [
      {
        "goal_id": "...",
        "goal_name": "想买的相机",
        "amount": "10.00",
        "new_current_amount": "1810.00",
        "progress_percent": 60.3
      },
      {
        "goal_id": "...",
        "goal_name": "应急金",
        "amount": "5.00",
        "new_current_amount": "8205.00",
        "progress_percent": 27.4
      }
    ],
    "created_at": "2026-05-09T15:30:00+08:00"
  }
}
```

**关键设计**：
- 一次响应包含所有 contributions（前端不用再查）
- 返回 `new_current_amount` 和 `progress_percent`（前端立即更新进度条）

### 6.4 GET /api/v1/budgets/execution（预算执行）

**Request**：

```
GET /api/v1/budgets/execution?year=2026&month=5&scope=family
```

**Response**：

```json
{
  "data": {
    "period": {"year": 2026, "month": 5},
    "summary": {
      "total_budget": "8000.00",
      "total_spent": "5234.50",
      "total_remaining": "2765.50",
      "execution_percent": 65.4,
      "status": "on_track"
    },
    "categories": [
      {
        "category": {"id": "...", "name": "餐饮"},
        "budget": "2000.00",
        "spent": "1234.50",
        "remaining": "765.50",
        "percent": 61.7,
        "status": "on_track"
      },
      {
        "category": {"id": "...", "name": "交通"},
        "budget": "500.00",
        "spent": "452.00",
        "remaining": "48.00",
        "percent": 90.4,
        "status": "warning"
      }
    ],
    "daily_trend": [
      {"date": "2026-05-01", "amount": "120.00"},
      {"date": "2026-05-02", "amount": "85.50"}
    ]
  }
}
```

**关键设计**：一次响应包含 PRD 4 核心图表全部数据，前端不需要多次调用。

### 6.5 POST /api/v1/families/{id}/invitations（邀请）

**Request**：

```json
POST /api/v1/families/01940d8e-.../invitations
Authorization: Bearer <jwt>

{
  "expires_in_days": 7
}
```

**Response 201**：

```json
{
  "data": {
    "id": "01940d8e-...",
    "invite_code": "A3F9X2",
    "invite_url": "https://app.ffa.com/join?token=eyJhbGciOi...",
    "expires_at": "2026-05-16T15:30:00+08:00",
    "status": "pending"
  }
}
```

**关键设计**：码 + 链接同时生成（PRD 决策），前端可让用户选择哪种方式分享。

### 6.6 OpenAPI 自动文档化

FastAPI 自带 OpenAPI 自动生成。配合 Pydantic schema：

```python
# src/presentation/schemas/transaction.py
from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
from typing import Literal
from uuid import UUID


class TransactionFromTextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500, description="自然语言描述")
    scope: Literal["personal", "family"]
    account_id: UUID


class CategoryRef(BaseModel):
    id: UUID
    name: str


class TransactionResponse(BaseModel):
    id: UUID
    amount: Decimal
    merchant: str | None = None
    category: CategoryRef
    transaction_time: datetime
    scope: str
    extraction_confidence: float | None = None
    user_confirmed: bool
    source: str


class TransactionFromTextResponse(BaseModel):
    data: TransactionResponse
    extraction_metadata: dict
```

**结果**：访问 `http://localhost:8000/docs` 会看到完整的交互式 API 文档（Swagger UI）。

**简历价值**：能讲"基于 OpenAPI + Pydantic 实现契约式 API 设计，自动生成交互式文档"。

---

## 7. 决策日志

| 编号 | 决策 | 理由 |
|---|---|---|
| API-001 | RESTful + 少量 RPC 风格混合 | 平衡 REST 标准化与复杂动作表达力 |
| API-002 | URL 版本（`/api/v1/`）| 业界主流，浏览器友好 |
| API-003 | kebab-case 路径 + snake_case 字段 | 业界标准约定 |
| API-004 | ISO 8601 时间 + 字符串金额 | 避免精度丢失 |
| API-005 | 列表精简、详情完整 | 减少响应体大小 |
| API-006 | 数据库唯一约束兜底幂等性 | 复用 P0-12 去重设计 |
| API-007 | 异步任务用通知+轮询 | 与现有 `unread-count` 端点一致 |
| API-008 | SSE 用于对话流式（B 方案推关键步骤）| token 级流式 + 前端感知速度 |
| API-009 | WebSocket 用于 Agent Console | 双向订阅式 + 多路复用 |
| API-010 | JWT 双 token：Access 1h + Refresh 30d | 安全/体验平衡 |
| API-011 | family_id 嵌入 JWT claims | 避免每次请求查 DB |
| API-012 | 中间件三件套：Auth + Tenant + RateLimit | 关注点分离 |
| API-013 | contextvar 传递 family_id | 避免业务层漏传 |
| API-014 | Owner/Member 两级权限 | YAGNI，V1.5 可扩展 |
| API-015 | view=personal 默认 | 隐私保守优先 |
| API-016 | single_family PIN 可选 | 用户配置驱动 |
| API-017 | 60 个业务错误码 + 命名规范 | 前端可精准处理 |
| API-018 | DomainError 基类 + exception_handler | 业务层抛异常即可 |

---

**文档结束**
