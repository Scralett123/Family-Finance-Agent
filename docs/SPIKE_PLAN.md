# 技术 Spike 验证规划文档（Spike Plan）

> **Document Version**: v1.0
> **Last Updated**: 2026-05-09
> **Project**: Family Finance Agent
> **Companion Documents**: [PRD.md](./PRD.md) · [TECH_STACK.md](./TECH_STACK.md) · [ARCHITECTURE.md](./ARCHITECTURE.md) · [DATA_MODEL.md](./DATA_MODEL.md) · [API_SPEC.md](./API_SPEC.md)

---

## 文档说明

本文档系统性记录 MVP 开发前的 **5 个技术 Spike** 验证规划——每个 Spike 验证什么、怎么验证、Pass/Fail 标准、失败应对、时间预算。

**Spike 是什么**：用最少代码验证最大风险的技术假设。和 MVP 不同——Spike 不追求可用产品，只追求"我能不能做出来"的答案。

**为什么必须做 Spike**：

整个项目设计阶段（PRD/TECH_STACK/ARCHITECTURE/DATA_MODEL/API_SPEC 5 份文档）基于大量**技术假设**：
- Claude Sonnet 4.5 的 VLM 能识别支付宝截图
- 阿里通义 v4 embedding 中文场景够好
- LangGraph PostgresSaver 能管理多 Agent 线程
- DeepSeek V3 文字抽取准确率达标
- NL2SQL 在中文金融场景能正确生成 SQL

如果直接进入 Sprint 编码，可能在第 3-4 个月才发现某个核心假设失败 → 推倒重来。**Spike 阶段就是在 Sprint 0 用 8 天小代码验证**，避免后续几个月返工。

---

## 目录

