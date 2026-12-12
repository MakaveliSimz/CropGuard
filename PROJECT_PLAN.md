# CropGuard Project Plan

**Last updated:** 12 December 2026  
**Project root:** `D:\CropGuard`  
**University submission deadline:** 15 December 2026 (from the supplied project brief)

## Current status

**V1.0 verification, 12 December 2026.** [Readiness review](docs/v1-readiness.md) completed with limitations. Publication awaits approval. Full assignment compliance remains open. The diagnostic release gate stays closed.

**Stage:** Phase 2 working application checkpoint (11 December 2026). FastAPI backend, Streamlit client and tests run locally; see [Phase 2 report](docs/phase-2-application.md). Photo checks ship as an experimental, always-referring feature; the diagnostic release gate remains closed. Earlier: See [model comparison](docs/phase-1b-model-comparison.md), [16-country historical climate coverage](docs/phase-1b-regional-climate.md), and [agricultural evidence register](docs/phase-1b-agricultural-evidence.md).

### Completed

- Inspected the workspace and read `docs/phase-1-feasibility.md`.
- Confirmed the workspace was not already a Git repository.
- Inspected local resources:
  - D: drive: approximately **202.88 GB free** at inspection.
  - System memory: approximately **15.65 GB total**, **3.25 GB free** at inspection.
  - Python 3.13.7 is available.
  - Python 3.11 is listed by the launcher but its registered executable path is missing.
  - Python 2.7 (ArcGIS) and a Conda Python 3.8 installation are also listed; do not use the legacy interpreter for this project without a specific compatibility reason.
- Added permanent project instructions in `AGENTS.md`.
- Updated the Phase 1 report to distinguish SADC country selection from verified service coverage and to include climate, model/dataset, and research feasibility gaps.
- Checked primary landing pages for CHIRPS v3, NASA POWER, FAOSTAT, FAO GIEWS, and the FAO Crop Calendar. CHIRPS v3 is available; its project-specific fit and the other sources' geographic/detail coverage still need evaluation.
- Initialized a local Git repository and added `.gitignore`; no remote is configured.
- Established a D:-resident Python 3.13.7 environment and ran two MobileNetV2 ONNX variants on 58 distinct photographs plus 56 degraded variants per export.
- Retrieved and checked 2015–2024 daily NASA POWER data for four points in Zimbabwe, Zambia, and Botswana.
- Compared six alternative CPU artifacts with the MobileNetV2 reference, including a locked 42-photo holdout. TinyViT leads the local research comparison. Independent SADC validation and crop/unsuitable-image rejection remain open.
- Retrieved complete 1991–2020 rainfall, temperature, and humidity for one locality anchor in every SADC country. Station comparison, additional subnational coverage, and crop-calendar validation remain open.

- Phase 2: tested the publisher energy OOD threshold on top of the frozen gate (not adopted: 13/13 vs 14/14 holdout answers, same 1/22 negative passed); added 7 Zimbabwe/Zambia climate points (Harare shares Marondera's grid cell); sourced disease weather conditions from UMN Extension and Crop Protection Network.
- Implemented FastAPI backend, Streamlit client (Home, Protect My Crop, Check My Crop, Get Help, Evidence and Methods), separate client/server requirements, model download script, README; 10 API tests pass including a locked-holdout regression test.

### Not started

- Full assignment/rubric review. The pasted brief ends partway through DATS 6401 requirement 1; obtain the complete requirements.
- Comprehensive SADC crop, disease, crop-calendar, climate, model/dataset, licensing, extension-service, pesticide-register, and supplier-source investigation.
- Permissioned local SADC image acquisition, expert labeling, and geographical validation.
- Model training, calibration, and representative held-out evaluation.
- User testing with farmers and extension officers; expert review of advice wording.
- Final academic analysis, visualizations, and submission package.

## Phases, deliverables, and gates

| Phase | Deliverables | Status / exit gate |
|---|---|---|
| 0. Foundation | `AGENTS.md`, `PROJECT_PLAN.md`, local Git repository, resource baseline, storage policy. | **Complete.** Repository initialized locally; no remote. |
| 1. Feasibility and requirements | Complete DATS rubric; SADC-wide availability versus verified support matrix; initial crop/disease recommendation; dataset/model, climate/calendar, pesticide, extension, mapping, licensing, and privacy evidence; risk and data-gap log. | **Phase 1B checkpoint reached.** Historical point-data retrieval passed across 16 countries. Farmer-facing diagnosis, advisory, treatment, and referral gates remain closed. Full rubric and broader source review remain open. |
| 2. Evidence and data curation | Source-linked crop/disease knowledge; permissioned image manifest; country/district/crop-calendar metadata; climate and referral source inventory; data dictionary and provenance. | **Not started.** Every record must have provenance, usage rights, geography, date, and limitations; no bulk downloads until justified. |
| 3. Model and scientific evaluation | CPU inference benchmark; dataset licensing/overlap review; independent field-image evaluation; abstention, quality, OOD, calibration, per-class results, latency, memory, success/failure examples. | **Phase 1 pilot evidence available.** Formal evaluation, licensing clearance, overlap audit, local labels, and calibration remain open. |
| 4. Backend services | Modular FastAPI health, supported-coverage, image assessment, climate/advisory, knowledge, and resource endpoints; backend-owned inference. | **Prototype complete (Phase 2).** Endpoints implemented and tested; inference backend-owned. |
| 5. Farmer-facing application | Streamlit UI: Home, Check My Crop, Protect My Crop, Get Help, About; mobile-friendly flow, location opt-in/manual fallback, plain-language uncertainty and safety. | **Approved-design implementation verified in Edge at desktop and mobile widths. Pending manual visual approval.** Photo check labelled experimental; scientific documentation remains in `docs/` and the evidence API. |
| 6. Integration and validation | API/UI integration, accessibility and low-bandwidth checks, privacy/coverage/error cases, evaluation visualizations, reproducible tests and run instructions. | **In progress.** Automated API and headless UI checks pass; manual browser, mobile and accessibility review pending. |
| 7. Submission and handoff | Final report/demo/repository contents and evidence mapped to the complete rubric; limitations and reproducibility instructions. | **Not started.** Due 15 December 2026; schedule only after complete rubric is obtained. |

## Coverage principles

- Make all 16 SADC countries selectable, as required, without implying that every country has disease-model, treatment, climate-advisory, or extension coverage.
- Initially investigate maize and tomato and validate maize streak disease, gray leaf spot, tomato early blight, and tomato late blight as candidate image classes. This is a feasibility starting point, not a final supported-class decision.
- Treat Zimbabwe and Zambia as candidate first local-validation/referral contexts, not as the only selectable countries. Confirm district-level local relevance, representative field images, official extension referrals, and national product authorization before release.
- Expand the supported crop/disease set only when actual image availability, independent evaluation, and reliable agricultural information justify it.

## Resource and storage guardrails

- Baseline resources vary over time; recheck free D: space and RAM before large operations.
- At setup time, Python 3.13.7 was the verified available modern interpreter; the Python 3.11 launcher entry points to a missing executable. Select and test a compatible project version before creating a D:-resident environment.
- Keep virtual environments, datasets, weights, caches, intermediate outputs, and temporary files on D:. Configure tools explicitly; do not assume their default cache location is safe.
- Prefer small samples, metadata inventories, point queries, or published summaries over continental raster/model downloads.
- Use one resource-intensive model process at a time; stop and report resource pressure rather than silently proceeding.
- Do not install dependencies or start model downloads until the framework/model decision and disk/cache plan are documented.
