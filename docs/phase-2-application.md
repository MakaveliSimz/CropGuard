# CropGuard Phase 2: experiments and working application

**11 December 2026** · Submission deadline **15 December 2026**

**Decision:** Ship TinyViT-11M INT8 behind the unchanged Phase 1B screened gate as an *experimental* photo check. The publisher's energy out-of-distribution threshold made the gate no safer, so it was not adopted. Climate-based seasonal watch levels are the primary service. The FastAPI backend, Streamlit client and tests run locally.

## Experiment 1: energy out-of-distribution threshold

The script [energy_gate.py](../experiments/phase2/energy_gate.py) added the publisher's fixed `energy_threshold` (−5.740, from `config.json`) to the frozen Phase 1B rule. Energy is computed as E = −T·logsumexp(z/T) with the publisher temperature (1.026). The formula is a CropGuard assumption, because the publisher's gate code was not retrieved. Nothing was fitted.

| Split | Rule | Pilot answered / correct | Negatives passed |
|---|---|---:|---:|
| Exploratory (29 pilot, 23 neg.) | Phase 1B screened | 16 / 15 | 1 |
| Exploratory | + energy | 16 / 15 | 1 |
| Holdout (20 pilot, 22 neg.) | Phase 1B screened | **14 / 14** | **1** |
| Holdout | + energy | 13 / 13 | 1 |

Energy alone classed 3/6 unrelated and 5/6 rice holdout photos as in-distribution, so it cannot separate the hard cases. Re-running the screened rule reproduced the Phase 1B holdout counts exactly. Outputs: `data/processed/phase2/energy_gate.json` and `energy-{explore,holdout}.csv`.

## Experiment 2: additional climate localities

The script [climate_extra.py](../experiments/phase2/climate_extra.py) reuses the Phase 1B NASA POWER retrieval and validation code to add approximate town-centre points: Harare, Bulawayo, Mutare and Masvingo (Zimbabwe), and Lusaka, Chipata and Kasama (Zambia). All seven returned 10,958 complete days (1991–2020) with no fill values. **Harare's series is identical to Marondera's.** Both fall in one NASA POWER grid cell, so the app flags the pair instead of presenting them as independent.

| Locality | Annual rain (mm) | Wettest month (mm) |
|---|---:|---|
| Harare | 774.8 | Jan (192.5), same cell as Marondera |
| Bulawayo | 625.6 | Dec (136.1) |
| Mutare | 1,028.7 | Dec (226.1) |
| Masvingo | 669.6 | Dec (145.0) |
| Lusaka | 766.1 | Jan (202.8) |
| Chipata | 928.9 | Jan (256.4) |
| Kasama | 1,084.5 | Jan (254.9) |

## Disease weather sources (fetched 11 December 2026)

| Disease | Source statement used | Watch band (monthly mean) |
|---|---|---|
| Maize gray leaf spot | UMN (reviewed 2018): moderate to warm temperatures with >24 h of >95% humidity or wet weather. CPN (2018): warm (80s °F), >90% humidity for 12+ h. | 20–32 °C (CropGuard interpretation) |
| Tomato early blight | UMN (reviewed 2024): develops at 59–80 °F, optimum 82–86 °F; spreads with wet weather, heavy dew or RH ≥ 90%. | 15–30 °C |
| Tomato late blight | UMN (reviewed 2021): favours cool (60–70 °F), damp conditions; hot, dry days halt spread. | 15–21 °C |

Moisture is scored from monthly mean RH (≥80% = 2, ≥70% = 1) and, for rain-fed crops only, monthly rain (≥100 mm = 2, ≥50 mm = 1). These cut-offs are CropGuard screening assumptions. Monthly means cannot capture hours of leaf wetness. The APS Education Center pages returned HTTP 403 and are not cited. [UMN GLS](https://extension.umn.edu/agriculture/crop-production/corn/gray-leaf-spot-on-corn) · [CPN GLS](https://cropprotectionnetwork.org/encyclopedia/gray-leaf-spot-of-corn) · [UMN early blight](https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato) · [UMN late blight](https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight)

## Application

- **Backend (FastAPI):**
  - Endpoints: `/api/health`, `/api/countries`, `/api/countries/{c}/localities`, `/api/nearest`, `/api/climate`, `/api/climate/seasons`, `/api/advisory`, `/api/assess`, `/api/assistance/{c}`, `/api/suppliers`, `/api/evidence`.
  - Inference is lazy-loaded, single-session, CPU, two threads. Uploads are capped at 10 MB and are not stored.
- **Frontend (Streamlit):** Home, Protect My Crop, Check My Crop, Get Help, and Evidence and Methods. The client only makes HTTP calls.
- **Gate outcomes shown to farmers:** retake (quality), not recognised (crop mass < 0.60), untested condition, uncertain (< 0.80), or preliminary match. Every outcome carries an extension referral and the chemical-withheld notice.
- **Tests:** 10 API tests pass, including a regression test that the deployed service reproduces all 84 locked holdout gate decisions (42 photos × 2 crop declarations). Headless Streamlit AppTest rendered every page and every assessment outcome without exceptions.
- **Supplier lookup:** works, but the public Overpass endpoint was overloaded during testing (HTTP 502 / timeout). The app reports the failure and retries once with back-off. Python's OS certificate store rejected the Overpass chain, so lookups use the `certifi` bundle.

## Gates

Farmer-facing *diagnosis* stays closed: the photo check is labelled experimental and always refers. Chemical advice stays closed for all 16 countries. The climate watch service is released as historical screening with explicit non-forecast wording. Next evidence steps are unchanged from Phase 1B:
- permissioned SADC field photos with expert labels;
- local review of the advice wording;
- verified district extension contacts;
- product registers and approved labels.
