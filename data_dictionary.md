# Data dictionary

Every column of `regression_dataset.csv` / `value_points.gpkg`. Raster features are stored on a 30 m grid (EPSG:32635) in `backend/layers/feature_stack.tif` and sampled at each parcel centroid; the web app samples the same raster for any clicked location.

| Column | Unit | Description | Source | Date | Resolution |
|---|---|---|---|---|---|
| `ilan_no` | – | Listing number on the website (private dataset only) | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | listing date | – |
| `listing_id` | – | Anonymous project id SLV001…SLV300 (public dataset) | this project | – | – |
| `latitude / longitude` | ° (WGS 84, EPSG:4326) | Parcel centroid (TKGM parcel, listing map pin or mahalle centroid – see coordinate_accuracy) | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `x / y` | m (EPSG:32635, UTM 35N) | Projected coordinates | computed | – | – |
| `unit_tl_m2` | TL/m² | LABEL – asking price per m² = price_tl / area_m2 | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `price_tl` | TL | Asking price | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `area_m2` | m² | Parcel area in the listing | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `imar_group` | category | Zoning status grouped into: Tarla / Arazi, Bağ & Bahçe, Villa İmarlı, Konut İmarlı, Ticari İmarlı, Sanayi / Depo, Diğer İmarlı, Bilinmiyor | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `mahalle` | – | Neighbourhood | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | – |
| `ilan_tarihi` | date | Listing date | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2023-09…2026-12 | – |
| `coordinate_accuracy` | category | parcel_verified (TKGM parcel centroid) / listing_pin / approximate / neighborhood_centroid | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | – |
| `ndvi_100m` | index (−1…1) | Mean NDVI (B8−B4)/(B8+B4) within 100 m | Sentinel-2 L2A (ESA Copernicus) | 2026-07-27 | 10 m → 30 m |
| `ndbi_100m` | index (−1…1) | Mean NDBI (B11−B8)/(B11+B8) within 100 m | Sentinel-2 L2A | 2026-07-27 | 20 m → 30 m |
| `mndwi_100m` | index (−1…1) | Mean MNDWI (B3−B11)/(B3+B11) within 100 m | Sentinel-2 L2A | 2026-07-27 | 20 m → 30 m |
| `ndbi_change_2019_2026` | index difference | Built-up change: NDBI 2026 − NDBI 2019, mean within 100 m | Sentinel-2 L2A | 2019-07-27 → 2026-07-27 | 30 m |
| `elevation_m` | m | Elevation | Copernicus DEM GLO-30 | 2011–2015 | 30 m |
| `slope_deg` | degree | Terrain slope from the DEM | Copernicus DEM GLO-30 | 2011–2015 | 30 m |
| `builtup_share_500m` | fraction 0–1 | Share of built-up land cover within 500 m | ESA WorldCover v200 | 2021 | 10 m |
| `tree_share_500m` | fraction 0–1 | Share of tree cover within 500 m | ESA WorldCover v200 | 2021 | 10 m |
| `cropland_share_500m` | fraction 0–1 | Share of cropland within 500 m | ESA WorldCover v200 | 2021 | 10 m |
| `dist_centre_m` | m | Distance to Silivri town centre (41.0737 N, 28.2465 E) | computed | – | 30 m |
| `dist_motorway_m` | m | Distance to motorway / trunk road (O-3, D-100) | OpenStreetMap via Overture Maps release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `dist_main_road_m` | m | Distance to motorway / trunk / primary / secondary road | OpenStreetMap via Overture Maps release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `dist_any_road_m` | m | Distance to any road | OpenStreetMap via Overture Maps release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `road_density_1km` | km/km² | Road length density within 1 km | OpenStreetMap via Overture Maps release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `dist_transit_m` | m | Distance to public transport (train / bus stations, transit facilities) | Overture Maps Places (confidence ≥ 0.5), release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `dist_school_m` | m | Distance to school (pre-, primary, middle, high school) | Overture Maps Places (confidence ≥ 0.5), release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `dist_hospital_m` | m | Distance to hospital | Overture Maps Places (confidence ≥ 0.5), release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `dist_park_m` | m | Distance to park / green area / plaza | Overture Maps Places + OpenStreetMap land use via Overture, release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `dist_university_m` | m | Distance to university / college campus | Overture Maps Places (confidence ≥ 0.5), release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `dist_coast_m` | m | Distance to the Marmara Sea shoreline | OpenStreetMap via Overture Maps release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `dist_river_m` | m | Distance to river / stream / canal | OpenStreetMap via Overture Maps release 2026-12-16.0 | 2026-12-16.0 | 30 m |
| `emsal` | ratio (KAKS) | Floor-area ratio; '%25 / 50' (TAKS/KAKS) → 0.50; missing → median of the imar group | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `emsal_missing` | 0/1 | 1 if emsal was not given in the listing | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | – | – |
| `gabari` | m | Max. building height; 'Serbest' → 15.5; missing → median of the imar group | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `gabari_missing` | 0/1 | 1 if gabari was not given | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | – | – |
| `log_area_m2` | ln(m²) | Natural log of parcel area | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `hisseli` | 0/1 | 1 = shared title (Hisseli Tapu), 0 = individual title | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `sahibinden` | 0/1 | 1 = sold by owner, 0 = by real-estate office (Kimden) | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `imar_0` | 0/1 | One-hot: imar group = Tarla / Arazi | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `imar_1` | 0/1 | One-hot: imar group = Bağ & Bahçe | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `imar_2` | 0/1 | One-hot: imar group = Villa İmarlı | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `imar_3` | 0/1 | One-hot: imar group = Konut İmarlı | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `imar_4` | 0/1 | One-hot: imar group = Ticari İmarlı | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `imar_5` | 0/1 | One-hot: imar group = Sanayi / Depo | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `imar_6` | 0/1 | One-hot: imar group = Diğer İmarlı | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |
| `imar_7` | 0/1 | One-hot: imar group = Bilinmiyor | Manually collected listings (emlakjet.com, remax.com.tr, sahibinden.com), 2026-12-01…03 | 2026-12 | parcel |

