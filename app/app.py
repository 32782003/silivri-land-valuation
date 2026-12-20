"""Silivri Land Valuation – Web GIS decision support system (Streamlit + Folium/Leaflet), English / Türkçe.

Everything runs on this backend: the trained model, the stored feature layers (backend/layers), uploads,
retraining, prediction and map generation. No Google Earth Engine / Google Maps / other API is called.
An online basemap is an optional background only; choose "None (offline)" to run fully offline.

Run:  streamlit run app/app.py
"""
from __future__ import annotations

import base64
import html
import io
import json
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import altair as alt  # noqa: E402
import folium  # noqa: E402
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from streamlit_folium import st_folium  # noqa: E402

from i18n import (LANGS, class_name, cols, facility_name, feat_name, imar_name, kimden_name, label_name,  # noqa: E402
                  lang, num, t, tapu_name)
from valuation import features as F  # noqa: E402
from valuation.config import (ADMIN_PATH, DATA, FIGURES, LAYERS, MODELS, OUTPUTS, PUBLIC, VECTORS_PATH,  # noqa: E402
                              _join_parts, cfg)
from valuation.mapping import (INDEX_BINS, INDEX_COLORS, colorize, fair_label, legend_png,  # noqa: E402
                               mahalle_stats, png_bytes, predict_surface, tif_bytes, to_index, to_web_mercator)
from valuation.modeling import (active_version, listings_features, load_bundle, load_registry, predict_tl,  # noqa: E402
                                retrain, save_bundle)
from valuation import uploads as U  # noqa: E402
from valuation.uploads import (FEATURE_LAYERS, FEATURE_TEMPLATE, LISTING_TEMPLATE, template_geojson,  # noqa: E402
                               validate_features, validate_listings)

C = cfg()
P = C["project"]
UPLOADS = DATA / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)
_join_parts(LAYERS)          # also after an update while the server keeps running
CENTER = [41.165, 28.19]
FAIR = C["valuation"]["fair_band"]
REF = C["valuation"]["reference_parcel"]
CLASS_KEYS = ["Çok düşük", "Düşük", "Orta", "Yüksek", "Çok yüksek"]
LABEL_COLORS = {"Ucuz (underpriced)": "#1a9850", "Makul (fair)": "#3b6fb6", "Pahalı (overpriced)": "#d73027"}
CLASS_COLORS = {"Çok düşük": "#2c7bb6", "Düşük": "#abd9e9", "Orta": "#ffffbf", "Yüksek": "#fdae61",
                "Çok yüksek": "#d7191c"}

st.set_page_config(page_title="Silivri Land Valuation", page_icon="🗺️", layout="wide",
                   initial_sidebar_state="expanded")

CSS = """
<style>
:root{--navy:#0f2c4c;--navy2:#174a75;--teal:#0e8a7e;--ink:#1c2733;--muted:#5b6b7b;--line:#e3e8ee;--soft:#f4f7fb}
#MainMenu, footer, [data-testid="stToolbarActions"], [data-testid="stMainMenu"], [data-testid="stAppDeployButton"],
[data-testid="stDecoration"]{visibility:hidden}
[data-testid="stExpandSidebarButton"]{visibility:visible;background:#0f2c4c;color:#fff;border-radius:8px}
[data-testid="stExpandSidebarButton"] *{fill:#fff !important;color:#fff !important}
[data-testid="stHeader"]{background:transparent}
.block-container{padding-top:1.4rem;padding-bottom:1rem;max-width:1440px}
h1,h2,h3,h4{color:var(--ink);letter-spacing:-.01em}
.hero{background:linear-gradient(115deg,#0f2c4c 0%,#174a75 62%,#0e8a7e 135%);color:#fff;border-radius:14px;
      padding:20px 26px 18px;margin-bottom:12px;box-shadow:0 4px 18px rgba(15,44,76,.18)}
.hero .eyebrow{font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;opacity:.78}
.hero .title{font-size:1.45rem;font-weight:700;line-height:1.3;margin:.25rem 0 .7rem;color:#fff}
.hero .meta{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:.86rem;align-items:center}
.hero .k{opacity:.7;margin-right:6px}
.chip{background:rgba(255,255,255,.13);border:1px solid rgba(255,255,255,.22);padding:2px 10px;border-radius:999px;
      white-space:nowrap}
.disc{border-left:4px solid #d9822b;background:#fff7ec;padding:8px 14px;border-radius:8px;font-size:.86rem;
      color:#6a4513;margin:0 0 14px}
.ph{margin:4px 0 12px}.ph .t{font-size:1.35rem;font-weight:700;color:var(--ink)}
.ph .l{color:var(--muted);font-size:.95rem;margin-top:2px}
div[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 16px;
      box-shadow:0 1px 2px rgba(16,24,40,.05)}
div[data-testid="stMetricLabel"] p{color:var(--muted);font-size:.82rem}
div[data-testid="stMetricValue"]{font-size:1.45rem;font-weight:650;color:var(--navy)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:6px 0 18px}
.kpi{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px;
     box-shadow:0 1px 2px rgba(16,24,40,.05)}
.kpi .v{font-size:1.45rem;font-weight:700;color:var(--navy)}.kpi .n{font-size:.8rem;color:var(--muted)}
.kpi .s{font-size:.75rem;color:#8a97a5;margin-top:2px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px;min-height:118px}
.card .h{font-weight:700;color:var(--navy);margin-bottom:4px}.card .b{font-size:.88rem;color:var(--muted)}
.verdict{display:inline-block;padding:8px 18px;border-radius:10px;color:#fff;font-size:1.25rem;font-weight:700;
         margin:6px 0 4px}
.sec{font-weight:700;color:var(--ink);font-size:1.02rem;margin:14px 0 6px}
.brand{padding:4px 2px 10px}.brand .a{font-weight:800;font-size:1.05rem;color:var(--navy)}
.brand .b{font-size:.78rem;color:var(--muted)}
section[data-testid="stSidebar"]{background:#f4f7fb;border-right:1px solid var(--line)}
section[data-testid="stSidebar"] div[role="radiogroup"]{gap:2px}
section[data-testid="stSidebar"] div[role="radiogroup"] label{padding:6px 10px;border-radius:8px;width:100%;margin:0}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:#e8eef6}
.st-key-nav label[data-testid="stRadioOption"] > div > div:first-child:not([data-testid]){display:none}
section[data-testid="stSidebar"] .st-key-nav div[role="radiogroup"] label:has(input:checked){background:#dfe9f5;
      box-shadow:inset 3px 0 0 var(--navy)}
section[data-testid="stSidebar"] .st-key-nav div[role="radiogroup"] label:has(input:checked) p{font-weight:700;color:var(--navy)}
.side-meta{font-size:.78rem;color:var(--muted);line-height:1.5}
.foot{border-top:1px solid var(--line);margin-top:26px;padding-top:12px;font-size:.78rem;color:var(--muted);
      display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px}
iframe{border-radius:12px}
[data-testid="stImage"] img{border-radius:10px}
</style>
"""


