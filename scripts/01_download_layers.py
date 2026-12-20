"""Step 1 – download and store all base layers for the study area (run once, offline).

Creates in backend/layers/:
  admin.gpkg                 district boundary + mahalle polygons (Overture divisions)
  grid.json                  30 m analysis grid (EPSG:32635)
  s2_indices_2026.tif        NDVI, NDBI, MNDWI  (Sentinel-2 L2A, 2026-07-27)
  s2_ndbi_2019.tif           NDBI (Sentinel-2 L2A, 2019-07-27) for built-up change
  s2_rgb_2026.tif            true-colour composite for the study-area figure
  dem_copernicus_30m.tif     elevation (Copernicus GLO-30)
  worldcover_shares_30m.tif  share of tree / grass / crop / built / water (ESA WorldCover 2021)
  vectors.gpkg               roads, POIs (school, hospital, park, transit, university), rivers, sea
  sources.json               source, date and resolution of every layer
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pyarrow.compute as pc  # noqa: E402
import rasterio  # noqa: E402
from rasterio.warp import Resampling  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

from valuation.config import ADMIN_PATH, LAYERS, VECTORS_PATH, cfg  # noqa: E402
from valuation.features import Grid  # noqa: E402
from valuation.opendata import (DEM_URL, S2_BASE, WC_URL, mosaic_first, warp_to_grid, overture, s2_band, s2_scene_meta,  # noqa: E402
                                tiles_1deg, tiles_3deg, to_frame)

C = cfg()
REL = C["sources"]["overture_release"]
CRS = C["study_area"]["crs_projected"]
RES = C["study_area"]["grid_res_m"]
sources = {}


def save_raster(path, arrays, names, grid, dtype="float32"):
    with rasterio.open(path, "w", driver="GTiff", width=grid.width, height=grid.height, count=len(arrays),
                       dtype=dtype, crs=grid.crs, transform=grid.transform,
                       nodata=np.nan if dtype == "float32" else 0, compress="deflate", tiled=True) as d:
        for i, (a, n) in enumerate(zip(arrays, names), 1):
            d.write(a.astype(dtype), i)
            d.set_band_description(i, n)


# ------------------------------------------------------------------ 1. administrative areas
print("1/6 administrative areas (Overture divisions)")
div = overture(REL, "divisions", "division_area", (27.7, 40.9, 28.7, 41.6),
               ["id", "names", "subtype", "class", "country"], pc.field("country") == "TR")
div = div[div["class"] == "land"]
district = div[(div.subtype == "county") & (div.name == C["study_area"]["ilce"])].dissolve()
district = district[["name", "geometry"]]
mah = div[div.subtype.isin(["neighborhood", "macrohood"])].copy()
mah = mah[mah.representative_point().within(district.geometry.iloc[0])]
mah = mah.sort_values("subtype").drop_duplicates("name")       # macrohood first: town mahalleleri
mah = mah[["name", "subtype", "geometry"]].reset_index(drop=True)
district.to_file(ADMIN_PATH, layer="district", driver="GPKG")
mah.to_file(ADMIN_PATH, layer="mahalle", driver="GPKG")
print(f"   district + {len(mah)} mahalle polygons")
sources["admin"] = dict(source=f"Overture Maps divisions, release {REL}", date=REL, resolution="vector")

# ------------------------------------------------------------------ 2. analysis grid
dist_utm = district.to_crs(CRS)
xmin, ymin, xmax, ymax = dist_utm.buffer(C["study_area"]["buffer_m"]).total_bounds
xmin, ymin = np.floor(xmin / RES) * RES, np.floor(ymin / RES) * RES
xmax, ymax = np.ceil(xmax / RES) * RES, np.ceil(ymax / RES) * RES
grid = Grid(rasterio.Affine(RES, 0, xmin, 0, -RES, ymax), int((xmax - xmin) / RES), int((ymax - ymin) / RES), CRS, RES)
grid.save()
lon_min, lat_min, lon_max, lat_max = gpd.GeoSeries.from_xy([xmin, xmax], [ymin, ymax], crs=CRS).to_crs(4326).total_bounds
BBOX = (lon_min - 0.15, lat_min - 0.1, lon_max + 0.15, lat_max + 0.1)    # wider for distances
print(f"2/6 grid {grid.width} x {grid.height} px @ {RES} m")

# ------------------------------------------------------------------ 3. Sentinel-2
print("3/6 Sentinel-2 L2A")


def s2_stack(scenes, bands):
    out = {}
    metas = [s2_scene_meta(s) for s in scenes]
    for b in bands:
        arrs = [s2_band(s, b, grid.transform, grid.shape, grid.crs, m,
                        resampling=Resampling.nearest if b == "SCL" else Resampling.average)
                for s, m in zip(scenes, metas)]
        out[b] = mosaic_first(arrs)
    cloud = np.isin(out["SCL"], [3, 8, 9, 10])                 # cloud shadow / cloud / cirrus
    for b in bands:
        if b != "SCL":
            out[b][cloud] = np.nan
    return out, metas


def nd(a, b):
    a, b = np.clip(a, 0, None), np.clip(b, 0, None)       # negative BOA reflectance → 0
    with np.errstate(invalid="ignore", divide="ignore"):
        out = (a - b) / (a + b)
    out[~np.isfinite(out)] = np.nan
    return np.clip(out, -1, 1)


s26, m26 = s2_stack(C["sources"]["s2_scene_2026"], ["B03", "B04", "B08", "B11", "SCL"])
save_raster(LAYERS / "s2_indices_2026.tif",
            [nd(s26["B08"], s26["B04"]), nd(s26["B11"], s26["B08"]), nd(s26["B03"], s26["B11"])],
            ["ndvi", "ndbi", "mndwi"], grid)
s19, m19 = s2_stack(C["sources"]["s2_scene_2019"], ["B08", "B11", "SCL"])
save_raster(LAYERS / "s2_ndbi_2019.tif", [nd(s19["B11"], s19["B08"])], ["ndbi_2019"], grid)
d26 = m26[0]["properties"]["datetime"][:10]
d19 = m19[0]["properties"]["datetime"][:10]
for k, d, scenes in (("sentinel2_2026", d26, C["sources"]["s2_scene_2026"]), ("sentinel2_2019", d19, C["sources"]["s2_scene_2019"])):
    sources[k] = dict(source="Copernicus Sentinel-2 L2A (ESA), COGs from AWS Open Data / Element84",
                      date=d, resolution="10–20 m, resampled to 30 m", scenes=scenes)

# true-colour image (finer, 15 m) for the study-area figure
g15 = Grid(rasterio.Affine(15, 0, xmin, 0, -15, ymax), grid.width * 2, grid.height * 2, CRS, 15)
rgb = []
for i in (1, 2, 3):
    arrs = []
    for s in C["sources"]["s2_scene_2026"]:
        arrs.append(warp_to_grid(f"{S2_BASE}/{s}/TCI.tif", g15.transform, g15.shape, CRS,
                                 resampling=Resampling.average, band=i, src_nodata=0))
    rgb.append(np.nan_to_num(mosaic_first(arrs)).astype("uint8"))
save_raster(LAYERS / "s2_rgb_2026.tif", rgb, ["red", "green", "blue"], g15, dtype="uint8")
print(f"   scenes 2026: {d26}, 2019: {d19}")

# ------------------------------------------------------------------ 4. DEM
print("4/6 Copernicus DEM GLO-30")
dems = []
for la, lo in tiles_1deg(lon_min, lat_min, lon_max, lat_max):
    try:
        dems.append(warp_to_grid(DEM_URL.format(lat=la, lon=lo), grid.transform, grid.shape, CRS))
    except Exception as e:  # sea-only tiles do not exist
        print("   skip", la, lo, e)
dem = mosaic_first(dems)
save_raster(LAYERS / "dem_copernicus_30m.tif", [dem], ["elevation_m"], grid)
sources["dem"] = dict(source="Copernicus DEM GLO-30 (ESA/Airbus), AWS Open Data", date="2011–2015 (TanDEM-X)",
                      resolution="30 m")

# ------------------------------------------------------------------ 5. WorldCover → class shares
print("5/6 ESA WorldCover 2021")
g10 = Grid(rasterio.Affine(10, 0, xmin, 0, -10, ymax), grid.width * 3, grid.height * 3, CRS, 10)
wcs = []
for la, lo in tiles_3deg(lon_min, lat_min, lon_max, lat_max):
    wcs.append(warp_to_grid(WC_URL.format(lat=la, lon=lo), g10.transform, g10.shape, CRS,
                            resampling=Resampling.nearest, src_nodata=0))
wc = mosaic_first(wcs)
classes = {"tree": 10, "grass": 30, "crop": 40, "built": 50, "water": 80}
shares = []
for n, v in classes.items():
    m = (wc == v).astype("float32")
    m[np.isnan(wc)] = np.nan
    shares.append(m.reshape(grid.height, 3, grid.width, 3).mean(axis=(1, 3)))
save_raster(LAYERS / "worldcover_shares_30m.tif", shares, list(classes), grid)
sources["worldcover"] = dict(source="ESA WorldCover 10 m 2021 v200, AWS Open Data", date="2021",
                             resolution="10 m → share per 30 m cell")

# ------------------------------------------------------------------ 6. vectors (OSM via Overture)
print("6/6 OpenStreetMap-derived vectors (Overture)")
if VECTORS_PATH.exists():
    VECTORS_PATH.unlink()
seg = overture(REL, "transportation", "segment", BBOX, ["id", "names", "subtype", "class"],
               pc.field("subtype") == "road")
seg = seg[~seg["class"].isin(["footway", "cycleway", "steps", "path", "pedestrian", "bridleway", "sidewalk",
                               "crosswalk", "track"])]
to_frame(seg, ["id", "name", "class"]).to_file(VECTORS_PATH, layer="roads", driver="GPKG")
print(f"   roads: {len(seg)}")

pl = overture(REL, "places", "place", BBOX, ["id", "names", "basic_category", "confidence"])
pl = pl[pl.confidence >= 0.5]
cats = {
    "poi_school": ["elementary_school", "middle_school", "high_school", "preschool", "school"],
    "poi_hospital": ["hospital"],
    "poi_park": ["park", "dog_park", "public_plaza"],
    "poi_transit": ["train_station", "public_transit_facility_or_service", "bus_station", "metro_station",
                    "light_rail_and_subway_stations", "transportation_location"],
    "poi_university": ["college_university"],
}
lu = overture(REL, "base", "land_use", BBOX, ["id", "names", "subtype", "class"])
for layer, cl in cats.items():
    g = pl[pl.basic_category.isin(cl)].copy()
    g["source"] = "overture_places"
    if layer == "poi_park":   # add OSM park polygons (as centroids + polygons)
        pk = lu[lu["class"].isin(["park", "garden", "playground", "recreation_ground"])].copy()
        pk["basic_category"], pk["source"] = "park_landuse", "overture_land_use"
        g = gpd.GeoDataFrame(np.concatenate([g.values, pk.reindex(columns=g.columns).values]), columns=g.columns,
                             geometry="geometry", crs=4326)
    to_frame(g, ["id", "name", "basic_category", "source"]).to_file(VECTORS_PATH, layer=layer, driver="GPKG")
    print(f"   {layer}: {len(g)}")

wat = overture(REL, "base", "water", BBOX, ["id", "names", "subtype", "class", "is_salt"])
riv = wat[wat["class"].isin(["river", "stream", "canal"]) | wat.subtype.isin(["river", "stream", "canal"])]
to_frame(riv, ["id", "name", "subtype", "class"]).to_file(VECTORS_PATH, layer="rivers", driver="GPKG")
# coast = Marmara Sea shoreline (the Black Sea / Aegean polygons are far from the district)
sea = wat[wat["name"].fillna("").str.contains("Marmara") & wat.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
if sea.empty:   # fall back to: land polygons → sea = bbox minus land
    land = overture(REL, "base", "land", BBOX, ["id", "subtype", "class"])
    from shapely.geometry import box
    sea = gpd.GeoDataFrame(geometry=[box(*BBOX).difference(unary_union(land.geometry))], crs=4326)
to_frame(sea, ["id", "name", "subtype", "class"]).to_file(VECTORS_PATH, layer="sea", driver="GPKG")
print(f"   rivers: {len(riv)}, sea polygons: {len(sea)}")
sources["vectors"] = dict(source=f"OpenStreetMap contributors via Overture Maps, release {REL} "
                                 "(transportation/segment, places/place, base/water, base/land_use)",
                          date=REL, resolution="vector")
sources["download_date"] = str(date.today())
(LAYERS / "sources.json").write_text(json.dumps(sources, indent=2, ensure_ascii=False), encoding="utf-8")
print("done")
