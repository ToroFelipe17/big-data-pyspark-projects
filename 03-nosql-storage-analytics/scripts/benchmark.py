from __future__ import annotations

import argparse
import csv
import json
import platform
import random
import statistics
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import cassandra
import pandas as pd
import pymongo
from cassandra.concurrent import execute_concurrent_with_args
from pymongo import ASCENDING

from common import CASSANDRA_KEYSPACE, MONGO_DB, RESULTS_DIR, cassandra_cluster, mongo_client, wait_for_services
from seed_cassandra import initialize_schema


SEED = 20260816
DEFAULT_SIZES = [1_000, 10_000, 50_000]
TARGET_CLIENT = "B001"
PERIOD_START = datetime(2026, 7, 1, tzinfo=timezone.utc)
PERIOD_END = datetime(2026, 8, 1, tzinfo=timezone.utc)


def generate_benchmark_dataset(size: int) -> list[dict[str, object]]:
    rng = random.Random(SEED + size)
    prices = {"P001": 499_990, "P002": 1_199_990, "P003": 129_990, "P004": 34_990, "P005": 69_990}
    product_ids = list(prices)
    start = datetime(2026, 6, 1, tzinfo=timezone.utc)
    span_seconds = 76 * 24 * 60 * 60
    rows = []
    for index in range(size):
        product_id = product_ids[rng.randrange(len(product_ids))]
        quantity = rng.choices([1, 2, 3], weights=[80, 17, 3], k=1)[0]
        rows.append(
            {
                "transaccion_id": f"B{size:05d}-{index:06d}",
                "cliente_id": f"B{(index % 50) + 1:03d}",
                "producto_id": product_id,
                "fecha": start + timedelta(seconds=rng.randrange(span_seconds)),
                "cantidad": quantity,
                "total_clp": prices[product_id] * quantity,
            }
        )
    return rows


def elapsed_ms(action) -> float:
    started = time.perf_counter()
    action()
    return (time.perf_counter() - started) * 1_000


def concurrent_insert(session, statement, args: list[tuple]) -> None:
    results = execute_concurrent_with_args(
        session,
        statement,
        args,
        concurrency=128,
        raise_on_first_error=True,
        results_generator=True,
    )
    for success, result in results:
        if not success:
            raise result


def summarize(volume: int, operation: str, engine: str, timings: list[float]) -> dict[str, object]:
    return {
        "volume": volume,
        "operation": operation,
        "engine": engine,
        "median_ms": round(statistics.median(timings), 3),
        "mean_ms": round(statistics.fmean(timings), 3),
        "min_ms": round(min(timings), 3),
        "max_ms": round(max(timings), 3),
        "repetitions": len(timings),
    }


