"""Interface texts in English and Turkish. t(key) returns the text in the active language."""
from __future__ import annotations

import streamlit as st

LANGS = {"en": "English", "tr": "Türkçe"}

T: dict[str, tuple[str, str]] = {  # key: (English, Türkçe)
    # ---- navigation
    "nav_overview": ("Overview", "Genel bakış"),
    "nav_map": ("Map & valuation", "Harita ve değer sorgu"),
    "nav_fair": ("Fair-price check", "Adil fiyat kontrolü"),
    "nav_search": ("Listing search", "İlan arama"),
    "nav_filter": ("Filter & explore", "Filtrele ve incele"),
    "nav_scenario": ("Scenario analysis", "Senaryo analizi"),
    "nav_index": ("Price index map", "Fiyat endeksi haritası"),
    "nav_upload": ("Data & model update", "Veri ve model güncelleme"),
    "nav_download": ("Downloads", "İndirmeler"),
    "nav_about": ("Methodology", "Yöntem"),
    "grp_analysis": ("ANALYSIS", "ANALİZ"),
    "grp_data": ("DATA & MODEL", "VERİ VE MODEL"),
    # ---- frame
    "members": ("Group members", "Grup üyeleri"),
    "supervisor": ("Supervisor", "Danışman"),
    "course": ("Course", "Ders"),
    "language": ("Language", "Dil"),
    "model_badge": ("Active model", "Aktif model"),
    "disclaimer": ("**Disclaimer:** results are for guidance only and are **not an official appraisal** by a licensed "
                   "valuation expert.",
                   "**Uyarı:** sonuçlar yalnızca yol gösterme amaçlıdır; lisanslı bir değerleme uzmanınca yapılmış "
                   "**resmî bir değerleme değildir**."),
    "offline_note": ("All processing runs on this backend. No external API is called; the basemap is optional.",
                     "Tüm işlemler bu sunucuda çalışır. Dış API çağrılmaz; altlık harita isteğe bağlıdır."),
    # ---- overview
    "ov_title": ("Land value decision support for Silivri", "Silivri için arazi değeri karar destek sistemi"),
    "ov_lead": ("A GIS and machine-learning system that estimates land value (TL/m²) for any location in Silivri, "
                "checks whether an asking price is fair and supports valuation, taxation, expropriation and planning.",
                "Silivri'de her konum için arazi değerini (TL/m²) tahmin eden, istenen fiyatın adil olup olmadığını "
                "kontrol eden ve değerleme, vergilendirme, kamulaştırma ve planlama kararlarını destekleyen bir CBS ve "
                "makine öğrenmesi sistemi."),
    "kpi_listings": ("Listings", "İlan"),
    "kpi_listings_sub": ("collected 1–3 Dec 2026", "1–3 Aralık 2026"),
    "kpi_median_ask": ("Median asking price", "Medyan istenen fiyat"),
    "kpi_median_pred": ("District median value", "İlçe medyan değeri"),
    "kpi_median_pred_sub": ("500 m² residential parcel", "500 m² konut imarlı parsel"),
    "kpi_r2": ("Model accuracy (R²)", "Model doğruluğu (R²)"),
    "kpi_r2_sub": ("spatial block CV", "mekânsal blok CV"),
    "kpi_rmse": ("Prediction error (RMSE)", "Tahmin hatası (RMSE)"),
    "kpi_moran": ("Moran's I", "Moran's I"),
    "kpi_moran_sub": ("strong spatial clustering", "güçlü mekânsal kümelenme"),
    "ov_what": ("What you can do", "Neler yapabilirsiniz"),
    "ov_f_map": ("Click anywhere on the map to get the predicted TL/m², price index and nearby listings.",
                 "Haritada herhangi bir noktaya tıklayın; tahmini TL/m², fiyat endeksi ve yakın ilanları görün."),
    "ov_f_fair": ("Compare an asking price with the model: underpriced, fair or overpriced (±15 %).",
                  "İstenen fiyatı modelle karşılaştırın: ucuz, makul veya pahalı (±%15)."),
    "ov_f_search": ("Find the best-value listings for a budget, area and zoning.",
                    "Bütçe, alan ve imara göre en iyi değerli ilanları bulun."),
    "ov_f_scn": ("Test scenarios: change zoning / emsal or add a metro station, park or school.",
                 "Senaryo deneyin: imar / emsal değiştirin, metro istasyonu, park veya okul ekleyin."),
    "ov_f_index": ("Read the land price index (district median = 100) by grid cell or mahalle.",
                   "Arazi fiyat endeksini (ilçe medyanı = 100) grid veya mahalle bazında inceleyin."),
    "ov_f_upload": ("Upload new listings or facilities, retrain the model and compare accuracy.",
                    "Yeni ilan veya tesis yükleyin, modeli yeniden eğitin, doğruluğu karşılaştırın."),
    "ov_map": ("Predicted land value", "Tahmini arazi değeri"),
    "ov_study": ("Study area – Sentinel-2, 27 Jul 2026", "Çalışma alanı – Sentinel-2, 27 Temmuz 2026"),
    "open": ("Open", "Aç"),
    # ---- common
    "basemap": ("Basemap (optional)", "Altlık harita (isteğe bağlı)"),
    "bm_none": ("None (offline)", "Yok (çevrimdışı)"),
    "bm_light": ("Light grey (Esri)", "Açık gri (Esri)"),
    "bm_osm": ("OpenStreetMap", "OpenStreetMap"),
    "bm_sat": ("Satellite (Esri)", "Uydu (Esri)"),
    "lyr_value": ("Predicted value (TL/m²)", "Tahmini değer (TL/m²)"),
    "lyr_index": ("Price index", "Fiyat endeksi"),
    "lyr_none": ("None", "Yok"),
    "raster_layer": ("Raster layer", "Raster katmanı"),
    "show_listings": ("Show listings", "İlanları göster"),
    "select_listing": ("Select a listing", "İlan seç"),
    "parcel_props": ("Parcel profile used for valuation", "Değerlemede kullanılan parsel özellikleri"),
    "imar": ("Zoning (imar)", "İmar durumu"),
    "area": ("Area (m²)", "Alan (m²)"),
    "emsal_known": ("Emsal (FAR) known", "Emsal biliniyor"),
    "emsal": ("Emsal / FAR (KAKS)", "Emsal (KAKS)"),
    "gabari": ("Height limit / gabari (m)", "Gabari (m)"),
    "unknown": ("Unknown", "Bilinmiyor"),
    "tapu": ("Title deed", "Tapu durumu"),
    "kimden": ("Seller", "Kimden"),
    "price": ("Asking price (TL)", "İstenen fiyat (TL)"),
    "lat": ("Latitude", "Enlem"),
    "lon": ("Longitude", "Boylam"),
    "legend_value": ("Predicted land value (TL/m²)", "Tahmini arazi değeri (TL/m²)"),
    "legend_index": ("Price index (district median = 100)", "Fiyat endeksi (ilçe medyanı = 100)"),
    "legend_diff": ("Change in predicted value (%)", "Tahmini değer değişimi (%)"),
    "outside": ("The location is outside the study area (Silivri).", "Konum çalışma alanının (Silivri) dışında."),
    # ---- map page
    "map_title": ("Map & valuation", "Harita ve değer sorgu"),
    "map_lead": ("Click any location on the map, or select a listing, to see the predicted value and details.",
                 "Tahmini değeri ve ayrıntıları görmek için haritada bir noktaya tıklayın veya bir ilan seçin."),
    "map_hint": ("Click on the map or select a listing.", "Haritaya tıklayın veya bir ilan seçin."),
    "clicked": ("Selected location", "Seçilen konum"),
    "pred_value": ("Predicted value", "Tahmini değer"),
    "price_index": ("Price index", "Fiyat endeksi"),
    "total_value": ("Estimated total", "Tahmini toplam"),
    "loc_features": ("Location features", "Konum öznitelikleri"),
    "nearest": ("Nearest listings", "En yakın ilanlar"),
    "listing": ("Listing", "İlan"),
    "vs_ask": ("vs. asking price", "istenen fiyata göre"),
    "label": ("Assessment", "Değerlendirme"),
    "details": ("Listing details", "İlan bilgileri"),
    # ---- fair page
    "fair_title": ("Fair-price check for buyers", "Alıcı için adil fiyat kontrolü"),
    "fair_lead": ("Compare an asking price with the model's estimate for the same parcel.",
                  "İstenen fiyatı aynı parsel için modelin tahminiyle karşılaştırın."),
    "source": ("Input", "Kaynak"),
    "src_existing": ("Existing listing", "Mevcut ilan"),
    "src_new": ("New listing (location + details)", "Yeni ilan (konum + bilgiler)"),
    "band": ("Fair-price band (± %)", "Adil fiyat aralığı (± %)"),
    "pick_loc": ("Click the map to set the location, or type coordinates.",
                 "Konumu haritaya tıklayarak seçin veya koordinat yazın."),
    "ask_m2": ("Asking price per m²", "İstenen birim fiyat"),
    "pred_m2": ("Predicted value per m²", "Tahmini birim değer"),
    "pred_total": ("Predicted total value", "Tahmini toplam değer"),
    "diff": ("Difference", "Fark"),
    "verdict": ("Verdict", "Sonuç"),
    "fair_rule": ("Asking price more than {b}% below the estimate → underpriced, more than {b}% above → overpriced, "
                  "otherwise fair. Fair range for this parcel: {lo} – {hi} TL.",
                  "İstenen fiyat tahminin %{b} altındaysa ucuz, %{b} üstündeyse pahalı, arada ise makul. "
                  "Bu parsel için adil aralık: {lo} – {hi} TL."),
    "asking": ("asking", "istenen"),
    # ---- search
    "search_title": ("Find listings by budget, area and zoning", "Bütçe, alan ve imara göre ilan arama"),
    "search_lead": ("Best value = lowest asking price relative to the model's estimate.",
                    "En iyi değer = istenen fiyatı tahmini değere göre en düşük olan ilan."),
    "budget": ("Budget (TL)", "Bütçe (TL)"),
    "n_best": ("Number of best options", "En iyi seçenek sayısı"),
    "n_match": ("{n} listings match the criteria.", "{n} ilan kriterlere uyuyor."),
    "best_options": ("Best-value options", "En iyi seçenekler"),
    "matching": ("Matching listings", "Uyan ilanlar"),
    "all": ("All", "Tümü"),
    # ---- filter
    "filter_title": ("Filter and explore listings and predictions", "İlanları ve tahminleri filtreleyip inceleyin"),
    "value_class": ("Value class (predicted, quintiles)", "Değer sınıfı (tahmin, beşte birlik)"),
    "color_by": ("Colour by", "Renklendirme"),
    "by_class": ("Value class", "Değer sınıfı"),
    "by_label": ("Price assessment", "Fiyat değerlendirmesi"),
    "show_surface": ("Show value surface", "Değer yüzeyini göster"),
    "selected": ("Selected listings", "Seçili ilan"),
    "by_imar": ("Summary by zoning", "İmar türüne göre özet"),
    # ---- scenario
    "scn_title": ("Scenario analysis", "Senaryo analizi"),
    "scn_lead": ("See how zoning / emsal changes or new facilities would change predicted land values.",
                 "İmar / emsal değişikliğinin veya yeni tesislerin tahmini değerleri nasıl değiştireceğini görün."),
    "scn_kind": ("Scenario", "Senaryo"),
    "scn_emsal": ("Zoning / emsal change", "İmar / emsal değişikliği"),
    "scn_fac": ("Add a facility", "Yeni tesis ekle"),
    "scn_emsal_note": ("Choose the current and the scenario zoning / emsal of the reference parcel (500 m²). The model "
                       "learns from the data: most listings have emsal ≤ 0.5, so very high emsal values add little.",
                       "Referans parselin (500 m²) mevcut ve senaryo imar / emsal değerlerini seçin. Model veriden "
                       "öğrenir: ilanların çoğunda emsal ≤ 0,5 olduğundan çok yüksek emsallerin etkisi sınırlıdır."),
    "cur_imar": ("Current zoning", "Mevcut imar"),
    "cur_emsal": ("Current emsal", "Mevcut emsal"),
    "new_imar": ("Scenario zoning", "Senaryo imarı"),
    "new_emsal": ("Scenario emsal", "Senaryo emsali"),
    "fac_type": ("Facility type", "Tesis türü"),
    "fac_click": ("Click the map to add one or more locations (grey dots = existing facilities).",
                  "Haritaya tıklayarak bir veya birkaç konum ekleyin (gri noktalar = mevcut tesisler)."),
    "clear_pts": ("Clear points", "Noktaları temizle"),
    "need_pt": ("Add at least one point on the map.", "Haritaya en az bir nokta ekleyin."),
    "mean_change": ("Mean change (district)", "Ortalama değişim (ilçe)"),
    "affected": ("Affected area (> 0.5 %)", "Etkilenen alan (> %0,5)"),
    "affected_mean": ("Mean change in affected area", "Etkilenen alanda ortalama"),
    "scn_listings": ("Effect on listings (15 largest changes)", "İlanlara etkisi (en çok değişen 15)"),
    "scn_dl": ("Download scenario result (GeoTIFF, % change)", "Senaryo sonucunu indir (GeoTIFF, % değişim)"),
    # ---- index
    "idx_title": ("Land price index", "Arazi fiyat endeksi"),
    "idx_lead": ("Predicted TL/m² of each 30 m cell divided by the district median (**{m} TL/m² = 100**). "
                 "Reference parcel: {a} m² {i}, emsal {e}.",
                 "Her 30 m hücrenin tahmini TL/m² değeri ilçe medyanına bölünmüştür (**{m} TL/m² = 100**). "
                 "Referans parsel: {a} m² {i}, emsal {e}."),
    "unit": ("Unit", "Birim"),
    "u_grid": ("Grid cell (30 m)", "Grid hücresi (30 m)"),
    "u_mah": ("Mahalle", "Mahalle"),
    # ---- upload
    "up_title": ("Data upload and model update", "Veri yükleme ve model güncelleme"),
    "tab_tpl": ("1 · Templates", "1 · Şablonlar"),
    "tab_lst": ("2 · New listings", "2 · Yeni ilanlar"),
    "tab_fea": ("3 · Feature data", "3 · Öznitelik verisi"),
    "tab_re": ("4 · Retrain model", "4 · Modeli yeniden eğit"),
    "tpl_lst": ("**Listing template** – required: `imar_durumu, area_m2, price_tl, latitude, longitude`; optional: "
                "`ilan_tarihi, mahalle, emsal, gabari, tapu_durumu, kimden`. Coordinates in WGS 84 (EPSG:4326) degrees.",
                "**İlan şablonu** – zorunlu: `imar_durumu, area_m2, price_tl, latitude, longitude`; isteğe bağlı: "
                "`ilan_tarihi, mahalle, emsal, gabari, tapu_durumu, kimden`. Koordinatlar WGS 84 (EPSG:4326) derece."),
    "tpl_fea": ("**Facility template** – `layer` ∈ {{{l}}}, `name`, `latitude`, `longitude`. Uploaded facilities "
                "update the matching distance layer (e.g. dist_transit_m) on the server.",
                "**Tesis şablonu** – `layer` ∈ {{{l}}}, `name`, `latitude`, `longitude`. Yüklenen tesisler ilgili "
                "mesafe katmanını (ör. dist_transit_m) sunucuda yeniden hesaplar."),
    "file_lst": ("Listings file (CSV or GeoJSON)", "İlan dosyası (CSV veya GeoJSON)"),
    "file_fea": ("Facility file (CSV or GeoJSON points)", "Tesis dosyası (CSV veya GeoJSON noktalar)"),
    "n_valid": ("{n} valid rows.", "{n} geçerli satır."),
    "save_rows": ("Save valid rows", "Geçerli satırları kaydet"),
    "saved": ("Saved. Continue with '4 · Retrain model'.", "Kaydedildi. '4 · Modeli yeniden eğit' sekmesine geçin."),
    "n_uploaded": ("Uploaded listings stored on the server: **{n}**", "Sunucuda kayıtlı yüklenmiş ilan: **{n}**"),
    "del_uploaded": ("Delete uploaded listings", "Yüklenen ilanları sil"),
    "add_layers": ("Add to layers and recompute features", "Katmanlara ekle ve öznitelikleri yeniden hesapla"),
    "recomputing": ("Recomputing distance layers …", "Mesafe katmanları yeniden hesaplanıyor …"),
    "layers_ok": ("Layers updated. Maps now use the new features; retrain the model in tab 4.",
                  "Katmanlar güncellendi. Haritalar yeni öznitelikleri kullanır; modeli 4. sekmede güncelleyin."),
    "active_model": ("Active model: **{m} v{v}** ({d}), trained on {n} listings. New uploaded listings: **{u}**.",
                     "Aktif model: **{m} v{v}** ({d}), {n} ilanla eğitildi. Yeni yüklenen ilan: **{u}**."),
    "retune": ("Also re-tune hyper-parameters (RF / XGBoost / LightGBM, ~1 min)",
               "Hiperparametreleri de yeniden ayarla (RF / XGBoost / LightGBM, ~1 dk)"),
    "retrain_btn": ("Retrain model and update maps", "Modeli yeniden eğit ve haritaları güncelle"),
    "training": ("Training with spatial block cross-validation …", "Mekânsal blok çapraz doğrulamayla eğitiliyor …"),
    "trained": ("New model v{v} saved and activated ({d}).", "Yeni model v{v} kaydedildi ve etkinleştirildi ({d})."),
    "before_after": ("Accuracy before / after the update", "Güncelleme öncesi / sonrası doğruluk"),
    "before": ("Before", "Önce"),
    "after": ("After", "Sonra"),
    "row_n": ("Training listings", "Eğitim ilan sayısı"),
    "row_r2": ("R² (spatial CV)", "R² (mekânsal CV)"),
    "on_new": ("Error on the uploaded listings:", "Yüklenen ilanlar üzerindeki hata:"),
    "old_model": ("Previous model", "Önceki model"),
    "new_model": ("New model (CV)", "Yeni model (CV)"),
    "versions": ("Model versions", "Model sürümleri"),
    "switch_ver": ("Switch active version", "Aktif sürümü değiştir"),
    "activate": ("Activate this version", "Bu sürümü etkinleştir"),
    # ---- download
    "dl_title": ("Download valuation results", "Değerleme sonuçlarını indir"),
    "dl_lst_csv": ("Listing valuations (CSV)", "İlan değerlemeleri (CSV)"),
    "dl_lst_geo": ("Listing valuations (GeoJSON)", "İlan değerlemeleri (GeoJSON)"),
    "dl_val": ("Land value map (GeoTIFF, TL/m², 30 m)", "Değer haritası (GeoTIFF, TL/m², 30 m)"),
    "dl_idx": ("Price index (GeoTIFF, median = 100)", "Fiyat endeksi (GeoTIFF, medyan = 100)"),
    "dl_mah_geo": ("Mahalle index (GeoJSON)", "Mahalle endeksi (GeoJSON)"),
    "dl_mah_csv": ("Mahalle index (CSV)", "Mahalle endeksi (CSV)"),
    "dl_all": ("All results (ZIP)", "Tüm sonuçlar (ZIP)"),
    "dl_scn": ("Last scenario: {t} (GeoTIFF)", "Son senaryo: {t} (GeoTIFF)"),
    "dl_tables": ("Tables", "Tablolar"),
    "dl_maps": ("Maps", "Haritalar"),
    # ---- about
    "ab_title": ("Methodology, data and models", "Yöntem, veri ve modeller"),
    "ab_data": ("Data", "Veri"),
    "ab_data_txt": ("300 *Satılık Arsa* listings collected manually between 1 and 3 December 2026 (emlakjet.com, "
                    "remax.com.tr, sahibinden.com). Label: `unit_tl_m2 = price / m²`. No seller names or phone numbers "
                    "were stored; listing numbers and URLs are kept only in the private report appendix.",
                    "1–3 Aralık 2026 tarihleri arasında elle toplanan 300 *Satılık Arsa* ilanı (emlakjet.com, "
                    "remax.com.tr, sahibinden.com). Etiket: `unit_tl_m2 = fiyat / m²`. Satıcı adı ve telefonu "
                    "kaydedilmedi; ilan numaraları ve URL'ler yalnızca raporun özel ekinde tutulur."),
    "ab_feat": ("Features (36)", "Öznitelikler (36)"),
    "ab_feat_txt": ("Ad details (zoning, emsal, gabari, area, title deed, seller) · Remote sensing (Sentinel-2 NDVI, "
                    "NDBI, MNDWI, built-up change 2019→2026; Copernicus DEM elevation and slope; ESA WorldCover "
                    "built-up / tree / cropland share) · Accessibility (Overture Maps: OpenStreetMap roads, coast and rivers; Overture "
                    "Places for transit, schools, hospitals, parks and universities; distances and road density). All layers "
                    "are stored on a 30 m grid on the backend.",
                    "İlan bilgileri (imar, emsal, gabari, alan, tapu, kimden) · Uzaktan algılama (Sentinel-2 NDVI, "
                    "NDBI, MNDWI, 2019→2026 yapılaşma değişimi; Copernicus DEM yükseklik ve eğim; ESA WorldCover "
                    "yapılaşma / orman / tarım payı) · Erişilebilirlik (Overture Maps: OpenStreetMap yol, kıyı ve dere; "
                    "toplu taşıma, okul, hastane, park ve üniversite için Overture Places; mesafeler ve yol yoğunluğu). Tüm katmanlar "
                    "sunucuda 30 m gridde saklanır."),
    "ab_models": ("Models", "Modeller"),
    "ab_models_txt": ("Random Forest, XGBoost and LightGBM (+ Ridge baseline), each tuned over 5 hyper-parameter sets "
                      "and evaluated with 3 km × 3 km spatial block cross-validation (5 folds). Target log(TL/m²); "
                      "metrics on the TL/m² scale.",
                      "Random Forest, XGBoost ve LightGBM (+ Ridge temel model); her biri 5 hiperparametre setiyle "
                      "ayarlandı ve 3 km × 3 km mekânsal blok çapraz doğrulamayla (5 kat) değerlendirildi. Hedef "
                      "log(TL/m²); metrikler TL/m² ölçeğinde."),
    "ab_moran": ("**Global Moran's I** = {i} (z = {z}, p = {p}, {w}): land value is significantly clustered in space.",
                 "**Global Moran's I** = {i} (z = {z}, p = {p}, {w}): arazi değeri mekânsal olarak anlamlı biçimde "
                 "kümelenmiştir."),
    "ab_figs": ("Figures", "Şekiller"),
    "ab_sources": ("Layer sources (sources.json)", "Katman kaynakları (sources.json)"),
    "fig_lisa": ("LISA cluster map", "LISA küme haritası"),
    "fig_shap": ("SHAP – best model", "SHAP – en iyi model"),
    "fig_obs": ("Observed vs predicted (spatial CV)", "Gözlenen – tahmin (mekânsal CV)"),
    "fig_s2": ("Sentinel-2 RGB", "Sentinel-2 RGB"),
    "fig_cv": ("Spatial CV blocks", "Mekânsal CV blokları"),
    "fig_imp": ("SHAP importance", "SHAP önem sırası"),
}

