CREATE KEYSPACE IF NOT EXISTS ecomtech
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE ecomtech;

CREATE TABLE IF NOT EXISTS transacciones_por_cliente (
    cliente_id text,
    fecha timestamp,
    transaccion_id text,
    producto_id text,
    cantidad int,
    total_clp bigint,
    PRIMARY KEY ((cliente_id), fecha, transaccion_id)
) WITH CLUSTERING ORDER BY (fecha DESC, transaccion_id ASC);
CREATE TABLE IF NOT EXISTS transacciones_por_mes (
    periodo_yyyymm text,
    fecha timestamp,
    transaccion_id text,
    cliente_id text,
    producto_id text,
    cantidad int,
    total_clp bigint,
    PRIMARY KEY ((periodo_yyyymm), fecha, transaccion_id)
) WITH CLUSTERING ORDER BY (fecha DESC, transaccion_id ASC);
