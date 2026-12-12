# CropGuard SADC historical climate coverage

**Retrieval date:** 6 December 2026. **Baseline:** 1991–2020 inclusive.

NASA POWER returned **10,958 days per location** for 16 selected agricultural-area locality anchors, one in each SADC member state. The validation checked exact date keys, returned coordinates, and absence of daily fill values for corrected precipitation, 2-metre air temperature, and 2-metre relative humidity. The resulting dataset contains **175,328 point-days**, **5,760 year-month summaries**, and **192 monthly normals**. The sources identify MERRA-2 and local solar time. [NASA POWER Daily API](https://power.larc.nasa.gov/docs/services/api/temporal/daily/) · [NASA POWER meteorology](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/)

| Country | Locality (lat., lon.) | Mean annual rain (mm) | Wettest normal month (mm) | Oct–Mar share |
| --- | --- | ---: | --- | ---: |
| Angola | Huambo (−12.78, 15.74) | 1,232.0 | Mar (261.4) | 92.0% |
| Botswana | Pandamatenga (−18.53, 25.63) | 583.3 | Jan (147.4) | 93.9% |
| Comoros | Fomboni (−12.28, 43.74) | 907.8 | Jan (210.2) | 74.7% |
| Democratic Republic of Congo | Lubumbashi (−11.67, 27.48) | 1,126.2 | Dec (261.9) | 94.4% |
| Eswatini | Malkerns (−26.57, 31.18) | 778.5 | Jan (133.6) | 83.0% |
| Lesotho | Mafeteng (−29.82, 27.24) | 677.0 | Jan (106.2) | 78.5% |
| Madagascar | Antsirabe (−19.87, 47.03) | 1,898.3 | Jan (454.2) | 86.2% |
| Malawi | Lilongwe (−13.96, 33.78) | 1,046.5 | Jan (298.6) | 94.4% |
| Mauritius | Centre de Flacq (−20.19, 57.71) | 702.0 | Jan (126.5) | 67.6% |
| Mozambique | Chimoio (−19.12, 33.48) | 1,188.0 | Jan (251.5) | 84.1% |
| Namibia | Grootfontein (−19.57, 18.12) | 510.4 | Jan (131.1) | 93.8% |
| Seychelles | Anse Royale (−4.74, 55.52) | 1,367.1 | Jan (219.1) | 62.2% |
| South Africa | Bethlehem (−28.23, 28.31) | 553.9 | Dec (92.2) | 84.0% |
| Tanzania | Mbeya (−8.91, 33.46) | 1,427.4 | Dec (284.8) | 84.1% |
| Zambia | Choma (−16.81, 26.99) | 784.8 | Jan (188.2) | 95.3% |
| Zimbabwe | Marondera (−18.19, 31.55) | 774.8 | Jan (192.5) | 92.2% |

The Oct–Mar comparison is a fixed six-month rainfall share. It is distinct from the locally observed onset of rains or crop planting season. For example, Choma receives 95.3% of its normal annual total in those months, while Anse Royale receives 62.2%. Both have a January rainfall maximum. These are approximate locality coordinates queried against a roughly 0.5° × 0.625° grid. Island and coastal cells can blend marine and land conditions. The grid also smooths altitude and terrain effects. Local station comparison remains open, especially for island and upland points. [MERRA-2 system description](https://ntrs.nasa.gov/api/citations/20160005045/downloads/20160005045.pdf)

Monthly precipitation sums the daily values. Monthly temperature and humidity average the daily values. Each normal is the mean across the 30 corresponding calendar months. No missing observations were interpolated. Wettest and driest refer to the monthly normals. The outputs contain historical weather statistics suitable for feasibility review. Advisory use needs local calendar, production-system, and microclimate evidence. See the [agricultural evidence register](phase-1b-agricultural-evidence.md).

Choma averages 22.0 °C and 77.5% relative humidity in January, versus 15.0 °C and 51.2% in July. Anse Royale averages 27.2 °C and 81.6% in January, versus 25.9 °C and 82.1% in July. The temperature and humidity patterns vary independently of the rainfall seasonality.

Run `./.venv/Scripts/python.exe experiments/phase1b/climate.py` to regenerate the summaries from the saved raw responses. Add `--fetch` to fetch missing points. Raw responses are in `data/raw/phase1b/climate`. The `data/processed/phase1b` directory contains `climate_months.csv`, `climate_normals.csv`, `climate_seasonality.csv`, and `climate_sources.json`, with the request URLs, provider headers, and checksums.
