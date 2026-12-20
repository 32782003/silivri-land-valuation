"""Land value surface, price index, colour rendering and zonal statistics."""
from __future__ import annotations

import io

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import rasterio  # noqa: E402
from matplotlib import colors as mcolors  # noqa: E402
from PIL import Image  # noqa: E402
from rasterio.features import rasterize  # noqa: E402
from rasterio.warp import Resampling, calculate_default_transform, reproject  # noqa: E402

from .config import ADMIN_PATH, cfg  # noqa: E402
from .features import AD_FEATURES, IMAR_GROUPS, RASTER_FEATURES, ad_features  # noqa: E402
from .modeling import predict_tl  # noqa: E402

VALUE_CMAP = "turbo"
INDEX_BINS = [0, 50, 75, 90, 110, 125, 150, 200, 10_000]
INDEX_COLORS = ["#2c7bb6", "#64a5cd", "#abd9e9", "#ffffbf", "#fee090", "#fdae61", "#f46d43", "#a50026"]
INDEX_LABELS = ["< 50", "50–75", "75–90", "90–110", "110–125", "125–150", "150–200", "> 200"]


def reference_frame(ref: dict | None = None) -> dict:
    ref = dict(cfg()["valuation"]["reference_parcel"], **(ref or {}))
    return ref


def ad_vector(ref: dict, medians: dict) -> pd.Series:
    one = pd.DataFrame([{"imar_group": ref["imar_group"], "imar_durumu": ref["imar_group"],
                         "area_m2": ref["area_m2"], "emsal": ref.get("emsal"), "gabari": ref.get("gabari"),
                         "tapu_durumu": "Hisseli Tapu" if ref.get("hisseli") else "Müstakil Tapulu",
                         "kimden": "Sahibinden" if ref.get("sahibinden") else "Emlak Ofisinden"}])
    ad, _ = ad_features(one, medians)
    return ad.iloc[0]


def predict_surface(bundle, fs, ref: dict | None = None, step: int = 1, mask: np.ndarray | None = None,
                    chunk: int = 200_000) -> np.ndarray:
    """Predict TL/m² for every (step-th) cell inside the district for a reference parcel profile."""
    ref = reference_frame(ref)
    data = fs.data[:, ::step, ::step]
    m = (fs.district_mask if mask is None else mask)[::step, ::step]
    m = m & ~np.isnan(data).any(axis=0)
    out = np.full(m.shape, np.nan, "float32")
    rows = data[:, m].T
    adv = ad_vector(ref, bundle["medians"])
    preds = []
    for i in range(0, len(rows), chunk):
        X = pd.DataFrame(rows[i:i + chunk], columns=RASTER_FEATURES)
        for c in AD_FEATURES:
            X[c] = adv[c]
        preds.append(predict_tl(bundle, X))
    out[m] = np.concatenate(preds) if preds else []
    return out


def to_index(surface: np.ndarray, median: float | None = None) -> tuple[np.ndarray, float]:
    med = float(np.nanmedian(surface)) if median is None else median
    return surface / med * 100, med


def save_tif(path, arr, fs, step=1, description=""):
    t = fs.grid.transform * rasterio.Affine.scale(step)
    with rasterio.open(path, "w", driver="GTiff", width=arr.shape[1], height=arr.shape[0], count=1,
                       dtype="float32", crs=fs.grid.crs, transform=t, nodata=np.nan, compress="deflate") as d:
        d.write(arr.astype("float32"), 1)
        d.set_band_description(1, description)


def tif_bytes(arr, fs, step=1, description="") -> bytes:
    buf = io.BytesIO()
    from rasterio.io import MemoryFile
    t = fs.grid.transform * rasterio.Affine.scale(step)
    with MemoryFile() as mf:
        with mf.open(driver="GTiff", width=arr.shape[1], height=arr.shape[0], count=1, dtype="float32",
                     crs=fs.grid.crs, transform=t, nodata=np.nan, compress="deflate") as d:
            d.write(arr.astype("float32"), 1)
            d.set_band_description(1, description)
        buf.write(mf.read())
    return buf.getvalue()