Columns in the public regression dataset: 48.

## Layer sources

```json
{
  "admin": {
    "source": "Overture Maps divisions, release 2026-12-16.0",
    "date": "2026-12-16.0",
    "resolution": "vector"
  },
  "sentinel2_2026": {
    "source": "Copernicus Sentinel-2 L2A (ESA), COGs from AWS Open Data / Element84",
    "date": "2026-07-27",
    "resolution": "10–20 m, resampled to 30 m",
    "scenes": [
      "35/T/PF/2026/7/S2A_35TPF_20260727_1_L2A",
      "35/T/NF/2026/7/S2A_35TNF_20260727_0_L2A"
    ]
  },
  "sentinel2_2019": {
    "source": "Copernicus Sentinel-2 L2A (ESA), COGs from AWS Open Data / Element84",
    "date": "2019-07-27",
    "resolution": "10–20 m, resampled to 30 m",
    "scenes": [
      "35/T/PF/2019/7/S2B_35TPF_20190727_0_L2A",
      "35/T/NF/2019/7/S2B_35TNF_20190727_0_L2A"
    ]
  },
  "dem": {
    "source": "Copernicus DEM GLO-30 (ESA/Airbus), AWS Open Data",
    "date": "2011–2015 (TanDEM-X)",
    "resolution": "30 m"
  },
  "worldcover": {
    "source": "ESA WorldCover 10 m 2021 v200, AWS Open Data",
    "date": "2021",
    "resolution": "10 m → share per 30 m cell"
  },
  "vectors": {
    "source": "OpenStreetMap contributors via Overture Maps, release 2026-12-16.0 (transportation/segment, places/place, base/water, base/land_use)",
    "date": "2026-12-16.0",
    "resolution": "vector"
  },
  "download_date": "2026-12-19"
}
```