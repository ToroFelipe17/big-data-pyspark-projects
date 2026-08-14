# ETL & Query Optimization

Pipeline de PySpark que integra ventas estructuradas e interacciones en JSON, transforma texto libre con reglas transparentes y prepara un resumen mensual para consultas eficientes.

## Objetivo

Aplicar un proceso ETL sobre ventas, reseñas y comentarios, integrando datos estructurados y no estructurados mediante PySpark y preparando el resultado para consultas eficientes.

## ETL

### Extract

- Ventas desde `data/ventas.csv`.
- Interacciones desde `data/interacciones.json`.

### Transform

- Limpieza y normalización de texto.
- Clasificación de opiniones negativas mediante patrones explícitos.
- Identificación de categorías de problema: daño físico, batería, pantalla, entrega y funcionamiento.
- Detección de intención de compra mediante reglas visibles.
- Normalización de fecha, plataforma, dispositivo y navegador.
- Unión de agregaciones mediante `producto_id`.

### Load

- Resumen mensual por producto.
- Escritura en formato Parquet.
- Particionamiento por `periodo`, por ejemplo `results/resumen_mensual/periodo=2026-07/`.

## Optimización aplicada

El código implementa las siguientes técnicas:

- Filtros tempranos por estado de pago y período.
- Selección de columnas antes de las transformaciones.
- Agregación previa de ventas e interacciones antes de unirlas.
- Unión mediante la clave común `producto_id`.
- Almacenamiento columnar en Parquet.
- Particionamiento mensual por `periodo`.
- Consulta posterior limitada a la partición, columnas y opiniones negativas necesarias.

La ejecución verificada generó un archivo `.snappy.parquet`, coherente con la compresión Snappy utilizada por la configuración local de Spark. El script no fija manualmente ese codec; la evidencia proviene del artefacto generado durante la validación.

## Resultado de julio de 2026

La ejecución produce 11 ventas válidas, 16 interacciones y 11 opiniones negativas. El resumen final es:

| Producto | Ventas | Unidades | Ingresos | Opiniones negativas | Problema principal |
| --- | ---: | ---: | ---: | ---: | --- |
| Smartphone 5G | 2 | 2 | 999.980 | 3 | batería |
| Notebook Gamer | 1 | 1 | 899.990 | 3 | daño físico |
| Monitor 24 pulgadas | 2 | 3 | 569.970 | 3 | pantalla |
| Mouse Gamer | 3 | 9 | 179.910 | 1 | daño físico |
| Teclado Mecanico | 3 | 6 | 149.940 | 1 | funcionamiento |

## Ejecución en Windows PowerShell

Desde la raíz del repositorio, con el entorno virtual activado:

```powershell
Set-Location .\02-etl-query-optimization
powershell -ExecutionPolicy Bypass -File .\src\build_windows_localfs.ps1
python .\src\etl_query_optimization.py
```

El primer comando auxiliar compila `WindowsRawLocalFileSystem.java` contra los JAR de PySpark y genera localmente `src/windows-localfs.jar`. Ese artefacto está excluido por `.gitignore`; así el soporte específico de Windows permanece reproducible desde código fuente sin versionar un binario generado.

El resultado se escribe bajo `results/`, que también está excluido del repositorio porque se trata de un artefacto generado. La estructura se puede inspeccionar después de la ejecución con:

```powershell
Get-ChildItem -Recurse .\results
```
