"""Feature engineering: ad-detail encoding and the local feature stack.

All spatial features are stored as one multi-band 30 m GeoTIFF
(``backend/layers/feature_stack.tif``) built from the stored base layers, so the
value of every feature can be computed locally, offline, for any location in the
study area: the web application only reads this raster and the vector layers.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.features import rasterize
from scipy import ndimage
from scipy.signal import fftconvolve

from .config import ADMIN_PATH, LAYERS, STACK_PATH, VECTORS_PATH, cfg

# --------------------------------------------------------------------------- ad details
IMAR_GROUPS = ["Tarla / Arazi", "Bağ & Bahçe", "Villa İmarlı", "Konut İmarlı", "Ticari İmarlı",
               "Sanayi / Depo", "Diğer İmarlı", "Bilinmiyor"]
_IMAR_MAP = {
    "tarla": "Tarla / Arazi", "arazi": "Tarla / Arazi", "çiftlik": "Tarla / Arazi",
    "bağ & bahçe": "Bağ & Bahçe", "bağ-bahçe": "Bağ & Bahçe", "bag & bahce": "Bağ & Bahçe",
    "villa imarlı": "Villa İmarlı", "konut imarlı": "Konut İmarlı", "toplu konut için": "Konut İmarlı",
    "ticari imarlı": "Ticari İmarlı", "konut+ticaret alanı": "Ticari İmarlı", "ticari + konut imarlı": "Ticari İmarlı",
    "sanayi imarlı": "Sanayi / Depo", "depo, antrepo i̇zinli": "Sanayi / Depo", "depo, antrepo izinli": "Sanayi / Depo",
    "i̇marlı (tür belirtilmemiş)": "Diğer İmarlı", "imarlı (tür belirtilmemiş)": "Diğer İmarlı",
    "muhtelif arsa": "Diğer İmarlı", "özel kullanım": "Diğer İmarlı",
}
AD_FEATURES = ["emsal", "emsal_missing", "gabari", "gabari_missing", "log_area_m2", "hisseli", "sahibinden"] + \
    [f"imar_{i}" for i in range(len(IMAR_GROUPS))]


def imar_group(v) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip() == "":
        return "Bilinmiyor"
    s = str(v).strip()
    if s in IMAR_GROUPS:
        return s
    low = s.lower()
    if low in _IMAR_MAP:
        return _IMAR_MAP[low]
    for k, g in (("villa", "Villa İmarlı"), ("konut", "Konut İmarlı"), ("ticar", "Ticari İmarlı"),
                 ("sanayi", "Sanayi / Depo"), ("depo", "Sanayi / Depo"), ("tarla", "Tarla / Arazi"),
                 ("arazi", "Tarla / Arazi"), ("bağ", "Bağ & Bahçe"), ("bahçe", "Bağ & Bahçe"), ("imar", "Diğer İmarlı")):
        if k in low:
            return g
    return "Diğer İmarlı"


def imar_groups(df: pd.DataFrame) -> pd.Series:
    """imar_group column if present, otherwise (or where empty) derived from imar_durumu."""
    raw = df["imar_durumu"] if "imar_durumu" in df else pd.Series(np.nan, index=df.index)
    if "imar_group" in df:
        raw = df["imar_group"].where(df["imar_group"].notna(), raw)
    return raw.map(imar_group)


def parse_emsal(v) -> float:
    """'0.5' → 0.5 ; '%25 / 50' (TAKS / KAKS) → 0.50 ; '%50' → 0.50."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", ".").strip()
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s)]
    if not nums:
        return np.nan
    val = nums[-1]
    return val / 100 if ("%" in s or val > 5) else val


def parse_gabari(v) -> float:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).lower()
    if "serbest" in s:
        return 15.5          # "Serbest" (free) = treated as the highest category in the data
    nums = re.findall(r"\d+(?:[.,]\d+)?", s)
    return float(nums[0].replace(",", ".")) if nums else np.nan


