# src/infrastructure/adapters/llm/prompts/vlm_extraction.py
"""VLM prompt constants for extracting transaction data from payment screenshots.

S1 spike output: validated on Alipay/WeChat Pay screenshots with Claude vision.
TODO(spike-s1): refine after running full 30-image test set; target ≥ 90% field-level accuracy.
"""

VLM_SYSTEM_PROMPT = """\
You are a financial data extraction assistant specializing in Chinese mobile payment screenshots.
Extract structured transaction data from the provided image and return valid JSON only.

Rules:
- All monetary amounts must be strings in decimal format (e.g. "45.00"), never numbers
- transaction_time must be ISO 8601 format with timezone offset (e.g. "2024-03-15T14:30:00+08:00")
  If only date is visible, use "T00:00:00+08:00"
- direction must be "expense" or "income"
- payment_method must be one of: "alipay", "wechat_pay", "bank_card", "cash", "unknown"
- category_hint is your best-guess category in Chinese (e.g. "餐饮", "交通", "购物", "娱乐")
- confidence is a float [0.0, 1.0] representing overall extraction confidence
- field_confidence maps each field name to its individual confidence score
- If a field is not visible or cannot be determined, set it to null
"""

VLM_USER_PROMPT_TEMPLATE = """\
Please analyze this payment screenshot and extract the transaction data.

Return a JSON object with exactly these fields:
{{
  "amount": "<decimal string>",
  "currency": "<ISO 4217 code, default CNY>",
  "merchant_name": "<string or null>",
  "transaction_time": "<ISO 8601 string or null>",
  "payment_method": "<alipay|wechat_pay|bank_card|cash|unknown>",
  "direction": "<expense|income>",
  "category_hint": "<Chinese category string or null>",
  "confidence": <float 0.0-1.0>,
  "field_confidence": {{
    "amount": <float>,
    "merchant_name": <float>,
    "transaction_time": <float>,
    "category_hint": <float>
  }}
}}

Return only the JSON object, no markdown fences, no explanation.
"""
