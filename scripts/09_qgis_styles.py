"""Step 9 – QGIS-ready outputs: a .qml style file next to every map layer.

QGIS loads a .qml with the same name automatically when the layer is added (drag & drop), so the maps open
with the project's colours and legends: land value, price index, mahalle index, LISA clusters, listing labels.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import rasterio  # noqa: E402
from matplotlib import colormaps, colors  # noqa: E402
from xml.sax.saxutils import quoteattr  # noqa: E402

from valuation.config import GRID_PRED_PATH, INDEX_PATH, MAPS, OUTPUTS, PUBLIC  # noqa: E402
from valuation.mapping import INDEX_BINS, INDEX_COLORS, INDEX_LABELS  # noqa: E402

HEAD = "<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>\n<qgis version=\"3.34\" styleCategories=\"AllStyleCategories\">\n"


def rgb(h, a=255):
    r, g, b = (int(x * 255) for x in colors.to_rgb(h))
    return f"{r},{g},{b},{a}"


def raster_qml(path, items, mode, vmin, vmax):
    body = "".join(f'      <item alpha="255" value="{v}" label={quoteattr(str(lab))} color="{c}"/>\n' for v, lab, c in items)
    xml = (HEAD + f' <pipe>\n  <rasterrenderer type="singlebandpseudocolor" band="1" opacity="0.85" alphaBand="-1" '
           f'classificationMin="{vmin}" classificationMax="{vmax}">\n   <rastershader>\n'
           f'    <colorrampshader colorRampType="{mode}" classificationMode="1" clip="0">\n{body}'
           '    </colorrampshader>\n   </rastershader>\n  </rasterrenderer>\n </pipe>\n</qgis>\n')
    Path(path).with_suffix(".qml").write_text(xml, encoding="utf-8")


def symbol(i, geom, color, size=2.4):
    if geom == "marker":
        lay = (f'<layer class="SimpleMarker" enabled="1" pass="0" locked="0"><Option type="Map">'
               f'<Option name="color" type="QString" value="{color}"/><Option name="name" type="QString" value="circle"/>'
               f'<Option name="size" type="QString" value="{size}"/><Option name="outline_color" type="QString" value="0,0,0,255"/>'
               f'<Option name="outline_width" type="QString" value="0.2"/></Option></layer>')
    else:
        lay = (f'<layer class="SimpleFill" enabled="1" pass="0" locked="0"><Option type="Map">'
               f'<Option name="color" type="QString" value="{color}"/><Option name="outline_color" type="QString" value="60,60,60,255"/>'
               f'<Option name="outline_width" type="QString" value="0.3"/><Option name="style" type="QString" value="solid"/></Option></layer>')
    return f'<symbol type="{geom}" name="{i}" alpha="1" clip_to_extent="1" force_rhr="0">{lay}</symbol>'


def categorized_qml(path, field, cats, geom="marker"):
    c = "".join(f'<category value={quoteattr(v)} symbol="{i}" label={quoteattr(v)} render="true"/>' for i, (v, _) in enumerate(cats))
    s = "".join(symbol(i, geom, rgb(col)) for i, (_, col) in enumerate(cats))
    xml = (HEAD + f'<renderer-v2 type="categorizedSymbol" attr="{field}" symbollevels="0" enableorderby="0">'
           f'<categories>{c}</categories><symbols>{s}</symbols></renderer-v2>\n</qgis>\n')
    Path(path).with_suffix(".qml").write_text(xml, encoding="utf-8")


def graduated_qml(path, field, bins, labels, cols, geom="fill"):
    r = "".join(f'<range lower="{lo}" upper="{hi}" symbol="{i}" label={quoteattr(lab)} render="true"/>'
                for i, (lo, hi, lab) in enumerate(zip(bins[:-1], bins[1:], labels)))
    s = "".join(symbol(i, geom, rgb(c, 200)) for i, c in enumerate(cols))
    xml = (HEAD + f'<renderer-v2 type="graduatedSymbol" attr="{field}" graduatedMethod="GraduatedColor" symbollevels="0">'
           f'<ranges>{r}</ranges><symbols>{s}</symbols></renderer-v2>\n</qgis>\n')
    Path(path).with_suffix(".qml").write_text(xml, encoding="utf-8")


# land value – continuous (turbo), 2–98 % stretch
with rasterio.open(GRID_PRED_PATH) as s:
    a = s.read(1)
lo, hi = (float(np.nanpercentile(a, q)) for q in (2, 98))
cm = colormaps["turbo"]
vals = np.linspace(lo, hi, 9)
raster_qml(GRID_PRED_PATH, [(round(v), f"{v:,.0f} TL/m²", colors.to_hex(cm(i / 8))) for i, v in enumerate(vals)],
           "INTERPOLATED", round(lo), round(hi))
# price index – discrete classes (upper bounds)
raster_qml(INDEX_PATH, [(ub if ub < 10_000 else "inf", lab, c) for ub, lab, c in zip(INDEX_BINS[1:], INDEX_LABELS, INDEX_COLORS)],
           "DISCRETE", 0, 400)
# mahalle index
graduated_qml(MAPS / "mahalle_price_index.geojson", "price_index", INDEX_BINS, INDEX_LABELS, INDEX_COLORS)
# LISA
categorized_qml(PUBLIC / "lisa_clusters.geojson", "lisa_cluster",
                [("High-High", "#d7191c"), ("Low-Low", "#2c7bb6"), ("High-Low", "#fdae61"), ("Low-High", "#abd9e9"),
                 ("Not significant", "#bdbdbd")])
# listings with predicted value + fair-price label
lv = pd.read_csv(OUTPUTS / "listing_valuation.csv")
lv = lv.rename(columns={"ask_vs_pred_%": "ask_vs_pred_pct"})
g = gpd.GeoDataFrame(lv, geometry=gpd.points_from_xy(lv.longitude, lv.latitude), crs=4326)
g.to_file(MAPS / "listing_valuation.geojson", driver="GeoJSON")
categorized_qml(MAPS / "listing_valuation.geojson", "label",
                [("Ucuz (underpriced)", "#1a9641"), ("Makul (fair)", "#2b83ba"), ("Pahalı (overpriced)", "#d7191c")])
print("QML styles written:", sorted(p.name for p in list(MAPS.glob("*.qml")) + list(PUBLIC.glob("*.qml"))))
