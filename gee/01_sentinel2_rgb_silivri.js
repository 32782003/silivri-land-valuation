// =============================================================================
// CME434 Final Project – Study area visualisation in Google Earth Engine
// Sentinel-2 true-colour (RGB) image of Silivri (İstanbul) with the image date.
// Paste into https://code.earthengine.google.com and press Run.
// =============================================================================
var district = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM1_NAME', 'Istanbul'))
  .filter(ee.Filter.eq('ADM2_NAME', 'Silivri'));

// Most recent, least-cloudy summer scene (same date used in the project: 2026-07-27)
var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(district)
  .filterDate('2026-06-01', '2026-09-01')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 5))
  .sort('CLOUDY_PIXEL_PERCENTAGE');

var best = ee.Image(s2.first());
var date = ee.Date(best.get('system:time_start')).format('YYYY-MM-dd');
// Mosaic all tiles acquired on that date so the whole district is covered
var day = ee.Date(best.get('system:time_start'));
var img = s2.filterDate(day.advance(-1, 'hour'), day.advance(1, 'hour')).mosaic().clip(district.geometry().buffer(1500));

Map.centerObject(district, 11);
Map.addLayer(img, {bands: ['B4', 'B3', 'B2'], min: 0, max: 3000, gamma: 1.2}, 'Sentinel-2 RGB');
Map.addLayer(ee.Image().paint(district, 0, 2), {palette: 'yellow'}, 'Silivri boundary');

date.evaluate(function (d) {
  var label = ui.Label('Sentinel-2 L2A RGB (B4/B3/B2) – Silivri – image date: ' + d,
    {fontWeight: 'bold', fontSize: '14px', padding: '6px'});
  Map.add(ui.Panel([label], null, {position: 'bottom-left'}));
  print('Image date:', d);
});

// Optional: export the RGB image (for the report)
Export.image.toDrive({
  image: img.select(['B4', 'B3', 'B2']).visualize({min: 0, max: 3000, gamma: 1.2}),
  description: 'Silivri_S2_RGB', region: district.geometry().bounds(), scale: 10, maxPixels: 1e10
});
