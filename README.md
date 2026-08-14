# Big Data PySpark Projects

Colección de proyectos académicos de Big Data desarrollados con Python y PySpark. El repositorio reorganiza dos implementaciones ejecutables para mostrar prácticas de procesamiento distribuido, transformación de datos y generación de resultados analíticos.

Los proyectos fueron desarrollados durante la formación en Ingeniería Informática, dentro de la asignatura Big Data. Los datasets incluidos son ficticios y fueron creados con fines académicos; no contienen información personal ni datos reales.

## Proyectos

| Proyecto | Enfoque |
| --- | --- |
| [01 — Sales & Inventory Processing](./01-sales-inventory-processing/) | Limpieza de ventas, indicadores comerciales, inventario y carritos abandonados con DataFrames. |
| [02 — ETL & Query Optimization](./02-etl-query-optimization/) | ETL de CSV y JSON, clasificación transparente de texto, agregación mensual y almacenamiento Parquet particionado. |

## Conceptos aplicados

- Lectura de datos CSV y JSON.
- DataFrames, filtros, selección de columnas y expresiones de PySpark.
- Eliminación de duplicados y validación de transacciones.
- Agrupaciones, agregaciones y joins mediante claves comunes.
- Limpieza y normalización de texto con reglas explícitas.
- Formato columnar Parquet y particionamiento mensual.
- Ejecución local reproducible desde Windows PowerShell.

## Tecnologías

- Python
- Apache Spark
- PySpark
- CSV, JSON y Parquet

## Ejecución general

Desde PowerShell, ubicado en la raíz del repositorio:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& .\.venv\Scripts\Activate.ps1
python -m pip install -r .\requirements.txt
```

Después, sigue las instrucciones del README de cada proyecto. El segundo proyecto requiere además compilar su pequeño adaptador Java para escritura local de Parquet en Windows.

## Autor

Felipe Toro — [ToroFelipe17](https://github.com/ToroFelipe17)
