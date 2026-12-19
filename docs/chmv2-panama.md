# CHMv2 Panamá — conexión a EarthEngine

Fuente permanente: https://github.com/CarlosVargasM/DeltaX-EarthEngine/tree/main/data/chmv2/panama.
Meta/WRI CHMv2 CC BY 4.0; altura entera en metros, CRS EPSG:3857. La partición SQL incluye las tres geometrías operacionales PA-PNM-01, PA-ANCON-01 y PA-BIOMUSEO-01, las alturas nativas y su validez.
El workflow restaura la base desde la rama principal de EarthEngine, verifica hashes, ejecuta el motor existente de segmentación y auditoría, y publica los resultados en `data/trees.json`. No depende de artefactos ni identificadores de ejecuciones. No obtiene datos satelitales del proveedor.
Los máximos regionales son copas candidatas; no se confirma un censo físico ni se asignan especies o edades individuales.
