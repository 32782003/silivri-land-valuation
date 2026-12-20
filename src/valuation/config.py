"""Project configuration and paths."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PRIVATE = DATA / "private"          # raw listings (URL, ilan no) – never pushed to GitHub
PUBLIC = DATA / "public"            # model variables only
LAYERS = ROOT / "backend" / "layers"
MODELS = ROOT / "models"
OUTPUTS = ROOT / "outputs"
FIGURES = OUTPUTS / "figures"
MAPS = OUTPUTS / "maps"
TEMPLATES = ROOT / "templates"

for p in (PRIVATE, PUBLIC, LAYERS, MODELS, FIGURES, MAPS, TEMPLATES):
    p.mkdir(parents=True, exist_ok=True)


def _join_parts(folder: Path):
    """Large files may be shipped as <name>.part01, .part02 … – join them once on first use."""
    for first in folder.glob("*.part01"):
        target = first.with_suffix("")
        parts = sorted(folder.glob(target.name + ".part*"))
        if not target.exists():
            with open(target, "wb") as out:
                for part in parts:
                    out.write(part.read_bytes())
        for part in parts:
            part.unlink()


_join_parts(LAYERS)

STACK_PATH = LAYERS / "feature_stack.tif"
VECTORS_PATH = LAYERS / "vectors.gpkg"
ADMIN_PATH = LAYERS / "admin.gpkg"
GRID_PRED_PATH = MAPS / "land_value_tl_m2.tif"
INDEX_PATH = MAPS / "price_index.tif"


@lru_cache
def cfg() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def members_line() -> str:
    m = cfg()["project"]["members"]
    return ", ".join(f"{x['name']} ({x['student_no']})" for x in m)