IMAR_EN = {"Tarla / Arazi": "Field / farmland", "Bağ & Bahçe": "Vineyard & orchard", "Villa İmarlı": "Villa zoning",
           "Konut İmarlı": "Residential zoning", "Ticari İmarlı": "Commercial zoning",
           "Sanayi / Depo": "Industrial / storage", "Diğer İmarlı": "Other zoned", "Bilinmiyor": "Unknown"}
LABEL = {"Ucuz (underpriced)": ("Underpriced", "Ucuz"), "Makul (fair)": ("Fair", "Makul"),
         "Pahalı (overpriced)": ("Overpriced", "Pahalı")}
CLASSES = {"Çok düşük": ("Very low", "Çok düşük"), "Düşük": ("Low", "Düşük"), "Orta": ("Medium", "Orta"),
           "Yüksek": ("High", "Yüksek"), "Çok yüksek": ("Very high", "Çok yüksek")}
FACILITY_EN = {"Metro / raylı sistem istasyonu": "Metro / rail station", "Park / yeşil alan": "Park / green space",
               "Okul": "School", "Hastane": "Hospital", "Üniversite": "University"}
TAPU_EN = {"Müstakil Tapulu": "Individual title", "Hisseli Tapu": "Shared title"}
KIMDEN_EN = {"Emlak Ofisinden": "Real-estate agent", "Sahibinden": "Owner"}

