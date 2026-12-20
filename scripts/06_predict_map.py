"""Step 6 – land value map (TL/m²) on the 30 m grid + price index (median = 100) + mahalle index.

The best model (active version in models/registry.json) predicts the unit value of a reference parcel
(config.yaml → valuation.reference_parcel, default: 500 m² Konut İmarlı, emsal 0.50, müstakil tapu) in every
30 m cell of the district. Each listing is also valued and labelled underpriced / fair / overpriced (±15 %).
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import geopandas as gpd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import colors as mcolors  # noqa: E402

from valuation.config import ADMIN_PATH, FIGURES, GRID_PRED_PATH, INDEX_PATH, MAPS, OUTPUTS, PUBLIC, cfg  # noqa: E402
from valuation.features import FeatureStack  # noqa: E402
from valuation.mapping import (INDEX_BINS, INDEX_COLORS, fair_label, mahalle_stats, predict_surface,  # noqa: E402
                               save_tif, to_index)
from valuation.modeling import listings_features, load_bundle, predict_tl  # noqa: E402

bundle = load_bundle()
fs = FeatureStack.load()
t = time.time()
surf = predict_surface(bundle, fs)
idx, med = to_index(surf)
print(f"predicted {np.isfinite(surf).sum():,} cells in {time.time() - t:.0f} s; median {med:,.0f} TL/m²")
save_tif(GRID_PRED_PATH, surf, fs, description="predicted TL/m2 (reference parcel)")
save_tif(INDEX_PATH, idx, fs, description="price index, district median = 100")
mah = mahalle_stats(surf, fs, median=med)
mah.to_file(MAPS / "mahalle_price_index.geojson", driver="GeoJSON")
mah.drop(columns="geometry").sort_values("price_index", ascending=False).round(1).to_csv(
    OUTPUTS / "mahalle_price_index.csv", index=False, encoding="utf-8-sig")
(MAPS / "map_meta.json").write_text(json.dumps({"model_version": bundle["version"], "model": bundle["model_name"],
                                                "median_tl_m2": med, "reference_parcel": cfg()["valuation"]["reference_parcel"],
                                                "grid_res_m": fs.grid.res}, indent=2, ensure_ascii=False), encoding="utf-8")

# ---- listing valuation (fair price check for every collected listing; out-of-sample is in model_comparison)
pts = pd.read_csv(PUBLIC / "value_points_public.csv")
X, _, _, df = listings_features(pts, fs, bundle["medians"])
pts["predicted_tl_m2"] = predict_tl(bundle, X).round(0)
pts["label"], r = fair_label(pts.unit_tl_m2, pts.predicted_tl_m2)
pts["ask_vs_pred_%"] = (r * 100).round(1)
pts.to_csv(OUTPUTS / "listing_valuation.csv", index=False, encoding="utf-8-sig")

# ---- static figures
district = gpd.read_file(ADMIN_PATH, layer="district").to_crs(fs.grid.crs)
ext = [fs.grid.transform.c, fs.grid.transform.c + fs.grid.width * fs.grid.res,
       fs.grid.transform.f - fs.grid.height * fs.grid.res, fs.grid.transform.f]
fig, ax = plt.subplots(figsize=(11, 9))
im = ax.imshow(surf, extent=ext, cmap="turbo", vmin=np.nanpercentile(surf, 2), vmax=np.nanpercentile(surf, 98))
district.boundary.plot(ax=ax, color="k", lw=0.8)
plt.colorbar(im, ax=ax, shrink=0.7, label="predicted TL/m²")
ax.set_title(f"Predicted land value (TL/m²), 30 m grid – {bundle['model_name']} v{bundle['version']}\n"
             "reference parcel: 500 m² Konut İmarlı, emsal 0.50")
ax.set_axis_off()
fig.tight_layout()
fig.savefig(FIGURES / "land_value_map.png", dpi=150)

fig, ax = plt.subplots(figsize=(11, 9))
cmap = mcolors.ListedColormap(INDEX_COLORS)
im = ax.imshow(idx, extent=ext, cmap=cmap, norm=mcolors.BoundaryNorm(INDEX_BINS[:-1] + [400], cmap.N))
district.boundary.plot(ax=ax, color="k", lw=0.8)
plt.colorbar(im, ax=ax, shrink=0.7, label="price index (median = 100)")
ax.set_title(f"Land price index – Silivri (district median {med:,.0f} TL/m² = 100)")
ax.set_axis_off()
fig.tight_layout()
fig.savefig(FIGURES / "price_index_map.png", dpi=150)
print(pts.label.value_counts().to_string())
