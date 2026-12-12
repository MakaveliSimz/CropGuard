# CropGuard Phase 1: Feasibility and Data Availability

**Review date:** 6 December 2026  
**Phase:** Source feasibility review. See the [Phase 1 experimental checkpoint](phase-1-checkpoint.md) for measured CPU and historical climate results.

## Executive recommendation

Build toward a small, locally reviewed pilot rather than worldwide treatment coverage:

- **Crops:** maize and tomato.
- **Geographic selection:** all 16 SADC member states must be selectable: Angola, Botswana, Comoros, Democratic Republic of Congo, Eswatini, Lesotho, Madagascar, Malawi, Mauritius, Mozambique, Namibia, Seychelles, South Africa, Tanzania, Zambia, and Zimbabwe. Selectability is not evidence of local data, disease-model, treatment, or referral coverage.
- **Initial local-validation contexts:** Zimbabwe and Zambia are candidate first contexts, not a restriction on the country selector. Their district-level crop and disease relevance, local images, official referrals, and country-specific treatment evidence still require verification.
- **Candidate image classes for validation:** maize streak disease and gray leaf spot; tomato early blight and late blight. These are candidates, not a claim that the model can reliably diagnose them in local field conditions. Confirm local relevance, image availability, and extension-office terminology before committing to the labels.
- **Chemical advice:** keep specific products, active ingredients, and application instructions out of the initial experience until the applicable country register and approved product label have both been checked for the crop and use. An unknown or inaccessible record means no chemical recommendation.
- **Experience:** upload a photo, review a clearly preliminary assessment, read safe management information, then contact a local extension service or find nearby assistance.

This scope makes country and crop coverage understandable and auditable. It does not support a claim of worldwide treatment coverage.

## What is feasible, and what is not verified yet

| Area | Phase 1 finding | Constraint / next verification |
|---|---|---|
| General crop-health guidance | Feasible to curate from FAO and national agricultural extension publications. FAO describes IPM as combining management methods while minimizing pesticide use. | Each disease entry still needs a named, reviewed source; a global source does not establish local prevalence or local advice. |
| Disease identification | Feasible to prototype as a preliminary image assessment for a small number of classes. The PlantVillage publication is a useful benchmark lead, not evidence of field accuracy in Southern Africa. | Gather locally photographed and expert-labelled images, including healthy plants and lookalike symptoms; evaluate by crop, disease, image conditions, and country before making performance claims. |
| Product registration and labels | The Zambia Environmental Management Agency (ZEMA) describes pesticide licensing and requires an approved label among licensing materials. | The page reviewed is a licensing page, not a searchable crop-by-product registration register. Confirm how to check current product registration, approved uses, labels, and status in Zambia. A current, publicly accessible Zimbabwe product register and label source were not verified in this review. Do not infer authorization from a product listing, neighbouring-country registration, or an active ingredient alone. |
| Nearby agro-dealers and extension offices | OpenStreetMap (OSM) data and its Overpass API are potential discovery sources; map links can provide directions. | Coverage, contact details, and freshness are not guaranteed. A mapped shop is not proof of an operating business, extension service, or product stock. Validate official contacts and supplier details locally. |
| Geocoding | OSM Nominatim may support occasional, user-initiated searches under its public-service policy. | The public endpoint has strict usage limits and no suitability for autocomplete or bulk lookups. Design so the provider can be changed; do not treat the public endpoint as a production service guarantee. |
| Local advisory assistance | Zimbabwe AGRITEX and Zambia Ministry of Agriculture extension officers are the intended first referral channels. | Confirm current official contact directories and district-level referral routes before presenting phone numbers or office locations. The official ministry pages were not reliably reachable during this review; no individual contacts are asserted here. |
| DATS 6401 requirements | Cannot be assessed from the available workspace. | The workspace contained no project files at the initial review, including no assignment brief, rubric, source application, or previous feasibility document. Compare the project plan with the complete course materials before implementation. |

## Recommended initial coverage

### Crops and disease candidates

