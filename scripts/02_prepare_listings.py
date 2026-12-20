"""Step 2 – listings → point layer "value_points" (+ unit price label).

Input : data/private/Silivri_Satilik_Arsa_GIS_Dataset.xlsx (sheet "Dataset", 300 listings,
        collected manually 2026-12-01 … 2026-12-03 from emlakjet.com, remax.com.tr, sahibinden.com)
Output: data/private/value_points.{geojson,shp,csv}   full ad details incl. İlan No + URL (private appendix)
        data/public/value_points_public.{geojson,csv}  only the variables the model needs (for GitHub)
No seller names or phone numbers are stored.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import warnings  # noqa: E402

import geopandas as gpd  # noqa: E402
import pandas as pd  # noqa: E402

from valuation.config import PRIVATE, PUBLIC, cfg  # noqa: E402
from valuation.features import imar_group, parse_emsal, parse_gabari  # noqa: E402

warnings.filterwarnings("ignore", message=".*Normalized/laundered field name.*")
warnings.filterwarnings("ignore", message=".*Column names longer than 10.*")

src = PRIVATE / "Silivri_Satilik_Arsa_GIS_Dataset.xlsx"
df = pd.read_excel(src, sheet_name="Dataset")
df = df.rename(columns={"Satıcı kategorisi": "kimden"})
print("listings read:", len(df))

# ------------------------------------------------------------------ cleaning & checks
df = df.drop_duplicates("ilan_no")
df = df[(df.area_m2 > 0) & (df.price_tl > 0) & df.latitude.between(40.9, 41.5) & df.longitude.between(27.8, 28.6)]
df["unit_tl_m2"] = df.price_tl / df.area_m2                       # target / label
df["imar_group"] = df.imar_durumu.map(imar_group)
df["emsal_num"] = df.emsal.map(parse_emsal)
df["gabari_num"] = df.gabari.map(parse_gabari)
df["ilan_tarihi"] = pd.to_datetime(df.ilan_tarihi).dt.date.astype(str)
df["collection_date"] = pd.to_datetime(df.collection_date).dt.date.astype(str)
df = df.reset_index(drop=True)
df.insert(0, "listing_id", [f"SLV{i:03d}" for i in range(1, len(df) + 1)])
print("valid listings:", len(df), "| collection dates:", sorted(df.collection_date.unique()))

gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.longitude, df.latitude), crs=4326)
p = gdf.to_crs(cfg()["study_area"]["crs_projected"])
gdf["x"], gdf["y"] = p.geometry.x.round(2), p.geometry.y.round(2)

full_cols = ["listing_id", "ilan_no", "ilan_tarihi", "url", "il", "ilce", "mahalle", "imar_durumu", "imar_group",
             "area_m2", "price_tl", "unit_tl_m2", "emsal", "emsal_num", "gabari", "gabari_num", "tapu_durumu",
             "kimden", "latitude", "longitude", "x", "y", "collection_date", "coordinate_accuracy", "geometry"]
full = gdf[full_cols].copy()
for c in ("emsal", "gabari"):
    full[c] = full[c].astype(str).replace("nan", None)
full.to_file(PRIVATE / "value_points.geojson", driver="GeoJSON")
full.to_file(PRIVATE / "value_points.shp", encoding="utf-8")
full.drop(columns="geometry").to_csv(PRIVATE / "value_points.csv", index=False, encoding="utf-8-sig")

public_cols = ["listing_id", "ilan_tarihi", "mahalle", "imar_durumu", "imar_group", "area_m2", "price_tl", "unit_tl_m2",
               "emsal_num", "gabari_num", "tapu_durumu", "kimden", "latitude", "longitude", "x", "y",
               "coordinate_accuracy", "geometry"]
pub = full[public_cols].rename(columns={"emsal_num": "emsal", "gabari_num": "gabari"})
pub.to_file(PUBLIC / "value_points_public.geojson", driver="GeoJSON")
pub.drop(columns="geometry").to_csv(PUBLIC / "value_points_public.csv", index=False, encoding="utf-8-sig")
print(pub.unit_tl_m2.describe().round(0).to_string())
