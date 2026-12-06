# Evaluation Results

- **Date**: 2026-12-06T01:05:22.460263+05:30
- **Chat Model**: `llama3.2:3b`
- **Embedding Model**: `nomic-embed-text`
- **OS**: Windows 11 (AMD64)
- **CPU**: Intel(R) Core(TM) Ultra 5 226V (8 cores / 8 threads)
- **RAM**: 15.55 GB
- **GPU**: Intel(R) Arc(TM) 130V GPU (8GB)
- **Python**: 3.12.0

## Corpus & Ingestion

- **PDFs ingested**: 4 (aurora_observatory_guide.pdf, kelpware_microgrid_spec.pdf, pelagic_glider_handbook.pdf, vermilion_botanical_archive.pdf)
- **Total pages**: 12
- **Total chunks**: 12 (1000-char window, 200-char overlap)
- **Ingestion time**: 12.175 s

## Summary Metrics

Evaluated **25** questions (15 single-fact, 5 multi-page, 5 unanswerable) through `agent.run_agent`.

| Metric | Score | Percentage |
| :--- | :--- | :--- |
| Retrieval Hit Rate (Answerable) | 18/20 | 90.00% |
| - Single-Fact Retrieval Hit Rate | 14/15 | 93.33% |
| - Multi-Page Retrieval Hit Rate | 4/5 | 80.00% |
| Answer Keyword Match Rate (Answerable) | 18/20 | 90.00% |
| - Single-Fact Keyword Match Rate | 14/15 | 93.33% |
| - Multi-Page Keyword Match Rate | 4/5 | 80.00% |
| Citation Page Correctness (Answerable) | 0/20 | 0.00% |
| - Single-Fact Citation Correctness | 0/15 | 0.00% |
| - Multi-Page Citation Correctness | 0/5 | 0.00% |
| Refusal Correctness (Unanswerable) | 5/5 | 100.00% |

## Latency

| Stage | p50 | p95 | Min | Max | Sample Size |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Retrieval (`search_documents` / Chroma + embed) | 2114.47 ms | 2172.60 ms | 2080.66 ms | 2230.58 ms | 23 calls |
| End-to-End (`agent.run_agent`) | 14.622 s | 20.644 s | 1.906 s | 27.888 s | 25 questions |

## Failures & Edge Cases

- **q01** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The elevation of the Aurora Ridge Optical Observatory is 3,420 meters. The primary mirror of the observatory is coated with protected silver, which maximizes near-infrared reflectance.`
- **q02** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The Aurora Ridge Optical Observatory enters winter shutdown when overnight dome temperatures drop below -22 degrees Celsius.`
- **q03** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The compression method used to archive raw FITS frames at Aurora Ridge Optical Observatory is lossless Rice compression.   The magnetic tape format used is dual LTO-9.`
- **q04** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `At the Aurora Ridge Optical Observatory, public tour groups are limited to 18 visitors per group. Tours run exclusively on Saturday afternoons between 13:00 and 16:30.`
- **q05** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The usable storage capacity of the KelpWare Island Microgrid LFP battery bank is 12.5 MWh. The nominal DC bus voltage is 800 volts.`
- **q06** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The automatic islanding trigger on the KelpWare Island Microgrid occurs within 18 milliseconds when the tie cable frequency deviates outside the 49.5 Hz to 50.5 Hz band.`
- **q07** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The municipal water desalination pumps are throttled by 40 percent during Tier-2 conservation mode on the KelpWare microgrid.`
- **q08** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `KelpWare inverter firmware updates may be staged during the weekly time window of Tuesday 02:00 to 04:00, which is the low-load window. The key type that signs these firmware updates is Ed25519, a type of cryptographic k`
- **q09** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The Vermilion Glasshouse Botanical Archive was founded by Dr. Clara Okafor in 1994. It houses 2,840 cataloged vascular plant specimens across four climate-controlled biomes.`
- **q10** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The predatory mite species used for biological pest control in the Vermilion Glasshouse Botanical Archive is Phytoseiulus persimilis. The recommended release density per square meter is 25 mites.`
- **q11** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `External university researchers must submit Form HB-12 to borrow pressed herbarium sheets from the Vermilion archive for up to 90 days.`
- **q12** (`single_fact`): citation mismatch (expected [1], cited []). Answer preview: `The maximum rated operating depth of the Pelagic-7 underwater glider is 1,000 meters, and the typical horizontal survey speed is 0.28 meters per second.`
- **q13** (`single_fact`): citation mismatch (expected [2], cited []). Answer preview: `The Pelagic-7 CTD sensor samples every 4 seconds. Its SBD telemetry packets are transmitted to shore operations over the Iridium satellite network.`
- **q14** (`single_fact`): retrieval miss (expected pelagic_glider_handbook.pdf pages [3], got []); missing keywords ['140']; citation mismatch (expected [3], cited []). Answer preview: `{"name":"search_documents",""parameters":{}}`
- **q15** (`single_fact`): citation mismatch (expected [3], cited []). Answer preview: `The Pelagic-7 hull O-rings must be tested at a pressure of 110 bar before launch. The acoustic recovery beacon pings at a frequency of 12.0 kHz for up to 72 hours in the event of a mission abort.`
- **q16** (`multi_page`): citation mismatch (expected [1, 2], cited []). Answer preview: `The primary spectrograph at the Aurora Ridge Optical Observatory is the Helios-400 spectrograph. Calibration dark frames must be exposed for 900 seconds while the CCD sensor is stabilized at -110 degrees Celsius.`
- **q17** (`multi_page`): citation mismatch (expected [2, 3], cited []). Answer preview: `The observing proposals are reviewed on two dates:  1. March 15 2. September 15  The night-shift staff at the Aurora Ridge Optical Observatory must carry an LED headlamp with a wavelength of 650 nm.`
- **q18** (`multi_page`): retrieval miss (expected kelpware_microgrid_spec.pdf pages [1, 3], got []); missing keywords ['4.2', 'August']; citation mismatch (expected [1, 3], cited []). Answer preview: `Since you're asking for general knowledge questions or words, I won't use the safe_calculator tool. Instead, I'll provide a direct answer:  The offshore tidal turbine array capacity is not specified in the provided funct`
- **q19** (`multi_page`): citation mismatch (expected [1, 2], cited []). Answer preview: `The cryogenic seed vault in the Vermilion Glasshouse Botanical Archive is chilled to -18 degrees Celsius.  The capacity of the rainwater cisterns feeding the Cloud Montane misting nozzles is 45,000 liters.`
- **q20** (`multi_page`): citation mismatch (expected [1, 2], cited []). Answer preview: `The Pelagic-7 autonomous underwater glider pumps mineral oil between an internal reservoir and an external elastomeric bladder, which serves as its buoyancy engine.  The vehicle surfaces to transmit telemetry every 6 hou`