def to_web_mercator(arr, fs, step=1):
    """Reproject a grid array to EPSG:3857 so it can be draped on a Leaflet map. Returns arr, latlon bounds."""
    src_t = fs.grid.transform * rasterio.Affine.scale(step)
    h, w = arr.shape
    left, top = src_t.c, src_t.f
    right, bottom = left + w * src_t.a, top + h * src_t.e
    dst_t, dw, dh = calculate_default_transform(fs.grid.crs, "EPSG:3857", w, h, left, bottom, right, top)
    dst = np.full((dh, dw), np.nan, "float32")
    reproject(arr.astype("float32"), dst, src_transform=src_t, src_crs=fs.grid.crs, dst_transform=dst_t,
              dst_crs="EPSG:3857", resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
    from pyproj import Transformer
    tr = Transformer.from_crs(3857, 4326, always_xy=True)
    lon0, lat0 = tr.transform(dst_t.c, dst_t.f + dh * dst_t.e)
    lon1, lat1 = tr.transform(dst_t.c + dw * dst_t.a, dst_t.f)
    return dst, [[lat0, lon0], [lat1, lon1]]


def colorize(arr, kind="value", vmin=None, vmax=None, alpha=0.75) -> np.ndarray:
    """RGBA uint8 image for an array (kind 'value' → continuous, 'index' → classes, 'diff' → diverging)."""
    valid = ~np.isnan(arr)
    if kind == "index":
        cmap = mcolors.ListedColormap(INDEX_COLORS)
        norm = mcolors.BoundaryNorm(INDEX_BINS, cmap.N)
    elif kind == "diff":
        lim = vmax or max(1e-6, float(np.nanpercentile(np.abs(arr), 99)))
        cmap, norm = plt.get_cmap("RdBu_r"), mcolors.TwoSlopeNorm(0, -lim, lim)
    else:
        vmin = float(np.nanpercentile(arr, 2)) if vmin is None else vmin
        vmax = float(np.nanpercentile(arr, 98)) if vmax is None else vmax
        cmap, norm = plt.get_cmap(VALUE_CMAP), mcolors.Normalize(vmin, vmax)
    rgba = (cmap(norm(np.where(valid, arr, 0))) * 255).astype("uint8")
    rgba[..., 3] = np.where(valid, int(alpha * 255), 0)
    return rgba


def png_bytes(rgba) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(rgba).save(buf, format="PNG")
    return buf.getvalue()


def legend_png(kind="value", vmin=0, vmax=1, title="") -> bytes:
    fig, ax = plt.subplots(figsize=(4.2, 0.75))
    if kind == "index":
        cmap = mcolors.ListedColormap(INDEX_COLORS)
        norm = mcolors.BoundaryNorm(range(len(INDEX_COLORS) + 1), cmap.N)
        cb = fig.colorbar(plt.cm.ScalarMappable(norm, cmap), cax=ax, orientation="horizontal")
        cb.set_ticks(np.arange(len(INDEX_LABELS)) + 0.5)
        cb.set_ticklabels(INDEX_LABELS, fontsize=7)
    elif kind == "diff":
        cb = fig.colorbar(plt.cm.ScalarMappable(mcolors.TwoSlopeNorm(0, -vmax, vmax), plt.get_cmap("RdBu_r")),
                          cax=ax, orientation="horizontal")
    else:
        cb = fig.colorbar(plt.cm.ScalarMappable(mcolors.Normalize(vmin, vmax), plt.get_cmap(VALUE_CMAP)),
                          cax=ax, orientation="horizontal")
    cb.ax.tick_params(labelsize=7)
    ax.set_title(title, fontsize=8)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()


def mahalle_stats(surface, fs, step=1, median=None) -> gpd.GeoDataFrame:
    mah = gpd.read_file(ADMIN_PATH, layer="mahalle").to_crs(fs.grid.crs)
    t = fs.grid.transform * rasterio.Affine.scale(step)
    ids = rasterize(((g, i + 1) for i, g in enumerate(mah.geometry)), out_shape=surface.shape, transform=t,
                    fill=0, dtype="int32")
    med = float(np.nanmedian(surface)) if median is None else median
    rows = []
    for i in range(len(mah)):
        v = surface[(ids == i + 1) & ~np.isnan(surface)]
        rows.append({"median_tl_m2": float(np.median(v)) if len(v) else np.nan,
                     "mean_tl_m2": float(v.mean()) if len(v) else np.nan, "n_cells": int(len(v))})
    out = pd.concat([mah.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    out["price_index"] = out.median_tl_m2 / med * 100
    return out.to_crs(4326)


def fair_label(asking_tl_m2, predicted_tl_m2, band=None):
    band = cfg()["valuation"]["fair_band"] if band is None else band
    r = np.asarray(asking_tl_m2) / np.asarray(predicted_tl_m2) - 1
    lab = np.where(r < -band, "Ucuz (underpriced)", np.where(r > band, "Pahalı (overpriced)", "Makul (fair)"))
    return lab, r


def value_class(v, edges):
    return pd.cut(v, edges, labels=["Çok düşük", "Düşük", "Orta", "Yüksek", "Çok yüksek"], include_lowest=True)


__all__ = ["IMAR_GROUPS", "predict_surface", "to_index", "save_tif", "colorize", "png_bytes", "legend_png",
           "mahalle_stats", "fair_label", "to_web_mercator", "tif_bytes", "value_class"]
