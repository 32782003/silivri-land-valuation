"""Study-area figure: Sentinel-2 true-colour image of Silivri with the image date, district boundary and listings.

The same image can be produced in Google Earth Engine with gee/01_sentinel2_rgb_silivri.js (required by the brief);
this script reproduces it offline from the stored Sentinel-2 L2A COG (s2_rgb_2026.tif).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import geopandas as gpd  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import rasterio  # noqa: E402

from valuation.config import ADMIN_PATH, FIGURES, LAYERS, PUBLIC  # noqa: E402

src = json.loads((LAYERS / "sources.json").read_text(encoding="utf-8"))
date = src["sentinel2_2026"]["date"]
with rasterio.open(LAYERS / "s2_rgb_2026.tif") as s:
    rgb = np.dstack([s.read(i) for i in (1, 2, 3)]).astype("float32")
    b = s.bounds
    crs = s.crs
lo, hi = np.percentile(rgb[rgb > 0], [1, 99])
rgb = np.clip((rgb - lo) / (hi - lo), 0, 1) ** 0.9
district = gpd.read_file(ADMIN_PATH, layer="district").to_crs(crs)
pts = gpd.read_file(PUBLIC / "value_points_public.geojson").to_crs(crs)

fig, ax = plt.subplots(figsize=(11, 10))
ax.imshow(rgb, extent=[b.left, b.right, b.bottom, b.top])
district.boundary.plot(ax=ax, color="yellow", linewidth=1.5)
pts.plot(ax=ax, color="red", markersize=8, edgecolor="white", linewidth=0.3, label=f"Satılık arsa ilanları (n={len(pts)})")
ax.text(0.01, 0.01, f"Sentinel-2 L2A true colour (B4/B3/B2)\nImage date: {date}\n"
        f"Tiles: 35TPF + 35TNF, cloud cover < 0.01 %", transform=ax.transAxes, fontsize=10, color="white",
        va="bottom", bbox=dict(facecolor="black", alpha=0.6))
ax.set_title(f"Study area: Silivri district (İstanbul) – Sentinel-2 RGB, {date}")
ax.legend(loc="upper right")
ax.set_axis_off()
fig.tight_layout()
fig.savefig(FIGURES / "study_area_s2.png", dpi=150)
print("saved", FIGURES / "study_area_s2.png")