## Per-Question Results

| ID | Category | Retrieval | Keywords | Citation | Refusal | E2E (s) | Tools Used |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| q01 | single_fact | PASS | PASS | FAIL | - | 15.656 | search_documents |
| q02 | single_fact | PASS | PASS | FAIL | - | 9.240 | search_documents |
| q03 | single_fact | PASS | PASS | FAIL | - | 11.532 | search_documents |
| q04 | single_fact | PASS | PASS | FAIL | - | 12.595 | search_documents |
| q05 | single_fact | PASS | PASS | FAIL | - | 14.318 | search_documents |
| q06 | single_fact | PASS | PASS | FAIL | - | 13.096 | search_documents |
| q07 | single_fact | PASS | PASS | FAIL | - | 14.336 | search_documents |
| q08 | single_fact | PASS | PASS | FAIL | - | 14.622 | search_documents |
| q09 | single_fact | PASS | PASS | FAIL | - | 12.257 | search_documents |
| q10 | single_fact | PASS | PASS | FAIL | - | 13.710 | search_documents |
| q11 | single_fact | PASS | PASS | FAIL | - | 11.764 | search_documents |
| q12 | single_fact | PASS | PASS | FAIL | - | 12.503 | search_documents |
| q13 | single_fact | PASS | PASS | FAIL | - | 14.798 | search_documents |
| q14 | single_fact | FAIL | FAIL | FAIL | - | 1.906 | none |
| q15 | single_fact | PASS | PASS | FAIL | - | 20.833 | search_documents |
| q16 | multi_page | PASS | PASS | FAIL | - | 18.148 | search_documents |
| q17 | multi_page | PASS | PASS | FAIL | - | 17.237 | search_documents |
| q18 | multi_page | FAIL | FAIL | FAIL | - | 16.528 | none |
| q19 | multi_page | PASS | PASS | FAIL | - | 17.542 | search_documents |
| q20 | multi_page | PASS | PASS | FAIL | - | 16.011 | search_documents |
| q21 | unanswerable | - | - | - | PASS | 19.674 | search_documents |
| q22 | unanswerable | - | - | - | PASS | 14.243 | search_documents |
| q23 | unanswerable | - | - | - | PASS | 17.666 | search_documents |
| q24 | unanswerable | - | - | - | PASS | 27.888 | search_documents |
| q25 | unanswerable | - | - | - | PASS | 19.886 | search_documents |