Start with **maize** and **tomato**, subject to confirming that the assignment’s audience and available local images support this choice. They permit a narrow pilot while covering staple and garden crops. Validate the following image-label candidates with local agronomists before training or publishing them:

- **Maize:** maize streak disease; gray leaf spot.
- **Tomato:** early blight; late blight.

Do not treat this list as an authoritative diagnosis catalogue or a locally verified prevalence ranking. Symptoms can overlap with other diseases, pests, nutrient problems, weather injury, and crop variety effects. A photo-only model should say “possible” and show uncertainty; uncertain or high-impact cases should go to an extension officer. A photo result must not trigger a chemical recommendation automatically.

PlantVillage is a potentially useful starting point for investigating image-class availability, but its published dataset is not a substitute for representative Zimbabwean or Zambian field images or local expert validation. Treat any model trained on it as an unvalidated prototype until locally evaluated.

### Country rollout

Make all 16 SADC countries selectable as required, while labeling country-specific coverage separately for crop/disease model evidence, climate and crop-calendar data, extension referrals, and pesticide products. Zimbabwe and Zambia are candidate initial validation contexts, but do not claim they are comprehensively supported until the relevant evidence is verified. For the other countries, show no locally authorized product, chemical treatment, extension contact, or disease support unless independently verified.

If either country’s product-level registration and label sources cannot be checked, that country can still show reviewed nonchemical and prevention guidance and its verified extension referral route; it must show no locally authorized commercial product or specific chemical treatment.

## Seasonal and climate advisory feasibility

The second proposed service, **Protect My Crop**, needs to be evaluated separately from image diagnosis. It should accept a country and subnational location, crop, planting date or growth stage, month, and irrigated/rain-fed context where relevant. Its output must distinguish historical averages, recent observations, forecasts, environmental suitability, and confirmed outbreaks. Do not output an invented disease probability or treat favorable weather as evidence that a disease is present.

Initial source checks found that CHIRPS v3 provides quasi-global land rainfall data at 0.05° from 1981 to near-present, with preliminary and final update products. The CHIRPS landing page also says v2 production ends after December 2026, so new work should evaluate v3 rather than build on a retiring v2 pipeline. NASA POWER exposes solar and meteorological data through its Data Access Viewer. FAOSTAT provides country and territory agricultural statistics, and FAO GIEWS monitors food production, consumption, trade, and food-security conditions; GIEWS is not a crop-disease outbreak registry. The FAO Crop Calendar application is reachable, but its SADC subnational coverage, crop detail, update dates, and reuse terms have not yet been audited.

Further sources to evaluate include SADC agrometeorological reports and national meteorological/agricultural institutions. Project-specific spatial completeness, API terms, and country-level fitness remain unverified. Prefer point or district summaries and a 1991–2020 baseline where available; do not download continental rasters before demonstrating need.

Investigate planting/harvest calendars, irrigated and rain-fed systems, agroecological zones, and disease-favorable conditions at subnational scale. National averages or a single calendar per country are not adequate. A location with incomplete climate or outbreak evidence should receive an explicit data limitation, not a fabricated risk map.

## Model, dataset, and research feasibility

Candidate datasets named in the supplied project brief include PlantVillage, PlantDoc, PlantWild, cassava disease datasets, and African crop-disease datasets. Their exact versions, licenses, crop/disease coverage, image conditions, dataset overlap, download sizes, and suitability for the candidate classes have not yet been compared. PlantVillage remains only a benchmark lead; it cannot establish Southern African field performance.

Candidate model families named in the brief include MobileNetV2/V3, EfficientNet-B0, lightweight ResNet models, and lightweight vision transformers. Do not choose one based on published headline accuracy alone. The planned investigation must check CPU runtime, memory, licensing, supported labels, field-image behavior, and independent evaluation opportunity before model selection.

The research question is whether environmental/geographical context improves on image-only assessment. Compare image-only assessment with a separate, sourced environmental suitability advisory. Train or evaluate a combined predictive model only if dated and geolocated disease observations with reliable labels exist. Do not adjust image model scores heuristically based on season, weather, or location.

