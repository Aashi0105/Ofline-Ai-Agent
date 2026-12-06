# Evaluation Results

- **Date**: 2026-12-06T14:43:22.426812+05:30
- **Chat Model**: `llama3.2:3b`
- **Embedding Model**: `nomic-embed-text`
- **OS**: Windows 11 (AMD64)
- **CPU**: Intel(R) Core(TM) Ultra 5 226V (8 cores / 8 threads)
- **RAM**: 15.55 GB
- **GPU**: Intel(R) Arc(TM) 130V GPU (8GB)
- **Python**: 3.12.0
- **Retrieval Settings**: `n_results=2`, `max_distance=None` (squared L2), deduplication enabled

## Corpus & Ingestion

- **PDFs ingested**: 4 (aurora_observatory_guide.pdf, kelpware_microgrid_spec.pdf, pelagic_glider_handbook.pdf, vermilion_botanical_archive.pdf)
- **Total pages**: 12
- **Total chunks**: 12 (1000-char window, 200-char overlap)
- **Ingestion time**: 10.455 s

## Summary Metrics

Evaluated **25** questions (15 single-fact, 5 multi-page, 5 unanswerable) through `agent.run_agent`.

| Metric | Score | Percentage |
| :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 18/20 | 90.00% |
| - Single-Fact Retrieval Hit Rate | 14/15 | 93.33% |
| - Multi-Page Retrieval Hit Rate | 4/5 | 80.00% |
| Answer Keyword Match Rate (Answerable) | 19/20 | 95.00% |
| - Single-Fact Keyword Match Rate | 15/15 | 100.00% |
| - Multi-Page Keyword Match Rate | 4/5 | 80.00% |
| Citation Page Correctness (Answerable) | 0/20 | 0.00% |
| - Single-Fact Citation Correctness | 0/15 | 0.00% |
| - Multi-Page Citation Correctness | 0/5 | 0.00% |
| Refusal Correctness (Unanswerable) | 5/5 | 100.00% |

## Latency

| Stage | p50 | p95 | Min | Max | Sample Size |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Retrieval (`search_documents` / Chroma + embed) | 2122.33 ms | 2196.15 ms | 2073.36 ms | 2220.72 ms | 23 calls |
| End-to-End (`agent.run_agent`) | 12.817 s | 21.262 s | 4.537 s | 24.581 s | 25 questions |

## Comparison: Baseline vs. Run 2 vs. Run 3

> **Note:** The evaluation set has only 25 questions (15 single-fact, 5 multi-page, 5 unanswerable), so small differences are not statistically conclusive.

| Metric | Baseline | Run 2 | Run 3 |
| :--- | :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 18/20 (90.00%) |
| - Single-Fact Retrieval Hit Rate | 14/15 (93.33%) | 15/15 (100.00%) | 14/15 (93.33%) |
| - Multi-Page Retrieval Hit Rate | 4/5 (80.00%) | 5/5 (100.00%) | 4/5 (80.00%) |
| Answer Keyword Match Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | 19/20 (95.00%) |
| - Single-Fact Keyword Match Rate | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Keyword Match Rate | 4/5 (80.00%) | 5/5 (100.00%) | 4/5 (80.00%) |
| Citation Page Correctness (Answerable) | 0/20 (0.00%) | 0/20 (0.00%) | 0/20 (0.00%) |
| - Single-Fact Citation Correctness | 0/15 (0.00%) | 0/15 (0.00%) | 0/15 (0.00%) |
| - Multi-Page Citation Correctness | 0/5 (0.00%) | 0/5 (0.00%) | 0/5 (0.00%) |
| Refusal Correctness (Unanswerable) | 5/5 (100.00%) | 4/5 (80.00%) | 5/5 (100.00%) |
| Retrieval Latency p50 | 2114.47 ms | 2110.75 ms | 2122.33 ms |
| Retrieval Latency p95 | 2172.60 ms | 2195.41 ms | 2196.15 ms |
| End-to-End Latency p50 | 14.622 s | 22.409 s | 12.817 s |
| End-to-End Latency p95 | 20.644 s | 28.848 s | 21.262 s |

## Failures & Edge Cases