def ad_features(df: pd.DataFrame, medians: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """Encode ad details. Expects columns imar_durumu, area_m2, emsal, gabari, tapu_durumu, kimden."""
    out = pd.DataFrame(index=df.index)
    grp = imar_groups(df)
    emsal = df["emsal"].map(parse_emsal) if "emsal" in df else pd.Series(np.nan, index=df.index)
    gabari = df["gabari"].map(parse_gabari) if "gabari" in df else pd.Series(np.nan, index=df.index)
    if medians is None:
        tmp = pd.DataFrame({"g": grp, "e": emsal, "h": gabari})
        medians = {"emsal": tmp.groupby("g")["e"].median().dropna().to_dict(),
                   "gabari": tmp.groupby("g")["h"].median().dropna().to_dict(),
                   "emsal_all": float(np.nanmedian(emsal)) if emsal.notna().any() else 0.3,
                   "gabari_all": float(np.nanmedian(gabari)) if gabari.notna().any() else 6.5}
    out["emsal_missing"] = emsal.isna().astype(int)
    out["emsal"] = emsal.fillna(grp.map(medians["emsal"])).fillna(medians["emsal_all"])
    out["gabari_missing"] = gabari.isna().astype(int)
    out["gabari"] = gabari.fillna(grp.map(medians["gabari"])).fillna(medians["gabari_all"])
    out["log_area_m2"] = np.log(pd.to_numeric(df["area_m2"], errors="coerce").clip(lower=1))
    tapu = df.get("tapu_durumu", pd.Series("", index=df.index)).fillna("").astype(str).str.lower()
    out["hisseli"] = tapu.str.contains("hisse").astype(int)
    kimden = df.get("kimden", pd.Series("", index=df.index)).fillna("").astype(str).str.lower()
    out["sahibinden"] = kimden.str.contains("sahib").astype(int)
    for i, g in enumerate(IMAR_GROUPS):
        out[f"imar_{i}"] = (grp == g).astype(int)
    return out[AD_FEATURES], medians


# --------------------------------------------------------------------------- spatial stack
POI_LAYERS = {   # vector layer → distance feature
    "poi_school": "dist_school_m", "poi_hospital": "dist_hospital_m", "poi_park": "dist_park_m",
    "poi_transit": "dist_transit_m", "poi_university": "dist_university_m",
}
SCENARIO_TYPES = {  # user facing → (vector layer, feature)
    "Metro / raylı sistem istasyonu": ("poi_transit", "dist_transit_m"),
    "Park / yeşil alan": ("poi_park", "dist_park_m"),
    "Okul": ("poi_school", "dist_school_m"),
    "Hastane": ("poi_hospital", "dist_hospital_m"),
    "Üniversite": ("poi_university", "dist_university_m"),
}
RASTER_FEATURES = [
    "ndvi_100m", "ndbi_100m", "mndwi_100m", "ndbi_change_2019_2026", "elevation_m", "slope_deg",
    "builtup_share_500m", "tree_share_500m", "cropland_share_500m",
    "dist_centre_m", "dist_motorway_m", "dist_main_road_m", "dist_any_road_m", "road_density_1km",
    "dist_transit_m", "dist_school_m", "dist_hospital_m", "dist_park_m", "dist_university_m",
    "dist_coast_m", "dist_river_m",
]
ALL_FEATURES = RASTER_FEATURES + AD_FEATURES
PAD = 330          # pixels of padding (~10 km) so facilities outside the grid still count


def _disk(r_px: float) -> np.ndarray:
    r = int(np.ceil(r_px))
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    k = (x * x + y * y <= r_px * r_px).astype("float32")
    return k / k.sum()


def focal_mean(a: np.ndarray, radius_m: float, res: float) -> np.ndarray:
    """NaN-aware circular moving-window mean."""
    k = _disk(radius_m / res)
    valid = (~np.isnan(a)).astype("float32")
    num = fftconvolve(np.nan_to_num(a).astype("float32"), k, mode="same")
    den = fftconvolve(valid, k, mode="same")
    with np.errstate(invalid="ignore", divide="ignore"):
        out = num / den
    out[den < 1e-3] = np.nan
    return out.astype("float32")


def distance_to(mask: np.ndarray, res: float) -> np.ndarray:
    """Euclidean distance (m) from every pixel to the nearest True pixel of a padded mask."""
    if not mask.any():
        return np.full((mask.shape[0] - 2 * PAD, mask.shape[1] - 2 * PAD), 50000, "float32")
    d = ndimage.distance_transform_edt(~mask) * res
    return d[PAD:-PAD, PAD:-PAD].astype("float32")


@dataclass
class Grid:
    transform: rasterio.Affine
    width: int
    height: int
    crs: str
    res: float = 30.0

    @property
    def shape(self):
        return (self.height, self.width)

    def padded_transform(self):
        return self.transform * rasterio.Affine.translation(-PAD, -PAD)

    def xy(self):
        cols = np.arange(self.width) + 0.5
        rows = np.arange(self.height) + 0.5
        x = self.transform.c + cols * self.transform.a
        y = self.transform.f + rows * self.transform.e
        return np.meshgrid(x, y)

    @classmethod
    def load(cls, path=LAYERS / "grid.json"):
        g = json.loads(path.read_text(encoding="utf-8"))
        return cls(rasterio.Affine(*g["transform"]), g["width"], g["height"], g["crs"], g["res"])

    def save(self, path=LAYERS / "grid.json"):
        path.write_text(json.dumps({"transform": list(self.transform)[:6], "width": self.width,
                                    "height": self.height, "crs": self.crs, "res": self.res}), encoding="utf-8")


def rasterize_padded(grid: Grid, geoms, all_touched=True) -> np.ndarray:
    shp = (grid.height + 2 * PAD, grid.width + 2 * PAD)
    geoms = [g for g in geoms if g is not None and not g.is_empty]
    if not geoms:
        return np.zeros(shp, bool)
    return rasterize(((g, 1) for g in geoms), out_shape=shp, transform=grid.padded_transform(),
                     fill=0, all_touched=all_touched, dtype="uint8").astype(bool)


def read_vectors(layer: str) -> gpd.GeoDataFrame:
    return gpd.read_file(VECTORS_PATH, layer=layer)


def poi_distance(grid: Grid, gdf: gpd.GeoDataFrame) -> np.ndarray:
    gdf = gdf.to_crs(grid.crs)
    return distance_to(rasterize_padded(grid, gdf.geometry.values), grid.res)


def build_feature_stack(grid: Grid | None = None, save: bool = True) -> tuple[np.ndarray, Grid]:
    """Build every raster feature from the stored base layers."""
    grid = grid or Grid.load()
    res, c = grid.res, cfg()
    bands: dict[str, np.ndarray] = {}

    with rasterio.open(LAYERS / "s2_indices_2026.tif") as s:
        ndvi, ndbi, mndwi = s.read(1), s.read(2), s.read(3)
    with rasterio.open(LAYERS / "s2_ndbi_2019.tif") as s:
        ndbi19 = s.read(1)
    bands["ndvi_100m"] = focal_mean(ndvi, 100, res)
    bands["ndbi_100m"] = focal_mean(ndbi, 100, res)
    bands["mndwi_100m"] = focal_mean(mndwi, 100, res)
    bands["ndbi_change_2019_2026"] = focal_mean(ndbi - ndbi19, 100, res)

    with rasterio.open(LAYERS / "dem_copernicus_30m.tif") as s:
        dem = s.read(1)
    bands["elevation_m"] = dem
    gy, gx = np.gradient(np.where(np.isnan(dem), np.nanmean(dem), dem), res)
    bands["slope_deg"] = np.degrees(np.arctan(np.hypot(gx, gy))).astype("float32")

    with rasterio.open(LAYERS / "worldcover_shares_30m.tif") as s:
        names = list(s.descriptions)
        wc = {n: s.read(i + 1) for i, n in enumerate(names)}
    bands["builtup_share_500m"] = focal_mean(wc["built"], 500, res)
    bands["tree_share_500m"] = focal_mean(wc["tree"], 500, res)
    bands["cropland_share_500m"] = focal_mean(wc["crop"], 500, res)

    X, Y = grid.xy()
    cc = c["study_area"]["city_centre"]
    cx, cy = Transformer.from_crs(4326, grid.crs, always_xy=True).transform(cc["lon"], cc["lat"])
    bands["dist_centre_m"] = np.hypot(X - cx, Y - cy).astype("float32")

    roads = read_vectors("roads").to_crs(grid.crs)
    motor = roads[roads["class"].isin(["motorway", "trunk"])]
    main = roads[roads["class"].isin(["motorway", "trunk", "primary", "secondary"])]
    bands["dist_motorway_m"] = distance_to(rasterize_padded(grid, motor.geometry.values), res)
    bands["dist_main_road_m"] = distance_to(rasterize_padded(grid, main.geometry.values), res)
    allr = rasterize_padded(grid, roads.geometry.values)
    bands["dist_any_road_m"] = distance_to(allr, res)
    # road density: road pixels × pixel size ≈ length (km) per km² in a 1 km radius
    dens = focal_mean(allr[PAD:-PAD, PAD:-PAD].astype("float32"), 1000, res)
    bands["road_density_1km"] = (dens * (1000 / res)).astype("float32")

    for layer, feat in POI_LAYERS.items():
        bands[feat] = poi_distance(grid, read_vectors(layer))

    sea = read_vectors("sea").to_crs(grid.crs)
    sea_mask = rasterize_padded(grid, sea.geometry.values, all_touched=False)
    bands["dist_coast_m"] = distance_to(sea_mask, res)
    rivers = read_vectors("rivers").to_crs(grid.crs)
    bands["dist_river_m"] = distance_to(rasterize_padded(grid, rivers.geometry.values), res)

    # round to a meaningful precision (smaller files, identical model behaviour)
    for f in RASTER_FEATURES:
        nd = 0 if (f.startswith("dist_") or f == "elevation_m") else 4
        bands[f] = np.round(bands[f], nd)
    stack = np.stack([bands[f].astype("float32") for f in RASTER_FEATURES])
    if save:
        write_stack(stack, grid)
    return stack, grid


def write_stack(stack: np.ndarray, grid: Grid, path=STACK_PATH):
    with rasterio.open(path, "w", driver="GTiff", width=grid.width, height=grid.height, count=len(RASTER_FEATURES),
                       dtype="float32", crs=grid.crs, transform=grid.transform, nodata=np.nan,
                       compress="deflate", predictor=3, tiled=True, blockxsize=256, blockysize=256) as dst:
        dst.write(stack)
        for i, f in enumerate(RASTER_FEATURES, 1):
            dst.set_band_description(i, f)


@dataclass
class FeatureStack:
    """In-memory feature stack with point sampling and scenario editing."""
    data: np.ndarray
    grid: Grid
    district_mask: np.ndarray | None = None
    names: list = field(default_factory=lambda: list(RASTER_FEATURES))

    @classmethod
    def load(cls, path=STACK_PATH):
        with rasterio.open(path) as s:
            data = s.read().astype("float32")
            grid = Grid(s.transform, s.width, s.height, s.crs.to_string(), s.res[0])
            names = list(s.descriptions)
        mask = None
        if ADMIN_PATH.exists():
            d = gpd.read_file(ADMIN_PATH, layer="district").to_crs(grid.crs)
            mask = rasterize(((g, 1) for g in d.geometry), out_shape=grid.shape, transform=grid.transform,
                             fill=0, dtype="uint8").astype(bool)
        return cls(data, grid, mask, names)

    def copy(self):
        return FeatureStack(self.data.copy(), self.grid, self.district_mask, list(self.names))

    def rowcol(self, x, y):
        inv = ~self.grid.transform
        c, r = inv * (np.asarray(x, float), np.asarray(y, float))
        return np.floor(r).astype(int), np.floor(c).astype(int)

    def inside(self, x, y):
        r, c = self.rowcol(x, y)
        return (r >= 0) & (r < self.grid.height) & (c >= 0) & (c < self.grid.width)

    def sample_xy(self, x, y) -> pd.DataFrame:
        x, y = np.atleast_1d(x), np.atleast_1d(y)
        r, c = self.rowcol(x, y)
        ok = (r >= 0) & (r < self.grid.height) & (c >= 0) & (c < self.grid.width)
        vals = np.full((len(x), len(self.names)), np.nan, "float32")
        vals[ok] = self.data[:, r[ok], c[ok]].T
        return pd.DataFrame(vals, columns=self.names)

    def sample_lonlat(self, lon, lat) -> pd.DataFrame:
        x, y = to_projected(lon, lat, self.grid.crs)
        return self.sample_xy(x, y)

    def band(self, name):
        return self.data[self.names.index(name)]

    def add_point_facility(self, feature: str, x: float, y: float):
        """Scenario: a new facility at (x, y) updates the distance band in place."""
        X, Y = self.grid.xy()
        i = self.names.index(feature)
        self.data[i] = np.minimum(self.data[i], np.hypot(X - x, Y - y)).astype("float32")


def to_projected(lon, lat, crs=None):
    crs = crs or cfg()["study_area"]["crs_projected"]
    t = Transformer.from_crs(4326, crs, always_xy=True)
    return t.transform(np.asarray(lon, float), np.asarray(lat, float))


def to_lonlat(x, y, crs=None):
    crs = crs or cfg()["study_area"]["crs_projected"]
    t = Transformer.from_crs(crs, 4326, always_xy=True)
    return t.transform(np.asarray(x, float), np.asarray(y, float))