# ============================================================================ cached backend state
def file_token(path: Path) -> int:
    """Cache key that changes when a layer or model file is replaced (e.g. after an update from GitHub)."""
    return path.stat().st_mtime_ns


@st.cache_resource(show_spinner="Loading feature layers …", max_entries=1)
def _stack(token: int) -> F.FeatureStack:
    return F.FeatureStack.load()


def get_stack() -> F.FeatureStack:
    return _stack(file_token(F.STACK_PATH))


@st.cache_resource(show_spinner="Loading model …", max_entries=3)
def _bundle(version: int, token: int) -> dict:
    return load_bundle(version)


def get_bundle(version: int) -> dict:
    return _bundle(version, file_token(MODELS / f"model_v{version}.joblib"))


@st.cache_data(show_spinner=False)
def admin_layers():
    return (gpd.read_file(ADMIN_PATH, layer="district").to_crs(4326),
            gpd.read_file(ADMIN_PATH, layer="mahalle").to_crs(4326))


def base_listings() -> pd.DataFrame:
    return pd.read_csv(PUBLIC / "value_points_public.csv")


def uploaded_listings() -> pd.DataFrame:
    p = UPLOADS / "uploaded_listings.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def all_listings() -> pd.DataFrame:
    up = uploaded_listings()
    b = base_listings().assign(kaynak="collected")
    return pd.concat([b, up.assign(kaynak="uploaded")], ignore_index=True) if len(up) else b


@st.cache_data(show_spinner="Valuing listings …")
def valued_listings(version: int, stack_token: str, n: int) -> pd.DataFrame:
    df = all_listings()
    b, fs = get_bundle(version), get_stack()
    X, _, _, d = listings_features(df, fs, b["medians"])
    df = d.copy()
    df["predicted_tl_m2"] = predict_tl(b, X)
    df["predicted_value_tl"] = df.predicted_tl_m2 * df.area_m2
    df["label"], r = fair_label(df.unit_tl_m2, df.predicted_tl_m2, FAIR)
    df["ask_vs_pred_%"] = r * 100
    q = np.nanquantile(df.predicted_tl_m2, [0, .2, .4, .6, .8, 1])
    q[0], q[-1] = -np.inf, np.inf
    df["value_class"] = pd.cut(df.predicted_tl_m2, q, labels=CLASS_KEYS)
    df["imar_group"] = F.imar_groups(df)
    return df


@st.cache_data(show_spinner="Computing value surface …", max_entries=12)
def surface(version: int, stack_token: str, ref_json: str):
    b, fs = get_bundle(version), get_stack()
    return predict_surface(b, fs, json.loads(ref_json))


@st.cache_data(show_spinner=False, max_entries=24)
def overlay_png(arr_bytes: bytes, shape, kind: str, vmin=None, vmax=None):
    arr = np.frombuffer(arr_bytes, dtype="float32").reshape(shape)
    merc, bounds = to_web_mercator(arr, get_stack())
    rgba = colorize(merc, kind, vmin, vmax)
    return "data:image/png;base64," + base64.b64encode(png_bytes(rgba)).decode(), bounds


@st.cache_data(show_spinner=False, max_entries=32)
def legend(kind, vmin, vmax, title):
    return legend_png(kind, vmin, vmax, title)


def stack_token() -> str:
    return f"{file_token(F.STACK_PATH)}-{file_token(MODELS / f'model_v{ver()}.joblib')}"


def ver() -> int:
    return st.session_state.get("model_version", active_version())


def listings() -> pd.DataFrame:
    return valued_listings(ver(), stack_token(), len(uploaded_listings()))


def ref_surface():
    return surface(ver(), stack_token(), json.dumps(REF, sort_keys=True))


def median_ref() -> float:
    """District median of the reference surface (index base = 100)."""
    return float(np.nanmedian(ref_surface()))


def esc(x) -> str:
    return html.escape("" if x is None or (isinstance(x, float) and np.isnan(x)) else str(x))


# ============================================================================ frame
def hero():
    members = "".join(f'<span class="chip">{esc(m["name"])} · {esc(m["student_no"])}</span>' for m in P["members"])
    st.markdown(
        f"""<div class="hero"><div class="eyebrow">{esc(P['course'])}</div>
        <div class="title">{esc(P['title'])}</div>
        <div class="meta"><span class="k">{t('members')}</span>{members}</div>
        <div class="meta" style="margin-top:6px"><span class="k">{t('supervisor')}</span>
        <span class="chip">{esc(P['supervisor'])}</span></div></div>
        <div class="disc">⚠️ {md(t('disclaimer'))}</div>""", unsafe_allow_html=True)


def md(x: str) -> str:
    """Tiny markdown → HTML for texts placed inside custom HTML blocks."""
    x = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", x)
    x = re.sub(r"\*(.+?)\*", r"<i>\1</i>", x)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", x)


def page_head(title: str, lead: str = ""):
    lead = md(lead)
    st.markdown(f'<div class="ph"><div class="t">{title}</div><div class="l">{lead}</div></div>',
                unsafe_allow_html=True)


def section(title: str):
    st.markdown(f'<div class="sec">{title}</div>', unsafe_allow_html=True)


def footer():
    b = get_bundle(ver())
    m = b["cv_metrics"]
    names = " · ".join(esc(x["name"]) for x in P["members"])
    st.markdown(
        f"""<div class="foot"><div>{esc(P['title'])}<br>{t('members')}: {names} · {t('supervisor')}:
        {esc(P['supervisor'])}</div><div style="text-align:right">{t('model_badge')}: {esc(b['model_name'])}
        v{b['version']} ({esc(b['trained_at'])}) · R² {num(m['R2'], 2)} · RMSE {num(m['RMSE_TL_m2'])} TL/m²<br>
        {t('offline_note')}</div></div>""", unsafe_allow_html=True)


BASEMAPS = ["osm", "light", "sat", "none"]


def base_map(zoom=11, center=None) -> folium.Map:
    bm = st.session_state.get("basemap", "osm")
    m = folium.Map(location=center or CENTER, zoom_start=zoom, tiles=None, control_scale=True, min_zoom=9)
    if bm == "osm":
        folium.TileLayer("OpenStreetMap", name="OpenStreetMap").add_to(m)
    elif bm == "sat":
        folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                         attr="Esri World Imagery", name="Esri World Imagery").add_to(m)
    elif bm == "light":
        folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/"
                         "tile/{z}/{y}/{x}", attr="Esri, HERE, Garmin, © OpenStreetMap contributors",
                         name="Esri Light Gray", max_zoom=16).add_to(m)
    district, mah = admin_layers()
    folium.GeoJson(mah, name="Mahalle", style_function=lambda f: {"color": "#6b7785", "weight": 0.6, "fillOpacity": 0},
                   tooltip=folium.GeoJsonTooltip(["name"], aliases=["Mahalle"])).add_to(m)
    folium.GeoJson(district, name="Silivri",
                   style_function=lambda f: {"color": "#0f2c4c", "weight": 2.2, "fillOpacity": 0}).add_to(m)
    return m


