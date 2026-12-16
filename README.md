# DeltaX-TreeIntelligence | Panamá

Proyecto independiente de análisis de árboles en Cerro Ancón, Parque Natural Metropolitano y Biomuseo y Parque. Usar maestros canónicos en lectura. Verificado PA-BIOMUSEO-01 en MRV; localizar las otras dos geometrías antes del cálculo.

Fuente prioritaria: Meta/WRI CHMv2, DINOv3, datos CC BY 4.0, aproximadamente 1.2 m de espaciado al ecuador, alturas enteras en metros. https://registry.opendata.aws/dataforgood-fb-forestsv2/ . V1 alternativa: https://datasets.wri.org/datasets/meta-tree-canopy-height . Cobertura de cada área y fechas pendientes de verificación. No es LiDAR medido ni inventario individual.

Motor local tree_engine.py detecta candidatos por máximos locales y calcula estadísticas de altura/cobertura sobre grillas suministradas. Umbral de altura y separación se requieren explícitos, sin valores predeterminados; se registran junto con los resultados; no requieren calibración ni validación de campo adicional. Detección y georreferenciación integradas; conectar los componentes disponibles de copas, especies, crecimiento y 3D. Publicar estimaciones identificadas como tales. No reactivar descargas de MRV, EarthEngine o LiDAR; no duplicar archivos de origen. No datos ficticios.

EarlyWarning anterior preservado en legacy-earlywarning-20261216. Estado: integración y ejecución técnica; resultados territoriales pendientes de datos disponibles.
