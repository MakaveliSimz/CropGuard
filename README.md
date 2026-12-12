# CropGuard

**Climate-Smart Agricultural Intelligence** · *Identify diseases. Anticipate risks. Protect your harvest.*
Developed by Simbarashe Simbanegavi.

## 1. What the application does

CropGuard is a decision-support prototype for smallholder farmers in the 16 SADC member states. It offers:

- **Protect My Crop**: choose a country, nearby town, crop (maize or tomato), planting month, season length and rain-fed or irrigated production. CropGuard shows 1991–2020 monthly rain, temperature and humidity from NASA POWER, year-to-year seasonal rainfall, and month-by-month *watch levels* for maize gray leaf spot, tomato early blight and tomato late blight. Each watch level comes from a transparent rule based on extension-sourced weather conditions, with monitoring and non-chemical prevention advice.
- **Check My Crop** *(experimental research feature)*: upload or capture a maize or tomato leaf photo for a preliminary possibility. For preliminary matches, expand **What influenced this result?** to see a Grad-CAM overlay when available. The highlighted areas may include background and cannot confirm disease. A frozen abstention gate asks for a retake or refers the farmer onward when the photo is poor, does not look like the declared crop, matches an untested condition, or is uncertain.
- **Get Help**: official extension and chemical-regulator pathways where they have been identified, a clear statement that named chemical advice is withheld, and an optional search for community-mapped agricultural shops (OpenStreetMap; unverified listings).
- **About** summarizes coverage and links to image credits. The [Phase 2 report](docs/phase-2-application.md) records model evaluation and climate methods.

CropGuard does **not** diagnose disease, forecast outbreaks, give disease probabilities or prescribe chemicals.

## 2. Where it runs

Everything runs locally on CPU, with no paid APIs or cloud services.

| Service | Technology | Default address |
|---|---|---|
| API server | FastAPI + Uvicorn, ONNX Runtime (CPU) | http://127.0.0.1:8000 (interactive docs at `/docs`) |
| Web client | Streamlit, which calls the API over HTTP only | http://127.0.0.1:8501 |

External links open third-party websites. The model runs only in the API process. Network access after setup depends on the action.
- `scripts/download_model.py` fetches the pinned model files once (11.5 MB) from Hugging Face.
- **Find mapped shops** queries the public OpenStreetMap Overpass API, only when the user presses the button. Set `CROPGUARD_SUPPLIER_LOOKUPS=0` to disable it, or `CROPGUARD_OVERPASS_URL` to use another compatible provider. The external map link opens the selected public climate point on OpenStreetMap even if the lookup fails.

Review the [verification and redistribution notes](docs/v1-readiness.md) before sharing.

## 3. Repository contents

```
backend/                 FastAPI server (requirements.txt = server dependencies)
  app/main.py            HTTP endpoints
  app/model.py           TinyViT inference + frozen abstention gate + Grad-CAM overlay
  app/climate.py         climate summaries, seasonal series, watch-level rule
  app/suppliers.py       OpenStreetMap shop lookup (replaceable provider)
  data/                  runtime app data: climate normals and monthly series (23 points),
                         locality provenance, disease knowledge, country coverage, evaluation summary
  tests/test_api.py      API tests, including a regression test against the locked holdout
frontend/                Streamlit client (requirements.txt = client dependencies)
  app.py                 page setup and navigation
  views.py               pages: Home, Protect My Crop, Check My Crop, Get Help, About
scripts/
  download_model.py      fetches and checksum-verifies the pinned TinyViT ONNX model
  build_app_data.py      rebuilds backend/data from local research outputs
experiments/             Phase 1, 1B and 2 research scripts (model comparison, climate retrieval)
docs/                    phase reports and evidence register
AGENTS.md, PROJECT_PLAN.md  project rules and status
```

The Home hero uses the licensed maize-field photograph at `frontend/static/hero-maize.webp`. The responsive crop is controlled in `frontend/style.html` and attribution is recorded in `frontend/static/CREDITS.md`.

Research images, raw API responses and model weights stay local and are git-ignored (`data/`, `models/`, `cache/`).

## 4. Local setup (fresh clone, Windows PowerShell)

Start each terminal at the repository root on D: and adjust the interpreter path if needed. Requires Python 3.13 (tested with 3.13.7). Keep the environment and caches on the project drive.

