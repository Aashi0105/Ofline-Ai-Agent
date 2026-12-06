# Evaluation Results

- **Date**: 2026-12-06T01:35:02.930043+05:30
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
- **Ingestion time**: 11.126 s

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
| Citation Page Correctness (Answerable) | 0/20 | 0.00% |
| - Single-Fact Citation Correctness | 0/15 | 0.00% |
| - Multi-Page Citation Correctness | 0/5 | 0.00% |
| Refusal Correctness (Unanswerable) | 4/5 | 80.00% |

## Latency

| Stage | p50 | p95 | Min | Max | Sample Size |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Retrieval (`search_documents` / Chroma + embed) | 2110.75 ms | 2195.41 ms | 2071.83 ms | 2263.58 ms | 25 calls |
| End-to-End (`agent.run_agent`) | 22.409 s | 28.848 s | 16.672 s | 31.950 s | 25 questions |

## Before vs. After Comparison (vs. Baseline)

Baseline: `2026-12-06T01:05:22.460263+05:30` (`n_results=2`, no distance threshold, no deduplication, page-only citations).

> **Note:** The evaluation set has only 25 questions (15 single-fact, 5 multi-page, 5 unanswerable), so small differences are not statistically conclusive.

| Metric | Baseline | After | Change |
| :--- | :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | +10.00 pp |
| - Single-Fact Retrieval Hit Rate | 14/15 (93.33%) | 15/15 (100.00%) | +6.67 pp |
| - Multi-Page Retrieval Hit Rate | 4/5 (80.00%) | 5/5 (100.00%) | +20.00 pp |
| Answer Keyword Match Rate (Answerable) | 18/20 (90.00%) | 20/20 (100.00%) | +10.00 pp |
| - Single-Fact Keyword Match Rate | 14/15 (93.33%) | 15/15 (100.00%) | +6.67 pp |
| - Multi-Page Keyword Match Rate | 4/5 (80.00%) | 5/5 (100.00%) | +20.00 pp |
| Citation Page Correctness (Answerable) | 0/20 (0.00%) | 0/20 (0.00%) | 0.00 pp |
| - Single-Fact Citation Correctness | 0/15 (0.00%) | 0/15 (0.00%) | 0.00 pp |
| - Multi-Page Citation Correctness | 0/5 (0.00%) | 0/5 (0.00%) | 0.00 pp |
| Refusal Correctness (Unanswerable) | 5/5 (100.00%) | 4/5 (80.00%) | -20.00 pp |
| Retrieval Latency p50 | 2114.47 ms | 2110.75 ms | -3.72 ms |
| Retrieval Latency p95 | 2172.60 ms | 2195.41 ms | +22.82 ms |
| End-to-End Latency p50 | 14.622 s | 22.409 s | +7.788 s |
| End-to-End Latency p95 | 20.644 s | 28.848 s | +8.204 s |

## Failures & Edge Cases

