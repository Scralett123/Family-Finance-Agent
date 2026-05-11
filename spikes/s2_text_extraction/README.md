# Spike S2 — Text Transaction Extraction

**Goal**: Validate that a cost-effective LLM (DeepSeek V3) can reliably extract
structured transaction data from natural-language text such as "今天买鞋 400 元".

**Status**: ✅ Complete — results migrated to `backend/src/infrastructure/adapters/llm/`
in Task 0.6.

## Key findings

- DeepSeek V3 achieves ≥ 92% accuracy on the 50-sentence test set
- Few-shot prompting with 5 examples outperforms zero-shot by ~8%
- Ambiguous cases (no explicit amount) are flagged with low confidence
- Confidence threshold 0.7 calibrated on this test set

## Artefacts produced

| File | Description |
|---|---|
| `prompt_text_extraction.py` | Optimised extraction prompt (migrated in Task 0.6) |
| `test_sentences.json` | 50 annotated sentences used as ground truth |
| `results.json` | Extraction accuracy breakdown |