```powershell
$python = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
New-Item -ItemType Directory -Force cache\temp | Out-Null
$env:TEMP = $env:TMP = "$PWD\cache\temp"
$env:PIP_CACHE_DIR = "$PWD\cache\pip"
& $python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements.txt -r frontend\requirements.txt
.\.venv\Scripts\python scripts\download_model.py
# terminal 1: API
Set-Location backend
..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# terminal 2: web client
Set-Location frontend
..\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
```

Open http://127.0.0.1:8501. Check http://127.0.0.1:8000/api/health for `model_available`. If false, stop the API, rerun the downloader from the repository root and restart. Use the default model directory unless you also pass the same directory to the downloader with `--target` and set `CROPGUARD_MODEL_DIR` for the API.

For POSIX shells with compatible Python wheels, the equivalent commands are below (untested).

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt -r frontend/requirements.txt
.venv/bin/python scripts/download_model.py
(cd backend && ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000)
# Second terminal from the project root
(cd frontend && ../.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true)
```

Run the tests with `cd backend; ..\.venv\Scripts\python -m pytest -q`. The holdout regression test is skipped when the local research images are absent. The client and server can use separate environments: install each `requirements.txt` into its own venv, and point the client at the API with `CROPGUARD_API_URL`.

## 5. Application and model limitations

- **Image checks are experimental.** The model is a third-party pretrained TinyViT-11M INT8 (KrishiLoop, trained on PlantWild). CropGuard did not train it.
  - On a locked 42-photo holdout of web images (PlantDoc and others), the gate answered 14 of the 20 in-scope photos, and all 14 answers were correct. With so few cases, the 95% interval for accuracy-when-answering is about 77–100%.
  - It wrongly accepted 1 of 22 negative photos (a potato leaf called tomato early blight). It covers only maize gray leaf spot, tomato early blight, tomato late blight and healthy leaves.
  - It has not been tested on SADC farm photos or expert-confirmed labels. Its scores are not calibrated probabilities. Its research/demo licence terms do not clear deployment.
- **Watch levels are historical screening, not forecasts.** They compare monthly averages with published disease weather conditions. The humidity and rain cut-offs are CropGuard assumptions, monthly averages cannot capture hours of leaf wetness, and the levels have not been validated against disease records.
- **Climate coverage is thin.** There is one grid point per country, plus seven towns in Zimbabwe and Zambia. NASA POWER grid estimates (about 0.5° × 0.625°) are not station data, and Harare and Marondera share one grid cell.
- **No chemical advice anywhere.** No product registration, approved label, supplier stock or district contact has been verified for any country. Shop listings come from OpenStreetMap volunteers and are unverified.
- Extension and regulator pathways are identified only for Zimbabwe, Zambia, South Africa and Tanzania (regulator only for the last two).
- Browser geolocation is not implemented. Manual coordinates are optional and are not stored.
- The full DATS 6401 assignment brief has not been obtained, so rubric compliance is not claimed.

### Locked model evaluation

Each block represents one photo in [evaluation.json](backend/data/evaluation.json). Solid blocks indicate answers and shaded blocks indicate abstentions.

    In scope    ██████████████░░░░░░    14 correct answers, 6 abstentions
    Negatives   █░░░░░░░░░░░░░░░░░░░░░   1 false answer, 21 abstentions

## 6. AI use disclosure

- Codex assisted with V1.0 verification, model loading checks, the heatmap display, supplier fallback, publication filtering and documentation.

- **Earlier phases (Codex):** an AI coding agent did the workspace setup, the Phase 1/1B experiment scripts, data retrieval and the reports, under the developer's direction.
- **Phase 2 and the application (Claude Code, Anthropic):** an AI agent wrote these components, with the developer setting requirements and reviewing:
  - the energy-gate experiment and the extra climate localities;
  - the FastAPI backend and the Streamlit client;
  - the tests and this README.
- **Verification:** all measured numbers come from scripts that ran locally, and their outputs are in `data/processed`. Disease weather conditions and prevention advice are summarised from cited extension pages, fetched on 11 December 2026.
- **Still needed:** an agricultural expert has not reviewed the advice wording. AI-generated text and code should be reviewed by the developer before submission.
