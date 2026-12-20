"""Step 5 – train, tune and compare models with spatial (block) cross-validation; explain with SHAP.

Models : Random Forest, XGBoost, LightGBM (+ Ridge regression as a linear baseline)
Tuning : 5 hyper-parameter sets per model, each scored with spatial CV
CV     : 3 km × 3 km spatial blocks, GroupKFold (5 folds) – no block is in train and test at the same time
Label  : log(unit_tl_m2); metrics reported on TL/m² (R², RMSE, MAE, MAPE)
Output : outputs/model_tuning.csv, outputs/model_comparison.csv/.md, outputs/figures/shap_*.png,
         outputs/figures/cv_blocks.png, outputs/figures/obs_vs_pred.png, models/model_v1.joblib, models/registry.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import shap  # noqa: E402

from valuation.config import FIGURES, MODELS, OUTPUTS, PUBLIC  # noqa: E402
from valuation.features import FeatureStack  # noqa: E402
from valuation.modeling import (BLOCK_SIZE_M, listings_features, make_bundle, pretty, save_bundle,  # noqa: E402
                                spatial_blocks, tune_and_compare)

pts = pd.read_csv(PUBLIC / "value_points_public.csv")
fs = FeatureStack.load()
X, y, medians, df = listings_features(pts, fs)
groups = spatial_blocks(df.x, df.y)
print(f"{len(X)} listings, {X.shape[1]} features, {groups.max() + 1} spatial blocks of {BLOCK_SIZE_M / 1000:.0f} km")

tuning, best = tune_and_compare(X, y, groups)
tuning.to_csv(OUTPUTS / "model_tuning.csv", index=False)

comp = pd.DataFrame([{"Model": k, "Best parameters": json.dumps(v["params"]), **{m: round(val, 3 if "R2" in m else 1)
                      for m, val in v["metrics"].items()}} for k, v in best.items()]).sort_values("RMSE_TL_m2")
comp.to_csv(OUTPUTS / "model_comparison.csv", index=False)
(OUTPUTS / "model_comparison.md").write_text(comp.drop(columns="Best parameters").to_markdown(index=False), encoding="utf-8")
print(comp.drop(columns="Best parameters").to_string(index=False))

ml = comp[comp.Model != "Ridge (baseline)"]
best_name = ml.iloc[0]["Model"]
b = best[best_name]
bundle = make_bundle(best_name, b["params"], X, y, medians, b["metrics"], version=1,
                     note="initial model – 300 listings collected 2026-12-01…03, corrected 2026 spectral indices")
print("best model:", best_name, "→", save_bundle(bundle))

# ---- figures: CV blocks, observed vs predicted, SHAP
fig, ax = plt.subplots(figsize=(8, 6))
ax.scatter(df.x, df.y, c=groups % 20, cmap="tab20", s=14)
ax.set_title(f"Spatial CV blocks ({BLOCK_SIZE_M / 1000:.0f} km), {groups.max() + 1} blocks, 5 folds")
ax.set_aspect("equal")
ax.set_axis_off()
fig.tight_layout()
fig.savefig(FIGURES / "cv_blocks.png", dpi=130)

fig, ax = plt.subplots(figsize=(6, 6))
obs, pred = np.exp(y), np.exp(b["oof"])
ax.scatter(obs, pred, s=12, alpha=0.7)
lim = [0, max(obs.max(), pred.max()) * 1.05]
ax.plot(lim, lim, "r--")
ax.set_xlim(lim)
ax.set_ylim(lim)
ax.set_xlabel("observed TL/m²")
ax.set_ylabel("predicted TL/m² (spatial CV, out-of-fold)")
ax.set_title(f"{best_name}: R² = {b['metrics']['R2']:.2f}, RMSE = {b['metrics']['RMSE_TL_m2']:.0f} TL/m²")
fig.tight_layout()
fig.savefig(FIGURES / "obs_vs_pred.png", dpi=130)

expl = shap.TreeExplainer(bundle["model"])
sv = expl.shap_values(X)
Xp = X.rename(columns=pretty)
plt.figure()
shap.summary_plot(sv, Xp, show=False, max_display=20)
plt.title(f"SHAP – {best_name} (impact on log TL/m²)")
plt.tight_layout()
plt.savefig(FIGURES / "shap_beeswarm.png", dpi=130, bbox_inches="tight")
plt.close("all")
plt.figure()
shap.summary_plot(sv, Xp, plot_type="bar", show=False, max_display=20)
plt.tight_layout()
plt.savefig(FIGURES / "shap_importance.png", dpi=130, bbox_inches="tight")
plt.close("all")
imp = pd.Series(np.abs(sv).mean(0), index=Xp.columns).sort_values(ascending=False)
imp.round(4).to_csv(OUTPUTS / "shap_importance.csv", header=["mean_abs_shap"])
print(imp.head(10).round(3).to_string())

# feature importance of the other models as well
rows = []
for name in ("RandomForest", "XGBoost", "LightGBM"):
    from valuation.modeling import make_model
    m = make_model(name, best[name]["params"]).fit(X, y)
    rows.append(pd.Series(m.feature_importances_ / m.feature_importances_.sum(), index=Xp.columns, name=name))
pd.concat(rows, axis=1).round(4).to_csv(OUTPUTS / "feature_importance_models.csv")
