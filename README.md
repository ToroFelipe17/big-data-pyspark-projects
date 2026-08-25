# Big Data Projects

Portafolio técnico de cuatro proyectos que recorren procesamiento de datos, ETL, almacenamiento NoSQL y analítica de negocio. Cada carpeta contiene código, configuración, documentación de ejecución y resultados verificables de su propia implementación.

## Proyectos

| Proyecto | Enfoque |
| --- | --- |
| [01 — Sales & Inventory Processing](./01-sales-inventory-processing/) | Limpieza de ventas, indicadores comerciales, inventario y carritos abandonados con DataFrames. |
| [02 — ETL & Query Optimization](./02-etl-query-optimization/) | ETL de CSV y JSON, clasificación transparente de texto, agregación mensual y almacenamiento Parquet particionado. |
| [03 — NoSQL Storage & Analytics](./03-nosql-storage-analytics/) | Modelado orientado a consultas en MongoDB y Cassandra, dashboard Streamlit/Plotly y benchmark reproducible. |
| [04 — NoSQL Business Intelligence](./04-nosql-business-intelligence/) | Dataset Olist, modelo estrella, cargas NoSQL y preparación de análisis interactivo en Power BI y Tableau. |

## Conceptos aplicados

- Lectura de datos CSV y JSON.
- DataFrames, filtros, selección de columnas y expresiones de PySpark.
- Eliminación de duplicados y validación de transacciones.
- Agrupaciones, agregaciones y joins mediante claves comunes.
- Limpieza y normalización de texto con reglas explícitas.
- Formato columnar Parquet y particionamiento mensual.
- Modelado documental, índices y validación de colecciones en MongoDB.
- Diseño de tablas y particiones orientadas a consulta en Cassandra.
- Dashboards interactivos y análisis geográfico con Streamlit, Plotly, Power BI y Tableau.
- Ejecución local reproducible desde Windows PowerShell.

## Tecnologías

- Python
- Apache Spark
- PySpark
- MongoDB
- Apache Cassandra
- Streamlit y Plotly
- Power BI y Tableau
- CSV, JSON y Parquet

## Ejecución general

Desde PowerShell, ubicado en la raíz del repositorio:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& .\.venv\Scripts\Activate.ps1
python -m pip install -r .\requirements.txt
```

Después, sigue las instrucciones del README de cada proyecto. Los proyectos 03 y 04 documentan sus servicios, datos de entrada y validaciones específicas; los artefactos generados y los binarios de escritorio no forman parte del repositorio.

## Autor

Felipe Toro — [ToroFelipe17](https://github.com/ToroFelipe17)
