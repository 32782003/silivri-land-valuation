# A GIS and ML-Based Land Parcel Valuation System for Decision Support – Silivri (İstanbul)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25452984.svg)](https://doi.org/10.5281/zenodo.25452984)
[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://silivri-land-valuation-cme434.streamlit.app)

**Course:** CME434 Geographic Information Systems – Department of Computer Engineering, Karabük University
**Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab**

| Group member | Student number |
|---|---|
| Elif Zehra Ünal | 2210213052 |
| Eda Nur Balyiyen | 2210213072 |

**Hosted system:** https://silivri-land-valuation-cme434.streamlit.app  ·  **Zenodo DOI:** 10.5281/zenodo.25452984

> Names, student numbers, the app URL and the DOI are set in one place: `config.yaml` (the app reads them from there).
---

## 1. What it does
A GIS + machine-learning system that estimates **land value (TL/m²)** for *Satılık Arsa* listings in **Silivri**,
produces a **30 m land value map** and a **price index map (district median = 100)**, and serves a **web GIS decision
support system** for land buyers, appraisers, municipalities and planners.

> ⚠️ Results are guidance only and **not an official appraisal** by a licensed valuation expert.

## 2. Study area and listings
* **Study area:** Silivri district, İstanbul (≈ 860 km²). Sentinel-2 RGB image dated **2026-07-27**
  (`outputs/figures/study_area_s2.png`; GEE version: `gee/01_sentinel2_rgb_silivri.js`).
* **Listings:** 300 *Satılık Arsa* listings collected **manually** from publicly visible pages (emlakjet.com,
  remax.com.tr, sahibinden.com) on **2026-12-01 … 2026-12-03**. No scraping tools or bots were used.
  No seller names or phone numbers were recorded. Each listing's URL is kept as its reference **in the private
  report appendix only**.
* Recorded ad details: İlan No, İlan Tarihi, URL, İmar Durumu, m², Fiyat (TL), Kaks (Emsal), Gabari, Tapu Durumu, Kimden.
* **Label:** `unit_tl_m2 = Fiyat / m²`.
* **Coordinates:** parcel centroid from TKGM parcel query (111), listing map pin (102), mahalle centroid (85), approximate (2).

**Data publication policy.** The public repository contains only the variables the model needs
(`data/public/value_points_public.*`, `data/public/regression_dataset.csv`: coordinates, price, m², imar, emsal,
gabari, tapu, date, features). İlan No and URLs are in `data/private/` which is **git-ignored**.

## 3. Features (36) – see `data_dictionary.md`
| Group | Features | Source (date, resolution) |
|---|---|---|
| Ad details | imar group (8 one-hot), emsal (+missing flag), gabari (+flag), log area, hisseli tapu, sahibinden | listings |
| Remote sensing | NDVI, NDBI, MNDWI (100 m mean), NDBI change 2019→2026 | Sentinel-2 L2A (2019-07-27, 2026-07-27; 10–20 m) |
| Terrain | elevation, slope | Copernicus DEM GLO-30 (30 m) |
| Land cover | built-up, tree, cropland share within 500 m | ESA WorldCover 2021 (10 m) |
| Accessibility | distance to centre, motorway, main road, any road, coast, river; road density 1 km | OpenStreetMap via Overture Maps 2026-12-16.0 |
| Accessibility (POIs) | distance to transit, school, hospital, park, university | Overture Maps Places (+ OSM park land use), 2026-12-16.0 |

All feature layers are stored in `backend/layers/` (30 m grid, EPSG:32635), so the features of **any** location are
computed locally – the running application calls **no** external API (no GEE, no Google Maps).
`gee/02_extract_rs_features.js` reproduces the remote-sensing features in Google Earth Engine (and adds VIIRS night lights)
for cross-checking, and `gee/04_check_rs_features.js` computes them at the 300 listings.

> **Correction (2026-12-20).** The 2026 Sentinel-2 scenes already include the BOA reflectance offset, but the first
> version (release v1.0.0) subtracted it again, so the 2026 NDVI, NDBI and MNDWI were wrong. `src/valuation/opendata.py` now
> checks the scene metadata, and the layers, model, maps and tables in this repository were rebuilt. Random Forest is still
> the best model (R² 0.727 now, 0.733 before).

## 4. Results
**Spatial autocorrelation:** Global Moran's I = **0.5158** (z = 19.911, p = 0.001,
KNN k = 8, 999 permutations). LISA: 80 High-High, 68 Low-Low,
16 High-Low, 5 Low-High (`outputs/figures/lisa_map.png`).

**Model comparison** – spatial block cross-validation (3 km × 3 km blocks, 5-fold GroupKFold), each model tuned
over 5 hyper-parameter sets (`outputs/model_tuning.csv`):

