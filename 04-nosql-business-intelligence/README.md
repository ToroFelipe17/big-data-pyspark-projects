# NoSQL Business Intelligence

Proyecto técnico de NoSQL y Business Intelligence construido sobre el Brazilian E-Commerce Public Dataset by Olist. Integra un modelo estrella, cargas orientadas a consulta en MongoDB y Cassandra, medidas DAX y fuentes preparadas para dashboards interactivos en Power BI y Tableau.

## Objetivo

Transformar un dataset comercial real y anonimizado en un modelo analítico reproducible que permita explorar ventas, pedidos, clientes, productos, fechas y geografía mediante filtros, mapas y visualizaciones interactivas.

## Arquitectura y flujo

~~~
Olist CSV (descarga local)
        │
        ├──> validación de calidad y privacidad
        ├──> modelo estrella: fact_ventas + dimensiones
        ├──> MongoDB: clientes y productos con índices
        ├──> Cassandra: hechos particionados por consulta
        └──> Power BI / Tableau: medidas, mapas, filtros y dashboards
~~~

La tabla de hechos fact_ventas se relaciona con dim_cliente, dim_producto, dim_fecha y dim_geografia. MongoDB y Cassandra reciben proyecciones del modelo limpio; Power BI y Tableau consumen las fuentes procesadas generadas localmente.

## Stack

- Python, pandas y validaciones reproducibles.
- MongoDB y Apache Cassandra mediante Docker Compose.
- Power BI Desktop con modelo estrella y medidas DAX.
- Tableau Desktop con fuentes tabuladas, mapas y filtros.
- CSV, Parquet y TSV para intercambio local.

## Estructura

~~~
04-nosql-business-intelligence/
├── data/DATASET_SOURCE.md  # procedencia, versión y hash; datos no incluidos
├── nosql/                   # esquemas y Compose
├── scripts/                # modelo, validación, carga y exportaciones BI
├── powerbi/                # medidas DAX, modelo y guía de construcción
├── tableau/                # guía de construcción
├── results/                # conteos, validaciones y diccionario de datos
└── docs/evidence/final/    # selección de evidencias finales
~~~

Los datos raw/processed, los archivos .pbix y .twbx, caches, entornos virtuales y capturas archivadas se mantienen fuera del repositorio público.

## Datos, procedencia y licencia

El dataset Olist se descarga localmente desde la URL y el endpoint versionado descritos en data/DATASET_SOURCE.md. Ese archivo conserva la versión, fecha de acceso, hash SHA-256 y conteos esperados. No se redistribuye el ZIP de 44,7 MB ni las tablas completas: la ficha de Kaggle debe consultarse para las condiciones de uso vigentes; no se inventa una licencia no confirmada.

## Reproducir y ejecutar

1. Descargar la versión 2 del dataset desde la fuente documentada y extraer sus CSV originales en data/raw/olist_v2/.
2. Crear el entorno e instalar dependencias:

~~~powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
~~~

3. Construir y validar el modelo estrella:

~~~powershell
& .\.venv\Scripts\python.exe .\scripts\build_model.py
& .\.venv\Scripts\python.exe .\scripts\validate_data.py
~~~

4. Levantar los servicios NoSQL y verificar las cargas:

~~~powershell
docker compose -p ecomtech-bi-nosql -f .\nosql\docker-compose.yml up -d
& .\.venv\Scripts\python.exe .\scripts\load_nosql.py
& .\.venv\Scripts\python.exe .\scripts\verify_nosql.py
~~~

5. Generar las fuentes tabuladas para Tableau cuando se necesite:

~~~powershell
& .\.venv\Scripts\python.exe .\scripts\prepare_tableau_source.py
& .\.venv\Scripts\python.exe .\scripts\prepare_tableau_aggregate.py
~~~

Las instrucciones detalladas de construcción y verificación están en powerbi/POWER_BI_BUILD.md y tableau/TABLEAU_BUILD.md.

## Evidencias seleccionadas

- [Fuente Olist y hash](./docs/evidence/final/01_dataset_real_fuente_sha256.png)
- [Validación del hash local](./docs/evidence/final/02_dataset_sha256_terminal.png)
- [Consulta e índices MongoDB](./docs/evidence/final/03_mongodb_consulta.png) · [índices](./docs/evidence/final/04_mongodb_indices.png)
- [Esquema y consulta Cassandra](./docs/evidence/final/05_cassandra_esquema_primary_key.png) · [consulta por período](./docs/evidence/final/06_cassandra_consulta_periodo.png)
- [Power BI: páginas 1–3](./docs/evidence/final/07_powerbi_pagina_1.png) · [página 2](./docs/evidence/final/08_powerbi_pagina_2.png) · [página 3](./docs/evidence/final/09_powerbi_pagina_3.png)
- [Tableau general y filtrado](./docs/evidence/final/11_tableau_dashboard_1_general.png) · [São Paulo](./docs/evidence/final/12_tableau_dashboard_1_filtrado_sao_paulo.png)
- [Tableau mapa y categoría](./docs/evidence/final/13_tableau_mapa_individual.png) · [ventas por categoría](./docs/evidence/final/14_tableau_ventas_por_categoria.png)

## Resultados verificables

La validación versionada registra 112.650 líneas de venta, 96.096 clientes únicos, 32.951 productos, 774 fechas y 14.994 claves geográficas. Las reglas de unicidad, claves foráneas, montos, fechas y privacidad quedan resumidas en results/data_validation.json, cuyo campo all_checks_pass es true.

Las cargas verificadas registran 96.096 documentos de clientes, 32.951 documentos de productos y 112.650 filas de hechos en Cassandra. La moneda se conserva como BRL y no se aplica conversión externa.
