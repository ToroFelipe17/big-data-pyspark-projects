# Resultados de filtros interactivos

## Power BI Desktop

- Filtro reproducible: `EstadoCliente = SP`.
- Filas antes: `112.650`.
- Filas después: `47.449`.
- El cambio esperado está documentado en `results/filter_validation.md`.

## Tableau Desktop

- Hoja verificada: `Hoja 4`.
- Filtro: `Estado Cliente`.
- Estado seleccionado para la prueba: `Acre`.
- Estado inicial: `27 marcas`.
- Al desmarcar `Acre`: `26 marcas`.
- El filtro se restauró a todos los estados y el mapa volvió a `27 marcas`.
- No se publicaron cambios en Tableau Public.