def run_benchmark(sizes: list[int], insert_repeats: int, query_repeats: int) -> list[dict[str, object]]:
    wait_for_services()
    mongo = mongo_client()
    cluster = cassandra_cluster()
    results: list[dict[str, object]] = []
    try:
        collection = mongo[MONGO_DB]["benchmark_transacciones"]
        collection.create_index([("cliente_id", ASCENDING), ("fecha", ASCENDING), ("transaccion_id", ASCENDING)], name="idx_cliente_fecha")

        session = cluster.connect()
        initialize_schema(session)
        insert_statement = session.prepare(
            "INSERT INTO benchmark_transacciones_por_cliente "
            "(cliente_id, fecha, transaccion_id, producto_id, cantidad, total_clp) VALUES (?, ?, ?, ?, ?, ?)"
        )
        select_client = session.prepare(
            "SELECT transaccion_id, cliente_id, producto_id, fecha, cantidad, total_clp "
            "FROM benchmark_transacciones_por_cliente WHERE cliente_id = ?"
        )
        select_period = session.prepare(
            "SELECT transaccion_id, cliente_id, producto_id, fecha, cantidad, total_clp "
            "FROM benchmark_transacciones_por_cliente WHERE cliente_id = ? AND fecha >= ? AND fecha < ?"
        )

        for volume in sizes:
            print(f"\n--- Volumen: {volume:,} transacciones ---".replace(",", "."))
            rows = generate_benchmark_dataset(volume)
            cassandra_args = [
                (
                    row["cliente_id"], row["fecha"], row["transaccion_id"], row["producto_id"],
                    row["cantidad"], row["total_clp"],
                )
                for row in rows
            ]

            warmup_rows = rows[: min(100, volume)]
            warmup_args = cassandra_args[: len(warmup_rows)]
            collection.delete_many({})
            collection.insert_many([dict(row) for row in warmup_rows], ordered=False)
            collection.delete_many({})
            session.execute("TRUNCATE benchmark_transacciones_por_cliente")
            concurrent_insert(session, insert_statement, warmup_args)
            session.execute("TRUNCATE benchmark_transacciones_por_cliente")

            mongo_insert_times = []
            cassandra_insert_times = []
            for repeat in range(insert_repeats):
                collection.delete_many({})
                mongo_insert_times.append(
                    elapsed_ms(lambda: collection.insert_many([dict(row) for row in rows], ordered=False))
                )

                session.execute("TRUNCATE benchmark_transacciones_por_cliente")
                cassandra_insert_times.append(
                    elapsed_ms(lambda: concurrent_insert(session, insert_statement, cassandra_args))
                )
                print(f"Inserción repetición {repeat + 1}/{insert_repeats} completada.")

            mongo_client_query = lambda: list(collection.find({"cliente_id": TARGET_CLIENT}, {"_id": 0}).sort([("fecha", ASCENDING), ("transaccion_id", ASCENDING)]))
            mongo_period_query = lambda: list(collection.find(
                {"cliente_id": TARGET_CLIENT, "fecha": {"$gte": PERIOD_START, "$lt": PERIOD_END}}, {"_id": 0}
            ).sort([("fecha", ASCENDING), ("transaccion_id", ASCENDING)]))
            cassandra_client_query = lambda: list(session.execute(select_client, [TARGET_CLIENT]))
            cassandra_period_query = lambda: list(session.execute(select_period, [TARGET_CLIENT, PERIOD_START, PERIOD_END]))

            for query in (mongo_client_query, mongo_period_query, cassandra_client_query, cassandra_period_query):
                query()
                query()

            mongo_client_times = [elapsed_ms(mongo_client_query) for _ in range(query_repeats)]
            mongo_period_times = [elapsed_ms(mongo_period_query) for _ in range(query_repeats)]
            cassandra_client_times = [elapsed_ms(cassandra_client_query) for _ in range(query_repeats)]
            cassandra_period_times = [elapsed_ms(cassandra_period_query) for _ in range(query_repeats)]

            mongo_client_count = len(mongo_client_query())
            cassandra_client_count = len(cassandra_client_query())
            mongo_period_count = len(mongo_period_query())
            cassandra_period_count = len(cassandra_period_query())
            if mongo_client_count != cassandra_client_count or mongo_period_count != cassandra_period_count:
                raise RuntimeError(
                    "Las consultas equivalentes devolvieron cantidades distintas: "
                    f"cliente Mongo={mongo_client_count}, Cassandra={cassandra_client_count}; "
                    f"período Mongo={mongo_period_count}, Cassandra={cassandra_period_count}."
                )

            results.extend(
                [
                    summarize(volume, "insert", "MongoDB", mongo_insert_times),
                    summarize(volume, "insert", "Cassandra", cassandra_insert_times),
                    summarize(volume, "query_client", "MongoDB", mongo_client_times),
                    summarize(volume, "query_client", "Cassandra", cassandra_client_times),
                    summarize(volume, "query_client_period", "MongoDB", mongo_period_times),
                    summarize(volume, "query_client_period", "Cassandra", cassandra_period_times),
                ]
            )
            print(f"Consultas verificadas: cliente={mongo_client_count} filas; cliente+período={mongo_period_count} filas.")
    finally:
        cluster.shutdown()
        mongo.close()
    return results


def save_results(results: list[dict[str, object]], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    columns = ["volume", "operation", "engine", "median_ms", "mean_ms", "min_ms", "max_ms", "repetitions"]
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(results)


def save_environment(output: Path, mongo_version: str, cassandra_version: str) -> None:
    metadata = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Prototipo local, MongoDB y Cassandra en una sola instancia/nodo; no representa un clúster productivo.",
        "seed": SEED,
        "python": platform.python_version(),
        "operating_system": platform.platform(),
        "mongodb_server": mongo_version,
        "pymongo": pymongo.version,
        "cassandra_server": cassandra_version,
        "cassandra_driver": cassandra.__version__,
    }
    with output.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(metadata, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark local reproducible MongoDB vs Cassandra.")
    parser.add_argument("--sizes", nargs="+", type=int, default=DEFAULT_SIZES)
    parser.add_argument("--insert-repeats", type=int, default=3)
    parser.add_argument("--query-repeats", type=int, default=7)
    parser.add_argument("--output", type=Path, default=RESULTS_DIR / "benchmark_results.csv")
    parser.add_argument(
        "--environment-output",
        type=Path,
        default=None,
        help="Ruta del JSON de entorno; por defecto usa benchmark_environment.json junto al CSV.",
    )
    args = parser.parse_args()
    if args.insert_repeats < 2 or args.query_repeats < 2:
        raise ValueError("Use al menos dos repeticiones para cada medición.")

    with mongo_client() as mongo:
        mongo_version = mongo.server_info()["version"]
    cluster = cassandra_cluster()
    try:
        cassandra_version = cluster.connect().execute("SELECT release_version FROM system.local").one().release_version
    finally:
        cluster.shutdown()

    results = run_benchmark(args.sizes, args.insert_repeats, args.query_repeats)
    save_results(results, args.output)
    environment_output = args.environment_output or args.output.with_name("benchmark_environment.json")
    save_environment(environment_output, mongo_version, cassandra_version)

    frame = pd.DataFrame(results)
    table = frame.pivot(index=["volume", "operation"], columns="engine", values="median_ms")
    print("\nMediana de tiempo (ms):")
    print(table.to_string(float_format=lambda value: f"{value:,.3f}"))
    print(f"\nResultados guardados en: {args.output.resolve()}")
    print(f"Entorno guardado en: {environment_output.resolve()}")


if __name__ == "__main__":
    main()
