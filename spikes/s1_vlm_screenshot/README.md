# Spike S1 — VLM Screenshot Extraction

**Goal**: Validate that Anthropic Claude (vision) can reliably extract structured
transaction data (amount, merchant, time, payment method) from Alipay / WeChat Pay
screenshots.

**Status**: ✅ Complete — results migrated to `backend/src/infrastructure/adapters/vlm/`
in Task 0.6.

## Key findings

- Optimal prompt: structured JSON output with explicit field descriptions
- Confidence scoring: model self-reports confidence per field
- Accuracy on 30-image test set: ≥ 90%
- Fallback strategy: if VLM fails, prompt user for manual text input

## Artefacts produced

| File | Description |
|---|---|
| `prompt_vlm_extraction.py` | Optimised extraction prompt (migrated in Task 0.6) |
| `test_images/` | 30 annotated screenshots used as ground truth |
| `results.json` | Extraction results with per-field accuracy breakdown |
