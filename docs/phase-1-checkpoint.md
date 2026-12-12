# CropGuard Phase 1 experimental checkpoint

**6 December 2026** · Submission deadline **15 December 2026**

Historical point-data retrieval passed at all four tested locations. Both MobileNetV2 exports ran on CPU, but the photo results leave farmer-facing diagnosis closed. Keep full-precision MobileNetV2 as a research baseline and prioritize maize gray leaf spot for local validation. Retain tomato early and late blight as research candidates. Maize streak disease is absent from the model vocabulary.

## CPU benchmark

The workspace initially held project documents and a local Git repository. The Windows Store Python alias failed to launch. The installed AMD64 CPython 3.13.7 executable worked and had compatible binary wheels. The local environment is `.venv`, with pip cache and temporary files under `cache`. The host exposed 16 logical processors, about 15.65 GiB RAM with 3.30 GiB available at inspection, and 202.9 GiB free on D:. The environment, caches, model files, and experiment data occupied about 227 MB after the run.

| Export | File size | Warm CPU forward p50 / p95 | Pilot PlantDoc class matches |
| --- | ---: | ---: | ---: |
| Full precision | 9.23 MB | 3.69 / 4.24 ms | 9/28 |
| Quantized | 2.69 MB | 68.91 / 71.12 ms | 2/28 |

Timings use ONNX Runtime 1.32.0 with CPUExecutionProvider, two intra-op threads, one inter-op thread, batch size one, and five warm-up calls per model. Percentiles cover 58 original photos per model. They measure the forward call and exclude model loading, image decoding, preprocessing, and any HTTP overhead. The quantized artifact was smaller and about 19 times slower at the median on this host. Runtime kernel profiling and per-model peak memory were outside this benchmark.

| Original sample | Full precision correct | Quantized correct |
| --- | ---: | ---: |
| PlantDoc maize gray leaf spot | 3/4 | 2/4 |
| PlantDoc tomato early blight | 3/8 | 0/8 |
| PlantDoc tomato late blight | 3/8 | 0/8 |
| PlantDoc tomato leaf, mapped to healthy | 0/8 | 0/8 |
| PlantVillage healthy maize lab control | 6/6 | 6/6 |
| PlantDoc potato and soybean, outside the pilot label set | 1/8 | 0/8 |
| Additional full-frame tomato late blight | 1/1 | 0/1 |
| Additional full frames outside the pilot label set, two potato and one tomato Septoria | 0/3 | 0/3 |

The remaining 12 originals were six rice photographs and six unrelated photos. These groups lack a target class in the model vocabulary. The test includes 36 images from the Cropped-PlantDoc test tree and four additional images from its detection release. All 25 filename-matched detection-release counterparts had identical bytes to already selected photos and were excluded from the additional full-frame sample. The benchmark ran 228 forward calls across both models, including a blurred and a 40×40 version of each of the 28 pilot PlantDoc images.

The images are a small, deterministic filename-ordered convenience sample. PlantDoc is sourced from web imagery, with variable framing, provenance and label quality. The primary model card identifies PlantVillage-derived training data, making PlantDoc an external source for this run. Cross-dataset duplicates and training overlap remain unaudited. The PlantVillage controls may overlap training. Photographer, device, local geography, and expert confirmation were unavailable for most images. These counts describe this sample and provide no estimate of SADC field accuracy.

## Abstention

The experiment swept the top softmax score and its gap to the runner-up, with and without a five-label pilot allowlist and a 96-pixel minimum short edge. Scores are uncalibrated. At score ≥0.90 and margin ≥0.30, the full-precision rule with both extra gates accepted 3 of 28 pilot PlantDoc cases, all correctly labeled, and accepted the one additional pilot full frame. It rejected all six unrelated photographs and all 11 outside-pilot known-label controls. It still accepted **1 of 6 rice photographs** as maize gray leaf spot at score **0.957**. That rice image also passed the 0.95/0.50 rule.

The quantized rule at 0.90/0.30 accepted two pilot PlantDoc images, including a diseased maize image labeled healthy at **0.980**, and accepted **4 of 6 rice photos**. With score and margin alone, full precision accepted **4 of 28** artificially low-resolution images and quantized accepted **22 of 28**. Every one of those accepted predictions was wrong. The minimum size rule rejected all 40×40 inputs by construction. Both variants rejected all 28 blurred inputs at 0.90/0.30. Blur was simulated and the study provides no field quality threshold.

Before any farmer pilot, collect permissioned, expert-reviewed maize and tomato phone photos in Zimbabwe and Zambia, including healthy plants, local lookalikes, unsupported crops, and noncrop photos. Establish separate threshold-selection and evaluation sets grouped by farm or capture session. Evaluate independent image quality and crop verification, including crop-selection mistakes, alongside class-level acceptance, error and rejection rates. Add maize streak disease only after finding suitable labeled evidence and a model that supports it.

