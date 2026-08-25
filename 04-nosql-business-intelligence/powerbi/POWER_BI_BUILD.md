# Guía de construcción y verificación de Power BI Desktop

## Carga

1. Abrir Power BI Desktop.
2. Obtener datos > Texto/CSV y cargar los cinco archivos de `data/processed`.
3. En la implementación realizada, las tablas quedaron como `fact_ventas`, `dim_cliente`, `dim_producto`, `dim_fecha` y `dim_geografia`.
4. En la vista Modelo, crear las relaciones descritas en `model_schema.json`, todas 1:* y con filtro único desde la dimensión hacia la tabla de hechos.
5. La tabla de fecha cargada es `dim_fecha`; su campo `Fecha` se utilizó en el eje temporal y en el segmentador.
6. Las medidas se crearon dentro de `dim_cliente` (ubicación de medida de Power BI), con referencias a `fact_ventas`.

## Estado de implementación

El archivo `ecomtech_bi_nosql.pbix` fue guardado y reabierto durante la sesión. Se comprobaron cinco tablas, las relaciones del modelo estrella y tres páginas (`Página 1`, `Página 2`, `Página 3`). Los nombres visibles de las páginas se conservaron porque el renombrado por interfaz no fue necesario para validar el contenido.

## Páginas requeridas

### Resumen ejecutivo — implementado en Página 1

Tarjetas para `[Ventas Totales]`, `[Pedidos]`, `[Clientes Únicos]`, `[Ticket Promedio]` y `[Unidades Vendidas]`; línea por `DimFecha[Mes]`; barras por `DimProducto[Categoria]`; mapa por `DimGeografia[Estado]`; segmentadores de `DimFecha[Fecha]`, `DimCliente[Estado]` y `DimProducto[Categoria]`.

### Clientes y comportamiento — implementado en Página 2

Tarjetas para `[Clientes Activos]`, `[Venta Promedio por Cliente]` y `[Ticket Promedio]`; barras de ventas por cliente; mapa por estado/ciudad; tabla de cliente, pedidos y ventas; filtros de fecha, estado y categoría. Configurar interacción entre los gráficos.

### Productos y rendimiento — implementado en Página 3

Barras de `[Ventas Totales]` y `[Unidades Vendidas]` por categoría/producto; tarjeta de `[Precio Promedio]`; tabla Top 10; dispersión de ventas contra `[Rating Promedio]` cuando el rating no sea nulo; filtros de fecha, estado y categoría.

## Verificación que debe quedar capturada

- La vista Modelo muestra las cinco tablas y relaciones 1:*.
- Las medidas aparecen en el panel de campos y se pueden seleccionar.
- Aplicar un filtro de estado que tenga datos, registrar el valor de `[Ventas Totales]` antes y después y conservar `08_powerbi_filter.png`.
- El mapa de Power BI se creó usando `EstadoCliente` y la medida `Ventas Totales`; la visual se cargó con datos cartográficos de Brasil.
- No seleccionar Publicar ni guardar en Power BI Service.