## Assignment evidence and current limitation

The supplied master brief confirms the course context and identifies at least one visualization requirement, but the pasted text is truncated during DATS 6401 requirement 1. The complete rubric and remaining submission requirements are not available in the workspace. Do not claim full assignment compliance until the complete requirements are obtained and mapped to deliverables.

## Treatment knowledge base: content and release rules

Use reviewed, source-linked records rather than generated treatment text. Each disease entry should contain:

- Crop name, supported disease, short description, visible symptoms, possible causes, and known transmission routes.
- Nonchemical management and prevention, tied to the source and region for which it is applicable.
- Chemical options and active ingredients only when authoritative sources support the disease/use and the local authorization has been independently verified.
- Country, registration result, verification date, product name (only when verified), official label link, and the authority/register source link.
- Safety precautions taken from the relevant official label and extension guidance, including any label restrictions and protective measures.
- Source title, publisher, stable URL, publication/update date when available, access/verification date, reviewer, and review status.

Keep disease guidance and product records separate: a valid disease page does not authorize a product. Use explicit states such as **verified for this country and use**, **not verified**, **not authorized**, and **expired/recheck required**. Missing, stale, conflicting, or inaccessible evidence must resolve to **not verified**, not a success-shaped default.

Before displaying a named product, verify all of the following against the competent national authority and the current approved label: registration is current; the label includes the crop and target; the use is permitted in that country; and the safety and application directions shown are copied accurately from the label. Do not invent rates, intervals, mixtures, or waiting periods. If any check fails, withhold product-specific chemical advice and refer the farmer to an agricultural specialist.

Use FAO IPM and FAO’s fall-armyworm-on-maize guide as examples of international technical material, while prioritizing national extension material for locally applicable advice. FAO guidance supports integrated management; it does not, by itself, verify a commercial product’s national registration.

## Location, suppliers, and professional referrals

Offer two equivalent ways to set a search area:

1. **Share browser location voluntarily**, only after an explicit user action and browser permission.
2. **Choose country and nearest town manually**, including when location permission is denied or unavailable.

Use location only to tailor country content and search for nearby assistance. Explain why it is requested, allow changing or clearing it, and avoid retaining precise coordinates unless a defined feature requires them.

### Mapping and directory feasibility

- **OSM data:** OSM is openly licensed under ODbL with attribution and share-alike obligations for derived databases. It can provide map features and some mapped business/office points, but it is community-maintained and incomplete.
- **Overpass API:** investigate for low-volume, bounded searches of mapped points such as agricultural supply shops and public offices. Confirm current endpoint terms and operational limits before deployment; provide graceful messaging when results are unavailable. Do not present its results as an authoritative directory.
- **Nominatim:** suitable only for deliberate, modest-volume geocoding that complies with its public usage policy. The public service requires attribution, an identifying user agent/referrer, a maximum of one request per second, and the ability for an app to switch providers. It disallows autocomplete and systematic/bulk lookups.
- **Directions:** link to an OSM route/map for the selected location, and clearly distinguish a map route from a verified business contact.
- **Directory verification:** show a supplier or office only with its name, location, contact details, source, and “last checked” date when these fields have been verified. Label community map entries as unverified listings until confirmed. Never imply stock or availability of a named chemical without direct, current confirmation from that supplier.

### Referral experience

Show a prominent, persistent notice near both the assessment and treatment content:

> **This is a preliminary assessment, not a confirmed diagnosis. Confirm it with an agricultural extension officer before buying or applying any chemical. Follow only the current approved product label.**

Use AGRITEX as the Zimbabwe referral pathway and Ministry of Agriculture extension officers in Zambia. Build a country-specific directory only after current official contacts and locations are verified. For other countries, require equivalent national or local advisory-service verification before enabling referrals.

## Mobile-first product flow

