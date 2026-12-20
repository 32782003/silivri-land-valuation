"""Templates and validation for data uploaded through the web application."""
from __future__ import annotations

import io
import json
import re

import geopandas as gpd
import numpy as np
import pandas as pd

from .config import ADMIN_PATH, cfg
from .features import POI_LAYERS

LISTING_TEMPLATE = pd.DataFrame([
    {"ilan_tarihi": "2026-12-10", "mahalle": "Selimpaşa Mahallesi", "imar_durumu": "Konut İmarlı", "area_m2": 450,
     "price_tl": 6750000, "emsal": 0.5, "gabari": 6.5, "tapu_durumu": "Müstakil Tapulu", "kimden": "Emlak Ofisinden",
     "latitude": 41.0712, "longitude": 28.0911},
    {"ilan_tarihi": "2026-12-11", "mahalle": "Kadıköy Mahallesi", "imar_durumu": "Tarla", "area_m2": 2500,
     "price_tl": 5000000, "emsal": None, "gabari": None, "tapu_durumu": "Hisseli Tapu", "kimden": "Sahibinden",
     "latitude": 41.1652, "longitude": 28.2581},
])
LISTING_REQUIRED = ["area_m2", "price_tl", "latitude", "longitude", "imar_durumu"]
LISTING_OPTIONAL = ["ilan_tarihi", "mahalle", "emsal", "gabari", "tapu_durumu", "kimden"]

FEATURE_TEMPLATE = pd.DataFrame([
    {"layer": "transit", "name": "Yeni metro istasyonu (örnek)", "latitude": 41.0790, "longitude": 28.2300},
    {"layer": "park", "name": "Yeni park (örnek)", "latitude": 41.0850, "longitude": 28.1900},
])
FEATURE_LAYERS = {k.replace("poi_", ""): k for k in POI_LAYERS}     # school, hospital, park, transit, university


def template_geojson(df: pd.DataFrame) -> str:
    g = gpd.GeoDataFrame(df.drop(columns=["latitude", "longitude"]),
                         geometry=gpd.points_from_xy(df.longitude, df.latitude), crs=4326)
    return g.to_json(ensure_ascii=False)


def _read_any(file_name: str, data: bytes) -> tuple[pd.DataFrame | None, list[str]]:
    errs = []
    name = file_name.lower()
    try:
        if name.endswith((".geojson", ".json")):
            g = gpd.read_file(io.BytesIO(data))
            if g.crs is None:
                g = g.set_crs(4326)
            if g.crs.to_epsg() != 4326:
                g = g.to_crs(4326)
            if not g.geom_type.eq("Point").all():
                errs.append(_m("GeoJSON must contain Point geometries only.", "GeoJSON yalnızca Point (nokta) geometrisi içermelidir."))
                return None, errs
            df = pd.DataFrame(g.drop(columns="geometry"))
            df["longitude"], df["latitude"] = g.geometry.x.values, g.geometry.y.values
        elif name.endswith(".csv"):
            txt = data.decode("utf-8-sig", errors="replace")
            sep = ";" if txt.splitlines()[0].count(";") > txt.splitlines()[0].count(",") else ","
            df = pd.read_csv(io.StringIO(txt), sep=sep)
        else:
            errs.append(_m("Unsupported file type: upload a .csv or .geojson file.", "Desteklenmeyen dosya türü: yalnızca .csv veya .geojson yükleyin."))
            return None, errs
    except Exception as e:  # noqa: BLE001
        errs.append(_m(f"File could not be read: {e}", f"Dosya okunamadı: {e}"))
        return None, errs
    df.columns = [str(c).strip() for c in df.columns]
    return df, errs


LANG = "en"  # set by the web app: "en" or "tr"


def _m(en: str, tr: str) -> str:
    """Message in the active interface language."""
    return tr if LANG == "tr" else en