| Model            |    R2 |   RMSE_TL_m2 |   MAE_TL_m2 |   R2_log |   MAPE_% |   R2_fold_std |
|:-----------------|------:|-------------:|------------:|---------:|---------:|--------------:|
| RandomForest     | 0.727 |       3876.9 |      2341.1 |    0.805 |     33.5 |         0.076 |
| LightGBM         | 0.713 |       3972.3 |      2390.6 |    0.798 |     34.2 |         0.053 |
| XGBoost          | 0.704 |       4032.8 |      2394.2 |    0.802 |     33.9 |         0.073 |
| Ridge (baseline) | 0.674 |       4232.4 |      2737.4 |    0.735 |     41.3 |         0.083 |

Best model: **Random Forest** (`models/model_v1.joblib`). SHAP (`outputs/figures/shap_beeswarm.png`) – most important:
`emsal`, `road_density_1km`, `log_area_m2`, `builtup_share_500m`, `hisseli`, `dist_coast_m`, `dist_centre_m`, `dist_university_m`.

**Maps:** `outputs/maps/land_value_tl_m2.tif` (30 m), `outputs/maps/price_index.tif`, `outputs/maps/mahalle_price_index.geojson`.

## 5. Web GIS decision support system (`app/app.py`, Streamlit + Folium/Leaflet)
| Requirement | Page |
|---|---|
| Click any location / select a listing → predicted TL/m², index, listing details | 🗺️ Map & valuation |
| Fair-price check (±15 %, adjustable): underpriced / fair / overpriced | ⚖️ Fair-price check |
| Search by budget, area, imar → best-value options on the map | 🔎 Listing search |
| Filter / visualise by imar durumu and value class | 🎛️ Filter & explore |
| Scenarios: change emsal, add metro station / park / school / hospital / university | 🧪 Scenario analysis |
| Land price index map (grid cell or mahalle, median = 100, legend) | 📈 Price index map |
| Upload new listings and feature data (CSV/GeoJSON template, column + coordinate validation, error messages) | 📤 Data & model update |
| Retrain, re-predict, before/after accuracy, model version + date, version switch | 📤 Data & model update |
| Download results (CSV, GeoJSON, GeoTIFF, ZIP) | ⬇️ Downloads |
| Overview: key results (listings, median values, R², RMSE, Moran's I) and links to every tool | 🏠 Overview |

The interface is bilingual: **English** (default) and **Türkçe**, switched in the sidebar. Every page shows the project
title, all group members and the supervisor, plus the disclaimer. The basemap (OpenStreetMap by default, Esri light grey,
Esri imagery) is only a background and can be set to **None (offline)**: valuation, maps and retraining run entirely on
the backend layers, so the system works without internet.

## 6. Repository structure
```
config.yaml                 project title, members, supervisor, study area, reference parcel
app/app.py                  Streamlit web GIS application
src/valuation/              features.py (feature stack), modeling.py, mapping.py, uploads.py, opendata.py
scripts/01…09_*.py          reproducible pipeline (download → dataset → Moran/LISA → models → maps → figures)
notebooks/                  project_walkthrough.ipynb (executed notebook of the pipeline)
gee/                        Google Earth Engine scripts (RGB study-area image, RS features)
backend/layers/             stored raster + vector layers (feature_stack.tif, vectors.gpkg, admin.gpkg, …)
data/public/                value_points.gpkg, value_points_public.{csv,geojson}, regression_dataset.csv, lisa_clusters.geojson
models/                     model_vN.joblib + registry.json (version, date, metrics)
outputs/                    tables, figures, maps (+ QGIS .qml styles)
run_pipeline.py             one-command pipeline (Windows/macOS/Linux)
start_app.bat               one-click start of the web app on Windows
templates/                  upload templates (listings / feature points)
data_dictionary.md          name, unit, source, date, resolution of every column
```

## 7. Run locally
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/app.py
```
Rebuild everything: `python run_pipeline.py` (add `--download` to re-download the open data; all other steps are offline).
Step 03 reads the private listing files in `data/private/`, which are not published. Without them, run `scripts/04…09` one by one:
they use only the public files.

On Windows you can also double-click `start_app.bat`.

**Desktop GIS (QGIS):** drag `outputs/maps/*.tif|*.geojson` and `data/public/lisa_clusters.geojson` into QGIS; the `.qml` style files next to them load the project colours and legends automatically.

## 8. Deploy (Streamlit Community Cloud)
1. Push this repository to GitHub (public). 2. https://share.streamlit.io → *New app* → repo, branch `main`,
main file `app/app.py`. 3. Copy the URL into `config.yaml` (`app_url`) and this README.
Uploaded data and retrained models are stored on the app's backend disk (on Streamlit Cloud this disk resets when the app restarts).

## 9. Zenodo
Log in to zenodo.org with GitHub → *GitHub* → enable this repository → create a GitHub **release** (e.g. `v1.0.0`).
Zenodo archives it and mints a DOI; authors and the supervisor note come from `.zenodo.json`. Put the DOI badge above.

## 10. Licence and data credits
Code: MIT. OpenStreetMap © contributors (ODbL) via Overture Maps; Overture Maps Places (CDLA Permissive 2.0); Copernicus Sentinel-2 and DEM © ESA/Copernicus;
ESA WorldCover (CC BY 4.0).
