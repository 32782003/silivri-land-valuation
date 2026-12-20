"""Download helpers for the open data sources used to build the backend layers.

Only used OFFLINE by ``scripts/01_download_layers.py``. The web application never
calls these functions: it reads the stored layers in ``backend/layers``.

Sources (all open, no API key):
* Overture Maps Foundation (OpenStreetMap-derived roads, POIs, water, land use,
  administrative areas) – GeoParquet on AWS S3, ODbL / CDLA.
* Sentinel-2 L2A Cloud-Optimised GeoTIFFs (Element84 / AWS Open Data) – ESA Copernicus.
* Copernicus DEM GLO-30 (AWS Open Data) – ESA / Airbus.
* ESA WorldCover 10 m 2021 v200 (AWS Open Data) – ESA.
"""
from __future__ import annotations

import json
import urllib.request

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.fs as pfs
import rasterio
from rasterio.warp import Resampling, reproject
from shapely import from_wkb

S2_BASE = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs"
DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM/"
           "Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM.tif")
WC_URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N{lat:02d}E{lon:03d}_Map.tif"


# --------------------------------------------------------------------------- Overture
def overture(release: str, theme: str, typ: str, bbox, columns, extra_filter=None) -> gpd.GeoDataFrame:
    """Read Overture features intersecting bbox=(xmin, ymin, xmax, ymax) in EPSG:4326."""
    fs = pfs.S3FileSystem(anonymous=True, region="us-west-2")
    path = f"overturemaps-us-west-2/release/{release}/theme={theme}/type={typ}/"
    dset = ds.dataset(path, filesystem=fs, format="parquet")
    xmin, ymin, xmax, ymax = bbox
    flt = ((pc.field("bbox", "xmin") < xmax) & (pc.field("bbox", "xmax") > xmin)
           & (pc.field("bbox", "ymin") < ymax) & (pc.field("bbox", "ymax") > ymin))
    if extra_filter is not None:
        flt = flt & extra_filter
    tab = dset.to_table(filter=flt, columns=list(dict.fromkeys(columns + ["geometry"])))
    df = tab.to_pandas()
    geom = from_wkb(df.pop("geometry").values)
    if "names" in df:
        df["name"] = df.pop("names").apply(lambda n: n.get("primary") if isinstance(n, dict) else None)
    return gpd.GeoDataFrame(df, geometry=geom, crs="EPSG:4326")


# --------------------------------------------------------------------------- rasters
def warp_to_grid(src_url: str, dst_transform, dst_shape, dst_crs, resampling=Resampling.bilinear,
                 band: int = 1, src_nodata=None, dtype="float32") -> np.ndarray:
    """Read (a window of) a remote COG and reproject it onto the project grid."""
    out = np.full(dst_shape, np.nan, dtype=dtype)
    env = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
               GDAL_HTTP_MULTIRANGE="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES")
    with rasterio.Env(**env), rasterio.open(src_url) as src:
        reproject(
            source=rasterio.band(src, band),
            destination=out,
            src_nodata=src.nodata if src_nodata is None else src_nodata,
            dst_transform=dst_transform, dst_crs=dst_crs, dst_nodata=np.nan,
            resampling=resampling,
        )
    return out


def s2_scene_meta(scene: str) -> dict:
    name = scene.split("/")[-1]
    with urllib.request.urlopen(f"{S2_BASE}/{scene}/{name}.json", timeout=60) as r:
        return json.load(r)


def s2_band(scene: str, band: str, dst_transform, dst_shape, dst_crs, meta: dict | None = None,
            resampling=Resampling.average) -> np.ndarray:
    """Surface reflectance (0-1) of one Sentinel-2 L2A band on the project grid."""
    arr = warp_to_grid(f"{S2_BASE}/{scene}/{band}.tif", dst_transform, dst_shape, dst_crs,
                       resampling=resampling, src_nodata=0)
    if band in ("SCL", "TCI"):
        return arr
    scale, offset = 1e-4, 0.0
    if meta is not None:
        key = {"B02": "blue", "B03": "green", "B04": "red", "B08": "nir", "B11": "swir16", "B12": "swir22"}[band]
        rb = meta["assets"][key].get("raster:bands", [{}])[0]
        scale, offset = rb.get("scale", 1e-4), rb.get("offset", 0.0)
        if meta["properties"].get("earthsearch:boa_offset_applied"):
            offset = 0.0                                       # the stored values already include the offset
    return arr * scale + offset


def mosaic_first(arrays) -> np.ndarray:
    out = arrays[0].copy()
    for a in arrays[1:]:
        m = np.isnan(out) & ~np.isnan(a)
        out[m] = a[m]
    return out


def tiles_1deg(lon_min, lat_min, lon_max, lat_max):
    return [(la, lo) for la in range(int(np.floor(lat_min)), int(np.floor(lat_max)) + 1)
            for lo in range(int(np.floor(lon_min)), int(np.floor(lon_max)) + 1)]


def tiles_3deg(lon_min, lat_min, lon_max, lat_max):
    f = lambda v: int(np.floor(v / 3) * 3)  # noqa: E731
    return sorted({(f(la), f(lo)) for la in (lat_min, lat_max) for lo in (lon_min, lon_max)})


def to_frame(gdf: gpd.GeoDataFrame, keep) -> gpd.GeoDataFrame:
    cols = [c for c in keep if c in gdf.columns]
    out = gdf[cols + ["geometry"]].copy()
    for c in cols:
        if out[c].dtype == object:
            out[c] = out[c].astype(str).where(out[c].notna(), None)
    return out


__all__ = ["overture", "warp_to_grid", "s2_scene_meta", "s2_band", "mosaic_first", "tiles_1deg",
           "tiles_3deg", "to_frame", "DEM_URL", "WC_URL", "pd"]
