# Fuente CHMv2 y alcance Panamá

Fuente: https://registry.opendata.aws/dataforgood-fb-forestsv2/
Prefijo público: s3://dataforgood-fb-data/forests/v2/global/dinov3_global_chm_v2_ml3/
Licencia CC BY 4.0. Índice tiles.geojson y archivos COG chm/<quadkey>.tif. Alturas enteras en metros; EPSG:3857; espaciado nominal 1.2 m al ecuador; respetar máscara y fecha de observación. Usar ventanas raster y geometrías canónicas, no descargar mosaico global.
Áreas: PA-PNM-01, PA-ANCON-01, PA-BIOMUSEO-01, identificadores confirmados en EarthEngine .github/workflows/panama-native-terrain.yml.
Pendiente: recuperar polígonos exactos, comprobar intersección con índice y disponibilidad COG. No confundir identificación de territorio con disponibilidad de su geometría. No reactivar otros motores.
