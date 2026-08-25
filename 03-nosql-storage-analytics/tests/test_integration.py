from __future__ import annotations

import sys
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from common import CASSANDRA_KEYSPACE, MONGO_DB, cassandra_cluster, mongo_client  # noqa: E402


class DatabaseIntegrationTests(unittest.TestCase):
    def test_loaded_counts_and_required_rows(self) -> None:
        with mongo_client() as client:
            db = client[MONGO_DB]
            self.assertEqual(db.clientes.count_documents({}), 10)
            self.assertEqual(db.productos.count_documents({}), 5)
            self.assertEqual(db.clientes.find_one({"cliente_id": "001"})["nombre"], "Ana Ruiz")

        cluster = cassandra_cluster()
        try:
            session = cluster.connect(CASSANDRA_KEYSPACE)
            by_client = sum(
                1
                for client_id in [f"{number:03d}" for number in range(1, 11)]
                for _ in session.execute(
                    "SELECT transaccion_id FROM transacciones_por_cliente WHERE cliente_id = %s",
                    [client_id],
                )
            )
            by_month = sum(
                1
                for period in ("202606", "202607", "202608")
                for _ in session.execute(
                    "SELECT transaccion_id FROM transacciones_por_mes WHERE periodo_yyyymm = %s",
                    [period],
                )
            )
            self.assertEqual(by_client, 300)
            self.assertEqual(by_month, 300)
        finally:
            cluster.shutdown()


class DashboardIntegrationTests(unittest.TestCase):
    def test_dashboard_and_filters(self) -> None:
        app = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py")).run(timeout=60)
        self.assertEqual(list(app.exception), [])
        self.assertEqual(len(app.metric), 4)
        self.assertEqual(app.metric[1].value, "300")
        self.assertEqual(len(app.get("plotly_chart")), 3)
        self.assertEqual(len(app.dataframe), 1)

        app.multiselect[0].select("001").run(timeout=60)
        self.assertEqual(app.metric[1].value, "39")
        self.assertEqual(app.metric[2].value, "1")

        app.multiselect[1].select("P001").run(timeout=60)
        self.assertEqual(app.metric[1].value, "8")
        self.assertEqual(list(app.exception), [])

    def test_benchmark_view(self) -> None:
        app = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "benchmark_app.py")).run(timeout=30)
        self.assertEqual(list(app.exception), [])
        self.assertEqual(len(app.get("plotly_chart")), 1)
        self.assertEqual(len(app.dataframe), 1)

    def test_benchmark_view_can_select_docker(self) -> None:
        app = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "benchmark_app.py")).run(timeout=30)
        app.radio[0].set_value("Docker").run(timeout=30)
        self.assertEqual(list(app.exception), [])
        self.assertEqual(app.radio[0].value, "Docker")
        self.assertEqual(len(app.get("plotly_chart")), 1)
        self.assertEqual(len(app.dataframe), 1)


if __name__ == "__main__":
    unittest.main()