- **q01** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The elevation of the Aurora Ridge Optical Observatory is 3,420 meters, and the primary mirror is coated with protected silver to maximize near-infrared reflectance.`
- **q02** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The Aurora Ridge Optical Observatory enters winter shutdown when the overnight dome temperature drops below -22 degrees Celsius.`
- **q03** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The compression method used to archive raw FITS frames at Aurora Ridge Optical Observatory is lossless Rice compression.   The magnetic tape format used to archive the raw FITS frames is dual LTO-9 magnetic tapes.`
- **q04** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `At the Aurora Ridge Optical Observatory, there are 18 visitors allowed per public tour group. Tours run exclusively on Saturday afternoons, between 13:00 and 16:30.`
- **q05** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The usable storage capacity of the KelpWare Island Microgrid LFP battery bank is 12.5 MWh, and the nominal DC bus voltage is 800 volts.`
- **q06** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `Automatic islanding on the KelpWare Island Microgrid triggers within 18 milliseconds if the tie cable frequency deviates outside the 49.5 Hz to 50.5 Hz band.`
- **q07** (`single_fact`): retrieval miss (expected kelpware_microgrid_spec.pdf pages [2], got []); citation mismatch (expected [2], cited []). Answer preview: `The municipal water desalination pumps are throttled by 40% during Tier-2 conservation mode on the KelpWare microgrid.`
- **q08** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `KelpWare inverter firmware updates can be staged during the weekly time window of Tuesday 02:00 to 04:00, which is the low-load window.  The key type that signs these updates is Ed25519, a type of cryptographic key.`
- **q09** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The Vermilion Glasshouse Botanical Archive was founded by Dr. Clara Okafor in 1994. It houses 2,840 cataloged vascular plant specimens across four climate-controlled biomes.`
- **q10** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The predatory mite species used for biological pest control in the Vermilion Glasshouse Botanical Archive is Phytoseiulus persimilis. The recommended release density per square meter is 25 mites.`
- **q11** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `To borrow pressed herbarium sheets from the Vermilion archive, external university researchers must submit Form HB-12 to the curator. The form allows researchers to borrow pressed herbarium sheets for up to 90 days.`
- **q12** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The maximum rated operating depth of the Pelagic-7 underwater glider is 1,000 meters. The typical horizontal survey speed of the glider is 0.28 meters per second.`
- **q13** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The Pelagic-7 CTD sensor samples every 4 seconds. The SBD telemetry packets from the Pelagic-7 are transmitted to shore operations over the Iridium satellite network.`
- **q14** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `The Pelagic-7 lithium-thionyl chloride battery pack provides 140 days of continuous endurance.`
- **q15** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `To answer your original question:  The Pelagic-7 hull O-rings must be tested at a pressure of 110 bar before launch. The acoustic recovery beacon pings at a frequency of 12.0 kHz.`
- **q16** (`multi_page`): citation mismatch (expected [1, 2], cited []). Answer preview: `The primary spectrograph at the Aurora Ridge Optical Observatory is the Helios-400 spectrograph.  Calibration dark frames must be exposed for 900 seconds.`
- **q17** (`multi_page`): citation mismatch (expected [2, 3], cited []). Answer preview: `The two dates when observing proposals are reviewed at the Aurora Ridge Optical Observatory are:  1. March 15 2. September 15  Night-shift staff must carry an LED headlamp emitting at a wavelength of 650 nm (red light) t`
- **q18** (`multi_page`): retrieval miss (expected kelpware_microgrid_spec.pdf pages [1, 3], got []); missing keywords ['4.2', 'August']; citation mismatch (expected [1, 3], cited []). Answer preview: `Since the prompt requires a JSON response with proper arguments for a function call that answers a question that cannot be answered directly by the tool, I will create a JSON response that provides the answer directly:  `
- **q19** (`multi_page`): citation mismatch (expected [1, 2], cited []). Answer preview: `The cryogenic seed vault at the Vermilion Glasshouse Botanical Archive is chilled to -18 degrees Celsius. The rainwater cisterns feeding the Cloud Montane misting nozzles have a capacity of 45,000 liters.`
- **q20** (`multi_page`): citation mismatch (expected [1, 2], cited []). Answer preview: `The Pelagic-7 autonomous underwater glider pumps mineral oil between an internal reservoir and an external elastomeric bladder. The vehicle surfaces to transmit telemetry every 6 hours, where it pitches its nose-down to `

## Per-Question Results

| ID | Category | Retrieval | Keywords | Citation | Refusal | E2E (s) | Tools Used |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | single_fact | PASS | PASS | FAIL | - | 22.134 | search_documents |
| q02 | single_fact | PASS | PASS | FAIL | - | 9.479 | search_documents |
| q03 | single_fact | PASS | PASS | FAIL | - | 13.942 | search_documents |
| q04 | single_fact | PASS | PASS | FAIL | - | 12.097 | search_documents |
| q05 | single_fact | PASS | PASS | FAIL | - | 11.481 | search_documents |
| q06 | single_fact | PASS | PASS | FAIL | - | 11.122 | search_documents |
| q07 | single_fact | FAIL | PASS | FAIL | - | 4.537 | safe_calculator |
| q08 | single_fact | PASS | PASS | FAIL | - | 12.817 | search_documents |
| q09 | single_fact | PASS | PASS | FAIL | - | 11.360 | search_documents |
| q10 | single_fact | PASS | PASS | FAIL | - | 12.843 | search_documents |
| q11 | single_fact | PASS | PASS | FAIL | - | 13.312 | search_documents |
| q12 | single_fact | PASS | PASS | FAIL | - | 12.247 | search_documents |
| q13 | single_fact | PASS | PASS | FAIL | - | 12.332 | search_documents |
| q14 | single_fact | PASS | PASS | FAIL | - | 11.495 | search_documents |
| q15 | single_fact | PASS | PASS | FAIL | - | 13.245 | search_documents |
| q16 | multi_page | PASS | PASS | FAIL | - | 12.773 | search_documents |
| q17 | multi_page | PASS | PASS | FAIL | - | 13.692 | search_documents |
| q18 | multi_page | FAIL | FAIL | FAIL | - | 6.290 | none |
| q19 | multi_page | PASS | PASS | FAIL | - | 15.568 | search_documents |
| q20 | multi_page | PASS | PASS | FAIL | - | 15.402 | search_documents |
| q21 | unanswerable | - | - | - | PASS | 17.736 | search_documents |
| q22 | unanswerable | - | - | - | PASS | 12.784 | search_documents |
| q23 | unanswerable | - | - | - | PASS | 17.774 | search_documents |
| q24 | unanswerable | - | - | - | PASS | 24.581 | search_documents |
| q25 | unanswerable | - | - | - | PASS | 16.725 | search_documents |
