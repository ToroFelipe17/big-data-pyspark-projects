# Sales & Inventory Processing

Pipeline local de PySpark para procesar datos comerciales y obtener indicadores de ventas, inventario y comportamiento de clientes.

## Objetivo

Procesar ventas, inventario y sesiones de carrito mediante DataFrames para transformar transacciones en indicadores útiles por producto.

## Funcionalidades

- Limpieza de ventas.
- Eliminación de duplicados por `venta_id`.
- Exclusión de transacciones con pago rechazado.
- Cálculo de unidades vendidas e ingresos.
- Agrupación de ventas por producto.
- Unión del resumen de ventas con el inventario.
- Detección de stock crítico cuando el stock actual es menor o igual al stock mínimo.
- Identificación y resumen de carritos abandonados con al menos diez minutos de inactividad.

## Flujo

```text
Datos → limpieza → transformación → agregación → unión → indicadores
```

## Tecnologías

- Python
- Apache Spark
- PySpark
- CSV
- DataFrames

## Resultados de la ejecución

Con los datos ficticios incluidos, el pipeline valida 11 ventas aprobadas y sin duplicados. El resumen por producto es:

| Producto | Unidades | Ingresos | Estado de stock |
| --- | ---: | ---: | --- |
| Mouse Gamer | 9 | 179.910 | CRITICO |
| Teclado Mecanico | 6 | 149.940 | DISPONIBLE |
| Monitor 24 pulgadas | 3 | 569.970 | DISPONIBLE |
| Notebook Gamer | 1 | 899.990 | CRITICO |
| Smartphone 5G | 2 | 999.980 | CRITICO |

También se detectan cinco sesiones abandonadas con el umbral configurado. Los mayores conteos de abandono corresponden a Mouse Gamer y Smartphone 5G, con dos sesiones cada uno.

## Ejecución en Windows PowerShell

Desde la raíz del repositorio, con el entorno virtual activado:

```powershell
python .\01-sales-inventory-processing\src\sales_inventory.py
```

El script lee los archivos de `data/` mediante una ruta relativa al propio script, por lo que no depende del directorio actual de PowerShell. Este proyecto muestra los resultados en consola y no versiona salidas generadas.
