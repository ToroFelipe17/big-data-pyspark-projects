from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from cassandra.cluster import Cluster
from pymongo import MongoClient


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"

MONGO_URI = os.getenv("ECOMTECH_MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.getenv("ECOMTECH_MONGO_DB", "ecomtech")
CASSANDRA_HOST = os.getenv("ECOMTECH_CASSANDRA_HOST", "127.0.0.1")
CASSANDRA_PORT = int(os.getenv("ECOMTECH_CASSANDRA_PORT", "9042"))
CASSANDRA_KEYSPACE = os.getenv("ECOMTECH_CASSANDRA_KEYSPACE", "ecomtech")


def read_json(filename: str) -> list[dict[str, Any]]:
    with (DATA_DIR / filename).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(filename: str, rows: list[dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with (DATA_DIR / filename).open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(rows, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def mongo_client(timeout_ms: int = 10_000) -> MongoClient:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=timeout_ms)
    client.admin.command("ping")
    return client


def cassandra_cluster(connect_timeout: float = 15.0) -> Cluster:
    return Cluster(
        [CASSANDRA_HOST],
        port=CASSANDRA_PORT,
        protocol_version=4,
        connect_timeout=connect_timeout,
    )


def wait_for_services(timeout_seconds: int = 180) -> None:
    deadline = time.monotonic() + timeout_seconds
    mongo_error: Exception | None = None
    cassandra_error: Exception | None = None

    while time.monotonic() < deadline:
        try:
            with mongo_client(timeout_ms=2_000) as client:
                client.admin.command("ping")
            mongo_error = None
        except Exception as exc:  # pragma: no cover - diagnostic path
            mongo_error = exc

        try:
            cluster = cassandra_cluster(connect_timeout=3.0)
            session = cluster.connect()
            session.execute("SELECT release_version FROM system.local")
            cluster.shutdown()
            cassandra_error = None
        except Exception as exc:  # pragma: no cover - diagnostic path
            cassandra_error = exc

        if mongo_error is None and cassandra_error is None:
            return
        time.sleep(2)

    raise RuntimeError(
        "Los servicios no estuvieron disponibles dentro del plazo. "
        f"MongoDB: {mongo_error!r}; Cassandra: {cassandra_error!r}"
    )


def clp(value: int | float) -> str:
    return "$" + f"{round(value):,}".replace(",", ".")