def add_overlay(m, arr, kind="value", name="value", vmin=None, vmax=None, opacity=0.75):
    url, bounds = overlay_png(arr.astype("float32").tobytes(), arr.shape, kind, vmin, vmax)
    folium.raster_layers.ImageOverlay(url, bounds=bounds, name=name, opacity=opacity, interactive=False,
                                      zindex=1).add_to(m)


def popup_html(r) -> str:
    rows = [(t("imar"), esc(r.get("imar_durumu"))), (t("area"), num(r.area_m2)),
            (t("price"), num(r.price_tl)), (t("ask_m2"), f"{num(r.unit_tl_m2)} TL/m²"),
            (t("pred_m2"), f"<b>{num(r.predicted_tl_m2)} TL/m²</b>"),
            (t("label"), f"{label_name(r.label)} ({num(r['ask_vs_pred_%'], 0)} %)"),
            (t("emsal"), esc(r.get("emsal"))), (t("tapu"), esc(tapu_name(r.get("tapu_durumu"))))]
    body = "".join(f"<tr><td style='color:#5b6b7b;padding-right:8px'>{a}</td><td>{b}</td></tr>" for a, b in rows)
    return (f"<div style='font-family:sans-serif;font-size:12px'><b>{esc(r.listing_id)}</b> · {esc(r.get('mahalle'))}"
            f"<table>{body}</table></div>")


def add_listings(m, df, color_by="label", name="listings", radius=5, highlight=None):
    fg = folium.FeatureGroup(name=name)
    for _, r in df.iterrows():
        col = (LABEL_COLORS.get(r.get("label"), "#555") if color_by == "label"
               else CLASS_COLORS.get(str(r.get("value_class")), "#555"))
        hl = highlight is not None and r.listing_id in highlight
        folium.CircleMarker([r.latitude, r.longitude], radius=radius + (4 if hl else 0), color="#111" if hl else "#fff",
                            weight=2 if hl else 0.8, fill=True, fill_color=col, fill_opacity=0.92,
                            popup=folium.Popup(popup_html(r), max_width=300),
                            tooltip=f"{r.listing_id}: {num(r.predicted_tl_m2)} TL/m²").add_to(fg)
    fg.add_to(m)


def show_map(m, key, height=560):
    folium.LayerControl(collapsed=True).add_to(m)
    return st_folium(m, key=key, height=height, use_container_width=True,
                     returned_objects=["last_clicked", "last_object_clicked"])


def parcel_inputs(prefix: str, defaults=None, show_price=False):
    d = dict(REF, **(defaults or {}))
    c1, c2, c3 = st.columns(3)
    imar = c1.selectbox(t("imar"), F.IMAR_GROUPS, index=F.IMAR_GROUPS.index(F.imar_group(d.get("imar_group"))),
                        key=prefix + "imar", format_func=imar_name)
    area = c2.number_input(t("area"), 10.0, 1_000_000.0, float(d.get("area_m2", 500)), step=50.0, key=prefix + "area")
    em = d.get("emsal")
    has_em = em is not None and not pd.isna(em)
    emsal_known = c3.checkbox(t("emsal_known"), value=has_em, key=prefix + "ek")
    emsal = c3.number_input(t("emsal"), 0.0, 5.0, float(em) if has_em else 0.5, step=0.05, key=prefix + "emsal",
                            disabled=not emsal_known)
    c4, c5, c6 = st.columns(3)
    gab = c4.selectbox(t("gabari"), ["?", 3.5, 6.5, 7.5, 9.5, 12.5, 15.5], key=prefix + "gab",
                       format_func=lambda g: t("unknown") if g == "?" else str(g))
    tapu = c5.selectbox(t("tapu"), ["Müstakil Tapulu", "Hisseli Tapu"], index=int(bool(d.get("hisseli", 0))),
                        key=prefix + "tapu", format_func=tapu_name)
    kimden = c6.selectbox(t("kimden"), ["Emlak Ofisinden", "Sahibinden"], index=int(bool(d.get("sahibinden", 0))),
                          key=prefix + "kim", format_func=kimden_name)
    price = None
    if show_price:
        price = st.number_input(t("price"), 0.0, 1e10, float(d.get("price_tl", 5_000_000)), step=100_000.0,
                                key=prefix + "price", format="%.0f")
    return {"imar_durumu": imar, "imar_group": imar, "area_m2": area, "emsal": emsal if emsal_known else np.nan,
            "gabari": np.nan if gab == "?" else gab, "tapu_durumu": tapu, "kimden": kimden, "price_tl": price}


def value_at(lat, lon, parcel: dict):
    fs, bundle = get_stack(), get_bundle(ver())
    row = pd.DataFrame([dict(parcel, latitude=lat, longitude=lon)])
    if not fs.inside(*F.to_projected(lon, lat, fs.grid.crs)).all():
        return None, None
    X, _, _, _ = listings_features(row, fs, bundle["medians"])
    return float(predict_tl(bundle, X)[0]), X.iloc[0]


def ref_from(parcel: dict) -> dict:
    return {"imar_group": parcel["imar_group"], "area_m2": parcel["area_m2"],
            "emsal": None if pd.isna(parcel["emsal"]) else parcel["emsal"],
            "gabari": None if pd.isna(parcel["gabari"]) else parcel["gabari"],
            "hisseli": int("hisse" in parcel["tapu_durumu"].lower()), "sahibinden": int("sahib" in parcel["kimden"].lower())}


def table(df, **kw):
    st.dataframe(cols(df), hide_index=True, width="stretch", **kw)


def go(page: str):
    st.session_state.page = page