COLS = {  # dataframe column display names
    "listing_id": ("ID", "ID"), "mahalle": ("Mahalle", "Mahalle"), "imar_durumu": ("Zoning", "İmar"),
    "imar_group": ("Zoning group", "İmar grubu"), "area_m2": ("Area m²", "Alan m²"), "price_tl": ("Price TL", "Fiyat TL"),
    "unit_tl_m2": ("Asking TL/m²", "İstenen TL/m²"), "predicted_tl_m2": ("Predicted TL/m²", "Tahmini TL/m²"),
    "predicted_value_tl": ("Predicted value TL", "Tahmini değer TL"), "ask_vs_pred_%": ("Ask vs pred. %", "Fark %"),
    "label": ("Assessment", "Değerlendirme"), "value_class": ("Value class", "Değer sınıfı"),
    "tapu_durumu": ("Title deed", "Tapu"), "km": ("km", "km"), "senaryo_tl_m2": ("Scenario TL/m²", "Senaryo TL/m²"),
    "change_%": ("Change %", "Değişim %"), "name": ("Name", "Ad"), "median_tl_m2": ("Median TL/m²", "Medyan TL/m²"),
    "price_index": ("Index", "Endeks"), "n_cells": ("Cells", "Hücre"), "latitude": ("Lat", "Enlem"),
    "longitude": ("Lon", "Boylam"), "n": ("Listings", "İlan"), "ask_med": ("Median asking TL/m²", "Medyan istenen TL/m²"),
    "pred_med": ("Median predicted TL/m²", "Medyan tahmini TL/m²"),
}


