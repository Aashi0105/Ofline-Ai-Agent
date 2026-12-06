# Evaluation Results

- **Date**: 2026-12-06T15:25:09.248691+05:30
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
- **Ingestion time**: 6.875 s

## Summary Metrics

Evaluated **25** questions (15 single-fact, 5 multi-page, 5 unanswerable) through `agent.run_agent`.

| Metric | Score | Percentage |
| :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 20/20 | 100.00% |
| - Single-Fact Retrieval Hit Rate | 15/15 | 100.00% |
| - Multi-Page Retrieval Hit Rate | 5/5 | 100.00% |
| Answer Keyword Match Rate (Answerable) | 19/20 | 95.00% |
| - Single-Fact Keyword Match Rate | 14/15 | 93.33% |
| - Multi-Page Keyword Match Rate | 5/5 | 100.00% |
| Citation Page Correctness (Answerable) | 19/20 | 95.00% |
| - Single-Fact Citation Correctness | 14/15 | 93.33% |
| - Multi-Page Citation Correctness | 5/5 | 100.00% |
| Refusal Correctness (Unanswerable) | 5/5 | 100.00% |

## Latency

| Stage | p50 | p95 | Min | Max | Sample Size |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Retrieval (`search_documents` / Chroma + embed) | 2079.33 ms | 2104.55 ms | 75.45 ms | 2111.62 ms | 25 calls |
| End-to-End (`agent.run_agent`) | 21.368 s | 26.173 s | 16.545 s | 27.152 s | 25 questions |

## Comparison: Baseline vs. Run 2 vs. Run 3

> **Note:** The evaluation set has only 25 questions (15 single-fact, 5 multi-page, 5 unanswerable), so small differences are not statistically conclusive.

| Metric | Baseline | Run 2 | Run 3 |
| :--- | :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 20/20 (100.00%) |
| - Single-Fact Retrieval Hit Rate | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Retrieval Hit Rate | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| Answer Keyword Match Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 19/20 (95.00%) |
| - Single-Fact Keyword Match Rate | 14/15 (93.33%) | 15/15 (100.00%) | 14/15 (93.33%) |
| - Multi-Page Keyword Match Rate | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| Citation Page Correctness (Answerable) | 0/20 (0.00%) | 0/20 (0.00%) | 19/20 (95.00%) |
| - Single-Fact Citation Correctness | 0/15 (0.00%) | 0/15 (0.00%) | 14/15 (93.33%) |
| - Multi-Page Citation Correctness | 0/5 (0.00%) | 0/5 (0.00%) | 5/5 (100.00%) |
| Refusal Correctness (Unanswerable) | 5/5 (100.00%) | 4/5 (80.00%) | 5/5 (100.00%) |
| Retrieval Latency p50 | 2114.47 ms | 2110.75 ms | 2079.33 ms |
| Retrieval Latency p95 | 2172.60 ms | 2195.41 ms | 2104.55 ms |
| End-to-End Latency p50 | 14.622 s | 22.409 s | 21.368 s |
| End-to-End Latency p95 | 20.644 s | 28.848 s | 26.173 s |

## Failures & Edge Cases

- **q04** (`single_fact`): missing keywords ['18', 'Saturday']; citation mismatch (expected [3], cited []). Answer preview: `I could not find this in the uploaded documents.`

## Per-Question Results

| ID | Category | Retrieval | Keywords | Citation | Refusal | E2E (s) | Tools Used |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | single_fact | PASS | PASS | PASS | - | 19.816 | search_documents |
| q02 | single_fact | PASS | PASS | PASS | - | 18.917 | search_documents |
| q03 | single_fact | PASS | PASS | PASS | - | 23.272 | search_documents |
| q04 | single_fact | PASS | FAIL | FAIL | - | 21.563 | search_documents |
| q05 | single_fact | PASS | PASS | PASS | - | 20.939 | search_documents |
| q06 | single_fact | PASS | PASS | PASS | - | 21.296 | search_documents |
| q07 | single_fact | PASS | PASS | PASS | - | 23.171 | search_documents |
| q08 | single_fact | PASS | PASS | PASS | - | 23.122 | search_documents |
| q09 | single_fact | PASS | PASS | PASS | - | 24.378 | search_documents |
| q10 | single_fact | PASS | PASS | PASS | - | 23.878 | search_documents |
| q11 | single_fact | PASS | PASS | PASS | - | 22.346 | search_documents |
| q12 | single_fact | PASS | PASS | PASS | - | 22.490 | search_documents |
| q13 | single_fact | PASS | PASS | PASS | - | 21.293 | search_documents |
| q14 | single_fact | PASS | PASS | PASS | - | 18.143 | search_documents |
| q15 | single_fact | PASS | PASS | PASS | - | 21.368 | search_documents |
| q16 | multi_page | PASS | PASS | PASS | - | 19.759 | search_documents |
| q17 | multi_page | PASS | PASS | PASS | - | 19.844 | search_documents |
| q18 | multi_page | PASS | PASS | PASS | - | 23.764 | search_documents |
| q19 | multi_page | PASS | PASS | PASS | - | 25.302 | search_documents |
| q20 | multi_page | PASS | PASS | PASS | - | 21.342 | search_documents |
| q21 | unanswerable | - | - | - | PASS | 16.545 | search_documents |
| q22 | unanswerable | - | - | - | PASS | 19.303 | search_documents |
| q23 | unanswerable | - | - | - | PASS | 18.862 | search_documents |
| q24 | unanswerable | - | - | - | PASS | 27.152 | search_documents |
| q25 | unanswerable | - | - | - | PASS | 26.391 | search_documents |
