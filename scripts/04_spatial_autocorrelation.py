"""Step 4 – spatial autocorrelation of land value: Global Moran's I and LISA.

Weights: k-nearest neighbours (k = 8), row-standardised, on projected coordinates.
Variable: log(unit_tl_m2). 999 permutations.
Output: outputs/spatial_autocorrelation.json, outputs/figures/lisa_map.png, outputs/figures/moran_scatter.png,
        data/public/lisa_clusters.geojson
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
import pandas as pd  # noqa: E402
from esda.moran import Moran, Moran_Local  # noqa: E402
from libpysal.weights import KNN  # noqa: E402

from valuation.config import ADMIN_PATH, FIGURES, OUTPUTS, PUBLIC, cfg  # noqa: E402

reg = pd.read_csv(PUBLIC / "regression_dataset.csv")
crs = cfg()["study_area"]["crs_projected"]
g = gpd.GeoDataFrame(reg, geometry=gpd.points_from_xy(reg.x, reg.y), crs=crs)
y = np.log(g.unit_tl_m2.values)

w = KNN.from_array(np.c_[g.x, g.y], k=8)
w.transform = "r"
mi = Moran(y, w, permutations=999)
lisa = Moran_Local(y, w, permutations=999, seed=42)
sig = lisa.p_sim < 0.05
labels = {1: "High-High", 2: "Low-High", 3: "Low-Low", 4: "High-Low"}
g["lisa_cluster"] = [labels[q] if s else "Not significant" for q, s in zip(lisa.q, sig)]
g["lisa_I"], g["lisa_p"] = lisa.Is, lisa.p_sim

res = {"variable": "log(unit_tl_m2)", "weights": "KNN k=8, row-standardised", "n": int(len(y)),
       "morans_I": round(float(mi.I), 4), "expected_I": round(float(mi.EI), 4), "z_score": round(float(mi.z_sim), 3),
       "p_value_permutation": float(mi.p_sim), "permutations": 999,
       "lisa_counts": g.lisa_cluster.value_counts().to_dict()}
(OUTPUTS / "spatial_autocorrelation.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
print(json.dumps(res, indent=2))

g.to_crs(4326)[["listing_id", "unit_tl_m2", "lisa_cluster", "lisa_I", "lisa_p", "geometry"]].to_file(
    PUBLIC / "lisa_clusters.geojson", driver="GeoJSON")

colors = {"High-High": "#d7191c", "Low-Low": "#2c7bb6", "High-Low": "#fdae61", "Low-High": "#abd9e9",
          "Not significant": "#d9d9d9"}
district = gpd.read_file(ADMIN_PATH, layer="district").to_crs(crs)
mah = gpd.read_file(ADMIN_PATH, layer="mahalle").to_crs(crs)
fig, ax = plt.subplots(figsize=(10, 8))
mah.boundary.plot(ax=ax, color="#bbbbbb", linewidth=0.4)
district.boundary.plot(ax=ax, color="black", linewidth=1)
for k, c in colors.items():
    s = g[g.lisa_cluster == k]
    if len(s):
        s.plot(ax=ax, color=c, markersize=28, edgecolor="k", linewidth=0.3, label=f"{k} ({len(s)})")
ax.legend(title="LISA (p < 0.05)", loc="upper right")
ax.set_title(f"LISA cluster map – log(TL/m²), Silivri\nGlobal Moran's I = {mi.I:.3f}, p = {mi.p_sim:.3f} (999 perm.)")
ax.set_axis_off()
fig.tight_layout()
fig.savefig(FIGURES / "lisa_map.png", dpi=150)

fig, ax = plt.subplots(figsize=(6, 6))
lag = w.sparse @ ((y - y.mean()) / y.std())
z = (y - y.mean()) / y.std()
ax.scatter(z, lag, s=12, c="#3b6ea8")
b = np.polyfit(z, lag, 1)
xx = np.linspace(z.min(), z.max(), 10)
ax.plot(xx, b[0] * xx + b[1], "r")
ax.axhline(0, c="grey", lw=0.6)
ax.axvline(0, c="grey", lw=0.6)
ax.set_xlabel("standardised log(TL/m²)")
ax.set_ylabel("spatial lag")
ax.set_title(f"Moran scatter plot (I = {mi.I:.3f})")
fig.tight_layout()
fig.savefig(FIGURES / "moran_scatter.png", dpi=150)
