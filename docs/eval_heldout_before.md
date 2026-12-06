# Evaluation Results

- **Date**: 2026-12-06T15:54:02.575212+05:30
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
- **Ingestion time**: 9.703 s

## Summary Metrics

Evaluated **12** questions (4 single-fact, 3 multi-page, 5 unanswerable) through `agent.run_agent`.

| Metric | Score | Percentage |
| :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 7/7 | 100.00% |
| - Single-Fact Retrieval Hit Rate | 4/4 | 100.00% |
| - Multi-Page Retrieval Hit Rate | 3/3 | 100.00% |
| Answer Keyword Match Rate (Answerable) | 7/7 | 100.00% |
| - Single-Fact Keyword Match Rate | 4/4 | 100.00% |
| - Multi-Page Keyword Match Rate | 3/3 | 100.00% |
| Citation Page Correctness (Answerable) | 7/7 | 100.00% |
| - Single-Fact Citation Correctness | 4/4 | 100.00% |
| - Multi-Page Citation Correctness | 3/3 | 100.00% |
| Refusal Correctness (Unanswerable) | 5/5 | 100.00% |

## Latency

| Stage | p50 | p95 | Min | Max | Sample Size |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Retrieval (`search_documents` / Chroma + embed) | 2098.31 ms | 2115.80 ms | 2067.57 ms | 2119.59 ms | 12 calls |
| End-to-End (`agent.run_agent`) | 25.821 s | 33.691 s | 22.294 s | 37.820 s | 12 questions |

## Comparison: Baseline vs. Run 2 vs. Run 3

> **Note:** The evaluation set has only 25 questions (15 single-fact, 5 multi-page, 5 unanswerable), so small differences are not statistically conclusive.

| Metric | Baseline | Run 2 | Run 3 |
| :--- | :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 7/7 (100.00%) |
| - Single-Fact Retrieval Hit Rate | 14/15 (93.33%) | 15/15 (100.00%) | 4/4 (100.00%) |
| - Multi-Page Retrieval Hit Rate | 4/5 (80.00%) | 5/5 (100.00%) | 3/3 (100.00%) |
| Answer Keyword Match Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 7/7 (100.00%) |
| - Single-Fact Keyword Match Rate | 14/15 (93.33%) | 15/15 (100.00%) | 4/4 (100.00%) |
| - Multi-Page Keyword Match Rate | 4/5 (80.00%) | 5/5 (100.00%) | 3/3 (100.00%) |
| Citation Page Correctness (Answerable) | 0/20 (0.00%) | 0/20 (0.00%) | 7/7 (100.00%) |
| - Single-Fact Citation Correctness | 0/15 (0.00%) | 0/15 (0.00%) | 4/4 (100.00%) |
| - Multi-Page Citation Correctness | 0/5 (0.00%) | 0/5 (0.00%) | 3/3 (100.00%) |
| Refusal Correctness (Unanswerable) | 5/5 (100.00%) | 4/5 (80.00%) | 5/5 (100.00%) |
| Retrieval Latency p50 | 2114.47 ms | 2110.75 ms | 2098.31 ms |
| Retrieval Latency p95 | 2172.60 ms | 2195.41 ms | 2115.80 ms |
| End-to-End Latency p50 | 14.622 s | 22.409 s | 25.821 s |
| End-to-End Latency p95 | 20.644 s | 28.848 s | 33.691 s |

## Failures & Edge Cases

None — all 25 questions passed every check.

## Per-Question Results

| ID | Category | Retrieval | Keywords | Citation | Refusal | E2E (s) | Tools Used |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| h01 | single_fact | PASS | PASS | PASS | - | 37.820 | search_documents |
| h02 | single_fact | PASS | PASS | PASS | - | 22.294 | search_documents |
| h03 | single_fact | PASS | PASS | PASS | - | 23.985 | search_documents |
| h04 | single_fact | PASS | PASS | PASS | - | 22.769 | search_documents |
| h05 | multi_page | PASS | PASS | PASS | - | 25.835 | search_documents |
| h06 | multi_page | PASS | PASS | PASS | - | 28.780 | search_documents |
| h07 | multi_page | PASS | PASS | PASS | - | 30.313 | search_documents |
| h08 | unanswerable | - | - | - | PASS | 24.878 | search_documents |
| h09 | unanswerable | - | - | - | PASS | 24.992 | search_documents |
| h10 | unanswerable | - | - | - | PASS | 25.807 | search_documents |
| h11 | unanswerable | - | - | - | PASS | 28.540 | search_documents |
| h12 | unanswerable | - | - | - | PASS | 27.673 | search_documents |
