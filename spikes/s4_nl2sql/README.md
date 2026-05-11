# Spike S4 — NL2SQL for Financial Queries

**Goal**: Validate that Claude Sonnet can generate safe, correct SQL from natural-language
financial questions, and design the 3-layer safety sandbox.

**Status**: ✅ Complete — prompt, sandbox, and LLM-judge migrated in Task 0.6.

## Key findings

- Claude Sonnet 4.5 achieves ≥ 85% execution accuracy on the 40-question test set
- 3-layer sandbox (SELECT-only check → family_id filter check → LIMIT injection)
  blocks all injection attempts in adversarial test set
- Prompt engineering: schema description + 3 few-shot examples + explicit
  family_id reminder reduces cross-tenant leakage to 0%

## Artefacts produced

| File | Description |
|---|---|
| `prompt_nl2sql.py` | Optimised NL2SQL prompt (migrated in Task 0.6) |
| `sandbox.py` | 3-layer SQL safety validator (migrated in Task 0.6) |
| `llm_judge.py` | LLM-as-judge evaluation script (migrated to tests/) |
| `test_questions.json` | 40 annotated NL→SQL question pairs |
| `adversarial_tests.json` | Injection + cross-tenant attack test cases |
