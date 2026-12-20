"""Step 3 – build the 30 m feature stack and the spatial regression dataset.

Output: backend/layers/feature_stack.tif            all raster features (used by the app)
        data/private/regression_dataset.csv          ilan_no, latitude, longitude, x, y, unit_tl_m2, features
        data/private/value_points.gpkg / .shp        points with all attributes
        data/public/regression_dataset.csv           same, ilan_no/URL replaced by listing_id (GitHub)
        data/public/value_points.gpkg                public point layer with all model attributes
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import geopandas as gpd  # noqa: E402
import pandas as pd  # noqa: E402

from valuation.config import PRIVATE, PUBLIC, STACK_PATH  # noqa: E402
from valuation.features import AD_FEATURES, RASTER_FEATURES, FeatureStack, ad_features, build_feature_stack  # noqa: E402

warnings.filterwarnings("ignore")

if not STACK_PATH.exists() or "--rebuild" in sys.argv:
    print("building feature stack …")
    build_feature_stack()
fs = FeatureStack.load()

pts = gpd.read_file(PRIVATE / "value_points.geojson")
rs = fs.sample_xy(pts.x.values, pts.y.values)
ad, _ = ad_features(pts.assign(emsal=pts.emsal_num, gabari=pts.gabari_num))
print("points with missing raster features:", int(rs.isna().any(axis=1).sum()))
rs = rs.fillna(rs.median())

base = pts[["ilan_no", "listing_id", "latitude", "longitude", "x", "y", "unit_tl_m2", "price_tl", "area_m2",
            "imar_group", "mahalle", "ilan_tarihi", "coordinate_accuracy"]].reset_index(drop=True)
reg = pd.concat([base, rs[RASTER_FEATURES], ad[AD_FEATURES].reset_index(drop=True)], axis=1)
reg.to_csv(PRIVATE / "regression_dataset.csv", index=False, encoding="utf-8-sig")
reg.drop(columns=["ilan_no"]).to_csv(PUBLIC / "regression_dataset.csv", index=False, encoding="utf-8-sig")

allp = pts.drop(columns=[c for c in RASTER_FEATURES + AD_FEATURES if c in pts]).reset_index(drop=True)
allp = gpd.GeoDataFrame(pd.concat([allp, rs[RASTER_FEATURES], ad[AD_FEATURES].reset_index(drop=True)], axis=1),
                        geometry="geometry", crs=4326)
allp.to_file(PRIVATE / "value_points.gpkg", layer="value_points", driver="GPKG")
allp.to_file(PRIVATE / "value_points.shp", encoding="utf-8")
allp.drop(columns=["ilan_no", "url"]).to_file(PUBLIC / "value_points.gpkg", layer="value_points", driver="GPKG")
print("regression dataset:", reg.shape, "features:", len(RASTER_FEATURES) + len(AD_FEATURES))
