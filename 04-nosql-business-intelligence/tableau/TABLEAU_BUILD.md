# Guía de construcción y verificación de Tableau Public/Desktop

Se entrega la fuente limpia en `data/processed/fact_ventas.csv` y las dimensiones separadas. Tableau puede conectarse directamente al CSV de hechos para una primera vista y relacionar las dimensiones por sus claves cuando la instalación lo permita.

## Hojas implementadas en el workbook local

- `KPI Ventas`: SUM(IngresoProductoBRL), COUNTD(PedidoID), COUNTD(ClienteID), AVG(IngresoProductoBRL).
- `Ventas por mes`: columnas `Periodo`, filas `SUM(IngresoProductoBRL)`, color por categoría.
- `Hoja 1`: serie temporal por `Periodo` con `SUMA(VentasBRL_Centavos)`.
- `Hoja 4`: hoja de mapa basada en `Estado Cliente`, `Pais`, coordenadas generadas y `SUMA(Pedidos)`, con filtro de estado visible.
- `Hoja 3`/`Hoja 5 (2)`: intentos de uso directo de `Latitude`/`Longitude` del TSV geográfico, conservados dentro del workbook.
- `Categoría y producto`: barras de ventas y unidades por `Categoria` y `ProductoID`.
- `Clientes`: tabla o barras de ventas por `ClienteID` con filtro Top N.

## Dashboard ejecutivo

Se creó `Dashboard 1` combinando `Hoja 1` y `Hoja 4`. El dashboard se guardó localmente como `ecomtech_bi_nosql.twbx` y se reabrió para verificar que conserva las hojas y las fuentes.

## Interactividad

La hoja temporal tiene el filtro `Periodo` en el estante de filtros. La hoja geográfica tiene `Estado Cliente` en filtros y Tableau muestra el control de valores al abrirla. La interacción de filtro quedó preparada para la captura manual; no se publicó el workbook.

## Limitación observada

La hoja geográfica basada en la geocodificación de estados mostró `27 desconocidos`. Aunque la fuente procesada conserva `Latitude`, `Longitude` y `Pais = Brazil`, la vista por estados no ubicó las marcas en Brasil de forma verificable desde esta edición. La limitación se conserva como resultado real y no se oculta con una captura externa.

## Publicación

No publicar en Tableau Public ni iniciar una prueba de Tableau Cloud. Si la versión instalada solo permite conservar el workbook mediante publicación, detenerse y solicitar aprobación antes de ese paso.
