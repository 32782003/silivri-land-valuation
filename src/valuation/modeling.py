"""Model training, spatial block cross-validation, model registry and prediction."""
from __future__ import annotations

import json
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import RidgeCV
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from .config import MODELS
from .features import ALL_FEATURES, IMAR_GROUPS, ad_features

REGISTRY = MODELS / "registry.json"
BLOCK_SIZE_M = 3000
N_FOLDS = 5
SEED = 42

# hyper-parameter sets – every model is trained again with each set and scored with spatial CV
PARAM_GRID = {
    "RandomForest": [
        dict(n_estimators=300, max_depth=None, min_samples_leaf=1, max_features=1.0),
        dict(n_estimators=500, max_depth=None, min_samples_leaf=2, max_features=0.5),
        dict(n_estimators=500, max_depth=12, min_samples_leaf=3, max_features=0.33),
        dict(n_estimators=800, max_depth=None, min_samples_leaf=1, max_features=0.33),
        dict(n_estimators=500, max_depth=8, min_samples_leaf=5, max_features=0.5),
    ],
    "XGBoost": [
        dict(n_estimators=300, learning_rate=0.1, max_depth=6, subsample=1.0, colsample_bytree=1.0, min_child_weight=1),
        dict(n_estimators=600, learning_rate=0.03, max_depth=4, subsample=0.8, colsample_bytree=0.7, min_child_weight=3),
        dict(n_estimators=1000, learning_rate=0.02, max_depth=3, subsample=0.8, colsample_bytree=0.6, min_child_weight=5),
        dict(n_estimators=400, learning_rate=0.05, max_depth=5, subsample=0.7, colsample_bytree=0.5, min_child_weight=2),
        dict(n_estimators=800, learning_rate=0.03, max_depth=2, subsample=0.9, colsample_bytree=0.8, min_child_weight=3),
    ],
    "LightGBM": [
        dict(n_estimators=300, learning_rate=0.1, num_leaves=31, min_child_samples=20, subsample=1.0, colsample_bytree=1.0),
        dict(n_estimators=600, learning_rate=0.03, num_leaves=15, min_child_samples=10, subsample=0.8, subsample_freq=1, colsample_bytree=0.7),
        dict(n_estimators=1000, learning_rate=0.02, num_leaves=7, min_child_samples=8, subsample=0.8, subsample_freq=1, colsample_bytree=0.6),
        dict(n_estimators=500, learning_rate=0.05, num_leaves=10, min_child_samples=15, reg_lambda=1.0, colsample_bytree=0.5),
        dict(n_estimators=800, learning_rate=0.03, num_leaves=4, min_child_samples=10, subsample=0.9, subsample_freq=1, colsample_bytree=0.8),
    ],
    "Ridge (baseline)": [dict(alphas=(0.1, 1.0, 10.0, 100.0))],
}


def make_model(name: str, params: dict):
    if name == "RandomForest":
        return RandomForestRegressor(random_state=SEED, n_jobs=-1, **params)
    if name == "XGBoost":
        return XGBRegressor(random_state=SEED, n_jobs=4, objective="reg:squarederror", **params)
    if name == "LightGBM":
        return LGBMRegressor(random_state=SEED, n_jobs=4, verbose=-1, **params)
    if name == "Ridge (baseline)":
        return make_pipeline(StandardScaler(), RidgeCV(**params))
    raise ValueError(name)


def spatial_blocks(x, y, size=BLOCK_SIZE_M) -> np.ndarray:
    """Square spatial blocks (size × size m); every block is kept together in one CV fold."""
    bx = np.floor(np.asarray(x) / size).astype(int)
    by = np.floor(np.asarray(y) / size).astype(int)
    return pd.factorize(pd.Series(bx).astype(str) + "_" + pd.Series(by).astype(str))[0]


def metrics(y_true_tl, y_pred_tl) -> dict:
    return {
        "R2": float(r2_score(y_true_tl, y_pred_tl)),
        "RMSE_TL_m2": float(np.sqrt(mean_squared_error(y_true_tl, y_pred_tl))),
        "MAE_TL_m2": float(mean_absolute_error(y_true_tl, y_pred_tl)),
        "R2_log": float(r2_score(np.log(y_true_tl), np.log(y_pred_tl))),
        "MAPE_%": float(np.mean(np.abs(y_pred_tl - y_true_tl) / y_true_tl) * 100),
    }


def prepare_xy(df: pd.DataFrame, medians=None):
    """df = listings (+ raster feature columns). Returns X (ALL_FEATURES), y (log TL/m²), medians."""
    ad, medians = ad_features(df, medians)
    X = pd.concat([df[[c for c in ALL_FEATURES if c not in ad.columns]].reset_index(drop=True),
                   ad.reset_index(drop=True)], axis=1)[ALL_FEATURES]
    y = np.log(df["unit_tl_m2"].values) if "unit_tl_m2" in df else None
    return X, y, medians


def spatial_cv(name, params, X, y_log, groups, n_folds=N_FOLDS):
    oof = np.zeros(len(y_log))
    gkf = GroupKFold(n_splits=n_folds, shuffle=True, random_state=SEED)
    fold_scores = []
    for tr, te in gkf.split(X, y_log, groups):
        m = make_model(name, params).fit(X.iloc[tr], y_log[tr])
        oof[te] = m.predict(X.iloc[te])
        fold_scores.append(r2_score(np.exp(y_log[te]), np.exp(oof[te])))
    res = metrics(np.exp(y_log), np.exp(oof))
    res["R2_fold_std"] = float(np.std(fold_scores))
    return res, oof