1. **Upload photograph** — one clear crop/leaf photo at a time, with simple capture guidance and crop selection.
2. **Analyze** — explain that the result is preliminary; show “unable to assess” when image quality, crop, or model confidence is inadequate.
3. **Understand possible disease** — plain-language symptoms and alternatives, with source links and uncertainty visible.
4. **Explore treatment** — lead with prevention and nonchemical options. Show a named chemical product only after the country, disease/use, registration, and label checks pass.
5. **Find local assistance** — AGRITEX or Zambia extension referral and nearby mapped assistance, with location permission optional and manual town selection available.

Use **CropGuard** as the product name and include **“Developed by Simbarashe Simbanegavi.”** Keep academic/course material out of the primary farmer workflow; preserve any required DATS 6401 material in the appropriate project/reporting surfaces after the rubric is available.

## Phase 1 go/no-go gates before implementation

1. Obtain the complete DATS 6401 rubric and map every requirement before claiming compliance.
2. Verify evidence, spatial coverage, license, freshness, and appropriate granularity for SADC crop calendars, agroecological zones, crop statistics, climate, outbreak records, and climate advisories.
3. Compare candidate datasets/models for license, labels, image context, class support, leakage, CPU cost, and independent field-image evaluation.
4. Have local agricultural reviewers confirm crop/disease labels, symptoms, differentials, management advice, and language.
5. Identify country-level authoritative product registers and approved-label retrieval procedures in each country before displaying any country-specific product or chemical advice.
6. Assemble a small, permissioned, representative set of local crop images and labels; define field evaluation and “uncertain” behavior before describing model accuracy.
7. Verify official extension-service contacts and a safe update process for the directory.
8. Confirm OSM attribution/licensing, endpoint usage limits, data freshness messaging, privacy behavior, and fallback operation.

Until these gates pass, present the work as a feasibility prototype—not a locally validated diagnostic or comprehensive treatment service.

## Sources reviewed

Access/verification date for links below: **6 December 2026**. Link availability does not imply that a product register, local recommendation, office contact, or supplier listing has been verified.

- FAO, [Integrated Pest Management](https://www.fao.org/agriculture/crops/thematic-sitemap/theme/pests/ipm/en/).
- FAO, [Integrated management of the Fall Armyworm on maize](https://www.fao.org/3/i8665en/I8665EN.pdf) (2018 guide; PDF redirects to FAO Open Knowledge).
- FAO, [About plant health and integrated approaches](https://www.fao.org/plant-health-2020/about/en/).
- ZEMA, [Pesticide and Toxic Substance Licence](https://www.zema.org.zm/service/pts/). This describes licensing requirements and legal references; it is not cited as a product-level register.
- Zambia Ministry of Agriculture, [official ministry website](https://www.agriculture.gov.zm/). The homepage returned an error during this review, so current extension contacts and register links were not verified.
- Zimbabwe Ministry of Lands, Agriculture, Fisheries, Water and Rural Development, [official ministry website](https://www.agriculture.gov.zw/). The site could not be reliably reached during this review; current AGRITEX contacts and pesticide-register links were not verified.
- Climate/agriculture source checks: [CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3), [CHIRPS v2 notice](https://www.chc.ucsb.edu/data/chirps), [NASA POWER Data Access Viewer](https://power.larc.nasa.gov/data-access-viewer/), [FAOSTAT](https://www.fao.org/faostat/en/#home), [FAO GIEWS](https://www.fao.org/giews/en/), and the [FAO Crop Calendar application](https://cropcalendar.apps.fao.org/). Public page availability was checked; project-specific coverage, terms, and data fitness remain unverified.
- OpenStreetMap Foundation, [Copyright and License](https://www.openstreetmap.org/copyright).
- OpenStreetMap Foundation, [Nominatim Usage Policy](https://operations.osmfoundation.org/policies/nominatim/).
- OpenStreetMap Wiki, [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API).
- Hughes and Salathé, [An open access repository of images on plant health to enable the development of mobile disease diagnostics](https://arxiv.org/abs/1511.08060). Dataset lead only; not evidence of regional field accuracy.
