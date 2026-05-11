# Spike S3 — Embedding-Based Category Deduplication

**Goal**: Validate cosine-similarity deduplication for transaction categories using
Alibaba DashScope (Qwen) embedding model, and calibrate the similarity threshold.

**Status**: ✅ Complete — threshold and adapter migrated to `backend/src/infrastructure/`
in Task 0.6.

## Key findings

- Qwen text-embedding-v3 produces high-quality embeddings for Chinese financial text
- Cosine similarity threshold **0.83** minimises false-positive duplicates while
  catching true duplicates (calibrated on 200-pair labelled dataset)
- Embedding dimension: 1536; stored in PostgreSQL pgvector column

## Artefacts produced

| File | Description |
|---|---|
| `threshold_calibration.py` | Script that produced the 0.83 threshold |
| `test_pairs.json` | 200 labelled category-pair dataset |
| `results.json` | Precision / recall curve at various thresholds |
