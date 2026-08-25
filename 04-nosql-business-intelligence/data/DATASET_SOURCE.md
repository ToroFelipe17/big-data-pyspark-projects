# Fuente del dataset

## Identificación

- **Nombre:** Brazilian E-Commerce Public Dataset by Olist
- **Proveedor publicado:** olistbr, Kaggle
- **URL:** https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- **Endpoint de descarga utilizado:** https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce?datasetVersionNumber=2
- **Fecha de acceso:** 2026-08-23 (America/Santiago)
- **Versión descargada:** datasetVersionNumber=2
- **Hash SHA-256 del ZIP:** `967E41E04FC306FE604E2A693F488995A8B41E5047418F8A5C8E4ABD6DECA784`

## Archivos originales conservados

El ZIP original está en `data/raw/olist_brazilian_ecommerce_v2.zip` y fue descomprimido sin modificación en `data/raw/olist_v2/`. No se editan ni sobrescriben estos archivos.

| Archivo | Filas originales | Columnas |
|---|---:|---:|
| olist_orders_dataset.csv | 99.441 | 8 |
| olist_order_items_dataset.csv | 112.650 | 7 |
| olist_customers_dataset.csv | 99.441 | 5 |
| olist_products_dataset.csv | 32.951 | 9 |
| olist_order_payments_dataset.csv | 103.886 | 5 |
| olist_order_reviews_dataset.csv | 99.224 | 7 |
| olist_sellers_dataset.csv | 3.095 | 4 |
| olist_geolocation_dataset.csv | 1.000.163 | 5 |
| product_category_name_translation.csv | 71 | 2 |

Las cantidades fueron contadas desde los archivos físicos conservados y se vuelven a verificar con `scripts/validate_data.py`. El detalle reproducible también queda en `results/model_counts.json` y `results/data_validation.json`.

## Uso en el proyecto

Se utiliza el dataset completo para el modelo analítico y las tablas limpias. No se aplica una muestra para Power BI/Tableau. MongoDB y Cassandra reciben proyecciones de las tablas limpias para las consultas NoSQL. La moneda original, BRL, se conserva sin conversión.

## Licencia y anonimización

La ficha de Kaggle debe consultarse para la licencia vigente y sus condiciones; no se inventa una licencia cuando la descarga/API no la expone de forma inequívoca. La descripción pública indica que los datos comerciales fueron anonimizados y que los textos identificadores fueron reemplazados. Este proyecto no agrega datos personales reales ni publica el dataset.
