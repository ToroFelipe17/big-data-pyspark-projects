from __future__ import annotations

import argparse
import random
from datetime import date, datetime, time, timedelta, timezone

from common import write_json


SEED = 20260816
DEFAULT_TRANSACTION_COUNT = 300

CLIENTS = [
    {
        "cliente_id": "001",
        "nombre": "Ana Ruiz",
        "edad": 32,
        "email": "ana.ruiz@email.com",
        "historial_compras": ["P001", "P003", "P005"],
        "preferencias": {"canal": "web", "categoria_favorita": "Electrónica"},
    },
    {
        "cliente_id": "002",
        "nombre": "Carlos López",
        "edad": 45,
        "email": "carlos.lopez@email.com",
        "historial_compras": ["P002", "P004"],
        "preferencias": {"canal": "tienda", "categoria_favorita": "Computación"},
    },
    {"cliente_id": "003", "nombre": "Valentina Soto", "edad": 29, "email": "valentina.soto@example.com", "historial_compras": ["P003", "P005"]},
    {"cliente_id": "004", "nombre": "Diego Morales", "edad": 38, "email": "diego.morales@example.com", "historial_compras": ["P001", "P004"]},
    {"cliente_id": "005", "nombre": "Camila Rojas", "edad": 34, "email": "camila.rojas@example.com", "historial_compras": ["P002", "P005"]},
    {"cliente_id": "006", "nombre": "Matías Herrera", "edad": 41, "email": "matias.herrera@example.com", "historial_compras": ["P003", "P004"]},
    {"cliente_id": "007", "nombre": "Francisca Silva", "edad": 27, "email": "francisca.silva@example.com", "historial_compras": ["P001", "P005"]},
    {"cliente_id": "008", "nombre": "Sebastián Fuentes", "edad": 36, "email": "sebastian.fuentes@example.com", "historial_compras": ["P002", "P003"]},
    {"cliente_id": "009", "nombre": "Javiera Contreras", "edad": 31, "email": "javiera.contreras@example.com", "historial_compras": ["P004", "P005"]},
    {"cliente_id": "010", "nombre": "Tomás Navarro", "edad": 43, "email": "tomas.navarro@example.com", "historial_compras": ["P001", "P002"]},
]

PRODUCTS = [
    {"producto_id": "P001", "nombre": "Teléfono Inteligente", "categoria": "Electrónica", "precio_clp": 499_990, "stock": 30},
    {"producto_id": "P002", "nombre": "Notebook Gamer", "categoria": "Computación", "precio_clp": 1_199_990, "stock": 15},
    {"producto_id": "P003", "nombre": "Monitor 24 pulgadas", "categoria": "Computación", "precio_clp": 129_990, "stock": 42},
    {"producto_id": "P004", "nombre": "Mouse Gamer", "categoria": "Accesorios", "precio_clp": 34_990, "stock": 80},
    {"producto_id": "P005", "nombre": "Teclado Mecánico", "categoria": "Accesorios", "precio_clp": 69_990, "stock": 55},
]


def _iso_at_noon(day: date) -> str:
    return datetime.combine(day, time(12, 0), tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


def generate_dashboard_transactions(count: int = DEFAULT_TRANSACTION_COUNT) -> list[dict[str, object]]:
    if count < 2:
        raise ValueError("Se requieren al menos dos transacciones para conservar T001 y T002.")

    rows: list[dict[str, object]] = [
        {
            "transaccion_id": "T001",
            "cliente_id": "001",
            "producto_id": "P001",
            "fecha": "2026-07-15T12:00:00Z",
            "cantidad": 1,
            "total_clp": 499_990,
        },
        {
            "transaccion_id": "T002",
            "cliente_id": "002",
            "producto_id": "P002",
            "fecha": "2026-07-20T12:00:00Z",
            "cantidad": 1,
            "total_clp": 1_199_990,
        },
    ]

    rng = random.Random(SEED)
    start = date(2026, 6, 1)
    span_days = (date(2026, 8, 15) - start).days
    prices = {product["producto_id"]: product["precio_clp"] for product in PRODUCTS}
    product_ids = list(prices)

    for number in range(3, count + 1):
        client_id = rng.choice(CLIENTS)["cliente_id"]
        product_id = rng.choices(product_ids, weights=[18, 10, 25, 27, 20], k=1)[0]
        quantity = rng.choices([1, 2, 3], weights=[78, 18, 4], k=1)[0]
        day = start + timedelta(days=rng.randint(0, span_days))
        rows.append(
            {
                "transaccion_id": f"T{number:03d}",
                "cliente_id": client_id,
                "producto_id": product_id,
                "fecha": _iso_at_noon(day),
                "cantidad": quantity,
                "total_clp": int(prices[product_id]) * quantity,
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera datos académicos reproducibles para eComTech.")
    parser.add_argument("--transactions", type=int, default=DEFAULT_TRANSACTION_COUNT)
    args = parser.parse_args()

    transactions = generate_dashboard_transactions(args.transactions)
    write_json("clientes.json", CLIENTS)
    write_json("productos.json", PRODUCTS)
    write_json("transacciones_dashboard.json", transactions)
    print(f"Datos generados con semilla {SEED}: {len(CLIENTS)} clientes, {len(PRODUCTS)} productos y {len(transactions)} transacciones.")


if __name__ == "__main__":
    main()