def _parse_number(v):
    """Accepts 1250000, '1.250.000', '1,250,000', '0,5', '6.750.000 TL'."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    if isinstance(v, (int, float, np.number)):
        return float(v)
    t = str(v).strip().replace("TL", "").replace("₺", "").replace(" ", "")
    if t == "":
        return np.nan
    if "." in t and "," in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3})+", t) else t.replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return np.nan


def _num(s: pd.Series) -> pd.Series:
    return s.map(_parse_number).astype(float)


def _district(buffer_m=1500):
    d = gpd.read_file(ADMIN_PATH, layer="district").to_crs(cfg()["study_area"]["crs_projected"])
    return d.buffer(buffer_m).iloc[0]


def check_coords(df: pd.DataFrame, errs: list, rows_bad: set):
    lat, lon = _num(df["latitude"]), _num(df["longitude"])
    df["latitude"], df["longitude"] = lat, lon
    if (lat.abs() > 90).any() or (lon.abs() > 180).any():
        errs.append(_m("Coordinates must be in degrees (WGS 84 / EPSG:4326); projected (metre) coordinates were found.",
                       "Koordinatlar derece cinsinden (WGS 84 / EPSG:4326) olmalıdır; projeksiyonlu (metre) "
                       "koordinat tespit edildi."))
    for i in df.index[lat.isna() | lon.isna()]:
        errs.append(_m(f"Row {i + 2}: latitude/longitude is empty or not a number.", f"Satır {i + 2}: latitude/longitude boş veya sayı değil."))
        rows_bad.add(i)
    ok = lat.notna() & lon.notna() & (lat.abs() <= 90) & (lon.abs() <= 180)
    if ok.any():
        g = gpd.GeoSeries(gpd.points_from_xy(lon[ok], lat[ok]), index=df.index[ok], crs=4326) \
            .to_crs(cfg()["study_area"]["crs_projected"])
        inside = g.within(_district())
        for i in inside.index[~inside]:
            errs.append(_m(f"Row {i + 2}: point ({lat[i]:.5f}, {lon[i]:.5f}) is outside the study area (Silivri). "
                           "Latitude and longitude may be swapped.",
                           f"Satır {i + 2}: nokta ({lat[i]:.5f}, {lon[i]:.5f}) çalışma alanı (Silivri) dışında. "
                           "Enlem/boylam yer değiştirmiş olabilir."))
            rows_bad.add(i)
    for i in df.index[~ok]:
        rows_bad.add(i)


def validate_listings(file_name: str, data: bytes):
    """Returns (valid rows, errors, warnings). Rows with errors are rejected; the rest are accepted."""
    df, errs = _read_any(file_name, data)
    warns: list[str] = []
    if df is None:
        return None, errs, warns
    missing = [c for c in LISTING_REQUIRED if c not in df.columns]
    if missing:
        cols = ', '.join(LISTING_REQUIRED + LISTING_OPTIONAL)
        errs.append(_m(f"Missing required column(s): {', '.join(missing)}. Use the template column names: {cols}",
                       f"Eksik zorunlu sütun(lar): {', '.join(missing)}. Şablondaki sütun adlarını kullanın: {cols}"))
        return None, errs, warns
    extra = [c for c in df.columns if c not in LISTING_REQUIRED + LISTING_OPTIONAL + ["listing_id"]]
    if extra:
        warns.append(_m(f"Unused columns were ignored: {', '.join(extra)}", f"Kullanılmayan sütunlar yok sayıldı: {', '.join(extra)}"))
    bad: set = set()
    for c in ("area_m2", "price_tl"):
        df[c] = _num(df[c])
        for i in df.index[df[c].isna() | (df[c] <= 0)]:
            errs.append(_m(f"Row {i + 2}: '{c}' must be a positive number (value: {df.loc[i, c]}).",
                           f"Satır {i + 2}: '{c}' pozitif bir sayı olmalı (değer: {df.loc[i, c]})."))
            bad.add(i)
    check_coords(df, errs, bad)
    for c in LISTING_OPTIONAL:
        if c not in df:
            df[c] = np.nan
    df["unit_tl_m2"] = df.price_tl / df.area_m2
    odd = df.index[(df.unit_tl_m2 < 100) | (df.unit_tl_m2 > 250_000)]
    for i in odd:
        if i not in bad:
            warns.append(_m(f"Row {i + 2}: unit price {df.unit_tl_m2[i]:,.0f} TL/m² is unusual; check area and price.",
                               f"Satır {i + 2}: birim fiyat {df.unit_tl_m2[i]:,.0f} TL/m² olağandışı; m² ve fiyatı kontrol edin."))
    dups = df.duplicated(["latitude", "longitude", "price_tl", "area_m2"])
    for i in df.index[dups]:
        warns.append(_m(f"Row {i + 2}: duplicate listing; the repeated row was removed.",
                           f"Satır {i + 2}: aynı ilan iki kez var; tekrarlı satır çıkarıldı."))
        bad.add(i)
    valid = df.drop(index=list(bad)).reset_index(drop=True)
    if "listing_id" not in valid or valid["listing_id"].isna().any():
        valid["listing_id"] = [f"UPL{i:04d}" for i in range(1, len(valid) + 1)]
    return valid, errs, warns


def validate_features(file_name: str, data: bytes):
    df, errs = _read_any(file_name, data)
    warns: list[str] = []
    if df is None:
        return None, errs, warns
    missing = [c for c in ("layer", "latitude", "longitude") if c not in df.columns]
    if missing:
        errs.append(_m(f"Missing required column(s): {', '.join(missing)} (template: layer, name, latitude, longitude).",
                       f"Eksik zorunlu sütun(lar): {', '.join(missing)} (şablon: layer, name, latitude, longitude)."))
        return None, errs, warns
    bad: set = set()
    df["layer"] = df["layer"].astype(str).str.strip().str.lower()
    for i in df.index[~df.layer.isin(FEATURE_LAYERS)]:
        errs.append(_m(f"Row {i + 2}: 'layer' = '{df.layer[i]}' is not valid. Allowed: {', '.join(FEATURE_LAYERS)}.",
                       f"Satır {i + 2}: 'layer' = '{df.layer[i]}' geçersiz. İzin verilenler: {', '.join(FEATURE_LAYERS)}."))
        bad.add(i)
    check_coords(df, errs, bad)
    if "name" not in df:
        df["name"] = "uploaded"
    return df.drop(index=list(bad)).reset_index(drop=True), errs, warns


def as_json(o) -> str:
    return json.dumps(o, ensure_ascii=False, indent=2, default=str)
