// =============================================================================
// CME434 Final Project – Remote-sensing features around every listing point (GEE)
// Upload data/public/value_points_public.geojson as an asset first, then set ASSET below.
// Output: CSV with mean NDVI / NDBI / MNDWI / NDBI change / VIIRS night lights / elevation / slope /
//         built-up share / tree share / crop share in a buffer around each point.
// NOTE: the web application does NOT call GEE. The same features are computed offline from the
// stored layers (backend/layers) by scripts/01_download_layers.py and scripts/03_build_dataset.py.
// This script documents/reproduces them in GEE, and adds VIIRS night lights.
// =============================================================================
var ASSET = 'projects/YOUR_PROJECT/assets/value_points_public';
var pts = ee.FeatureCollection(ASSET);
var aoi = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM2_NAME', 'Silivri')).geometry().buffer(3000);

function s2median(start, end) {
  return ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(aoi).filterDate(start, end)
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 10))
    .map(function (i) {
      var scl = i.select('SCL');
      var ok = scl.neq(3).and(scl.neq(8)).and(scl.neq(9)).and(scl.neq(10));
      return i.updateMask(ok).divide(10000);
    }).median();
}
var s26 = s2median('2026-06-01', '2026-09-01');
var s19 = s2median('2019-06-01', '2019-09-01');
var ndvi = s26.normalizedDifference(['B8', 'B4']).rename('ndvi');
var ndbi = s26.normalizedDifference(['B11', 'B8']).rename('ndbi');
var mndwi = s26.normalizedDifference(['B3', 'B11']).rename('mndwi');
var ndbiChange = ndbi.subtract(s19.normalizedDifference(['B11', 'B8'])).rename('ndbi_change_2019_2026');

var viirs = ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG')
  .filterDate('2025-01-01', '2026-12-01').select('avg_rad').median().rename('viirs_ntl');
var dem = ee.ImageCollection('COPERNICUS/DEM/GLO30').select('DEM').filterBounds(aoi).mosaic()
  .setDefaultProjection('EPSG:4326', null, 30).rename('elevation_m');
var slope = ee.Terrain.slope(dem).rename('slope_deg');
var wc = ee.ImageCollection('ESA/WorldCover/v200').first();
var built = wc.eq(50).rename('builtup_share');
var tree = wc.eq(10).rename('tree_share');
var crop = wc.eq(40).rename('cropland_share');

var stack100 = ee.Image.cat([ndvi, ndbi, mndwi, ndbiChange, dem, slope]);
var stack500 = ee.Image.cat([built, tree, crop, viirs]);

var f100 = stack100.reduceRegions({collection: pts.map(function (f) { return f.buffer(100); }),
  reducer: ee.Reducer.mean(), scale: 10});
var f500 = stack500.reduceRegions({collection: pts.map(function (f) { return f.buffer(500); }),
  reducer: ee.Reducer.mean(), scale: 10});
var joined = ee.Join.inner().apply(f100, f500, ee.Filter.equals({leftField: 'listing_id', rightField: 'listing_id'}))
  .map(function (p) { return ee.Feature(p.get('primary')).copyProperties(ee.Feature(p.get('secondary'))); });

print('First rows', joined.limit(5));
Export.table.toDrive({collection: joined, description: 'silivri_gee_rs_features', fileFormat: 'CSV'});
Map.centerObject(aoi, 11);
Map.addLayer(ndvi.clip(aoi), {min: 0, max: 0.8, palette: ['white', 'green']}, 'NDVI 2026');
Map.addLayer(viirs.clip(aoi), {min: 0, max: 40, palette: ['black', 'yellow']}, 'VIIRS night lights');
