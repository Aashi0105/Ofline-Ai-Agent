# Variance Run Summary

- **Condition**: `B` — Condition B (RAG_TEMPERATURE=0, RAG_SEED=42)
- **Repeat**: `r1`
- **Start Time**: `2026-12-11T11:07:28.718513+05:30`
- **End Time**: `2026-12-11T11:12:35.563751+05:30`
- **Chat Options Passed**: `{"num_predict": 256, "temperature": 0.0, "seed": 42}` (`keep_alive=10m`)
- **Environment Settings**: `RAG_TEMPERATURE=0`, `RAG_SEED=42`, `RAG_N_RESULTS=4`, `RAG_MAX_DISTANCE=0.6`, `RAG_MAX_CHUNK_CHARS=600`, `RAG_MAX_TOKENS=256`

---
# Evaluation Results

- **Date**: 2026-12-11T11:12:35.511212+05:30
- **Chat Model**: `llama3.2:3b`
- **Embedding Model**: `nomic-embed-text`
- **OS**: Windows 11 (AMD64)
- **CPU**: Intel(R) Core(TM) Ultra 5 226V (8 cores / 8 threads)
- **RAM**: 15.55 GB
- **GPU**: Intel(R) Arc(TM) 130V GPU (8GB)
- **Python**: 3.12.0
- **Retrieval Settings**: `n_results=4`, `max_distance=0.6` (squared L2), deduplication enabled

## Corpus & Ingestion

- **PDFs ingested**: 4 (aurora_observatory_guide.pdf, kelpware_microgrid_spec.pdf, pelagic_glider_handbook.pdf, vermilion_botanical_archive.pdf)
- **Total pages**: 12
- **Total chunks**: 12 (1000-char window, 200-char overlap)
- **Ingestion time**: 7.940 s

## Summary Metrics

Evaluated **25** questions (15 single-fact, 5 multi-page, 5 unanswerable) through `agent.run_agent`.

| Metric | Score | Percentage |
| :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 20/20 | 100.00% |
| - Single-Fact Retrieval Hit Rate | 15/15 | 100.00% |
| - Multi-Page Retrieval Hit Rate | 5/5 | 100.00% |
| Answer Keyword Match Rate (Answerable) | 20/20 | 100.00% |
| - Single-Fact Keyword Match Rate | 15/15 | 100.00% |
| - Multi-Page Keyword Match Rate | 5/5 | 100.00% |
| Citation Page Correctness (Answerable) | 20/20 | 100.00% |
| - Single-Fact Citation Correctness | 15/15 | 100.00% |
| - Multi-Page Citation Correctness | 5/5 | 100.00% |
| Refusal Correctness (Unanswerable) | 5/5 | 100.00% |

## Latency

| Stage | p50 | p95 | Min | Max | Sample Size |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Retrieval (`search_documents` / Chroma + embed) | 2096.78 ms | 2150.25 ms | 54.35 ms | 2218.45 ms | 25 calls |
| End-to-End (`agent.run_agent`) | 9.557 s | 21.714 s | 4.139 s | 23.960 s | 25 questions |

## Comparison: Baseline vs. Run 2 vs. Run 3

> **Note:** The evaluation set has only 25 questions (15 single-fact, 5 multi-page, 5 unanswerable), so small differences are not statistically conclusive.

| Metric | Baseline | Run 2 | Run 3 |
| :--- | :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 20/20 (100.00%) |
| - Single-Fact Retrieval Hit Rate | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Retrieval Hit Rate | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| Answer Keyword Match Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 20/20 (100.00%) |
| - Single-Fact Keyword Match Rate | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Keyword Match Rate | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| Citation Page Correctness (Answerable) | 0/20 (0.00%) | 0/20 (0.00%) | 20/20 (100.00%) |
| - Single-Fact Citation Correctness | 0/15 (0.00%) | 0/15 (0.00%) | 15/15 (100.00%) |
| - Multi-Page Citation Correctness | 0/5 (0.00%) | 0/5 (0.00%) | 5/5 (100.00%) |
| Refusal Correctness (Unanswerable) | 5/5 (100.00%) | 4/5 (80.00%) | 5/5 (100.00%) |
| Retrieval Latency p50 | 2114.47 ms | 2110.75 ms | 2096.78 ms |
| Retrieval Latency p95 | 2172.60 ms | 2195.41 ms | 2150.25 ms |
| End-to-End Latency p50 | 14.622 s | 22.409 s | 9.557 s |
| End-to-End Latency p95 | 20.644 s | 28.848 s | 21.714 s |

## Failures & Edge Cases

None — all 25 questions passed every check.

## Per-Question Results

| ID | Category | Retrieval | Keywords | Citation | Refusal | E2E (s) | Tools Used |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | single_fact | PASS | PASS | PASS | - | 5.289 | search_documents |
| q02 | single_fact | PASS | PASS | PASS | - | 4.139 | search_documents |
| q03 | single_fact | PASS | PASS | PASS | - | 18.290 | search_documents |
| q04 | single_fact | PASS | PASS | PASS | - | 22.139 | search_documents |
| q05 | single_fact | PASS | PASS | PASS | - | 10.002 | search_documents |
| q06 | single_fact | PASS | PASS | PASS | - | 23.960 | search_documents |
| q07 | single_fact | PASS | PASS | PASS | - | 9.645 | search_documents |
| q08 | single_fact | PASS | PASS | PASS | - | 9.557 | search_documents |
| q09 | single_fact | PASS | PASS | PASS | - | 7.553 | search_documents |
| q10 | single_fact | PASS | PASS | PASS | - | 8.886 | search_documents |
| q11 | single_fact | PASS | PASS | PASS | - | 8.174 | search_documents |
| q12 | single_fact | PASS | PASS | PASS | - | 8.021 | search_documents |
| q13 | single_fact | PASS | PASS | PASS | - | 18.446 | search_documents |
| q14 | single_fact | PASS | PASS | PASS | - | 6.634 | search_documents |
| q15 | single_fact | PASS | PASS | PASS | - | 18.332 | search_documents |
| q16 | multi_page | PASS | PASS | PASS | - | 8.131 | search_documents |
| q17 | multi_page | PASS | PASS | PASS | - | 20.017 | search_documents |
| q18 | multi_page | PASS | PASS | PASS | - | 8.939 | search_documents |
| q19 | multi_page | PASS | PASS | PASS | - | 12.316 | search_documents |
| q20 | multi_page | PASS | PASS | PASS | - | 14.448 | search_documents |
| q21 | unanswerable | - | - | - | PASS | 6.117 | search_documents |
| q22 | unanswerable | - | - | - | PASS | 19.933 | search_documents |
| q23 | unanswerable | - | - | - | PASS | 14.128 | search_documents |
| q24 | unanswerable | - | - | - | PASS | 5.163 | search_documents |
| q25 | unanswerable | - | - | - | PASS | 4.651 | search_documents |
