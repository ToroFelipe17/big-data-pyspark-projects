from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
from cassandra.cluster import Cluster
from pymongo import MongoClient
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
EVIDENCE = ROOT / "docs" / "evidence"
MONGO_URI = os.getenv("Ecomtech_BI_MONGO_URI", "mongodb://127.0.0.1:27028")
CASSANDRA_HOST = os.getenv("Ecomtech_BI_CASSANDRA_HOST", "127.0.0.1")
CASSANDRA_PORT = int(os.getenv("Ecomtech_BI_CASSANDRA_PORT", "9043"))


def f(size: int):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def card(path: Path, title: str, lines: list[str]) -> None:
    image = Image.new("RGB", (1900, max(900, 150 + len(lines) * 42)), "white")
    d = ImageDraw.Draw(image)
    d.rectangle((0, 0, 1900, 90), fill=(35, 70, 110))
    d.text((35, 25), title, fill="white", font=f(34))
    y = 130
    for line in lines:
        d.text((40, y), line[:150], fill="black", font=f(22))
        y += 38
    image.save(path)


def main() -> None:
    mongo = MongoClient(MONGO_URI, serverSelectionTimeoutMS=8000)
    mongo.admin.command("ping")
    db = mongo["ecomtech_bi"]
    target_category = db.productos.find_one({"categoria": {"$ne": ""}}, {"categoria": 1})["categoria"]
    mongo_query = db.productos.find({"categoria": target_category}, {"_id": 0, "producto_id": 1, "categoria": 1}).sort("producto_id", 1).limit(5)
    mongo_rows = list(mongo_query)
    mongo_explain = db.productos.find({"categoria": target_category}).sort("producto_id", 1).explain()
    mongo_info = {
        "clientes_count": db.clientes.count_documents({}),
        "productos_count": db.productos.count_documents({}),
        "indexes_clientes": list(db.clientes.index_information()),
        "indexes_productos": list(db.productos.index_information()),
        "query_nReturned": mongo_explain.get("executionStats", {}).get("nReturned"),
        "query_totalKeysExamined": mongo_explain.get("executionStats", {}).get("totalKeysExamined"),
        "query_totalDocsExamined": mongo_explain.get("executionStats", {}).get("totalDocsExamined"),
        "target_category": target_category,
        "sample": mongo_rows,
    }
    mongo.close()

    cluster = Cluster([CASSANDRA_HOST], port=CASSANDRA_PORT)
    session = cluster.connect("ecomtech_bi")
    period = session.execute("SELECT periodo FROM ventas_por_periodo LIMIT 1").one().periodo
    cass_rows = list(session.execute("SELECT periodo, fecha, estado_cliente, categoria, pedido_id, linea_pedido, ingreso_brl FROM ventas_por_periodo WHERE periodo = %s LIMIT 5", (period,)))
    cass_count = session.execute("SELECT COUNT(*) FROM ventas_por_periodo WHERE periodo = %s", (period,)).one()[0]
    client = session.execute("SELECT cliente_id FROM transacciones_por_cliente LIMIT 1").one().cliente_id
    client_rows = list(session.execute("SELECT cliente_id, fecha, pedido_id, producto_id, ingreso_brl FROM transacciones_por_cliente WHERE cliente_id = %s LIMIT 5", (client,)))
    cass_info = {"periodo_consultado": period, "periodo_rows": cass_count, "cliente_consultado": client, "cliente_rows": len(client_rows), "sample_periodo": [dict(r._asdict()) for r in cass_rows], "sample_cliente": [dict(r._asdict()) for r in client_rows]}
    cluster.shutdown()

    result = {"mongodb": mongo_info, "cassandra": cass_info, "allow_filtering_used": False}
    (RESULTS / "nosql_verification.json").write_text(json.dumps(result, indent=2, default=str, ensure_ascii=False), encoding="utf-8")
    card(EVIDENCE / "02_mongodb_schema_query.png", "02 — MongoDB: documentos, índices y consulta", [
        f"MongoDB: {MONGO_URI}",
        f"clientes: {mongo_info['clientes_count']} | productos: {mongo_info['productos_count']}",
        "Índices: ux_clientes_cliente_id; ix_clientes_estado_ciudad; ux_productos_producto_id; ix_productos_categoria_producto",
        f"Explain: nReturned={mongo_info['query_nReturned']} | keysExamined={mongo_info['query_totalKeysExamined']} | docsExamined={mongo_info['query_totalDocsExamined']}",
        f"Muestra: {mongo_rows}",
    ])
    card(EVIDENCE / "03_cassandra_query.png", "03 — Cassandra: consulta por partición y resultados", [
        f"Keyspace: ecomtech_bi | tabla: ventas_por_periodo | periodo: {period}",
        f"Filas en la partición consultada: {cass_count}",
        f"Consulta adicional: transacciones_por_cliente | cliente_id: {client}",
        "Diseño: PRIMARY KEY ((periodo), fecha, estado_cliente, categoria, pedido_id, linea_pedido)",
        "ALLOW FILTERING: no utilizado",
        f"Muestra período: {cass_info['sample_periodo']}",
    ])
    print(json.dumps(result, indent=2, default=str, ensure_ascii=False))


if __name__ == "__main__":
    main()
