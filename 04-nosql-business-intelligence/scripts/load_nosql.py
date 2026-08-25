from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pandas as pd
from cassandra.cluster import Cluster
from cassandra.concurrent import execute_concurrent_with_args
from pymongo import MongoClient


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
MONGO_URI = os.getenv("Ecomtech_BI_MONGO_URI", "mongodb://127.0.0.1:27028")
CASSANDRA_HOST = os.getenv("Ecomtech_BI_CASSANDRA_HOST", "127.0.0.1")
CASSANDRA_PORT = int(os.getenv("Ecomtech_BI_CASSANDRA_PORT", "9043"))


def main() -> None:
    clientes = pd.read_csv(DATA / "dim_cliente.csv").drop_duplicates("ClienteID").fillna("")
    productos = pd.read_csv(DATA / "dim_producto.csv").drop_duplicates("ProductoID").fillna("")
    fact = pd.read_csv(DATA / "fact_ventas.csv", parse_dates=["Fecha"]).fillna("")

    mongo = MongoClient(MONGO_URI, serverSelectionTimeoutMS=8000)
    mongo.admin.command("ping")
    db = mongo["ecomtech_bi"]
    db.clientes.drop()
    db.productos.drop()
    client_docs = []
    for _, row in clientes.iterrows():
        client_docs.append({
            "cliente_id": str(row.ClienteID),
            "cliente_pedido_id": str(row.ClientePedidoID),
            "ubicacion": {"estado": str(row.Estado), "ciudad": str(row.Ciudad), "codigo_postal_prefix": int(row.CodigoPostalPrefix)},
            "perfil": {"tipo_documento": "anonimizado", "fuente": "Olist"},
        })
    product_docs = []
    for _, row in productos.iterrows():
        product_docs.append({
            "producto_id": str(row.ProductoID),
            "categoria": str(row.Categoria),
            "categoria_original": str(row.CategoriaOriginal),
            "atributos": {"largo_nombre": str(row.LargoNombre), "fotos": str(row.CantidadFotos), "peso_gramos": str(row.PesoGramos)},
        })
    if client_docs:
        db.clientes.insert_many(client_docs, ordered=False)
    if product_docs:
        db.productos.insert_many(product_docs, ordered=False)
    db.clientes.create_index("cliente_id", unique=True, name="ux_clientes_cliente_id")
    db.clientes.create_index([("ubicacion.estado", 1), ("ubicacion.ciudad", 1)], name="ix_clientes_estado_ciudad")
    db.productos.create_index("producto_id", unique=True, name="ux_productos_producto_id")
    db.productos.create_index([("categoria", 1), ("producto_id", 1)], name="ix_productos_categoria_producto")

    cluster = Cluster([CASSANDRA_HOST], port=CASSANDRA_PORT)
    session = cluster.connect()
    session.execute("CREATE KEYSPACE IF NOT EXISTS ecomtech_bi WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1}")
    session.set_keyspace("ecomtech_bi")
    session.execute("DROP TABLE IF EXISTS transacciones_por_cliente")
    session.execute("DROP TABLE IF EXISTS ventas_por_periodo")
    session.execute("""CREATE TABLE IF NOT EXISTS transacciones_por_cliente (
        cliente_id text, fecha timestamp, pedido_id text, linea_pedido int,
        producto_id text, categoria text, estado text, estado_cliente text,
        ciudad_cliente text, ingreso_brl decimal, unidades int,
        PRIMARY KEY ((cliente_id), fecha, pedido_id, linea_pedido)
    ) WITH CLUSTERING ORDER BY (fecha DESC, pedido_id ASC, linea_pedido ASC)""")
    session.execute("""CREATE TABLE IF NOT EXISTS ventas_por_periodo (
        periodo text, fecha timestamp, estado_cliente text, categoria text,
        pedido_id text, linea_pedido int, cliente_id text, producto_id text,
        ingreso_brl decimal, unidades int,
        PRIMARY KEY ((periodo), fecha, estado_cliente, categoria, pedido_id, linea_pedido)
    ) WITH CLUSTERING ORDER BY (fecha DESC, estado_cliente ASC, categoria ASC, pedido_id ASC, linea_pedido ASC)""")
    insert_client = session.prepare("INSERT INTO transacciones_por_cliente (cliente_id, fecha, pedido_id, linea_pedido, producto_id, categoria, estado, estado_cliente, ciudad_cliente, ingreso_brl, unidades) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)")
    insert_period = session.prepare("INSERT INTO ventas_por_periodo (periodo, fecha, estado_cliente, categoria, pedido_id, linea_pedido, cliente_id, producto_id, ingreso_brl, unidades) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)")
    client_args = []
    period_args = []
    for row in fact.itertuples(index=False):
        fecha = pd.Timestamp(row.Fecha).to_pydatetime()
        args = (str(row.ClienteID), fecha, str(row.PedidoID), int(row.LineaPedido), str(row.ProductoID), str(row.Categoria), str(row.EstadoPedido), str(row.EstadoCliente), str(row.CiudadCliente), float(row.IngresoProductoBRL), int(row.Unidades))
        client_args.append(args)
        period_args.append((str(row.Periodo), fecha, str(row.EstadoCliente), str(row.Categoria), str(row.PedidoID), int(row.LineaPedido), str(row.ClienteID), str(row.ProductoID), float(row.IngresoProductoBRL), int(row.Unidades)))
    client_results = execute_concurrent_with_args(session, insert_client, client_args, concurrency=64, raise_on_first_error=True)
    period_results = execute_concurrent_with_args(session, insert_period, period_args, concurrency=64, raise_on_first_error=True)
    rows_loaded = len(client_results)
    if not all(ok for ok, _ in client_results + period_results):
        raise RuntimeError("Una o más inserciones Cassandra no fueron exitosas")
    cluster.shutdown()
    mongo.close()
    result = {"mongo_clientes": len(client_docs), "mongo_productos": len(product_docs), "cassandra_fact_rows": rows_loaded, "mongo_uri": MONGO_URI, "cassandra": f"{CASSANDRA_HOST}:{CASSANDRA_PORT}"}
    (RESULTS / "nosql_load.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