## Historical climate

Fetched daily `T2M` and `PRECTOTCORR` from NASA POWER's Agroclimatology point service for 1 January 2015 through 31 December 2024. For each place and variable, all **3,653** requested dates were present and neither series contained a fill value. Monthly precipitation sums daily corrected precipitation, monthly temperature averages daily values, and annual rainfall sums the monthly totals. The table summarizes the ten calendar years.

| Point (latitude, longitude) | Annual rain mean and range (mm) | January rain / temperature | July rain / temperature |
| --- | ---: | ---: | ---: |
| Harare, Zimbabwe (−17.83, 31.05) | 783.1 (451.9–1059.6) | 202.0 mm / 21.2 °C | 4.2 mm / 13.9 °C |
| Bulawayo, Zimbabwe (−20.15, 28.58) | 747.1 (402.4–1026.9) | 140.8 mm / 22.4 °C | 1.5 mm / 14.2 °C |
| Lusaka, Zambia (−15.42, 28.28) | 848.1 (563.3–1226.2) | 238.1 mm / 22.4 °C | 0.8 mm / 17.7 °C |
| Gaborone, Botswana (−24.65, 25.91) | 500.2 (330.1–750.8) | 87.3 mm / 26.1 °C | 1.8 mm / 13.5 °C |

The response headers identify MERRA-2 and local solar time. These are historical gridded estimates queried by point. The four locations establish retrieval feasibility across three countries. Station agreement, district representativeness, CHIRPS comparison, crop calendars, irrigation context, and advisory skill remain untested. The series provides historical context only. [NASA POWER Daily API](https://power.larc.nasa.gov/docs/services/api/temporal/daily/)

## Source decisions

| Source | Use and evidence boundary |
| --- | --- |
| [Linkanjarad MobileNetV2 model card](https://huggingface.co/linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification) and [ONNX export revision](https://huggingface.co/onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX/tree/95110a1ffcc188d1b5a36524d52e303e40c2403d) | Tested two lightweight exports of one pretrained checkpoint, using model data and a standard runtime. The publisher lists the license as `other`. Release and redistribution rights remain unresolved. |
| [Neghani MobileNetV2](https://huggingface.co/neghani/plantvillage-mobilenetv2) | Reviewed as a second checkpoint. Recent versions use Cropped-PlantDoc for training, so those versions require a separate held-out field source. No measurements from this checkpoint appear in the tables. |
| [Cropped-PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) and [PlantDoc detection release](https://github.com/pratikkayal/PlantDoc-Object-Detection-Dataset) | Source for external crop samples. The cropped repository declares CC BY 4.0. Web-scraped image provenance and per-image rights warrant review before redistribution. |
| [PlantWild v2](https://tqwei05.github.io/PlantWild/) | Expert-refined external dataset candidate with 115 classes and a stated CC BY-NC-ND 4.0 license. No bulk package was acquired. |
| [PlantVillage controls](https://github.com/spMohanty/PlantVillage-Dataset), [rice controls](https://github.com/Tanwar-12/DETECTING-RICE-LEAF-DISEASES), [UCI rice dataset reference](https://archive.ics.uci.edu/dataset/486/rice%2Bleaf%2Bdiseases), and [scikit-image photographic controls](https://scikit-image.org/docs/0.25.x/api/skimage.data.html) | The rice photos came from the listed GitHub mirror. Equivalence to the UCI release and per-image redistribution rights for the controls remain unverified. Images and model files stayed local and are ignored by Git. |

## Reproduce from the workspace

Run `./.venv/Scripts/python.exe experiments/phase1/evaluate.py` from the project root. The dependency versions are pinned in [requirements.txt](../experiments/phase1/requirements.txt). The input manifest in `data/raw/phase1/images.json` records source URLs, labels and SHA-256 fingerprints, and can be regenerated with [fetch_images.py](../experiments/phase1/fetch_images.py) using the saved source indexes. Raw climate responses are under `data/raw/phase1/climate`. The evaluator writes `predictions.csv`, `abstention.csv`, `benchmark.json`, `monthly_climate.csv` and `climate_sources.json` under `data/processed/phase1`. The climate provenance file records complete request URLs, response metadata and checksums.

The Phase 1 checkpoint supports continued evidence work. All 16 SADC countries remain in scope for eventual selection. Diagnostic, climate-advisory, treatment, supplier, and referral coverage require separate validation. The full DATS 6401 rubric is still missing. Backend and frontend implementation remain at their respective gates.