# ============================================================================ pages
def page_overview():
    page_head(t("ov_title"), t("ov_lead"))
    df = listings()
    b = get_bundle(ver())
    sa = json.loads((OUTPUTS / "spatial_autocorrelation.json").read_text(encoding="utf-8"))
    kp = [(f"{len(df)}", t("kpi_listings"), t("kpi_listings_sub")),
          (f"{num(df.unit_tl_m2.median())} TL/m²", t("kpi_median_ask"), ""),
          (f"{num(median_ref())} TL/m²", t("kpi_median_pred"), t("kpi_median_pred_sub")),
          (num(b["cv_metrics"]["R2"], 3), t("kpi_r2"), f"{b['model_name']} · {t('kpi_r2_sub')}"),
          (f"{num(b['cv_metrics']['RMSE_TL_m2'])} TL/m²", t("kpi_rmse"), t("kpi_r2_sub")),
          (num(sa["morans_I"], 2), t("kpi_moran"), f"p = {sa['p_value_permutation']} · {t('kpi_moran_sub')}")]
    st.markdown('<div class="kpis">' + "".join(
        f'<div class="kpi"><div class="n">{n}</div><div class="v">{v}</div><div class="s">{esc(s)}</div></div>'
        for v, n, s in kp) + "</div>", unsafe_allow_html=True)
    section(t("ov_what"))
    feats = [("map", "nav_map", "ov_f_map"), ("fair", "nav_fair", "ov_f_fair"), ("search", "nav_search", "ov_f_search"),
             ("scenario", "nav_scenario", "ov_f_scn"), ("index", "nav_index", "ov_f_index"),
             ("upload", "nav_upload", "ov_f_upload")]
    for row in (feats[:3], feats[3:]):
        cs = st.columns(3)
        for c, (pid, h, b_) in zip(cs, row):
            with c:
                st.markdown(f'<div class="card"><div class="h">{ICONS[pid]} {t(h)}</div><div class="b">{t(b_)}</div></div>',
                            unsafe_allow_html=True)
                st.button(f"{t('open')} →", key=f"go_{pid}", on_click=go, args=(pid,), type="tertiary")
    c1, c2 = st.columns(2)
    for c, f, cap in ((c1, "land_value_map.png", "ov_map"), (c2, "study_area_s2.png", "ov_study")):
        if (FIGURES / f).exists():
            with c:
                section(t(cap))
                st.image(str(FIGURES / f), width="stretch")


def page_map():
    page_head(t("map_title"), t("map_lead"))
    df = listings()
    with st.expander(t("parcel_props"), expanded=False):
        parcel = parcel_inputs("m_")
    c1, c2, c3 = st.columns([1.3, 1, 1.4])
    layer = c1.segmented_control(t("raster_layer"), ["value", "index", "none"], default="value", key="m_layer",
                                 format_func=lambda k: t({"value": "lyr_value", "index": "lyr_index", "none": "lyr_none"}[k]))
    layer = layer or "none"
    show_pts = c2.toggle(t("show_listings"), True)
    sel = c3.selectbox(t("select_listing"), ["—"] + df.listing_id.tolist(), key="m_sel")
    s = surface(ver(), stack_token(), json.dumps(ref_from(parcel), sort_keys=True))
    med = median_ref()
    center, zoom = None, 11
    if sel != "—":
        r = df[df.listing_id == sel].iloc[0]
        center, zoom = [r.latitude, r.longitude], 14
    m = base_map(zoom, center)
    lo, hi = float(np.nanpercentile(s, 2)), float(np.nanpercentile(s, 98))
    if layer == "value":
        add_overlay(m, s, "value", t("lyr_value"), lo, hi)
    elif layer == "index":
        add_overlay(m, s / med * 100, "index", t("lyr_index"))
    if show_pts:
        add_listings(m, df, highlight=[sel] if sel != "—" else None)
    left, right = st.columns([3, 2], gap="medium")
    with left:
        out = show_map(m, "map_main", 600)
        if layer == "value":
            st.image(legend("value", lo, hi, t("legend_value")), width=420)
        elif layer == "index":
            st.image(legend("index", 0, 1, t("legend_index")), width=420)
    with right:
        click = (out or {}).get("last_clicked")
        if sel != "—":
            r = df[df.listing_id == sel].iloc[0]
            section(f"{t('listing')} {sel} · {esc(r.mahalle)}")
            a, b = st.columns(2)
            a.metric(t("pred_m2"), f"{num(r.predicted_tl_m2)} TL/m²")
            b.metric(t("ask_m2"), f"{num(r.unit_tl_m2)} TL/m²", f"{r['ask_vs_pred_%']:+.1f} %", delta_color="inverse")
            st.markdown(f"**{t('label')}:** :{verdict_color(r.label)}[{label_name(r.label)}]")
            det = pd.DataFrame({"k": [t("imar"), t("area"), t("price"), t("emsal"), t("gabari"), t("tapu"),
                                      t("kimden"), "İlan tarihi" if lang() == "tr" else "Listing date", t("lat"), t("lon")],
                                "v": [r.imar_durumu, num(r.area_m2), num(r.price_tl), esc(r.emsal), esc(r.gabari),
                                      tapu_name(r.tapu_durumu), kimden_name(r.kimden), r.ilan_tarihi,
                                      f"{r.latitude:.6f}", f"{r.longitude:.6f}"]})
            st.dataframe(det, hide_index=True, width="stretch", column_config={"k": t("details"), "v": ""})
        if click:
            lat, lon = click["lat"], click["lng"]
            v, X = value_at(lat, lon, parcel)
            section(f"{t('clicked')} ({lat:.5f}, {lon:.5f})")
            if v is None:
                st.warning(t("outside"))
            else:
                a, b = st.columns(2)
                a.metric(t("pred_value"), f"{num(v)} TL/m²")
                b.metric(t("price_index"), f"{v / med * 100:.0f}", help=t("legend_index"))
                st.metric(f"{t('total_value')} · {num(parcel['area_m2'])} m² {imar_name(parcel['imar_group'])}",
                          f"{num(v * parcel['area_m2'])} TL")
                fx = pd.DataFrame({"f": [feat_name(k) for k in F.RASTER_FEATURES],
                                   "v": [num(X[k], 2) for k in F.RASTER_FEATURES]})
                st.dataframe(fx, hide_index=True, width="stretch", height=260,
                             column_config={"f": t("loc_features"), "v": ""})
                nn = df.assign(km=np.hypot((df.latitude - lat) * 111, (df.longitude - lon) * 84)).nsmallest(5, "km")
                section(t("nearest"))
                table(nn[["listing_id", "imar_group", "unit_tl_m2", "predicted_tl_m2", "km"]].round(1))
        if not click and sel == "—":
            st.info(t("map_hint"))


def verdict_color(lab) -> str:
    return {"Ucuz (underpriced)": "green", "Makul (fair)": "blue", "Pahalı (overpriced)": "red"}.get(str(lab), "gray")


