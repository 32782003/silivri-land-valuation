<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="AllStyleCategories">
 <pipe>
  <rasterrenderer type="singlebandpseudocolor" band="1" opacity="0.85" alphaBand="-1" classificationMin="0" classificationMax="400">
   <rastershader>
    <colorrampshader colorRampType="DISCRETE" classificationMode="1" clip="0">
      <item alpha="255" value="50" label="&lt; 50" color="#2c7bb6"/>
      <item alpha="255" value="75" label="50–75" color="#64a5cd"/>
      <item alpha="255" value="90" label="75–90" color="#abd9e9"/>
      <item alpha="255" value="110" label="90–110" color="#ffffbf"/>
      <item alpha="255" value="125" label="110–125" color="#fee090"/>
      <item alpha="255" value="150" label="125–150" color="#fdae61"/>
      <item alpha="255" value="200" label="150–200" color="#f46d43"/>
      <item alpha="255" value="inf" label="&gt; 200" color="#a50026"/>
    </colorrampshader>
   </rastershader>
  </rasterrenderer>
 </pipe>
</qgis>