def tune_and_compare(X, y_log, groups, log=print):
    rows, best = [], {}
    for name, grid in PARAM_GRID.items():
        for i, p in enumerate(grid):
            r, oof = spatial_cv(name, p, X, y_log, groups)
            rows.append({"model": name, "param_set": i + 1, "params": json.dumps(p), **r})
            log(f"  {name:17s} set {i + 1}: R²={r['R2']:.3f}  RMSE={r['RMSE_TL_m2']:.0f} TL/m²")
            if name not in best or r["RMSE_TL_m2"] < best[name]["metrics"]["RMSE_TL_m2"]:
                best[name] = {"params": p, "metrics": r, "oof": oof}
    return pd.DataFrame(rows), best


# --------------------------------------------------------------------------- bundle & registry
def make_bundle(name, params, X, y_log, medians, cv_metrics, version, note=""):
    model = make_model(name, params).fit(X, y_log)
    return {"model_name": name, "params": params, "model": model, "features": list(X.columns),
            "medians": medians, "target": "log(unit_tl_m2)", "version": version,
            "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "n_train": int(len(y_log)),
            "cv_metrics": cv_metrics, "note": note}


def save_bundle(bundle) -> str:
    path = MODELS / f"model_v{bundle['version']}.joblib"
    joblib.dump(bundle, path, compress=3)
    reg = load_registry()
    reg = [r for r in reg if r["version"] != bundle["version"]]
    reg.append({"version": bundle["version"], "date": bundle["trained_at"], "model": bundle["model_name"],
                "params": bundle["params"], "n_train": bundle["n_train"],
                "cv_R2": round(bundle["cv_metrics"]["R2"], 4),
                "cv_RMSE_TL_m2": round(bundle["cv_metrics"]["RMSE_TL_m2"], 1),
                "cv_MAE_TL_m2": round(bundle["cv_metrics"]["MAE_TL_m2"], 1),
                "file": path.name, "note": bundle.get("note", "")})
    reg.sort(key=lambda r: r["version"])
    REGISTRY.write_text(json.dumps(reg, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    (MODELS / "ACTIVE").write_text(str(bundle["version"]), encoding="utf-8")
    return str(path)


def load_registry() -> list:
    return json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.exists() else []


def active_version() -> int:
    p = MODELS / "ACTIVE"
    return int(p.read_text(encoding="utf-8")) if p.exists() else max(r["version"] for r in load_registry())


def load_bundle(version: int | None = None):
    v = active_version() if version is None else version
    return joblib.load(MODELS / f"model_v{v}.joblib")


def predict_tl(bundle, X: pd.DataFrame) -> np.ndarray:
    return np.exp(bundle["model"].predict(X[bundle["features"]]))


def pretty(name: str) -> str:
    if name.startswith("imar_"):
        return f"imar = {IMAR_GROUPS[int(name.split('_')[1])]}"
    return name


def listings_features(listings: pd.DataFrame, fs, medians=None):
    """Raw listings (lat/lon + ad details) → model matrix using the local feature stack."""
    df = listings.reset_index(drop=True).copy()
    if "x" not in df or df["x"].isna().any():
        from .features import to_projected
        df["x"], df["y"] = to_projected(df.longitude.values, df.latitude.values, fs.grid.crs)
    rs = fs.sample_xy(df.x.values, df.y.values)
    rs = rs.fillna(rs.median())
    df = pd.concat([df.drop(columns=[c for c in rs.columns if c in df]), rs], axis=1)
    X, y, medians = prepare_xy(df, medians)
    return X, y, medians, df


def retrain(base_pts: pd.DataFrame, new_pts: pd.DataFrame, fs, current: dict, retune: bool = False, log=print):
    """Retrain with the uploaded listings and compare accuracy before / after the update.

    before : CV metrics stored with the active model + the active model's error on the new listings
             (they were not in its training data, so this is an out-of-sample check)
    after  : spatial-CV metrics of the new model on the combined data + its out-of-fold error on the new rows
    """
    combo = pd.concat([base_pts.assign(_new=0), new_pts.assign(_new=1)], ignore_index=True)
    X, y, med, df = listings_features(combo, fs)
    groups = spatial_blocks(df.x, df.y)
    name, params = current["model_name"], current["params"]
    if retune:
        log("hyper-parameter tuning on the combined data …")
        _, best = tune_and_compare(X, y, groups, log=log)
        best = {k: v for k, v in best.items() if k != "Ridge (baseline)"}
        name = min(best, key=lambda k: best[k]["metrics"]["RMSE_TL_m2"])
        params, after, oof = best[name]["params"], best[name]["metrics"], best[name]["oof"]
    else:
        after, oof = spatial_cv(name, params, X, y, groups)
    newm = df["_new"].values == 1
    Xn, _, _, _ = listings_features(new_pts, fs, current["medians"])
    old_pred_new = predict_tl(current, Xn)
    report = {
        "before": dict(current["cv_metrics"], version=current["version"], n_train=current["n_train"]),
        "after": dict(after, n_train=int(len(y))),
        "new_rows": int(newm.sum()),
    }
    if newm.sum() >= 2:
        report["on_new_listings"] = {"old_model": metrics(np.exp(y[newm]), old_pred_new),
                                     "new_model_oof": metrics(np.exp(y[newm]), np.exp(oof[newm]))}
    version = max([r["version"] for r in load_registry()] + [0]) + 1
    bundle = make_bundle(name, params, X, y, med, after, version,
                         note=f"retrained with {int(newm.sum())} uploaded listings" + (" (re-tuned)" if retune else ""))
    return bundle, report