def page_fair():
    page_head(t("fair_title"), t("fair_lead"))
    df = listings()
    c1, c2 = st.columns([2, 1])
    mode = c1.segmented_control(t("source"), ["existing", "new"], default="existing", key="f_mode",
                                format_func=lambda k: t("src_existing" if k == "existing" else "src_new")) or "existing"
    band = c2.slider(t("band"), 5, 30, int(FAIR * 100)) / 100
    if mode == "existing":
        di = df.set_index("listing_id")
        sel = st.selectbox(t("listing"), df.listing_id.tolist(),
                           format_func=lambda i: f"{i} – {di.loc[i, 'mahalle']} – {num(di.loc[i, 'area_m2'])} m² – "
                                                 f"{num(di.loc[i, 'price_tl'])} TL")
        r = df[df.listing_id == sel].iloc[0]
        lat, lon = r.latitude, r.longitude
        parcel = {k: r[k] for k in ("imar_durumu", "area_m2", "emsal", "gabari", "tapu_durumu", "kimden", "price_tl")}
        parcel["imar_group"] = F.imar_group(r.imar_durumu)
    else:
        st.caption(t("pick_loc"))
        m = base_map()
        if "fair_click" in st.session_state:
            folium.Marker(st.session_state.fair_click, icon=folium.Icon(color="red")).add_to(m)
        out = show_map(m, "map_fair", 380)
        if out and out.get("last_clicked"):
            st.session_state.fair_click = [out["last_clicked"]["lat"], out["last_clicked"]["lng"]]
        c1, c2 = st.columns(2)
        dl = st.session_state.get("fair_click", [41.0737, 28.2465])
        lat = c1.number_input(t("lat"), 40.9, 41.5, float(dl[0]), format="%.6f")
        lon = c2.number_input(t("lon"), 27.8, 28.6, float(dl[1]), format="%.6f")
        parcel = parcel_inputs("f_", {"price_tl": 5_000_000}, show_price=True)
    v, _ = value_at(lat, lon, parcel)
    if v is None:
        st.error(t("outside"))
        return
    ask_m2 = parcel["price_tl"] / parcel["area_m2"] if parcel["price_tl"] else np.nan
    lab, rr = fair_label(ask_m2, v, band)
    lab = str(lab)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(t("ask_m2"), f"{num(ask_m2)} TL/m²")
    c2.metric(t("pred_m2"), f"{num(v)} TL/m²")
    c3.metric(t("pred_total"), f"{num(v * parcel['area_m2'])} TL")
    c4.metric(t("diff"), f"{float(rr) * 100:+.1f} %")
    st.markdown(f'<div class="verdict" style="background:{LABEL_COLORS.get(lab, "#555")}">{t("verdict")}: '
                f'{label_name(lab)}</div>', unsafe_allow_html=True)
    lo, hi = v * (1 - band), v * (1 + band)
    st.caption(t("fair_rule", b=f"{band * 100:.0f}", lo=num(lo * parcel["area_m2"]), hi=num(hi * parcel["area_m2"])))
    names = [label_name(k) for k in LABEL_COLORS]
    xs = pd.DataFrame({"x0": [0, lo, hi], "x1": [lo, hi, max(hi * 1.6, ask_m2 * 1.1)], "s": names})
    bars = alt.Chart(xs).mark_bar(height=30, cornerRadius=3).encode(
        x=alt.X("x0", title="TL/m²"), x2="x1",
        color=alt.Color("s", scale=alt.Scale(domain=names, range=list(LABEL_COLORS.values())), legend=None),
        tooltip=["s"])
    tick = alt.Chart(pd.DataFrame({"x0": [ask_m2], "t": [f"▼ {t('asking')}"]}))
    chart = bars + tick.mark_tick(thickness=4, size=46, color="#111").encode(x="x0") + \
        tick.mark_text(dy=-28, fontWeight="bold").encode(x="x0", text="t")
    st.altair_chart(chart.properties(height=100), width="stretch")


def page_search():
    page_head(t("search_title"), t("search_lead"))
    df = listings()
    c1, c2, c3 = st.columns(3)
    bmax = float(df.price_tl.max())
    budget = c1.slider(t("budget"), 0.0, bmax, (0.0, min(bmax, 10_000_000.0)), step=250_000.0, format="%.0f")
    amax = float(df.area_m2.max())
    area = c2.slider(t("area"), 0.0, amax, (0.0, min(amax, 5000.0)), step=50.0)
    imars = c3.multiselect(t("imar"), F.IMAR_GROUPS, default=[], format_func=imar_name, placeholder=t("all"))
    c4, c5 = st.columns(2)
    tapu = c4.multiselect(t("tapu"), sorted(df.tapu_durumu.dropna().unique()), default=[], format_func=tapu_name,
                          placeholder=t("all"))
    topn = c5.slider(t("n_best"), 3, 30, 10)
    q = df[df.price_tl.between(*budget) & df.area_m2.between(*area)]
    if imars:
        q = q[q.imar_group.isin(imars)]
    if tapu:
        q = q[q.tapu_durumu.isin(tapu)]
    q = q.sort_values("ask_vs_pred_%")
    best = q.head(topn)
    st.success(t("n_match", n=len(q)))
    m = base_map()
    add_listings(m, q, name=t("matching"), radius=4)
    fg = folium.FeatureGroup(name=t("best_options"))
    for i, (_, r) in enumerate(best.iterrows(), 1):
        folium.Marker([r.latitude, r.longitude], tooltip=f"#{i} {r.listing_id} ({r['ask_vs_pred_%']:+.0f} %)",
                      icon=folium.DivIcon(html=f'<div style="background:#ffc107;border:2px solid #0f2c4c;border-radius:50%;'
                                               f'width:24px;height:24px;line-height:20px;text-align:center;font-weight:700;'
                                               f'font-size:12px;color:#0f2c4c">{i}</div>')).add_to(fg)
    fg.add_to(m)
    show_map(m, "map_search", 520)
    section(t("best_options"))
    table(best[["listing_id", "mahalle", "imar_durumu", "area_m2", "price_tl", "unit_tl_m2", "predicted_tl_m2",
                "ask_vs_pred_%", "label"]].round(0))


def page_filter():
    page_head(t("filter_title"))
    df = listings()
    c1, c2, c3 = st.columns(3)
    imars = c1.multiselect(t("imar"), F.IMAR_GROUPS, default=F.IMAR_GROUPS, format_func=imar_name)
    classes = c2.multiselect(t("value_class"), CLASS_KEYS, default=CLASS_KEYS, format_func=class_name)
    color_by = c3.segmented_control(t("color_by"), ["value_class", "label"], default="value_class", key="flt_col",
                                    format_func=lambda k: t("by_class" if k == "value_class" else "by_label")) \
        or "value_class"
    show_grid = c3.toggle(t("show_surface"), False)
    q = df[df.imar_group.isin(imars) & df.value_class.astype(str).isin(classes)]
    m = base_map()
    if show_grid:
        s = ref_surface()
        add_overlay(m, s, "value", t("lyr_value"), float(np.nanpercentile(s, 2)), float(np.nanpercentile(s, 98)), 0.55)
    add_listings(m, q, color_by)
    left, right = st.columns([3, 2], gap="medium")
    with left:
        show_map(m, "map_filter", 540)
    with right:
        st.metric(t("selected"), len(q))
        d = q.assign(g=q.imar_group.map(imar_name), lb=q.label.map(label_name))
        st.altair_chart(alt.Chart(d).mark_boxplot(color="#174a75").encode(
            y=alt.Y("g:N", title=None), x=alt.X("predicted_tl_m2:Q", title=t("pred_m2") + " (TL/m²)")),
            width="stretch")
        names = [label_name(k) for k in LABEL_COLORS]
        st.altair_chart(alt.Chart(d).mark_bar(cornerRadiusEnd=3).encode(
            y=alt.Y("lb:N", title=None, sort=names), x=alt.X("count():Q", title=t("kpi_listings")),
            color=alt.Color("lb:N", scale=alt.Scale(domain=names, range=list(LABEL_COLORS.values())), legend=None)),
            width="stretch")
    section(t("by_imar"))
    g = q.groupby("imar_group", observed=True).agg(n=("listing_id", "count"), ask_med=("unit_tl_m2", "median"),
                                                   pred_med=("predicted_tl_m2", "median")).round(0).reset_index()
    table(g)


