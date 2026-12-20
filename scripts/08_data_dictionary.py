"""Writes data_dictionary.md: name, unit, source (+ date, resolution) of every column."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pandas as pd  # noqa: E402

from valuation.config import LAYERS, PUBLIC, ROOT  # noqa: E402
from valuation.features import IMAR_GROUPS  # noqa: E402

S = json.loads((LAYERS / "sources.json").read_text(encoding="utf-8"))
s2, s19, ov = S["sentinel2_2026"]["date"], S["sentinel2_2019"]["date"], S["vectors"]["date"]
LIST = "Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03"
OSM = f"OpenStreetMap via Overture Maps release {ov}"
PLC = f"Overture Maps Places (confidence ≥ 0.5), release {ov}"
PRK = f"Overture Maps Places + OpenStreetMap land use via Overture, release {ov}"
D = [
    # name, unit, description, source, date, resolution
    ("ilan_no", "–", "Listing number on the website (private dataset only)", LIST, "listing date", "–"),
    ("listing_id", "–", "Anonymous project id SLV001…SLV300 (public dataset)", "this project", "–", "–"),
    ("latitude / longitude", "° (WGS 84, EPSG:4326)", "Parcel centroid (TKGM parcel, listing map pin or mahalle centroid – see coordinate_accuracy)", LIST, "2026-12", "parcel"),
    ("x / y", "m (EPSG:32635, UTM 35N)", "Projected coordinates", "computed", "–", "–"),
    ("unit_tl_m2", "TL/m²", "LABEL – asking price per m² = price_tl / area_m2", LIST, "2026-12", "parcel"),
    ("price_tl", "TL", "Asking price", LIST, "2026-12", "parcel"),
    ("area_m2", "m²", "Parcel area in the listing", LIST, "2026-12", "parcel"),
    ("imar_group", "category", "Zoning status grouped into: " + ", ".join(IMAR_GROUPS), LIST, "2026-12", "parcel"),
    ("mahalle", "–", "Neighbourhood", LIST, "2026-12", "–"),
    ("ilan_tarihi", "date", "Listing date", LIST, "2023-09…2026-12", "–"),
    ("coordinate_accuracy", "category", "parcel_verified (TKGM parcel centroid) / listing_pin / approximate / neighborhood_centroid", LIST, "2026-12", "–"),
    ("ndvi_100m", "index (−1…1)", "Mean NDVI (B8−B4)/(B8+B4) within 100 m", "Sentinel-2 L2A (ESA Copernicus)", s2, "10 m → 30 m"),
    ("ndbi_100m", "index (−1…1)", "Mean NDBI (B11−B8)/(B11+B8) within 100 m", "Sentinel-2 L2A", s2, "20 m → 30 m"),
    ("mndwi_100m", "index (−1…1)", "Mean MNDWI (B3−B11)/(B3+B11) within 100 m", "Sentinel-2 L2A", s2, "20 m → 30 m"),
    ("ndbi_change_2019_2026", "index difference", "Built-up change: NDBI 2026 − NDBI 2019, mean within 100 m", "Sentinel-2 L2A", f"{s19} → {s2}", "30 m"),
    ("elevation_m", "m", "Elevation", "Copernicus DEM GLO-30", "2011–2015", "30 m"),
    ("slope_deg", "degree", "Terrain slope from the DEM", "Copernicus DEM GLO-30", "2011–2015", "30 m"),
    ("builtup_share_500m", "fraction 0–1", "Share of built-up land cover within 500 m", "ESA WorldCover v200", "2021", "10 m"),
    ("tree_share_500m", "fraction 0–1", "Share of tree cover within 500 m", "ESA WorldCover v200", "2021", "10 m"),
    ("cropland_share_500m", "fraction 0–1", "Share of cropland within 500 m", "ESA WorldCover v200", "2021", "10 m"),
    ("dist_centre_m", "m", "Distance to Silivri town centre (41.0737 N, 28.2465 E)", "computed", "–", "30 m"),
    ("dist_motorway_m", "m", "Distance to motorway / trunk road (O-3, D-100)", OSM, ov, "30 m"),
    ("dist_main_road_m", "m", "Distance to motorway / trunk / primary / secondary road", OSM, ov, "30 m"),
    ("dist_any_road_m", "m", "Distance to any road", OSM, ov, "30 m"),
    ("road_density_1km", "km/km²", "Road length density within 1 km", OSM, ov, "30 m"),
    ("dist_transit_m", "m", "Distance to public transport (train / bus stations, transit facilities)", PLC, ov, "30 m"),
    ("dist_school_m", "m", "Distance to school (pre-, primary, middle, high school)", PLC, ov, "30 m"),
    ("dist_hospital_m", "m", "Distance to hospital", PLC, ov, "30 m"),
    ("dist_park_m", "m", "Distance to park / green area / plaza", PRK, ov, "30 m"),
    ("dist_university_m", "m", "Distance to university / college campus", PLC, ov, "30 m"),
    ("dist_coast_m", "m", "Distance to the Marmara Sea shoreline", OSM, ov, "30 m"),
    ("dist_river_m", "m", "Distance to river / stream / canal", OSM, ov, "30 m"),
    ("emsal", "ratio (KAKS)", "Floor-area ratio; '%25 / 50' (TAKS/KAKS) → 0.50; missing → median of the imar group", LIST, "2026-12", "parcel"),
    ("emsal_missing", "0/1", "1 if emsal was not given in the listing", LIST, "–", "–"),
    ("gabari", "m", "Max. building height; 'Serbest' → 15.5; missing → median of the imar group", LIST, "2026-12", "parcel"),
    ("gabari_missing", "0/1", "1 if gabari was not given", LIST, "–", "–"),
    ("log_area_m2", "ln(m²)", "Natural log of parcel area", LIST, "2026-12", "parcel"),
    ("hisseli", "0/1", "1 = shared title (Hisseli Tapu), 0 = individual title", LIST, "2026-12", "parcel"),
    ("sahibinden", "0/1", "1 = sold by owner, 0 = by real-estate office (Kimden)", LIST, "2026-12", "parcel"),
] + [(f"imar_{i}", "0/1", f"One-hot: imar group = {g}", LIST, "2026-12", "parcel") for i, g in enumerate(IMAR_GROUPS)]

reg = pd.read_csv(PUBLIC / "regression_dataset.csv", nrows=1)
lines = ["# Data dictionary", "",
         "Every column of `regression_dataset.csv` / `value_points.gpkg`. Raster features are stored on a 30 m grid "
         "(EPSG:32635) in `backend/layers/feature_stack.tif` and sampled at each parcel centroid; the web app samples "
         "the same raster for any clicked location.", "",
         "| Column | Unit | Description | Source | Date | Resolution |", "|---|---|---|---|---|---|"]
lines += [f"| `{a}` | {b} | {c} | {d} | {e} | {f} |" for a, b, c, d, e, f in D]
lines += ["", f"Columns in the public regression dataset: {len(reg.columns)}.", "",
          "## Layer sources", "", "```json", json.dumps(S, indent=2, ensure_ascii=False), "```"]
(ROOT / "data_dictionary.md").write_text("\n".join(lines), encoding="utf-8")
print("written", len(D), "entries")
