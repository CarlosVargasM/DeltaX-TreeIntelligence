# DeltaX-EarlyWarning
Sistema de alerta temprana y acción anticipatoria basado en información climática, satelital, agrícola y socioeconómica. Identifica amenazas futuras y facilita intervenciones preventivas para proteger agricultores, familias, comunidades y medios de vida.

## Evaluación de alertas

Con Python 3.10 o posterior, configura cada regla con el nombre de la métrica,
un límite numérico y la dirección. Usa `at_least` para activar la alerta al
alcanzar o superar el límite y `at_most` para activarla al alcanzar el límite o
caer por debajo de él. La observación y el límite deben usar la misma unidad.

```python
from alerts import Threshold, evaluate_alert

# Ejemplo con datos y umbrales sintéticos.
observations = {"temperatura_c": 35.0, "precipitacion_mm": 1.5}
rules = [
    Threshold("temperatura_c", 35.0, "at_least"),
    Threshold("precipitacion_mm", 2.0, "at_most"),
]

for rule in rules:
    result = evaluate_alert(rule, observations)
    print(rule.metric, result.status)
```

El resultado incluye la regla y el valor evaluado. El estado es `triggered` si
se activa la alerta, `clear` si no se alcanza la condición y `missing` si la
observación está ausente o es `None`. Los valores inválidos, como cadenas,
booleanos, NaN e infinitos, producen `ValueError`.

Ejecuta las pruebas locales con la biblioteca estándar de Python.

```sh
python3 -m unittest discover -s tests -v
```

[Metodología institucional](methodology.md). Motor de reglas y pronóstico en la terminal principal.