def page_scenario():
    page_head(t("scn_title"), t("scn_lead"))
    kind = st.segmented_control(t("scn_kind"), ["emsal", "facility"], default="emsal", key="scn_kind",
                                format_func=lambda k: t("scn_emsal" if k == "emsal" else "scn_fac")) or "emsal"
    fs0, b = get_stack(), get_bundle(ver())
    base_ref = dict(REF)
    fs1 = fs0
    if kind == "emsal":
        st.caption(t("scn_emsal_note"))
        c1, c2, c3, c4 = st.columns(4)
        imar0 = c1.selectbox(t("cur_imar"), F.IMAR_GROUPS, index=0, format_func=imar_name)
        e0 = c2.number_input(t("cur_emsal"), 0.01, 3.0, 0.05, 0.05)
        imar = c3.selectbox(t("new_imar"), F.IMAR_GROUPS, index=F.IMAR_GROUPS.index("Konut İmarlı"),
                            format_func=imar_name)
        e1 = c4.number_input(t("new_emsal"), 0.01, 3.0, 0.30, 0.05)
        r0, r1 = dict(base_ref, imar_group=imar0, emsal=e0), dict(base_ref, imar_group=imar, emsal=e1)
        s0 = surface(ver(), stack_token(), json.dumps(r0, sort_keys=True))
        s1 = surface(ver(), stack_token(), json.dumps(r1, sort_keys=True))
        title = f"{imar_name(imar0)} (emsal {e0:.2f}) → {imar_name(imar)} (emsal {e1:.2f})"
    else:
        c1, c2 = st.columns([1, 2], gap="medium")
        typ = c1.selectbox(t("fac_type"), list(F.SCENARIO_TYPES), format_func=facility_name)
        c1.caption(t("fac_click"))
        pts = st.session_state.setdefault("scn_pts", [])
        if c1.button(t("clear_pts")):
            pts.clear()
        m = base_map()
        layer, feat = F.SCENARIO_TYPES[typ]
        ex = F.read_vectors(layer)
        ex = ex[ex.geometry.geom_type == "Point"]
        for g in ex.geometry:
            folium.CircleMarker([g.y, g.x], radius=3, color="#6b7785", fill=True).add_to(m)
        for p in pts:
            folium.Marker(p, icon=folium.Icon(color="red", icon="star")).add_to(m)
        with c2:
            out = show_map(m, "map_scn", 400)
        if out and out.get("last_clicked"):
            p = [round(out["last_clicked"]["lat"], 6), round(out["last_clicked"]["lng"], 6)]
            if p not in pts:
                pts.append(p)
                st.rerun()
        if not pts:
            st.info(t("need_pt"))
            return
        fs1 = fs0.copy()
        for lat, lon in pts:
            x, y = F.to_projected(lon, lat, fs0.grid.crs)
            fs1.add_point_facility(feat, float(x), float(y))
        s0 = ref_surface()
        s1 = predict_surface(b, fs1, base_ref)
        title = f"+{len(pts)} {facility_name(typ)}"
    d = s1 - s0
    pct = d / s0 * 100
    section(title)
    c1, c2, c3 = st.columns(3)
    c1.metric(t("mean_change"), f"{'+' if np.nanmean(d) > 0 else ''}{num(np.nanmean(d))} TL/m²", f"{np.nanmean(pct):+.2f} %")
    changed = np.abs(pct) > 0.5
    c2.metric(t("affected"), f"{num(changed.sum() * fs0.grid.res ** 2 / 1e6, 1)} km²")
    c3.metric(t("affected_mean"), f"{(np.nanmean(np.where(changed, pct, np.nan)) if changed.any() else 0):+.1f} %")
    m = base_map()
    lim = float(np.nanpercentile(np.abs(pct), 99.5)) or 1.0
    add_overlay(m, pct.astype("float32"), "diff", t("legend_diff"), vmax=lim)
    if kind != "emsal":
        for p in st.session_state.scn_pts:
            folium.Marker(p, icon=folium.Icon(color="red", icon="star")).add_to(m)
    show_map(m, "map_scn_res", 480)
    st.image(legend("diff", 0, lim, t("legend_diff")), width=420)
    lst = listings().copy()
    if kind == "emsal":
        lst = lst[lst.imar_group == imar0].copy()
        lst["emsal"], lst["imar_group"], lst["imar_durumu"] = e1, imar, imar
    X, _, _, _ = listings_features(lst, fs1, b["medians"])
    lst["senaryo_tl_m2"] = predict_tl(b, X)
    lst["change_%"] = (lst.senaryo_tl_m2 / lst.predicted_tl_m2 - 1) * 100
    section(t("scn_listings"))
    table(lst.reindex(lst["change_%"].abs().sort_values(ascending=False).index).head(15)[
        ["listing_id", "mahalle", "imar_durumu", "predicted_tl_m2", "senaryo_tl_m2", "change_%"]].round(1))
    st.session_state["scenario_result"] = {"title": title, "pct": pct, "s1": s1}
    st.download_button(t("scn_dl"), tif_bytes(pct, fs0, description=title), "scenario_change.tif", type="primary")


def page_index():
    s = ref_surface()
    idx, med = to_index(s)
    page_head(t("idx_title"), t("idx_lead", m=num(med), a=REF["area_m2"], i=imar_name(REF["imar_group"]),
                                     e=REF["emsal"]))
    mode = st.segmented_control(t("unit"), ["grid", "mah"], default="grid", key="idx_mode",
                                format_func=lambda k: t("u_grid" if k == "grid" else "u_mah")) or "grid"
    m = base_map()
    mah = mahalle_stats(s, get_stack(), median=med)
    if mode == "grid":
        add_overlay(m, idx, "index", t("lyr_index"))
    else:
        def sty(f):
            v = f["properties"]["price_index"]
            if v is None or np.isnan(v):
                return {"fillOpacity": 0, "weight": 0.5, "color": "#555"}
            k = int(np.digitize(v, INDEX_BINS[1:-1]))
            return {"fillColor": INDEX_COLORS[k], "fillOpacity": 0.78, "weight": 0.7, "color": "#333"}
        folium.GeoJson(mah[["name", "median_tl_m2", "price_index", "geometry"]].round(1), name=t("u_mah"),
                       style_function=sty,
                       tooltip=folium.GeoJsonTooltip(["name", "median_tl_m2", "price_index"],
                                                     aliases=["Mahalle", "TL/m²", t("price_index")])).add_to(m)
    left, right = st.columns([3, 2], gap="medium")
    with left:
        show_map(m, "map_index", 580)
        st.image(legend("index", 0, 1, t("legend_index")), width=460)
    with right:
        section(f"{t('u_mah')} · {t('price_index')}")
        table(mah.drop(columns="geometry").sort_values("price_index", ascending=False)
              [["name", "median_tl_m2", "price_index", "n_cells"]].round(1), height=560)