1. [风险识别与排序](#1-风险识别与排序)
2. [S1：VLM 截图记账可行性](#2-s1vlm-截图记账可行性)
3. [S2：DeepSeek 文字记账抽取](#3-s2deepseek-v3-文字记账抽取)
4. [S3：阿里通义 v4 中文 Embedding](#4-s3阿里通义-v4-中文-embedding)
5. [S4：NL2SQL 端到端](#5-s4nl2sql-端到端)
6. [S5：LangGraph 多 Agent + PostgresSaver](#6-s5langgraph-多-agent--postgressaver)
7. [执行顺序与时间预算](#7-执行顺序与时间预算)
8. [Spike 阶段工程纪律](#8-spike-阶段工程纪律)
9. [决策日志](#9-决策日志)

---

## 1. 风险识别与排序

### 1.1 风险评估框架

每个"假设"按 2 个维度评估：

| 维度 | 含义 |
|---|---|
| **不确定性** | 当前对这个技术能不能做到的把握有多低 |
| **影响范围** | 如果失败，要重做多少代码 |

**风险评分 = 不确定性 × 影响范围**。只有高分项才值得做 Spike。

### 1.2 全部假设清单

| # | 假设 | 不确定性 | 影响范围 | 是否需 Spike |
|---|---|---|---|---|
| 1 | Claude Sonnet 4.5 VLM 能识别中文支付截图（≥85%）| 高 | 极大 | ✅ **必做** |
| 2 | DeepSeek V3 文字记账抽取（≥90%）| 中 | 大 | ✅ **必做** |
| 3 | 阿里通义 v4 中文 Embedding 分类去重 | 中 | 中 | ✅ **必做** |
| 4 | NL2SQL 在中文金融场景正确率（≥80%）| 高 | 极大 | ✅ **必做** |
| 5 | LangGraph PostgresSaver 4 Agent 并发稳定 | 中 | 大 | ✅ **必做** |
| 6 | SSE 在 4G 网络首字节 < 1s | 低 | 中 | ❌ 可放后期 |
| 7 | UUID v7 在 PG 16 中性能 | 极低 | 小 | ❌ 不必（业界已验证）|
| 8 | pgvector HNSW 索引召回率 | 低 | 中 | ❌ 不必（MVP 数据少）|
| 9 | Langfuse 自部署 + 集成 | 中 | 中 | ⚠️ Sprint 1 启动时一并完成 |
| 10 | 月度成本控制在 ¥80 内 | 中 | 中 | ⚠️ Sprint 1 中段做 |
| 11 | Claude Code 工作流 | 低 | 小 | ❌ 不必 |
| 12 | docker-compose 一键启动 | 极低 | 小 | ❌ 不必 |

### 1.3 风险优先级矩阵

```
              影响范围
              ↑
      极大    │ #1 VLM      #4 NL2SQL
              │ ⭐ P0       ⭐ P0
              │
       大     │ #5 LangGraph #2 文字记账
              │ ⭐ P0        ⭐ P0
              │
       中     │ #9 Langfuse  #3 Embedding
              │ P1           ⭐ P0
              │              #10 成本
              │              P1
       小     │ #6 SSE      #7 UUID v7
              │ 不做         不做
              └──────────────────────────────→
                低         中         高
                          不确定性
```

### 1.4 最终 Spike 清单

#### 必做 Spike（P0）

| Spike | 名称 | 估计天数 |
|---|---|---|
| **S1** | VLM 截图记账可行性 | 2 天 |
| **S2** | DeepSeek 文字记账抽取 | 1 天 |
| **S3** | 阿里通义 v4 中文 Embedding | 0.5 天 |
| **S4** | NL2SQL 端到端 | 3 天 |
| **S5** | LangGraph 多 Agent + PostgresSaver | 1.5 天 |

**总计：8 个工作日（约 1.5 周）**

#### 可选 Spike（P1，Sprint 1 中做）

| Spike | 名称 | 估计天数 | 何时做 |
|---|---|---|---|
| S6 | Langfuse 自部署 + 集成 | 0.5 天 | Sprint 1 启动时 |
| S7 | LLM 月度成本压测 | 1 天 | Sprint 1 中段（有真实数据后）|

### 1.5 Spike 失败的应对策略

| 严重程度 | 应对 |
|---|---|
| 准确率 ≥ 85% / 设计目标 | ✅ 按计划进行 |
| 70-85% | ⚠️ A：调整 PRD 标准 + 加强 HITL |
| 50-70% | ⚠️ B：切换技术栈（如换 GPT-4o VLM）重新 Spike |
| < 50% | ❌ C：改变功能形态（如把"截图直接录入"改为"截图辅助记账"）|

**阶梯式应对**：避免"非黑即白"决策。

---

## 2. S1：VLM 截图记账可行性

### 2.1 Spike 目标

**核心问题**：

> Claude Sonnet 4.5 在中文支付宝/微信截图场景下，能否达到"5 字段抽取 ≥85% 字段级准确率"的 PRD 要求？

**次要问题**：

1. 不同截图类型（支付宝账单详情/微信支付完成页/电商订单截图）的准确率差异？
2. 截图质量（清晰/模糊/部分截屏）对准确率的影响？
3. VLM 调用成本是否符合 ¥0.08/次的估算？
4. VLM 平均延迟是多少（影响 P0-2 用户体验）？

### 2.2 验证范围

**5 字段抽取**（PRD 4.1.2 节）：

| 字段 | 含义 | 难度 |
|---|---|---|
| amount | 金额 | 易 |
| transaction_time | 交易时间 | 中 |
| merchant | 商家名称 | 中 |
| description | 商品/订单描述 | 中 |
| category_hint | 分类暗示 | 难 |

### 2.3 实施步骤

#### Step 1：准备测试数据集（0.5 天）

**30 张真实截图**，按类型分布：

| 类型 | 数量 |
|---|---|
| 支付宝账单详情页 | 8 |
| 微信支付完成页 | 6 |
| 微信账单详情页 | 4 |
| 美团/饿了么订单页 | 4 |
| 淘宝/京东订单详情 | 4 |
| 银行转账截图 | 2 |
| 故意模糊/低清晰度 | 2 |
| **合计** | **30 张** |

**数据脱敏**（重要）：
- 涂掉真实姓名、卡号尾段
- 替换真实金额为合成金额（保持上下文逻辑一致）

**Ground Truth**：每张截图人工填写 5 字段的"正确答案"，存为 JSON：

```json
{
  "image_path": "test_data/alipay_001.png",
  "ground_truth": {
    "amount": "-38.00",
    "transaction_time": "2026-04-15T14:23:00+08:00",
    "merchant": "星巴克",
    "description": "美式咖啡 38.00",
    "category_hint": "餐饮"
  }
}
```

#### Step 2：编写 Spike 脚本（0.5 天）

**最小代码**——单文件 Python 脚本，**不引入应用代码框架**：

```python
# spikes/s1_vlm_screenshot/run_spike.py
import asyncio
import base64
import json
from pathlib import Path
from datetime import datetime
from decimal import Decimal
from anthropic import AsyncAnthropic

PROMPT = """
You are extracting transaction details from a Chinese payment screenshot
(Alipay, WeChat Pay, or e-commerce order page).

Extract these 5 fields and respond ONLY with JSON:
{
  "amount": string,           // 负数=支出, 正数=收入, 例: "-38.00"
  "transaction_time": string, // ISO 8601 with +08:00 timezone
  "merchant": string,         // 商家名称, 找不到填 null
  "description": string,      // 商品/订单描述
  "category_hint": string,    // 8 大类之一: 餐饮/交通/服饰/居家/娱乐/医疗/教育/其他
  "confidence": float         // 0.0-1.0, your overall confidence
}

If you cannot identify a field, use null.
Be conservative with confidence: only use >0.9 if everything is crystal clear.
"""


async def extract_from_image(client: AsyncAnthropic, image_path: Path) -> dict:
    """单张图片调用 VLM, 返回抽取结果"""
    image_data = base64.standard_b64encode(image_path.read_bytes()).decode()

    response = await client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=512,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": image_data,
                }},
                {"type": "text", "text": PROMPT},
            ],
        }],
    )

    return json.loads(response.content[0].text)


async def evaluate_dataset(test_dir: Path) -> list[dict]:
    """评估整个数据集, 返回每张图的对比结果"""
    client = AsyncAnthropic()
    results = []

    for ground_truth_file in test_dir.glob("*.json"):
        gt = json.loads(ground_truth_file.read_text())
        image_path = test_dir / gt["image_path"]

        try:
            extracted = await extract_from_image(client, image_path)
            results.append({
                "image": gt["image_path"],
                "ground_truth": gt["ground_truth"],
                "extracted": extracted,
                "field_match": compare_fields(gt["ground_truth"], extracted),
            })
        except Exception as e:
            results.append({
                "image": gt["image_path"],
                "error": str(e),
            })

    return results


def compare_fields(gt: dict, extracted: dict) -> dict:
    """字段级对比, 返回 5 字段各自的匹配状态"""
    return {
        "amount": _amounts_match(gt["amount"], extracted.get("amount")),
        "merchant": _strings_match(gt["merchant"], extracted.get("merchant")),
        "transaction_time": _times_match(
            gt["transaction_time"],
            extracted.get("transaction_time"),
        ),
        "description": _fuzzy_match(
            gt["description"],
            extracted.get("description"),
        ),
        "category_hint": gt["category_hint"] == extracted.get("category_hint"),
    }


def _amounts_match(gt_amount: str, ext_amount: str | None) -> bool:
    """金额完全相等(精确到分)"""
    if ext_amount is None:
        return False
    return Decimal(gt_amount) == Decimal(ext_amount)


def _strings_match(gt: str | None, ext: str | None) -> bool:
    """字符串忽略空格大小写"""
    if gt is None and ext is None:
        return True
    if gt is None or ext is None:
        return False
    return gt.strip().lower() == ext.strip().lower()


def _times_match(gt_time: str, ext_time: str | None) -> bool:
    """时间允许 ±5 分钟误差"""
    if ext_time is None:
        return False
    gt_dt = datetime.fromisoformat(gt_time)
    ext_dt = datetime.fromisoformat(ext_time)
    return abs((gt_dt - ext_dt).total_seconds()) <= 300


def _fuzzy_match(gt: str, ext: str | None) -> bool:
    """描述允许部分匹配 (Jaccard >= 0.6)"""
    if ext is None:
        return False
    gt_tokens = set(gt)
    ext_tokens = set(ext)
    intersection = gt_tokens & ext_tokens
    union = gt_tokens | ext_tokens
    return len(intersection) / len(union) >= 0.6


def report(results: list[dict]) -> None:
    """生成评估报告"""
    total = len(results)
    field_accuracy = {
        "amount": 0, "merchant": 0, "transaction_time": 0,
        "description": 0, "category_hint": 0,
    }

    for r in results:
        if "error" in r:
            continue
        for field, matched in r["field_match"].items():
            if matched:
                field_accuracy[field] += 1

    print(f"\n=== VLM Spike Report ({total} images) ===")
    for field, count in field_accuracy.items():
        accuracy = count / total * 100
        threshold = "✅" if accuracy >= 85 else "⚠️" if accuracy >= 70 else "❌"
        print(f"{threshold} {field}: {accuracy:.1f}% ({count}/{total})")


if __name__ == "__main__":
    results = asyncio.run(evaluate_dataset(Path("test_data")))
    report(results)
    Path("results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2)
    )
```

**关键设计**：
- 单文件脚本，**不依赖应用代码**（避免 Spike 被框架污染）
- 字段级评估而非整体（精确度更高）
- 时间允许 ±5 分钟误差（截图时间不够精确）
- 描述用 Jaccard 模糊匹配（避免词序差异误判）

#### Step 3：执行评估（0.5 天）

```bash
cd spikes/s1_vlm_screenshot
ANTHROPIC_API_KEY=... python run_spike.py
```

**输出示例**（Pass 场景）：
```
=== VLM Spike Report (30 images) ===
✅ amount: 96.7% (29/30)
✅ merchant: 86.7% (26/30)
✅ transaction_time: 90.0% (27/30)
✅ description: 83.3% (25/30)
⚠️ category_hint: 76.7% (23/30)
```

#### Step 4：分析失败案例（0.5 天）

逐一查看 `results.json` 中失败的 case，归类原因：

| 失败原因 | 应对 |
|---|---|
| Prompt 不够明确 | 优化 prompt（rerun） |
| 截图模糊 | 接受这部分降级（HITL 兜底） |
| 商家名识别为子品牌 | 加 examples 到 prompt |
| 时间格式混乱（如"刚刚"）| Prompt 强调 ISO 8601 |
| Category 偏向"其他" | Prompt 加分类示例 |

如果 Prompt 优化后仍不达标 → 触发 **决策 P5-1.2 阶梯应对**。

### 2.4 成功标准

**Pass 标准**（全部满足）：

| 字段 | 准确率门槛 | 备注 |
|---|---|---|
| amount | ≥ 95% | 金额是核心，不能错 |
| merchant | ≥ 80% | 商家名容错（子品牌 OK）|
| transaction_time | ≥ 85% | 业务时间 |
| description | ≥ 75% | 模糊匹配标准 |
| category_hint | ≥ 70% | 后续 LLM 二次确认 |
| **整体加权** | **≥ 85%** | (amount × 2 + merchant + time + desc + cat) / 6 |
| 平均延迟 | ≤ 4 秒 | 用户可接受范围 |
| 平均成本 | ≤ ¥0.10/次 | PRD 预算内 |

**Fail 应对**：

| 整体加权 | 应对 |
|---|---|
| ≥ 85% | ✅ Pass，按计划进入 Sprint |
| 70-85% | ⚠️ Prompt 优化 1 轮，仍不达标则降低 PRD 标准 + 加强 HITL |
| 50-70% | ❌ 切换 GPT-4o VLM 重新 Spike |
| < 50% | ❌ 改变功能形态（截图辅助 vs 截图录入）|

### 2.5 备选方案

如果 Claude Sonnet 4.5 失败：

| 备选 | 评估 |
|---|---|
| **GPT-4o** | OpenAI 视觉旗舰，需访问海外 |
| **Qwen-VL-Max（阿里）** | 中文场景优化，国内可用 |
| **零一万物 Yi-VL** | 国产开源 |

**推荐预备选**：Qwen-VL-Max（中文场景 + 国内可用）。

### 2.6 输出物

1. **30 张测试截图 + ground truth**（保存为后续回归测试用）
2. **`results.json`**（每张截图的对比结果，留存 baseline）
3. **`SPIKE_S1_REPORT.md`**（结论 + 准确率表 + 失败案例分析 + 决策建议）
4. **优化后的 prompt**（直接给 Sprint 1 用）
5. **成本与延迟基线**（写入 ARCHITECTURE.md 决策日志）

### 2.7 时间预算

| 子任务 | 时长 |
|---|---|
| Step 1: 准备数据集（含脱敏） | 0.5 天 |
| Step 2: 编写脚本 | 0.5 天 |
| Step 3: 执行评估 | 0.5 天 |
| Step 4: 失败分析 + Prompt 优化 + 重跑 | 0.5 天 |
| **合计** | **2 天** |

---

## 3. S2：DeepSeek V3 文字记账抽取

### 3.1 Spike 目标

**核心问题**：

> DeepSeek V3 在中文文字记账场景下，能否达到"5 字段抽取 ≥90% 字段级准确率"？同时验证多 LLM 路由策略的成本节省假设。

### 3.2 验证范围

**5 字段抽取**（PRD 4.1.1）：

| 字段 | 含义 |
|---|---|
| amount | 金额（含正负号约定） |
| transaction_time | 交易时间（"今天"、"昨天" → ISO 时间） |
| merchant | 商家（可选） |
| description | 用户输入的原文摘要 |
| category | 8 大类分类 |

**输入样本类型**：

| 类型 | 示例 |
|---|---|
| 极简 | "鞋 400" |
| 含商家 | "星巴克 38" |
| 含时间 | "昨天打车 25" |
| 含修饰 | "买了双新鞋 400 块" |
| 含错别字 | "今天买靴子4百" |
| 多笔合并 | "中午吃饭 50 + 下午咖啡 30" |
| 含背景信息 | "宝宝奶粉 280 一罐" |
| 收入 | "今天发工资了 8500" |

### 3.3 实施步骤

#### Step 1：准备测试集（0.25 天）

50 条文字记账，按类型分布：

| 类型 | 数量 |
|---|---|
| 极简 | 10 |
| 含商家 | 10 |
| 含时间 | 8 |
| 含修饰/错别字 | 10 |
| 多笔合并 | 5 |
| 收入 | 5 |
| 边缘 case | 2 |
| **合计** | **50 条** |

**Ground truth 标注**：

```json
{
  "input": "宝宝奶粉 280 一罐",
  "ground_truth": {
    "amount": "-280.00",
    "transaction_time": null,
    "merchant": null,
    "description": "宝宝奶粉",
    "category": "居家"
  }
}
```

`null` 表示用户未明确说，Agent 不应"编造"——这点很重要。

#### Step 2：编写 Spike 脚本（0.25 天）

```python
# spikes/s2_text_extraction/run_spike.py
import asyncio
import json
from pathlib import Path
from openai import AsyncOpenAI

# DeepSeek 用 OpenAI 兼容协议
client = AsyncOpenAI(
    api_key="...",
    base_url="https://api.deepseek.com",
)

PROMPT_SYSTEM = """
你是财务记账助手。从用户的中文输入中抽取交易信息。

规则:
1. amount: 支出用负数,收入用正数,精确到分。例: "-38.00", "+8500.00"
2. transaction_time: 解析"今天"、"昨天"等相对时间。如果未提及,返回 null
3. merchant: 商家名称。如果未明确提及,返回 null (不要编造)
4. description: 用户输入的核心内容(不超过 30 字)
5. category: 必须是 8 类之一: 餐饮 / 交通 / 服饰 / 居家 / 娱乐 / 医疗 / 教育 / 其他

仅返回 JSON,不加任何解释:
{"amount": str, "transaction_time": str|null, "merchant": str|null,
 "description": str, "category": str, "confidence": float}

confidence: 0.0-1.0, 你对整体抽取的把握。
"""


async def extract(text: str, today: str = "2026-05-09") -> dict:
    """单条抽取"""
    response = await client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": PROMPT_SYSTEM},
            {"role": "user", "content": f"今天是 {today}。请抽取: {text}"},
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
    )
    return json.loads(response.choices[0].message.content)


# compare_fields / report 等函数与 S1 类似,此处省略


if __name__ == "__main__":
    results = asyncio.run(evaluate_dataset(Path("test_data.json")))
    report(results)
```

**关键差异（vs S1）**：

| 维度 | S1 (VLM) | S2 (Text) |
|---|---|---|
| 测试集大小 | 30 张 | 50 条 |
| 单次成本 | ~¥0.07 | ~¥0.005 |
| 单次延迟 | 3-4 秒 | 0.5-1.5 秒 |
| 收集难度 | 高（截图脱敏）| 低（输入字符串）|
| Pass 标准 | 整体加权 ≥ 85% | 整体加权 ≥ 90% |

#### Step 3：执行 + 失败分析（0.5 天）

**重点关注**：

1. **不要让 Agent 编造**：用户没说商家时，Agent 不能猜
2. **多笔合并**：DeepSeek 是否能识别"中午吃饭 50 + 下午咖啡 30"为 2 笔
3. **错别字鲁棒性**："4 百"、"四百"应都识别为 400
4. **时间相对解析**："昨天" → 准确减一天

### 3.4 成功标准

| 字段 | 准确率门槛 |
|---|---|
| amount | ≥ 98% |
| transaction_time | ≥ 90% |
| merchant | ≥ 85%（含 null 判断） |
| description | ≥ 80% |
| category | ≥ 85% |
| **整体加权** | **≥ 90%** |
| 平均成本 | ≤ ¥0.01/次 |
| 平均延迟 | ≤ 1.5 秒 |

**特殊关注**：**不编造率 ≥ 95%**——用户没说的字段，Agent 必须返回 null。

### 3.5 备选方案

如果 DeepSeek V3 不达标：

| 备选 | 评估 |
|---|---|
| **DeepSeek V3 + Few-shot Examples** | Prompt 加 5 个示例 |
| **Qwen 3 Max（阿里）** | 中文场景同级 |
| **Claude Haiku 4.5** | 性能高但成本是 DeepSeek 5 倍 |
| **降级到 Sonnet** | 成本翻 10 倍，仅作最后兜底 |

### 3.6 时间预算

| 子任务 | 时长 |
|---|---|
| 准备测试集（含 ground truth） | 0.25 天 |
| 编写脚本 | 0.25 天 |
| 执行 + 分析 | 0.25 天 |
| Prompt 优化 + 重跑 | 0.25 天 |
| **合计** | **1 天** |

---

## 4. S3：阿里通义 v4 中文 Embedding

### 4.1 Spike 目标

**核心问题**：

> 阿里通义 v4 embedding 在"中文分类去重"场景下，相似度阈值（如 0.85）能否正确区分"应该归并"和"应该独立"的分类？

**为什么需要 Spike**：

回顾决策 3.3.1（分类反馈学习闭环）：用户每次手动分类，系统通过 embedding 相似度查重。**相似度阈值的合理值是经验性的**，不能拍脑袋。

### 4.2 验证范围

| 用户输入 | 已有分类 | 预期 |
|---|---|---|
| "外卖" | "餐饮" | 应归并 |
| "咖啡" | "餐饮" | 应归并 |
| "打车" | "交通" | 应归并 |
| "高铁票" | "交通" | 应归并 |
| "买衣服" | "服饰" | 应归并 |
| "电费" | "居家" | 应归并 |
| "看病" | "医疗" | 应归并 |
| "买书" | "教育" | 应归并 |
| "应急金存入" | "其他" | 应独立 |
| "投资理财" | "其他" | 应独立 |
| "婴儿奶粉" | "居家" | 边缘 case |
| "宝宝玩具" | "娱乐" | 边缘 case |
| "宠物用品" | "其他" | 应独立 |
| "礼物" | "其他" | 边缘 case |

约 30-40 对，覆盖"应归并"、"应独立"、"边缘"三类。

### 4.3 实施步骤

#### Step 1：准备测试集（0.1 天）

```json
[
  {
    "candidate": "外卖",
    "existing": "餐饮",
    "expected": "merge"
  },
  {
    "candidate": "宠物用品",
    "existing": "其他",
    "expected": "independent"
  }
]
```

#### Step 2：编写 Spike 脚本（0.2 天）

```python
# spikes/s3_embedding/run_spike.py
import asyncio
import json
from pathlib import Path
import dashscope
from dashscope import TextEmbedding
import numpy as np

dashscope.api_key = "..."


async def get_embedding(text: str) -> list[float]:
    """获取单条 embedding (1024 维)"""
    response = TextEmbedding.call(
        model=TextEmbedding.Models.text_embedding_v4,
        input=text,
        output_dim=1024,
    )
    return response.output["embeddings"][0]["embedding"]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """余弦相似度"""
    a, b = np.array(a), np.array(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


async def evaluate_threshold(test_data: list[dict]) -> dict:
    """评估不同阈值下的 precision/recall"""
    pairs_with_similarity = []

    for item in test_data:
        emb_candidate = await get_embedding(item["candidate"])
        emb_existing = await get_embedding(item["existing"])
        similarity = cosine_similarity(emb_candidate, emb_existing)

        pairs_with_similarity.append({
            "candidate": item["candidate"],
            "existing": item["existing"],
            "expected": item["expected"],
            "similarity": similarity,
        })

    # 测试不同阈值
    threshold_results = {}
    for threshold in [0.70, 0.75, 0.80, 0.85, 0.90]:
        tp = fp = tn = fn = 0
        for p in pairs_with_similarity:
            predicted_merge = p["similarity"] >= threshold
            actual_merge = p["expected"] == "merge"

            if predicted_merge and actual_merge:
                tp += 1
            elif predicted_merge and not actual_merge:
                fp += 1
            elif not predicted_merge and not actual_merge:
                tn += 1
            else:
                fn += 1

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

        threshold_results[threshold] = {
            "precision": precision, "recall": recall, "f1": f1,
            "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        }

    return {
        "pairs": pairs_with_similarity,
        "thresholds": threshold_results,
    }


def report(result: dict) -> None:
    print("\n=== Embedding Threshold Analysis ===")
    print(f"{'Threshold':<10} {'Precision':<12} {'Recall':<10} {'F1':<10}")
    for t, m in result["thresholds"].items():
        print(f"{t:<10} {m['precision']:.2%}      {m['recall']:.2%}    {m['f1']:.2%}")

    print("\n=== Borderline Cases (similarity 0.65 - 0.90) ===")
    borderline = [
        p for p in result["pairs"]
        if 0.65 <= p["similarity"] <= 0.90
    ]
    for p in sorted(borderline, key=lambda x: x["similarity"]):
        print(f"  {p['candidate']} <-> {p['existing']}: "
              f"{p['similarity']:.3f} ({p['expected']})")


if __name__ == "__main__":
    test_data = json.loads(Path("test_data.json").read_text())
    result = asyncio.run(evaluate_threshold(test_data))
    report(result)
    Path("results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
```

#### Step 3：分析结果（0.2 天）

**期望输出**：

```
=== Embedding Threshold Analysis ===
Threshold  Precision    Recall    F1
0.70       65.00%       100.00%   78.79%   ← 阈值过低
0.75       80.00%       100.00%   88.89%
0.80       92.31%       96.00%    94.12%   ← F1 最优
0.85       100.00%      88.00%    93.62%
0.90       100.00%      72.00%    83.72%   ← 阈值过高

=== Borderline Cases ===
  宠物用品 <-> 其他: 0.683 (independent)
  礼物 <-> 其他: 0.712 (independent)
  婴儿奶粉 <-> 居家: 0.785 (merge)
  宝宝玩具 <-> 娱乐: 0.823 (merge)
```

### 4.4 成功标准

| 指标 | 门槛 |
|---|---|
| 在某个阈值下，F1 ≥ 0.85 | ✅ Pass |
| 没有阈值能达到 0.80 F1 | ❌ Fail |

**预期阈值**：0.80-0.85。

### 4.5 备选方案

如果阿里通义 v4 不达标：

| 备选 | 评估 |
|---|---|
| **使用 1024 维以外** | dashscope v4 支持多维度 |
| **OpenAI text-embedding-3-large** | 业界顶级，但海外访问 |
| **BAAI/bge-large-zh** | 国产开源，本地部署 |

### 4.6 时间预算

| 子任务 | 时长 |
|---|---|
| 准备 30-40 对测试集 | 0.1 天 |
| 编写脚本 + 执行 | 0.2 天 |
| 阈值分析 + 文档化 | 0.2 天 |
| **合计** | **0.5 天** |

---

## 5. S4：NL2SQL 端到端

### 5.1 为什么这是最复杂的 Spike

S4 是一条完整链路：

```
用户中文问题
   ↓
[1] LLM 生成 SQL（中文 → SQL）
   ↓
[2] SQL 安全沙箱校验
   ↓
[3] SQL 在只读连接上执行
   ↓
[4] 结果返回给 LLM 总结
   ↓
[5] LLM 生成自然语言回答 + 图表 spec
```

**5 个环节，每个都可能出问题**：

| 环节 | 主要风险 |
|---|---|
| 1 | LLM 生成的 SQL 不正确（join 错表、聚合错维度） |
| 2 | 沙箱校验失败（漏检注入、误杀合法 SQL） |
| 3 | SQL 执行超时、空结果 |
| 4 | 结果太大让 LLM 上下文爆炸 |
| 5 | LLM 幻觉编造数字 |

### 5.2 Spike 目标

**核心问题**：

> 在中文家庭财务场景下，NL2SQL 链路能否达到 **80% 端到端正确率**（用户得到正确答案 + 不暴露其他家庭数据）？

### 5.3 验证范围

#### 用户问题分类（40 个问题）

| 难度 | 问题类型 | 示例 | 占比 |
|---|---|---|---|
| L1 简单聚合 | 单维度求和/计数 | "我这个月外卖花了多少？" | 30% |
| L2 时间对比 | 跨周期对比 | "本月 vs 上月餐饮支出" | 25% |
| L3 多维分组 | 按分类/商家分组 | "上个月各类支出占比" | 20% |
| L4 复杂筛选 | 带商家/标签条件 | "星巴克这季度去过几次？" | 15% |
| L5 嵌套查询 | 子查询/CTE | "找出本月超过平均值 50% 的支出" | 10% |

每个问题包含：

```json
{
  "id": "q01",
  "level": "L1",
  "question": "我这个月外卖花了多少？",
  "expected_sql_intent": "SELECT SUM(amount) FROM transactions WHERE family_id=? AND merchant ILIKE '%外卖%' AND transaction_time >= 'YYYY-MM-01' AND deleted_at IS NULL",
  "expected_answer_pattern": "本月外卖支出 ¥\\d+\\.\\d{2}",
  "expected_chart": "bar | line | none"
}
```

### 5.4 实施步骤

#### Step 1：搭建 Spike 环境（0.5 天）

```bash
# spikes/s4_nl2sql/
├── docker-compose.yml      # 单独 PG 实例
├── seed_test_data.sql      # 100 条假交易
├── ground_truth.json       # 40 个问题
├── run_spike.py
└── reports/
```

**测试数据设计要点**：

```sql
-- 场景 1: 跨月数据(测试时间过滤)
-- 场景 2: 多商家(测试 merchant 模糊匹配)
--   '星巴克' / '星巴克 (国贸店)' / 'Starbucks'
-- 场景 3: 多分类
-- 场景 4: 跨家庭数据(测试隔离)
--   2 个 family,各 50 条交易,测试不应跨越
-- 场景 5: 边缘金额(0.01 / 9999.99 / 内部转账 0)
```

#### Step 2：实现 NL2SQL 链路（1 天）

```python
# spikes/s4_nl2sql/run_spike.py
import json
import re
from anthropic import AsyncAnthropic
from sqlalchemy.ext.asyncio import create_async_engine
from sqlglot import parse_one, exp


# === 步骤 1: SQL 生成 ===
SQL_GEN_PROMPT = """
你是 NL2SQL 助手。基于以下 schema 生成 PostgreSQL SQL 查询。

## Schema (relevant tables only)

transactions:
- id (UUID), family_id (UUID, MUST FILTER), owner_user_id (UUID)
- amount (NUMERIC, 负数=支出, 正数=收入)
- category_id (UUID, FK → categories.id)
- transaction_time (TIMESTAMPTZ)
- merchant (VARCHAR, nullable)
- description (VARCHAR, nullable)
- is_internal_transfer (BOOLEAN)
- deleted_at (TIMESTAMPTZ, nullable, 必须过滤 IS NULL)

categories:
- id (UUID), name (VARCHAR), kind (VARCHAR: 'expense' | 'income' | 'transfer')

accounts:
- id (UUID), family_id (UUID), name (VARCHAR), scope (VARCHAR)

## Rules (STRICT)

1. ONLY SELECT statements (no INSERT/UPDATE/DELETE)
2. ALWAYS filter: family_id = :family_id
3. ALWAYS filter: deleted_at IS NULL
4. EXCLUDE internal transfers from family aggregates
5. Use parameter placeholder :family_id
6. Today is {today}
7. Return ONLY the SQL, no explanation

## User Question

{question}
"""


async def generate_sql(client: AsyncAnthropic, question: str, today: str) -> str:
    response = await client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=512,
        messages=[{
            "role": "user",
            "content": SQL_GEN_PROMPT.format(question=question, today=today),
        }],
    )
    return response.content[0].text.strip()


# === 步骤 2: SQL 安全校验(三层) ===
def validate_sql(sql: str, family_id: str) -> tuple[bool, str]:
    try:
        parsed = parse_one(sql, dialect="postgres")
    except Exception as e:
        return False, f"SQL 解析失败: {e}"

    # 校验 1: 必须是 SELECT
    if not isinstance(parsed, exp.Select):
        return False, "仅允许 SELECT 语句"

    # 校验 2: 不允许 DDL/DML 关键字
    sql_upper = sql.upper()
    forbidden = ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER",
                 "CREATE", "TRUNCATE", "GRANT", "REVOKE"]
    for kw in forbidden:
        if re.search(rf"\b{kw}\b", sql_upper):
            return False, f"禁用关键字: {kw}"

    # 校验 3: 必须含 family_id 过滤
    if "family_id" not in sql.lower():
        return False, "缺少 family_id 过滤"

    return True, "OK"


def inject_safety_limit(sql: str) -> str:
    """注入 LIMIT 1000 防止结果集爆炸"""
    parsed = parse_one(sql, dialect="postgres")
    if not parsed.args.get("limit"):
        parsed.set("limit", exp.Limit(expression=exp.Literal.number(1000)))
    return parsed.sql(dialect="postgres")


# === 步骤 3: SQL 执行 ===
async def execute_sql(engine, sql: str, family_id: str) -> list[dict]:
    """在只读连接上执行,5 秒超时"""
    async with engine.connect() as conn:
        await conn.execute(text("SET statement_timeout = '5s'"))
        result = await conn.execute(text(sql), {"family_id": family_id})
        return [dict(row) for row in result.mappings()]


# === 步骤 4: 自然语言回答 ===
ANSWER_PROMPT = """
基于 SQL 查询结果,用中文简洁回答用户问题。

用户问题: {question}
SQL: {sql}
查询结果(前 50 行): {result}

要求:
1. 直接给出数字答案,不复述问题
2. 金额格式: ¥1,234.56
3. 如果结果为空,说明"没有相关记录"
4. 不要编造未在结果中出现的数据

仅返回 JSON: {"answer": "...", "chart_type": "bar|line|none"}
"""


# === 主流程 ===
async def evaluate_question(client, engine, question: dict, family_id: str) -> dict:
    result = {
        "question": question["question"],
        "level": question["level"],
        "stages": {},
    }

    # 阶段 1: SQL 生成
    try:
        sql = await generate_sql(client, question["question"], "2026-05-09")
        result["stages"]["sql_generated"] = sql
    except Exception as e:
        result["stages"]["sql_generation_failed"] = str(e)
        return result

    # 阶段 2: 安全校验
    valid, reason = validate_sql(sql, family_id)
    if not valid:
        result["stages"]["validation_failed"] = reason
        return result

    sql = inject_safety_limit(sql)

    # 阶段 3: 执行
    try:
        rows = await execute_sql(engine, sql, family_id)
        result["stages"]["rows_returned"] = len(rows)
    except Exception as e:
        result["stages"]["execution_failed"] = str(e)
        return result

    # 阶段 4: 答案生成
    try:
        answer = await generate_answer(client, question["question"], sql, rows)
        result["stages"]["final_answer"] = answer
    except Exception as e:
        result["stages"]["answer_generation_failed"] = str(e)

    return result
```

#### Step 3：评估指标设计（关键）

NL2SQL 不能简单用"字段匹配"评估，需要 5 个维度：

| 维度 | 含义 | 自动化 |
|---|---|---|
| **SQL 生成成功率** | LLM 没卡住 | 自动 |
| **沙箱通过率** | 安全校验通过 | 自动 |
| **执行成功率** | 没超时/报错 | 自动 |
| **答案语义正确性** | 数字答对了 | 半自动（LLM-as-judge） |
| **跨家庭隔离** | 不暴露其他家庭数据 | 自动 |

**LLM-as-judge 评估**：

```python
JUDGE_PROMPT = """
你是 SQL 评估专家。判断给出的答案是否正确回答了用户问题。

用户问题: {question}
预期答案模式: {expected_pattern}
实际答案: {actual_answer}
SQL 执行结果: {execution_result}

评分:
- "correct": 答案数字与查询结果一致,且回答了问题
- "partial": 数字对但表述不完整
- "wrong": 数字错误或没回答问题
- "hallucination": 答案中含查询结果中没的数字(幻觉)

仅返回 JSON: {"verdict": "correct|partial|wrong|hallucination", "reason": "..."}
"""
```

#### Step 4：执行 + 失败模式分析（1 天）

预期失败模式：

| 失败类型 | 示例 | 应对 |
|---|---|---|
| **时间解析错** | "上个月" → 30 天前而非月初 | Prompt 加示例 |
| **金额符号错** | 支出当成正数求和 | Prompt 强调约定 |
| **维度选错** | 按 owner 分组而非 category | 加 schema 注释 |
| **JOIN 漏 family_id** | JOIN categories 时没过滤 | 沙箱拦截 |
| **聚合算错** | "平均值"用 SUM/COUNT 而非 AVG | Prompt 加示例 |
| **幻觉数字** | 答案有 SQL 结果中没的数字 | LLM-as-judge 拦截 |

### 5.5 成功标准

| 维度 | L1-L3 门槛 | L4-L5 门槛 |
|---|---|---|
| SQL 生成成功率 | ≥ 95% | ≥ 90% |
| 沙箱通过率（合法 SQL）| ≥ 95% | ≥ 90% |
| 执行成功率 | ≥ 95% | ≥ 85% |
| **答案语义正确率** | **≥ 85%** | **≥ 70%** |
| 跨家庭隔离 | **必须 100%**（任何泄露都 Fail）|
| 端到端延迟 | ≤ 5 秒 P95 |

**整体加权**：
```
总分 = (L1-L3 正确率 × 0.75) + (L4-L5 正确率 × 0.25)
要求: 总分 ≥ 80%
```

**特殊关注**：
- 跨家庭泄露**任何一次都是 Fail**
- 幻觉率必须 < 5%

### 5.6 失败应对（阶梯）

| 总分 | 应对 |
|---|---|
| ≥ 80% | ✅ Pass |
| 65-80% | ⚠️ Prompt 优化 + Few-shot examples 重跑 |
| 50-65% | ⚠️ 降低 PRD 标准（仅支持 L1-L3）+ L4-L5 fallback |
| < 50% | ❌ 重新评估架构（NL → DSL → SQL 两阶段方案）|

**架构降级备选**：

如果纯 NL2SQL 失败率太高，采用 **NL → 结构化查询 DSL → SQL** 的两阶段方案：

```
用户: "我这个月外卖花了多少？"
   ↓ LLM 第 1 步: 生成结构化 DSL
{
  "intent": "aggregate",
  "metric": "sum_amount",
  "filters": [
    {"field": "transaction_time", "op": "current_month"},
    {"field": "merchant", "op": "contains", "value": "外卖"}
  ]
}
   ↓ 应用层第 2 步: DSL → SQL（确定性,不会出错）
SELECT SUM(amount) FROM transactions WHERE ...
```

**作为 V1.5 升级路径在简历中体现**。

### 5.7 输出物

1. **`test_data/seed.sql`**：100 条多样化测试数据
2. **`ground_truth.json`**：40 个问题 + 期望答案
3. **`results.json`**：每个问题的 5 阶段输出 + LLM-judge 评分
4. **`SPIKE_S4_REPORT.md`**：分难度成功率 + 失败模式 + 决策建议
5. **优化后的 prompt**：直接给 Sprint 用
6. **失败 case 数据集**：作为后续回归测试基线

### 5.8 时间预算

| 子任务 | 时长 |
|---|---|
| Step 1: 搭建 Spike 环境 + 测试数据 | 0.5 天 |
| Step 2: 实现 NL2SQL 链路 | 1 天 |
| Step 3: 编写 LLM-as-judge 评估 | 0.5 天 |
| Step 4: 执行 + 失败分析 + 2 轮 prompt 优化 | 1 天 |
| **合计** | **3 天** |

---

## 6. S5：LangGraph 多 Agent + PostgresSaver

### 6.1 Spike 目标

**核心问题**：

> 4 个 Agent（Supervisor / Bookkeeper / Analyst / Planner）共享 LangGraph PostgresSaver 时，是否存在 thread_id 冲突、状态恢复异常或并发问题？

**为什么需要 Spike**：

LangGraph 官方文档大多以单 Agent 演示。**4 个 Agent 共用一个 PostgresSaver 实例 + 不同 thread_id 命名空间** 是我们的具体场景，未在官方 demo 中出现。

### 6.2 验证范围

| 场景 | 测试目的 |
|---|---|
| **场景 1**：单 Agent 多轮对话 | thread_id 命名规范是否生效 |
| **场景 2**：4 Agent 并发执行 | 数据库连接池/锁竞争 |
| **场景 3**：Agent 中断后恢复 | checkpoint 是否完整恢复 |
| **场景 4**：thread_id 跨家庭隔离 | 不同 family_id 不互相干扰 |
| **场景 5**：长会话（50 轮） | checkpoint 表膨胀情况 |

### 6.3 实施步骤

#### Step 1：搭建最小化 Agent 系统（0.5 天）

```python
# spikes/s5_langgraph/run_spike.py
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import StateGraph, END
from typing import TypedDict


class GlobalState(TypedDict):
    family_id: str
    user_id: str
    messages: list
    agent_invoked: str


def make_simple_agent(name: str):
    def node(state: GlobalState) -> dict:
        return {
            "messages": state["messages"] + [f"[{name}] processed"],
            "agent_invoked": name,
        }
    return node


def build_supervisor_graph(checkpointer):
    graph = StateGraph(GlobalState)
    graph.add_node("supervisor", make_simple_agent("Supervisor"))
    graph.add_node("bookkeeper", make_simple_agent("Bookkeeper"))
    graph.add_node("analyst", make_simple_agent("Analyst"))
    graph.add_node("planner", make_simple_agent("Planner"))

    graph.set_entry_point("supervisor")
    graph.add_conditional_edges(
        "supervisor",
        lambda s: random.choice(["bookkeeper", "analyst", "planner"]),
    )
    graph.add_edge("bookkeeper", END)
    graph.add_edge("analyst", END)
    graph.add_edge("planner", END)

    return graph.compile(checkpointer=checkpointer)
```

#### Step 2：场景测试（1 天）

**场景 1：thread_id 命名空间**

```python
async def test_thread_naming():
    """验证 thread_id 命名规范"""
    checkpointer = AsyncPostgresSaver.from_conn_string(POSTGRES_URL)
    await checkpointer.setup()

    graph = build_supervisor_graph(checkpointer)

    config_a = {"configurable": {"thread_id": "fam_A:user_1:analyst"}}
    await graph.ainvoke({"messages": ["问题 1"]}, config=config_a)
    await graph.ainvoke({"messages": ["问题 2"]}, config=config_a)

    state = await graph.aget_state(config_a)
    assert len(state.values["messages"]) == 4
```

**场景 2：4 Agent 并发**

```python
async def test_concurrent_agents():
    """4 个 thread 并发执行"""
    threads = [f"fam_A:user_{i}:analyst" for i in range(4)]

    async def run_one(thread_id):
        config = {"configurable": {"thread_id": thread_id}}
        for _ in range(10):
            await graph.ainvoke({"messages": [f"msg"]}, config=config)

    await asyncio.gather(*[run_one(t) for t in threads])

    for t in threads:
        config = {"configurable": {"thread_id": t}}
        state = await graph.aget_state(config)
        assert len(state.values["messages"]) == 20
```

**场景 3：中断恢复**

```python
async def test_interrupt_recovery():
    """模拟 Agent 在执行到一半时中断,然后恢复"""
    config = {"configurable": {"thread_id": "fam_A:user_1:test"}}

    try:
        await graph.ainvoke(
            {"messages": ["问题"]},
            config=config,
            interrupt_before=["analyst"],
        )
    except Exception:
        pass

    state = await graph.aget_state(config)
    assert state.next == ("analyst",)

    # 恢复执行
    await graph.ainvoke(None, config=config)
    final_state = await graph.aget_state(config)
    assert final_state.next == ()
```

**场景 4：跨家庭隔离**

```python
async def test_cross_family_isolation():
    """两个家庭的 thread 不应互相影响"""
    config_a = {"configurable": {"thread_id": "fam_A:user_1:analyst"}}
    config_b = {"configurable": {"thread_id": "fam_B:user_1:analyst"}}

    await graph.ainvoke({"messages": ["A 的问题"]}, config=config_a)
    await graph.ainvoke({"messages": ["B 的问题"]}, config=config_b)

    state_a = await graph.aget_state(config_a)
    state_b = await graph.aget_state(config_b)

    assert "A 的问题" in str(state_a.values["messages"])
    assert "A 的问题" not in str(state_b.values["messages"])
```

**场景 5：长会话膨胀**

```python
async def test_long_session_checkpoint_size():
    """50 轮对话后,checkpoint 表大小如何"""
    config = {"configurable": {"thread_id": "fam_A:user_1:long"}}

    for i in range(50):
        await graph.ainvoke({"messages": [f"第 {i} 轮"]}, config=config)

    async with engine.connect() as conn:
        result = await conn.execute(text("""
            SELECT
                pg_size_pretty(pg_total_relation_size('checkpoints')) as size,
                COUNT(*) as row_count
            FROM checkpoints
            WHERE thread_id = 'fam_A:user_1:long'
        """))
        row = result.fetchone()
        print(f"50 轮后: {row.size}, {row.row_count} 行")
```

### 6.4 成功标准

| 验证项 | 标准 |
|---|---|
| 场景 1（thread 命名）| ✅ 状态正确累积 |
| 场景 2（并发）| ✅ 4 thread 各自独立，无互相干扰 |
| 场景 3（中断恢复）| ✅ 从 checkpoint 完整恢复 |
| 场景 4（跨家庭）| ✅ 100% 隔离 |
| 场景 5（长会话）| ✅ 表大小线性增长，单 thread < 1MB |

### 6.5 失败应对

| 失败场景 | 应对 |
|---|---|
| 并发死锁 | 升级 LangGraph 版本 / 调整连接池 |
| 跨家庭泄露 | **严重，必须修复**（命名规范 bug） |
| 长会话膨胀严重 | 启用 LangGraph TTL 清理或 V1.5 加压缩 |
| 中断恢复失败 | 用 LangGraph 0.2.x 最新版 |

### 6.6 时间预算

| 子任务 | 时长 |
|---|---|
| 搭建 Agent 系统 | 0.5 天 |
| 5 个场景测试 | 1 天 |
| **合计** | **1.5 天** |

---

## 7. 执行顺序与时间预算

### 7.1 5 个 Spike 的依赖图

```
┌─────────────────────────────────────────────────────────┐
│  S1 VLM 截图                  S4 NL2SQL                 │
│  (2 天, 高风险)               (3 天, 最高风险)          │
│   ↓                            ↓                        │
│   独立                         独立                      │
│   ↓                            ↓                        │
│  S2 文字记账                  S5 LangGraph 多 Agent     │
│  (1 天, 中风险)               (1.5 天, 中风险)          │
│                                ↑                        │
│                              S4 必须先有                │
│                                                         │
│  S3 Embedding                                           │
│  (0.5 天, 低风险)                                       │
└─────────────────────────────────────────────────────────┘
```

**依赖关系**：除 S4→S5 有强依赖（S5 的 Analyst Agent 测试需要 NL2SQL 能力），其他都独立。

### 7.2 执行顺序：风险优先

```
Day 1-2:  S1 VLM 截图          (最大风险,先验证)
Day 3-5:  S4 NL2SQL            (第二大风险,3 天连续)
Day 6:    S2 文字记账          (中风险)
Day 7:    S5 LangGraph 多 Agent (依赖 S4 完成)
Day 7.5:  S5 第二天
Day 8:    S3 Embedding         (低风险,快速收尾)
```

**总计：8 个工作日（约 1.5 周）**

**为什么不"先易后难"**：
- 工程上"先排雷"更稳妥
- S1 失败后还有 6 天可换 GPT-4o / Qwen-VL 重新 Spike
- S4 和 S1 都是高风险但失败模式不同（S1 是 VLM 能力，S4 是 SQL 生成）

### 7.3 详细时间表

#### Week 1：Day 1-5

| 日期 | Spike | 主要工作 | 产出 |
|---|---|---|---|
| Day 1 上午 | S1 VLM | 收集 + 脱敏 30 张截图 | 测试集 |
| Day 1 下午 | S1 VLM | 标注 ground truth + 编写脚本 | 脚本 |
| Day 2 上午 | S1 VLM | 执行 + 失败分析 | 初版结果 |
| Day 2 下午 | S1 VLM | Prompt 优化 + 重跑 | 最终结果 + S1 Report |
| Day 3 | S4 NL2SQL | 搭建环境 + 100 条测试数据 + 40 问题集 | Spike 环境 |
| Day 4 | S4 NL2SQL | 实现 5 阶段链路 + LLM-as-judge | 链路代码 |
| Day 5 | S4 NL2SQL | 执行 + 2 轮 prompt 优化 | S4 Report |

#### Week 2：Day 6-8

| 日期 | Spike | 主要工作 | 产出 |
|---|---|---|---|
| Day 6 | S2 文字记账 | 50 条测试集 + 脚本 + 评估 | S2 Report |
| Day 7 上午 | S5 LangGraph | 搭建 4 Agent + 5 场景测试代码 | 测试代码 |
| Day 7 下午 | S5 LangGraph | 执行 5 场景 + 分析 | S5 Report |
| Day 8 上午 | S3 Embedding | 30+ 对测试 + 阈值扫描 | S3 Report |
| Day 8 下午 | 整理 | 5 份 Spike Report 汇总成 SPIKE_FINDINGS.md | 总报告 |

### 7.4 与 Sprint 0 的衔接

```
┌─────────────────────────────────────────────────────────┐
│ Phase 5: Spike 验证                  8 工作日（~1.5 周）│
│                                                         │
│ 产出: 5 份 Report + SPIKE_PLAN.md + 测试集 + 优化 Prompt│
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ Phase 6: Sprint 拆解                 2 天               │
│                                                         │
│ 基于 Spike 结果调整 Sprint 任务,产出 SPRINT_PLAN.md     │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ Sprint 0: 工程基础                   1 周               │
│                                                         │
│ 仓库初始化 + Docker Compose + Alembic + 基础 CI         │
│ Spike 产出物迁移到正式代码                              │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ Sprint 1+: 正式开发                  ~4 个月            │
└─────────────────────────────────────────────────────────┘
```

**关键衔接点**：

| Spike 产出 | 给 Sprint 用 |
|---|---|
| S1 优化后的 VLM prompt | 直接用于 P0-2 截图记账 |
| S1 30 张测试截图 + ground truth | 后续回归测试基线 |
| S2 优化后的文字抽取 prompt | 直接用于 P0-1 文字记账 |
| S2 50 条测试集 | 评估框架的初始数据集（决策 3.3.5）|
| S3 阈值（如 0.83）| 决策 3.3.1 的实际阈值参数 |
| S4 NL2SQL prompt + 沙箱代码 | P0-5b Analyst 的核心代码 |
| S4 40 问题集 + LLM-judge | 评估框架持续运行的 baseline |
| S5 thread_id 命名规范 | 应用层 ChatThread 表的 langgraph_thread_id |

**没有 Spike，Sprint 1 起步时这些事都要从零开始**——这就是 Spike 阶段的核心价值。

### 7.5 Spike 失败的补救预算

| Spike | Time Box | 失败补救（按概率）|
|---|---|---|
| S1 VLM | 2 天 | Prompt 优化 → 换 Qwen-VL → 改功能形态 |
| S2 文字 | 1 天 | Few-shot examples → 切 Qwen → 升级 Sonnet |
| S3 Embedding | 0.5 天 | 调整阈值 → 换维度 → 换 BGE 模型 |
| S4 NL2SQL | 3 天 | Prompt 优化 → DSL 两阶段方案 → 降低 PRD 标准 |
| S5 LangGraph | 1.5 天 | 升级版本 → 调连接池 → 重新设计 thread 命名 |

**补救预算**：每个 Spike 失败后追加**最多 50% 时间**（如 S1 失败追加 1 天）。**超过则触发架构调整决策**（与 Tech Lead 讨论是否降低标准或换技术）。

---

## 8. Spike 阶段工程纪律

为保证 Spike 不变成"无限期研究"：

| 纪律 | 实施 |
|---|---|
| **Time-boxing** | 每天结束 review 进度，超时 50% 立即触发补救 |
| **Spike ≠ 产品代码** | Spike 代码放 `spikes/` 目录，不污染主代码库 |
| **每个 Spike 强制写 Report** | 即使失败也要 Report |
| **测试集就是产出** | 不只是验证用，要交付到 Sprint 1 |
| **Prompt 版本化** | 每次优化都 commit，便于追溯 |

### 8.1 Spike 阶段对外可见性

为了让 Spike 阶段成为简历亮点：

```markdown
## Project Timeline (README.md)

### Phase 0: Pre-Sprint Spike (Week 1-2)
8 days of high-risk technical validation before Sprint 1:
- [S1 VLM Screenshot Recognition](docs/spikes/SPIKE_S1_REPORT.md) - 89% accuracy
- [S2 Text Extraction (DeepSeek V3)](docs/spikes/SPIKE_S2_REPORT.md) - 92% accuracy
- [S3 Chinese Embedding Threshold](docs/spikes/SPIKE_S3_REPORT.md) - 0.83 optimal threshold
- [S4 NL2SQL End-to-End](docs/spikes/SPIKE_S4_REPORT.md) - 82% weighted accuracy
- [S5 LangGraph Multi-Agent](docs/spikes/SPIKE_S5_REPORT.md) - 5 scenarios passed

### Phase 1+: Sprint Development (Week 3+)
...
```

### 8.2 Spike 仓库结构

```
spikes/
├── README.md                  # 本目录说明
├── s1_vlm_screenshot/
│   ├── test_data/             # 30 张脱敏截图
│   ├── ground_truth.json      # 标注答案
│   ├── run_spike.py           # 评估脚本
│   ├── results.json           # 执行结果
│   ├── prompts/
│   │   ├── v1_initial.txt
│   │   └── v2_optimized.txt
│   └── SPIKE_S1_REPORT.md     # 结论 + 决策建议
├── s2_text_extraction/
├── s3_embedding/
├── s4_nl2sql/
│   ├── docker-compose.yml     # 独立 PG 实例
│   └── ...
├── s5_langgraph/
└── SPIKE_FINDINGS.md          # 5 个 Spike 的总结
```

### 8.3 简历叙事

> "在 8 个工作日内完成 5 个高风险技术点的 Spike 验证：VLM 截图识别（30 张测试集）、DeepSeek 文字抽取（50 条测试集）、阿里通义 Embedding 阈值（F1 曲线扫描）、NL2SQL 端到端（40 问题 + LLM-as-judge 评估）、LangGraph 多 Agent 状态管理（5 关键场景）。每个 Spike 都有明确的 Pass/Fail 标准、time-box 时间盒、阶梯式失败应对策略。Spike 产出的测试集、prompt、阈值参数直接作为 Sprint 1 的回归测试基线和初始参数。这种'编码前先排雷'的研发流程避免了潜在的中后期大规模返工。"

---

## 9. 决策日志

| 编号 | 决策 | 理由 |
|---|---|---|
| SP-001 | 5 个 P0 Spike 全做（8 天） | 平衡时间与风险 |
| SP-002 | 阶梯失败应对（85%/70%/50% 三档）| 避免非黑即白决策 |
| SP-003 | 风险优先序执行（先 S1 后 S4） | 工程上"先排雷"更稳 |
| SP-004 | S1 测试集 30 张 | 平衡统计意义与收集成本 |
| SP-005 | S2 测试集 50 条 | 文字成本低，可多收 |
| SP-006 | S3 全局阈值（MVP）+ 动态阈值（V1.5）| YAGNI |
| SP-007 | S4 失败再做 DSL 备选 Spike | 节省前期时间 |
| SP-008 | S4 用 LLM-as-judge 评估 | 业界标准做法 |
| SP-009 | S5 必须验证跨家庭隔离 | 安全底线 |
| SP-010 | Spike 进 Git + README 主动叙事 | 简历亮点 |
| SP-011 | Spike 代码放独立目录 | 不污染主代码库 |
| SP-012 | 每个 Spike 强制写 Report | 即使失败也产出 |
| SP-013 | Time-box 超时 50% 触发补救 | 避免无限期研究 |
| SP-014 | 测试集作为 Sprint 1 回归基线 | 一次投入，多次复用 |

---

**文档结束**
