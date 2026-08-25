from __future__ import annotations

from datetime import datetime

from cassandra.concurrent import execute_concurrent_with_args

from common import CASSANDRA_KEYSPACE, cassandra_cluster, read_json


CREATE_KEYSPACE = f"""
CREATE KEYSPACE IF NOT EXISTS {CASSANDRA_KEYSPACE}
WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 1}}
"""

CREATE_BY_CLIENT = """
CREATE TABLE IF NOT EXISTS transacciones_por_cliente (
    cliente_id text,
    fecha timestamp,
    transaccion_id text,
    producto_id text,
    cantidad int,
    total_clp bigint,
    PRIMARY KEY ((cliente_id), fecha, transaccion_id)
) WITH CLUSTERING ORDER BY (fecha DESC, transaccion_id ASC)
"""

CREATE_BY_MONTH = """
CREATE TABLE IF NOT EXISTS transacciones_por_mes (
    periodo_yyyymm text,
    fecha timestamp,
    transaccion_id text,
    cliente_id text,
    producto_id text,
    cantidad int,
    total_clp bigint,
    PRIMARY KEY ((periodo_yyyymm), fecha, transaccion_id)
) WITH CLUSTERING ORDER BY (fecha DESC, transaccion_id ASC)
"""

CREATE_BENCHMARK = """
CREATE TABLE IF NOT EXISTS benchmark_transacciones_por_cliente (
    cliente_id text,
    fecha timestamp,
    transaccion_id text,
    producto_id text,
    cantidad int,
    total_clp bigint,
    PRIMARY KEY ((cliente_id), fecha, transaccion_id)
) WITH CLUSTERING ORDER BY (fecha ASC, transaccion_id ASC)
"""


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def initialize_schema(session) -> None:
    session.execute(CREATE_KEYSPACE)
    session.set_keyspace(CASSANDRA_KEYSPACE)
    session.execute(CREATE_BY_CLIENT)
    session.execute(CREATE_BY_MONTH)
    session.execute(CREATE_BENCHMARK)


def seed_cassandra() -> tuple[int, int]:
    rows = read_json("transacciones_dashboard.json")
    cluster = cassandra_cluster()
    try:
        session = cluster.connect()
        initialize_schema(session)
        session.execute("TRUNCATE transacciones_por_cliente")
        session.execute("TRUNCATE transacciones_por_mes")

        by_client = session.prepare(
            "INSERT INTO transacciones_por_cliente "
            "(cliente_id, fecha, transaccion_id, producto_id, cantidad, total_clp) "
            "VALUES (?, ?, ?, ?, ?, ?)"
        )
        by_month = session.prepare(
            "INSERT INTO transacciones_por_mes "
            "(periodo_yyyymm, fecha, transaccion_id, cliente_id, producto_id, cantidad, total_clp) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)"
        )

        client_args = []
        month_args = []
        for row in rows:
            timestamp = parse_timestamp(str(row["fecha"]))
            client_args.append(
                (
                    row["cliente_id"],
                    timestamp,
                    row["transaccion_id"],
                    row["producto_id"],
                    int(row["cantidad"]),
                    int(row["total_clp"]),
                )
            )
            month_args.append(
                (
                    timestamp.strftime("%Y%m"),
                    timestamp,
                    row["transaccion_id"],
                    row["cliente_id"],
                    row["producto_id"],
                    int(row["cantidad"]),
                    int(row["total_clp"]),
                )
            )

        execute_concurrent_with_args(session, by_client, client_args, concurrency=64, raise_on_first_error=True)
        execute_concurrent_with_args(session, by_month, month_args, concurrency=64, raise_on_first_error=True)

        client_count = sum(1 for client_id in {str(row["cliente_id"]) for row in rows} for _ in session.execute(
            "SELECT transaccion_id FROM transacciones_por_cliente WHERE cliente_id = %s", [client_id]
        ))
        month_count = sum(1 for period in {parse_timestamp(str(row["fecha"])).strftime("%Y%m") for row in rows} for _ in session.execute(
            "SELECT transaccion_id FROM transacciones_por_mes WHERE periodo_yyyymm = %s", [period]
        ))
        return client_count, month_count
    finally:
        cluster.shutdown()


def main() -> None:
    client_count, month_count = seed_cassandra()
    print(
        "Cassandra cargado: "
        f"{client_count} filas por cliente y {month_count} filas por mes en '{CASSANDRA_KEYSPACE}'."
    )


if __name__ == "__main__":
    main()