def lang() -> str:
    return st.session_state.get("lang", "en")


def t(key: str, **kw) -> str:
    en, tr = T[key]
    s = en if lang() == "en" else tr
    return s.format(**kw) if kw else s


def imar_name(g) -> str:
    return IMAR_EN.get(g, g) if lang() == "en" else g


def label_name(v) -> str:
    v = str(v)
    return LABEL[v][0 if lang() == "en" else 1] if v in LABEL else v


def class_name(v) -> str:
    v = str(v)
    return CLASSES[v][0 if lang() == "en" else 1] if v in CLASSES else v


def facility_name(v) -> str:
    return FACILITY_EN.get(v, v) if lang() == "en" else v


def tapu_name(v) -> str:
    return TAPU_EN.get(v, v) if lang() == "en" else v


def kimden_name(v) -> str:
    return KIMDEN_EN.get(v, v) if lang() == "en" else v


def cols(df):
    """Rename columns for display and translate category values."""
    out = df.copy()
    if "label" in out:
        out["label"] = out["label"].map(label_name)
    if "value_class" in out:
        out["value_class"] = out["value_class"].map(class_name)
    if "imar_group" in out:
        out["imar_group"] = out["imar_group"].map(imar_name)
    i = 0 if lang() == "en" else 1
    return out.rename(columns={k: v[i] for k, v in COLS.items()})


