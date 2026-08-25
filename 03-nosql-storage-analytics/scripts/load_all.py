from __future__ import annotations

from generate_data import DEFAULT_TRANSACTION_COUNT, generate_dashboard_transactions, CLIENTS, PRODUCTS
from common import write_json, wait_for_services
from seed_cassandra import seed_cassandra
from seed_mongodb import seed_mongodb


def main() -> None:
    print("Esperando MongoDB y Cassandra...")
    wait_for_services()

    transactions = generate_dashboard_transactions(DEFAULT_TRANSACTION_COUNT)
    write_json("clientes.json", CLIENTS)
    write_json("productos.json", PRODUCTS)
    write_json("transacciones_dashboard.json", transactions)
    print(f"Datos reproducibles generados: {len(transactions)} transacciones.")

    client_count, product_count = seed_mongodb()
    print(f"MongoDB: {client_count} clientes y {product_count} productos.")

    by_client_count, by_month_count = seed_cassandra()
    print(f"Cassandra: {by_client_count} filas por cliente y {by_month_count} filas por mes.")
    print("Carga completa finalizada correctamente.")


if __name__ == "__main__":
    main()
