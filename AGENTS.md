# CropGuard Project Instructions

## Mission and product scope

CropGuard is a practical, evidence-based agricultural decision-support product:

- Product name: **CropGuard**
- Subtitle: **Climate-Smart Agricultural Intelligence**
- Tagline: **Identify diseases. Anticipate risks. Protect your harvest.**
- Credit: **Developed by Simbarashe Simbanegavi**

Keep the farmer experience simple, mobile-friendly, accessible, and mindful of low bandwidth. Do not put university branding, course codes, equations, or model internals in the primary farmer workflow.

## Required architecture and constraints

- Preserve the FastAPI backend and Streamlit frontend architecture. The backend owns model inference and exposes services over HTTP; the frontend must not load or run model weights.
- Start with CPU inference. Do not run multiple resource-intensive model jobs at once or download large datasets/model weights without a justified plan.
- Keep project files, virtual environments, datasets, model weights, temporary files, and configurable caches on `D:\CropGuard` or another explicitly approved path on drive D:.
- Do not modify or delete `D:\Disaster-Intelligence-Platform` or any other research project.
- Do not use paid APIs or cloud infrastructure. Do not execute untrusted remote model code.
- Do not push to GitHub or another remote without explicit approval.
- Preserve useful work and unrelated user changes. Never discard work to make a task easier.

## Geography and evidence boundaries

- All 16 SADC member states must be selectable: Angola, Botswana, Comoros, Democratic Republic of Congo, Eswatini, Lesotho, Madagascar, Malawi, Mauritius, Mozambique, Namibia, Seychelles, South Africa, Tanzania, Zambia, and Zimbabwe.
- A selectable country is not automatically supported for disease detection, climate advisories, extension referrals, or pesticide recommendations. Display and document each kind of coverage separately.
- Never assume a country has one climate or agricultural season. Prefer district- or coordinate-specific information and distinguish rain-fed from irrigated production when supported.
- Use authoritative, reviewable sources. Record source URLs, dates, scope, limitations, and verification status. Never invent data, findings, citations, contacts, product registrations, or capabilities.
- Keep historical climate, recent observations, forecasts, environmental suitability, and confirmed outbreak records distinct. Environmental suitability is not a confirmed outbreak or a validated disease forecast.

## Crop diagnosis and treatment safety

- Treat image results as preliminary possibilities, not confirmed diagnoses. Support abstention for poor-quality or unsupported images, uncertain predictions, and out-of-scope crops or objects.
- Do not present raw model scores as calibrated probabilities without evidence. Report evaluation limits, field-image failures, and coverage.
- Prefer integrated pest management and nonchemical guidance.
- Show a named pesticide or chemical application information only when current national authorization for the crop/use and the applicable approved label have been verified. Never transfer registrations across countries or invent rates, schedules, registration numbers, or stock status.
- If diagnosis is uncertain, registration or label evidence is missing/stale, or a claim cannot be verified, withhold specific chemical advice and refer the farmer to a qualified agricultural specialist.
- Prominently advise farmers to confirm preliminary assessments with an agricultural extension officer before purchasing or applying chemicals and to follow the current local product label.

## Location, mapping, and referrals

- Browser geolocation must be optional and user-initiated. Provide manual country and town selection; avoid unnecessary storage of precise coordinates.
- Respect source licenses, attribution, privacy terms, and service rate limits. Design external service integrations so providers can be replaced.
- Distinguish mapped/community listings from independently verified businesses and official extension offices. A directory listing is not proof of current operation, contact accuracy, or product availability.
- Never claim a supplier stocks a chemical without current, direct verification.
- Use AGRITEX as the Zimbabwe extension pathway and Ministry of Agriculture extension services in Zambia; verify official contact details before displaying them. Verify equivalent local services before enabling referrals elsewhere.

## Project and assignment workflow

- Follow `PROJECT_PLAN.md` and update progress when a phase or gate changes.
- Keep the assignment's academic evidence in appropriate project/reporting surfaces and a distinct Evidence and Methods experience, not in the primary farmer workflow.
- The supplied DATS 6401 brief is incomplete: obtain the complete assignment requirements before claiming compliance or finalizing submission materials.
- Investigate first; do not begin model training, bulk data acquisition, or unsupported product implementation until the corresponding feasibility and safety gates are met.
- Before installing dependencies or creating a virtual environment, select a compatible Python version and keep the environment on D:.
- Validate changes with the smallest relevant existing tests/checks. State clearly what was and was not verified.
