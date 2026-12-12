# CropGuard V1.0 verification record

12 December 2026. Publication is on hold for owner approval. This is a readiness record. The complete DATS 6401 brief is missing, so final rubric compliance remains open.

## Tested scope

- An isolated local Git snapshot was cloned under the ignored D-drive cache because the working repository had no commits. The initial clean clone installed both pinned requirements files on Windows Python 3.13.7. Pip found no broken dependencies. Both downloads matched SHA-256. FastAPI and Streamlit started on loopback. See [startup commands](../README.md#4-local-setup-fresh-clone-windows-powershell).
- Before the final fixes, 11 original tests passed locally. The clean clone passed 10 and skipped the private holdout as designed. Starlette warned about its HTTPX test client. Logs show 84 successful HTTP assessment responses across 42 original photos and both crop choices. Unsupported crops and unrelated photos were included. One known potato false acceptance remains. See [evaluation](../backend/data/evaluation.json).
- The final changes used the existing clone environment. Two additional checks passed for missing and corrupt assets and simulated supplier success and failure. The original suite and installation were not repeated. The revised downloader verified local files. A fresh remote download with the refactored checksum manifest was not repeated.
- Headless Edge loaded Home, About, Check My Crop, Protect My Crop and Get Help. Upload through Streamlit reached CPU inference and displayed the preliminary result and Grad-CAM image. A simulated browser camera captured a frame. Physical camera hardware was not tested.
- Streamlit tests exercised 16 country selections with climate points, irrigated tomato and the four abstention messages using controlled responses. Browser checks confirmed seasonal watch levels, both maps, rain, temperature, humidity and seasonal rainfall charts. Stopping the backend produced the friendly service error.
- Live Overpass returned HTTP 502 for Marondera. No live listing was verified. With lookups disabled, the interface retained the map link and displayed an unavailable message. The external area URL returned HTTP 200. No supplier operation or availability is implied.
- The initial browser harness targeted buttons for tabs. Edge reported DIV elements with tab roles. Direct climate navigation and SVG inspection verified the charts. The interrupted run did not retain its final traceback.

## Requested technical criteria

FastAPI serves the third-party trained model. Streamlit uses HTTP and displays an optional model attribution image for eligible results. Scores are uncalibrated and the client distinguishes preliminary results, uncertainty and abstention. Each service has its own requirements file. Windows setup was exercised at the initial checkpoint. The project does not claim original training, exact transitive version locking, field validation or diagnostic certainty.

## Publication scope and sources

Include the root README, plan, project instructions and ignore rules, both applications, pinned dependency files, tests, backend runtime data and checksums, scripts, experiments, evidence reports, and credited static assets. Exclude the original design, extracted mark and portrait, raw and processed research folders, all weights, environments, caches, local verification files and secrets. The publication copy uses the existing project SVG logo. Local installations with the approved mark retain it.

Source review on 11–12 December 2026 covered the following.

- [TinyViT model card](https://huggingface.co/ABRUBAB/krishiloop-agritriage-tinyvit) describes research and demo use. The downloader retrieves the pinned ONNX and configuration directly from the publisher. No model redistribution or deployment rights are assumed. PlantWild and the research photo collections remain outside the release. Aggregate results are included.
- [Image credits and map terms](../frontend/static/CREDITS.md) cover the two modified Wikimedia photos under CC BY-SA 4.0 and public-domain Natural Earth boundaries. Preserve the attribution and share-alike terms on the photos. No third-party licence is extended to the whole repository.
- Climate summaries derive from NASA Langley Research Center's POWER project, funded by NASA's Earth Science Division. POWER Daily API v2.10.5 data for 1991–2020 were obtained on 6 and 11 December 2026. [Point records](../backend/data/localities.json) identify the requests, dates and sources. The [POWER referencing guide](https://power.larc.nasa.gov/docs/referencing/) requests publication and redistribution notification. No notification was sent. Retain this attribution with the derived tables.
- OpenStreetMap supplier responses remain transient. The app credits contributors and identifies the ODbL. No supplier database is included.

The scan covered candidate file paths, text patterns and image metadata. It cannot certify absence of every secret or independently establish ownership of project-created material. The developer credit is intentional.
