from __future__ import annotations

import argparse
import json

from common import CASSANDRA_KEYSPACE, MONGO_DB, cassandra_cluster, clp, mongo_client


def clean_mongo(document: dict) -> dict:
    return {key: value for key, value in document.items() if key != "_id"}


def print_mongodb_evidence() -> None:
    print("=== EVIDENCIA MONGODB ===")
    with mongo_client() as client:
        db = client[MONGO_DB]
        version = client.server_info()["version"]
        clients = [clean_mongo(row) for row in db.clientes.find({}, {"_id": 0}).sort("cliente_id", 1).limit(3)]
        products = [clean_mongo(row) for row in db.productos.find({}, {"_id": 0}).sort("producto_id", 1).limit(5)]
        print(f"MongoDB {version} | base: {MONGO_DB} | colección: clientes")
        print(json.dumps(clients, ensure_ascii=False, indent=2))
        print("Colección: productos")
        print(json.dumps(products, ensure_ascii=False, indent=2))

def print_cassandra_evidence() -> None:
    print("=== EVIDENCIA CASSANDRA ===")
    cluster = cassandra_cluster()
    try:
        session = cluster.connect(CASSANDRA_KEYSPACE)
        release = session.execute("SELECT release_version FROM system.local").one().release_version
        rows = session.execute(
            "SELECT cliente_id, producto_id, fecha, cantidad, total_clp, transaccion_id "
            "FROM transacciones_por_cliente WHERE cliente_id = %s LIMIT 10",
            ["001"],
        )
        print(f"Apache Cassandra {release} | keyspace: {CASSANDRA_KEYSPACE}")
        print("Consulta: SELECT ... FROM transacciones_por_cliente WHERE cliente_id = '001' LIMIT 10;")
        print("cliente | producto | fecha       | cantidad | total CLP    | transacción")
        print("--------+----------+-------------+----------+--------------+------------")
        for row in rows:
            print(
                f"{row.cliente_id:<7} | {row.producto_id:<8} | {row.fecha:%Y-%m-%d}  | "
                f"{row.cantidad:<8} | {clp(row.total_clp):<12} | {row.transaccion_id}"
            )
    finally:
        cluster.shutdown()


def main() -> None:
    parser = argparse.ArgumentParser(description="Consulta y muestra evidencia legible de las bases eComTech.")
    parser.add_argument("--section", choices=["all", "mongodb", "cassandra"], default="all")
    args = parser.parse_args()
    if args.section in ("all", "mongodb"):
        print_mongodb_evidence()
    if args.section == "all":
        print()
    if args.section in ("all", "cassandra"):
        print_cassandra_evidence()


if __name__ == "__main__":
    main()
