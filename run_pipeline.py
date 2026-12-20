"""Run the whole analysis pipeline with one command (Windows, macOS, Linux):

    python run_pipeline.py            # uses the stored layers, re-runs every analysis step
    python run_pipeline.py --download # also re-downloads the open data layers (internet needed, ~2 min)

Then start the web application:  streamlit run app/app.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    ("01_download_layers.py", "Açık veri katmanlarını indir (Sentinel-2, DEM, WorldCover, OSM)"),
    ("02_prepare_listings.py", "İlanları value_points katmanına dönüştür"),
    ("03_build_dataset.py", "30 m öznitelik yığını + regresyon veri seti"),
    ("04_spatial_autocorrelation.py", "Global Moran's I + LISA"),
    ("05_train_models.py", "RF / XGBoost / LightGBM, ayar, mekânsal CV, SHAP"),
    ("06_predict_map.py", "30 m değer haritası + fiyat endeksi"),
    ("07_study_area_figure.py", "Sentinel-2 çalışma alanı görseli"),
    ("08_data_dictionary.py", "data_dictionary.md"),
    ("09_qgis_styles.py", "QGIS stil dosyaları (.qml)"),
]

download = "--download" in sys.argv or not any((ROOT / "backend/layers").glob("feature_stack.tif*"))   # .part01 … are joined by config.py
has_private = (ROOT / "data/private/Silivri_Satilik_Arsa_GIS_Dataset.xlsx").exists()
for script, title in STEPS:
    if script.startswith("01") and not download:
        continue
    if script.startswith("02") and not has_private:
        print("• 02 atlandı: data/private/ içinde ham Excel yok (public veriler kullanılıyor)")
        continue
    extra = ["--rebuild"] if script.startswith("03") and download else []
    print(f"\n▶ {script} – {title}")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *extra], cwd=ROOT)
    if r.returncode != 0:
        sys.exit(f"✗ {script} başarısız oldu (çıkış kodu {r.returncode})")
print("\n✓ Tamamlandı. Uygulamayı başlatmak için:  streamlit run app/app.py")