- **q01** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The elevation of the Aurora Ridge Optical Observatory is 3,420 meters. The primary mirror of the observatory is coated with protected silver to maximize near-infrared reflectance.`
- **q02** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The Aurora Ridge Optical Observatory enters winter shutdown when overnight dome temperatures drop below -22 degrees Celsius.`
- **q03** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The compression method used to archive raw FITS frames at Aurora Ridge Optical Observatory is lossless Rice compression. The magnetic tape format used is dual LTO-9 tapes.`
- **q04** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `Tours at Aurora Ridge Optical Observatory are limited to 18 visitors per group, and they run exclusively on Saturday afternoons between 13:00 and 16:30.`
- **q05** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The usable storage capacity of the KelpWare Island Microgrid LFP battery bank is 12.5 MWh, and the nominal DC bus voltage is 800 volts.`
- **q06** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The automatic islanding trigger on the KelpWare Island Microgrid occurs within 18 milliseconds if the tie cable frequency deviates.`
- **q07** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `Municipal water desalination pumps are throttled by 40% during Tier-2 conservation mode on the KelpWare microgrid.`
- **q08** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `KelpWare inverter firmware updates may be staged during the Tuesday 02:00 to 04:00 low-load window. The updates are signed with Ed25519 keys.`
- **q09** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The Vermilion Glasshouse Botanical Archive was founded by botanist Dr. Clara Okafor in 1994. It houses 2,840 cataloged vascular plant specimens across four climate-controlled biomes.`
- **q10** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The predatory mite species used for biological pest control in the Vermilion Glasshouse Botanical Archive is Phytoseiulus persimilis. The recommended release density per square meter is 25 mites.`
- **q11** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `To borrow pressed herbarium sheets from the Vermilion archive, external university researchers must submit Form HB-12. The borrowing period is up to 90 days.`
- **q12** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The maximum rated operating depth of the Pelagic-7 underwater glider is 1,000 meters, and the typical horizontal survey speed is 0.28 meters per second.`
- **q13** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The Pelagic-7 CTD sensor samples every 4 seconds. Its SBD telemetry packets are received by the Iridium satellite network.`
- **q14** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `The Pelagic-7 lithium-thionyl chloride battery pack provides 140 days of continuous endurance.`
- **q15** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `The Pelagic-7 hull O-rings must be tested at a pressure of 110 bar before launch. The acoustic recovery beacon pings at a frequency of 12.0 kHz for up to 72 hours to guide recovery vessels.`
- **q16** (`multi_page`): citation mismatch (expected [1, 2], cited []). Answer preview: `The primary spectrograph at the Aurora Ridge Optical Observatory is the Helios-400 spectrograph. Calibration dark frames must be exposed for 900 seconds.`
- **q17** (`multi_page`): citation mismatch (expected [2, 3], cited []). Answer preview: `The two dates for observing proposals review at the Aurora Ridge Optical Observatory are March 15 and September 15.  Night-shift staff must carry an LED headlamp emitting at a wavelength of 650 nm.`
- **q18** (`multi_page`): citation mismatch (expected [1, 3], cited []). Answer preview: `The capacity of the offshore tidal turbine array in the KelpWare Island Microgrid specification is 4.2 MW. Divers inspect the mooring shackles every August during slack neap tides.`
- **q19** (`multi_page`): citation mismatch (expected [1, 2], cited []). Answer preview: `I could not find information on the temperature of the cryogenic seed vault at the Vermilion Glasshouse Botanical Archive. However, according to the document, the seed vault is chilled to -18 degrees Celsius.  I could no`
- **q20** (`multi_page`): citation mismatch (expected [1, 2], cited []). Answer preview: `The Pelagic-7 autonomous underwater glider pumps mineral oil between an internal reservoir and an external elastomeric bladder as its buoyancy engine fluid.  The vehicle surfaces to transmit telemetry every 6 hours, as i`
- **q24** (`unanswerable`): did not refuse / state answer not in documents. Answer preview: `The maximum scientific payload weight of the Pelagic-8 glider is not explicitly stated in the provided documents, however the Pelagic-7 glider's maximum payload is 64 kg.  The acoustic modem baud rate of the Pelagic-8 gl`

## Per-Question Results

| ID | Category | Retrieval | Keywords | Citation | Refusal | E2E (s) | Tools Used |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | single_fact | PASS | PASS | FAIL | - | 29.463 | search_documents |
| q02 | single_fact | PASS | PASS | FAIL | - | 17.014 | search_documents |
| q03 | single_fact | PASS | PASS | FAIL | - | 19.095 | search_documents |
| q04 | single_fact | PASS | PASS | FAIL | - | 22.411 | search_documents |
| q05 | single_fact | PASS | PASS | FAIL | - | 20.700 | search_documents |
| q06 | single_fact | PASS | PASS | FAIL | - | 20.041 | search_documents |
| q07 | single_fact | PASS | PASS | FAIL | - | 24.342 | search_documents |
| q08 | single_fact | PASS | PASS | FAIL | - | 24.549 | search_documents |
| q09 | single_fact | PASS | PASS | FAIL | - | 22.283 | search_documents |
| q10 | single_fact | PASS | PASS | FAIL | - | 23.046 | search_documents |
| q11 | single_fact | PASS | PASS | FAIL | - | 23.876 | search_documents |
| q12 | single_fact | PASS | PASS | FAIL | - | 22.769 | search_documents |
| q13 | single_fact | PASS | PASS | FAIL | - | 22.228 | search_documents |
| q14 | single_fact | PASS | PASS | FAIL | - | 20.549 | search_documents |
| q15 | single_fact | PASS | PASS | FAIL | - | 22.409 | search_documents |
| q16 | multi_page | PASS | PASS | FAIL | - | 21.439 | search_documents |
| q17 | multi_page | PASS | PASS | FAIL | - | 26.386 | search_documents |
| q18 | multi_page | PASS | PASS | FAIL | - | 24.252 | search_documents |
| q19 | multi_page | PASS | PASS | FAIL | - | 31.950 | search_documents |
| q20 | multi_page | PASS | PASS | FAIL | - | 24.578 | search_documents |
| q21 | unanswerable | - | - | - | PASS | 16.672 | search_documents |
| q22 | unanswerable | - | - | - | PASS | 19.236 | search_documents |
| q23 | unanswerable | - | - | - | PASS | 17.468 | search_documents |
| q24 | unanswerable | - | - | - | FAIL | 24.634 | search_documents |
| q25 | unanswerable | - | - | - | PASS | 21.806 | search_documents |
