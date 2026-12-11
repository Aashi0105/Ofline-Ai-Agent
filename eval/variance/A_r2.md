# Variance Run Summary

- **Condition**: `A` — Condition A (Current Defaults)
- **Repeat**: `r2`
- **Start Time**: `2026-12-11T10:52:07.280856+05:30`
- **End Time**: `2026-12-11T10:59:20.179714+05:30`
- **Chat Options Passed**: `{"num_predict": 256}` (`keep_alive=10m`)
- **Environment Settings**: `RAG_TEMPERATURE=None`, `RAG_SEED=None`, `RAG_N_RESULTS=4`, `RAG_MAX_DISTANCE=0.6`, `RAG_MAX_CHUNK_CHARS=600`, `RAG_MAX_TOKENS=256`

---
# Evaluation Results

- **Date**: 2026-12-11T10:59:20.124943+05:30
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
- **Ingestion time**: 11.462 s

## Summary Metrics

Evaluated **25** questions (15 single-fact, 5 multi-page, 5 unanswerable) through `agent.run_agent`.

| Metric | Score | Percentage |
| :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 20/20 | 100.00% |
| - Single-Fact Retrieval Hit Rate | 15/15 | 100.00% |
| - Multi-Page Retrieval Hit Rate | 5/5 | 100.00% |
| Answer Keyword Match Rate (Answerable) | 18/20 | 90.00% |
| - Single-Fact Keyword Match Rate | 15/15 | 100.00% |
| - Multi-Page Keyword Match Rate | 3/5 | 60.00% |
| Citation Page Correctness (Answerable) | 19/20 | 95.00% |
| - Single-Fact Citation Correctness | 15/15 | 100.00% |
| - Multi-Page Citation Correctness | 4/5 | 80.00% |
| Refusal Correctness (Unanswerable) | 5/5 | 100.00% |

## Latency

| Stage | p50 | p95 | Min | Max | Sample Size |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Retrieval (`search_documents` / Chroma + embed) | 2123.16 ms | 2165.12 ms | 62.65 ms | 2180.13 ms | 25 calls |
| End-to-End (`agent.run_agent`) | 18.874 s | 24.009 s | 5.025 s | 27.703 s | 25 questions |

## Comparison: Baseline vs. Run 2 vs. Run 3

> **Note:** The evaluation set has only 25 questions (15 single-fact, 5 multi-page, 5 unanswerable), so small differences are not statistically conclusive.

| Metric | Baseline | Run 2 | Run 3 |
| :--- | :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 20/20 (100.00%) |
| - Single-Fact Retrieval Hit Rate | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Retrieval Hit Rate | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| Answer Keyword Match Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 18/20 (90.00%) |
| - Single-Fact Keyword Match Rate | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Keyword Match Rate | 4/5 (80.00%) | 5/5 (100.00%) | 3/5 (60.00%) |
| Citation Page Correctness (Answerable) | 0/20 (0.00%) | 0/20 (0.00%) | 19/20 (95.00%) |
| - Single-Fact Citation Correctness | 0/15 (0.00%) | 0/15 (0.00%) | 15/15 (100.00%) |
| - Multi-Page Citation Correctness | 0/5 (0.00%) | 0/5 (0.00%) | 4/5 (80.00%) |
| Refusal Correctness (Unanswerable) | 5/5 (100.00%) | 4/5 (80.00%) | 5/5 (100.00%) |
| Retrieval Latency p50 | 2114.47 ms | 2110.75 ms | 2123.16 ms |
| Retrieval Latency p95 | 2172.60 ms | 2195.41 ms | 2165.12 ms |
| End-to-End Latency p50 | 14.622 s | 22.409 s | 18.874 s |
| End-to-End Latency p95 | 20.644 s | 28.848 s | 24.009 s |

## Failures & Edge Cases

- **q16** (`multi_page`): missing keywords ['Helios-400', '900']; citation mismatch (expected [1, 2], cited []). Answer preview: `I could not find this in the uploaded documents.`
- **q19** (`multi_page`): missing keywords ['45,000']. Answer preview: `The cryogenic seed vault in the Vermilion Glasshouse Botanical Archive is chilled to -18 degrees Celsius. However, I could not find the capacity in liters of the rainwater cisterns feeding Cloud Montane misting nozzles i`

## Per-Question Results

| ID | Category | Retrieval | Keywords | Citation | Refusal | E2E (s) | Tools Used |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | single_fact | PASS | PASS | PASS | - | 15.586 | search_documents |
| q02 | single_fact | PASS | PASS | PASS | - | 6.324 | search_documents |
| q03 | single_fact | PASS | PASS | PASS | - | 19.451 | search_documents |
| q04 | single_fact | PASS | PASS | PASS | - | 24.212 | search_documents |
| q05 | single_fact | PASS | PASS | PASS | - | 9.947 | search_documents |
| q06 | single_fact | PASS | PASS | PASS | - | 20.779 | search_documents |
| q07 | single_fact | PASS | PASS | PASS | - | 19.143 | search_documents |
| q08 | single_fact | PASS | PASS | PASS | - | 23.198 | search_documents |
| q09 | single_fact | PASS | PASS | PASS | - | 18.825 | search_documents |
| q10 | single_fact | PASS | PASS | PASS | - | 10.387 | search_documents |
| q11 | single_fact | PASS | PASS | PASS | - | 20.767 | search_documents |
| q12 | single_fact | PASS | PASS | PASS | - | 19.233 | search_documents |
| q13 | single_fact | PASS | PASS | PASS | - | 19.977 | search_documents |
| q14 | single_fact | PASS | PASS | PASS | - | 18.874 | search_documents |
| q15 | single_fact | PASS | PASS | PASS | - | 22.156 | search_documents |
| q16 | multi_page | PASS | FAIL | FAIL | - | 21.741 | search_documents |
| q17 | multi_page | PASS | PASS | PASS | - | 9.385 | search_documents |
| q18 | multi_page | PASS | PASS | PASS | - | 10.021 | search_documents |
| q19 | multi_page | PASS | FAIL | PASS | - | 27.703 | search_documents |
| q20 | multi_page | PASS | PASS | PASS | - | 22.628 | search_documents |
| q21 | unanswerable | - | - | - | PASS | 6.603 | search_documents |
| q22 | unanswerable | - | - | - | PASS | 8.884 | search_documents |
| q23 | unanswerable | - | - | - | PASS | 14.709 | search_documents |
| q24 | unanswerable | - | - | - | PASS | 5.025 | search_documents |
| q25 | unanswerable | - | - | - | PASS | 16.819 | search_documents |