def page_upload():
    page_head(t("up_title"))
    U.LANG = lang()
    t1, t2, t3, t4 = st.tabs([t("tab_tpl"), t("tab_lst"), t("tab_fea"), t("tab_re")])
    with t1:
        st.markdown(t("tpl_lst"))
        c1, c2 = st.columns(2)
        c1.download_button("listing_template.csv", LISTING_TEMPLATE.to_csv(index=False).encode("utf-8-sig"),
                           "listing_template.csv")
        c2.download_button("listing_template.geojson", template_geojson(LISTING_TEMPLATE), "listing_template.geojson")
        st.dataframe(LISTING_TEMPLATE, hide_index=True)
        st.markdown(t("tpl_fea", l=", ".join(FEATURE_LAYERS)))
        c1, c2 = st.columns(2)
        c1.download_button("feature_template.csv", FEATURE_TEMPLATE.to_csv(index=False).encode("utf-8-sig"),
                           "feature_template.csv")
        c2.download_button("feature_template.geojson", template_geojson(FEATURE_TEMPLATE), "feature_template.geojson")
    with t2:
        f = st.file_uploader(t("file_lst"), type=["csv", "geojson", "json"], key="up_l")
        if f is not None:
            valid, errs, warns = validate_listings(f.name, f.getvalue())
            for e in errs:
                st.error(e)
            for w in warns:
                st.warning(w)
            if valid is not None and len(valid):
                st.success(t("n_valid", n=len(valid)))
                st.dataframe(valid, hide_index=True)
                if st.button(t("save_rows"), type="primary"):
                    old = uploaded_listings()
                    start = len(old)
                    valid["listing_id"] = [f"UPL{start + i:04d}" for i in range(1, len(valid) + 1)]
                    valid["coordinate_accuracy"] = valid.get("coordinate_accuracy", "uploaded")
                    pd.concat([old, valid], ignore_index=True).to_csv(UPLOADS / "uploaded_listings.csv", index=False)
                    st.cache_data.clear()
                    st.success(t("saved"))
        up = uploaded_listings()
        if len(up):
            st.write(t("n_uploaded", n=len(up)))
            if st.button(t("del_uploaded")):
                (UPLOADS / "uploaded_listings.csv").unlink()
                st.cache_data.clear()
                st.rerun()
    with t3:
        f = st.file_uploader(t("file_fea"), type=["csv", "geojson", "json"], key="up_f")
        if f is not None:
            valid, errs, warns = validate_features(f.name, f.getvalue())
            for e in errs:
                st.error(e)
            for w in warns:
                st.warning(w)
            if valid is not None and len(valid):
                st.dataframe(valid, hide_index=True)
                if st.button(t("add_layers"), type="primary"):
                    with st.spinner(t("recomputing")):
                        fs = get_stack()
                        for lay, grp in valid.groupby("layer"):
                            vl = FEATURE_LAYERS[lay]
                            g0 = F.read_vectors(vl)
                            add = gpd.GeoDataFrame({"id": [f"upload_{datetime.now():%Y%m%d%H%M%S}_{i}" for i in range(len(grp))],
                                                    "name": grp["name"].astype(str).values,
                                                    "basic_category": lay, "source": "uploaded"},
                                                   geometry=gpd.points_from_xy(grp.longitude, grp.latitude), crs=4326)
                            g1 = pd.concat([g0, add.to_crs(g0.crs)], ignore_index=True)
                            g1.to_file(VECTORS_PATH, layer=vl, driver="GPKG")
                            fs.data[fs.names.index(F.POI_LAYERS[vl])] = F.poi_distance(fs.grid, g1)
                        F.write_stack(fs.data, fs.grid)
                        st.cache_resource.clear()
                        st.cache_data.clear()
                    st.success(t("layers_ok"))
    with t4:
        cur = get_bundle(ver())
        up = uploaded_listings()
        st.markdown(t("active_model", m=cur["model_name"], v=cur["version"], d=cur["trained_at"], n=cur["n_train"],
                      u=len(up)))
        retune = st.checkbox(t("retune"), False)
        if st.button(t("retrain_btn"), type="primary", disabled=len(up) == 0):
            log = st.empty()
            lines = []

            def lg(s):
                lines.append(s)
                log.code("\n".join(lines[-12:]))
            with st.spinner(t("training")):
                before_surface = ref_surface()
                nb, rep = retrain(base_listings(), up, get_stack(), cur, retune=retune, log=lg)
                save_bundle(nb)
                st.session_state.model_version = nb["version"]
                st.session_state.last_report = rep
                st.session_state.before_surface = before_surface
            st.cache_data.clear()
            st.success(t("trained", v=nb["version"], d=nb["trained_at"]))
        rep = st.session_state.get("last_report")
        if rep:
            section(t("before_after"))
            b, a = rep["before"], rep["after"]
            tab = pd.DataFrame({f"{t('before')} (v{b['version']})": [b["n_train"], b["R2"], b["RMSE_TL_m2"], b["MAE_TL_m2"]],
                                f"{t('after')} (v{ver()})": [a["n_train"], a["R2"], a["RMSE_TL_m2"], a["MAE_TL_m2"]]},
                               index=[t("row_n"), t("row_r2"), "RMSE (TL/m²)", "MAE (TL/m²)"])
            st.dataframe(tab.round(3))
            if "on_new_listings" in rep:
                o = rep["on_new_listings"]
                st.write(t("on_new"))
                st.dataframe(pd.DataFrame({t("old_model"): o["old_model"], t("new_model"): o["new_model_oof"]}).round(3))
            if "before_surface" in st.session_state:
                s_new = ref_surface()
                s_old = st.session_state.before_surface
                lo, hi = float(np.nanpercentile(s_old, 2)), float(np.nanpercentile(s_old, 98))
                c1, c2 = st.columns(2)
                for col, arr, nm in ((c1, s_old, t("before")), (c2, s_new, t("after"))):
                    with col:
                        st.write(f"**{nm}** – median {num(np.nanmedian(arr))} TL/m²")
                        mm = base_map(10)
                        add_overlay(mm, arr, "value", nm, lo, hi)
                        show_map(mm, f"map_upd_{nm}", 360)
                st.image(legend("value", lo, hi, "TL/m²"), width=420)
        section(t("versions"))
        reg = load_registry()
        if reg:
            st.dataframe(pd.DataFrame(reg).drop(columns=["file"]), hide_index=True, width="stretch")
            vers = [r["version"] for r in reg]
            vsel = st.selectbox(t("switch_ver"), vers, index=vers.index(ver()) if ver() in vers else len(vers) - 1)
            if st.button(t("activate")):
                (MODELS / "ACTIVE").write_text(str(vsel), encoding="utf-8")
                st.session_state.model_version = vsel
                st.cache_data.clear()
                st.rerun()


