# NoSQL Storage & Analytics

Proyecto técnico de almacenamiento NoSQL y analítica sobre un catálogo y transacciones sintéticas. El objetivo es comparar dos modelos orientados a consulta, cargarlos de forma reproducible y exponer sus resultados mediante un dashboard interactivo.

## Objetivo

Implementar una solución local que combine MongoDB para documentos flexibles, Cassandra para tablas diseñadas por consulta y Streamlit + Plotly para explorar ventas, clientes y productos. El proyecto incluye un benchmark controlado de inserciones y consultas equivalentes.

## Arquitectura y flujo

~~~
clientes/productos ──> MongoDB ─────┐
                                    ├──> Python/pandas ──> Streamlit + Plotly
transacciones ───────> Cassandra ───┘

dataset sintético ──> carga aislada ──> benchmark MongoDB/Cassandra
~~~

MongoDB conserva las colecciones clientes y productos. Cassandra mantiene las transacciones en tablas particionadas por cliente y por período mensual, de modo que las consultas no requieren joins ni ALLOW FILTERING.

## Stack

- Python, pandas y PyMongo.
- Apache Cassandra y Cassandra Python Driver.
- MongoDB.
- Streamlit y Plotly.
- Docker Compose como configuración alternativa de servicios.
- PowerShell para preparación y ejecución local.

## Estructura

~~~
03-nosql-storage-analytics/
├── dashboard/       # dashboard principal y vista de benchmark
├── data/            # catálogos y transacciones sintéticas pequeñas
├── results/         # benchmark validado y metadatos del entorno
├── scripts/         # generación, carga, verificación y operación local
├── tests/           # pruebas de reproducibilidad y datos obligatorios
├── docker-compose.yml
├── requirements.txt
└── schema.cql
~~~

Los directorios tools, runtime y .venv de la ejecución local se excluyen del repositorio. No se incluyen bases de datos materializadas ni logs.

## Reproducir y ejecutar

Desde esta carpeta, en PowerShell:

~~~powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
~~~

Para la ruta local validada, preparar Cassandra según scripts/setup_cassandra.ps1, iniciar los servicios y cargar los datos:

~~~powershell
.\scripts\setup_cassandra.ps1
.\scripts\start_databases.ps1
& .\.venv\Scripts\python.exe .\scripts\load_all.py
& .\.venv\Scripts\python.exe .\scripts\verify_databases.py
~~~

Iniciar el dashboard y el benchmark:

~~~powershell
& .\.venv\Scripts\python.exe -m streamlit run .\dashboard\app.py
& .\.venv\Scripts\python.exe .\scripts\benchmark.py
& .\.venv\Scripts\python.exe -m streamlit run .\dashboard\benchmark_app.py --server.port 8502
~~~

La configuración docker-compose.yml conserva una ruta alternativa para un entorno con Docker. La validación documentada en este portafolio corresponde a una instancia local de MongoDB y un nodo local de Cassandra en Windows.

## Evidencias y resultados verificables

Los resultados versionados en results/benchmark_results.csv y results/benchmark_environment.json corresponden a mediciones reales de una ejecución local: tres repeticiones de inserción y siete de consulta después de warm-up.

| Volumen | Operación | MongoDB (ms) | Cassandra (ms) |
| ---: | --- | ---: | ---: |
| 1.000 | Inserción | 12,943 | 197,561 |
| 1.000 | Consulta por cliente | 0,643 | 15,791 |
| 10.000 | Inserción | 110,581 | 1.638,829 |
| 10.000 | Consulta por cliente | 2,000 | 15,497 |
| 50.000 | Inserción | 722,981 | 7.710,193 |
| 50.000 | Consulta por cliente | 5,042 | 15,561 |

Las cifras describen este prototipo de un solo nodo y no representan el comportamiento general de un clúster productivo.

## Validación

~~~powershell
& .\.venv\Scripts\python.exe -m unittest discover -s .\tests -v
~~~

La prueba sin dependencias externas verifica reproducibilidad, identificadores obligatorios y consistencia entre cantidad, precio y total. La prueba de integración requiere que MongoDB y Cassandra estén activos.
