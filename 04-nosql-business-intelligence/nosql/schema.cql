CREATE KEYSPACE IF NOT EXISTS ecomtech_bi
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE ecomtech_bi;

-- Query: transactions of one customer ordered by purchase time.
CREATE TABLE IF NOT EXISTS transacciones_por_cliente (
    cliente_id text,
    fecha timestamp,
    pedido_id text,
    linea_pedido int,
    producto_id text,
    categoria text,
    estado text,
    estado_cliente text,
    ciudad_cliente text,
    ingreso_brl decimal,
    unidades int,
    PRIMARY KEY ((cliente_id), fecha, pedido_id, linea_pedido)
) WITH CLUSTERING ORDER BY (fecha DESC, pedido_id ASC, linea_pedido ASC);

-- Query: sales by month, state and category for BI extracts.
CREATE TABLE IF NOT EXISTS ventas_por_periodo (
    periodo text,
    fecha timestamp,
    estado_cliente text,
    categoria text,
    pedido_id text,
    linea_pedido int,
    cliente_id text,
    producto_id text,
    ingreso_brl decimal,
    unidades int,
    PRIMARY KEY ((periodo), fecha, estado_cliente, categoria, pedido_id, linea_pedido)
) WITH CLUSTERING ORDER BY (fecha DESC, estado_cliente ASC, categoria ASC, pedido_id ASC, linea_pedido ASC);