def page_download():
    page_head(t("dl_title"))
    df = listings()
    s = ref_surface()
    idx, med = to_index(s)
    fs = get_stack()
    cl = ["listing_id", "mahalle", "imar_durumu", "area_m2", "price_tl", "unit_tl_m2", "predicted_tl_m2",
          "predicted_value_tl", "ask_vs_pred_%", "label", "value_class", "latitude", "longitude"]
    mah = mahalle_stats(s, fs, median=med)
    c1, c2, c3 = st.columns(3)
    with c1:
        section(t("dl_tables"))
        st.download_button(t("dl_lst_csv"), df[cl].round(2).to_csv(index=False).encode("utf-8-sig"),
                           "listing_valuations.csv", width="stretch")
        g = gpd.GeoDataFrame(df[cl].round(2), geometry=gpd.points_from_xy(df.longitude, df.latitude), crs=4326)
        st.download_button(t("dl_lst_geo"), g.to_json(ensure_ascii=False, default=str), "listing_valuations.geojson",
                           width="stretch")
    with c2:
        section(t("dl_maps"))
        st.download_button(t("dl_val"), tif_bytes(s, fs, description="TL/m2"), "land_value_tl_m2.tif", width="stretch")
        st.download_button(t("dl_idx"), tif_bytes(idx, fs, description="index"), "price_index.tif", width="stretch")
    with c3:
        section("Mahalle")
        st.download_button(t("dl_mah_geo"), mah.round(2).to_json(ensure_ascii=False), "mahalle_index.geojson",
                           width="stretch")
        st.download_button(t("dl_mah_csv"), mah.drop(columns="geometry").round(2).to_csv(index=False).encode("utf-8-sig"),
                           "mahalle_index.csv", width="stretch")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("listing_valuations.csv", df[cl].round(2).to_csv(index=False))
        z.writestr("land_value_tl_m2.tif", tif_bytes(s, fs))
        z.writestr("price_index.tif", tif_bytes(idx, fs))
        z.writestr("mahalle_index.geojson", mah.round(2).to_json(ensure_ascii=False))
        z.writestr("model_registry.json", json.dumps(load_registry(), indent=2, ensure_ascii=False))
        z.writestr("README.txt", f"{P['title']}\nModel v{ver()} – {datetime.now():%Y-%m-%d %H:%M}\n"
                                 "Guidance only – not an official appraisal. / Yalnızca yol göstericidir; resmî "
                                 "değerleme değildir.\n")
    st.download_button(f"📦 {t('dl_all')}", buf.getvalue(), "silivri_valuation_results.zip", type="primary")
    if "scenario_result" in st.session_state:
        sr = st.session_state.scenario_result
        st.download_button(t("dl_scn", t=sr["title"]), tif_bytes(sr["pct"], fs), "scenario.tif")
    table(df[cl].round(1))


def page_about():
    page_head(t("ab_title"))
    c1, c2, c3 = st.columns(3)
    for c, h, b in ((c1, "ab_data", "ab_data_txt"), (c2, "ab_feat", "ab_feat_txt"), (c3, "ab_models", "ab_models_txt")):
        with c:
            st.markdown(f'<div class="card"><div class="h">{t(h)}</div><div class="b">{md(t(b))}</div></div>',
                        unsafe_allow_html=True)
    p = OUTPUTS / "model_comparison.csv"
    if p.exists():
        section(t("ab_models"))
        mc = pd.read_csv(p)
        st.dataframe(mc.drop(columns=["Best parameters"]), hide_index=True, width="stretch")
        with st.expander("Best hyper-parameters" if lang() == "en" else "En iyi hiperparametreler"):
            st.dataframe(mc[["Model", "Best parameters"]], hide_index=True, width="stretch")
    sa = OUTPUTS / "spatial_autocorrelation.json"
    if sa.exists():
        j = json.loads(sa.read_text(encoding="utf-8"))
        st.markdown(t("ab_moran", i=j["morans_I"], z=j["z_score"], p=j["p_value_permutation"], w=j["weights"]))
    section(t("ab_figs"))
    imgs = [("lisa_map.png", "fig_lisa"), ("shap_beeswarm.png", "fig_shap"), ("obs_vs_pred.png", "fig_obs"),
            ("study_area_s2.png", "fig_s2"), ("cv_blocks.png", "fig_cv"), ("shap_importance.png", "fig_imp")]
    cs = st.columns(2)
    for i, (f, cap) in enumerate(imgs):
        if (FIGURES / f).exists():
            cs[i % 2].image(str(FIGURES / f), caption=t(cap))
    src = ROOT / "backend" / "layers" / "sources.json"
    if src.exists():
        with st.expander(t("ab_sources")):
            st.json(json.loads(src.read_text(encoding="utf-8")))


PAGES = {"overview": page_overview, "map": page_map, "fair": page_fair, "search": page_search,
         "filter": page_filter, "scenario": page_scenario, "index": page_index, "upload": page_upload,
         "download": page_download, "about": page_about}
ICONS = {"overview": "🏠", "map": "🗺️", "fair": "⚖️", "search": "🔎", "filter": "🎛️", "scenario": "🧪",
         "index": "📈", "upload": "📤", "download": "⬇️", "about": "ℹ️"}


def main():
    st.markdown(CSS, unsafe_allow_html=True)
    st.session_state.setdefault("lang", "en")
    st.session_state.setdefault("page", "overview")
    st.session_state.setdefault("basemap", "osm")
    with st.sidebar:
        st.markdown(f'<div class="brand"><div class="a">🗺️ Silivri Land Valuation</div>'
                    f'<div class="b">{esc(P["short_title"])} · Web GIS DSS</div></div>', unsafe_allow_html=True)
        st.radio(t("language"), list(LANGS), key="lang", format_func=LANGS.get, horizontal=True)
        with st.container(key="nav"):
            st.radio("nav", list(PAGES), key="page", label_visibility="collapsed",
                     format_func=lambda k: f"{ICONS[k]}  {t('nav_' + k)}")
        st.divider()
        st.selectbox(t("basemap"), BASEMAPS, key="basemap",
                     format_func=lambda k: t({"light": "bm_light", "osm": "bm_osm", "sat": "bm_sat", "none": "bm_none"}[k]))
        b = get_bundle(ver())
        names = "<br>".join(f"{esc(m['name'])} · {esc(m['student_no'])}" for m in P["members"])
        st.markdown(f'<div class="side-meta"><b>{t("members")}</b><br>{names}<br><br><b>{t("supervisor")}</b><br>'
                    f'{esc(P["supervisor"])}<br><br><b>{t("model_badge")}</b><br>{esc(b["model_name"])} v{b["version"]} · '
                    f'R² {num(b["cv_metrics"]["R2"], 3)}</div>', unsafe_allow_html=True)
    hero()
    PAGES[st.session_state.page]()
    footer()


main()