def num(x, d=0) -> str:
    """Number with the locale's thousands separator (1,234 in English, 1.234 in Turkish)."""
    try:
        s = f"{float(x):,.{d}f}"
    except (TypeError, ValueError):
        return str(x)
    if lang() == "tr":
        s = s.replace(",", "§").replace(".", ",").replace("§", ".")
    return s


FEAT = {  # location feature display names
    "ndvi_100m": ("NDVI (100 m mean)", "NDVI (100 m ortalama)"),
    "ndbi_100m": ("NDBI built-up index (100 m)", "NDBI yapılaşma indeksi (100 m)"),
    "mndwi_100m": ("MNDWI water index (100 m)", "MNDWI su indeksi (100 m)"),
    "ndbi_change_2019_2026": ("Built-up change 2019→2026", "Yapılaşma değişimi 2019→2026"),
    "elevation_m": ("Elevation (m)", "Yükseklik (m)"),
    "slope_deg": ("Slope (°)", "Eğim (°)"),
    "builtup_share_500m": ("Built-up share (500 m)", "Yapılaşma payı (500 m)"),
    "tree_share_500m": ("Tree cover share (500 m)", "Ağaç örtüsü payı (500 m)"),
    "cropland_share_500m": ("Cropland share (500 m)", "Tarım alanı payı (500 m)"),
    "dist_centre_m": ("Distance to centre (m)", "Merkeze uzaklık (m)"),
    "dist_motorway_m": ("Distance to motorway (m)", "Otoyola uzaklık (m)"),
    "dist_main_road_m": ("Distance to main road (m)", "Ana yola uzaklık (m)"),
    "dist_any_road_m": ("Distance to any road (m)", "En yakın yola uzaklık (m)"),
    "road_density_1km": ("Road density (1 km radius)", "Yol yoğunluğu (1 km yarıçap)"),
    "dist_transit_m": ("Distance to transit (m)", "Toplu taşımaya uzaklık (m)"),
    "dist_school_m": ("Distance to school (m)", "Okula uzaklık (m)"),
    "dist_hospital_m": ("Distance to hospital (m)", "Hastaneye uzaklık (m)"),
    "dist_park_m": ("Distance to park (m)", "Parka uzaklık (m)"),
    "dist_university_m": ("Distance to university (m)", "Üniversiteye uzaklık (m)"),
    "dist_coast_m": ("Distance to coast (m)", "Kıyıya uzaklık (m)"),
    "dist_river_m": ("Distance to river (m)", "Dereye uzaklık (m)"),
}


def feat_name(k) -> str:
    return FEAT[k][0 if lang() == "en" else 1] if k in FEAT else k
