from __future__ import annotations

import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from generate_data import CLIENTS, PRODUCTS, generate_dashboard_transactions  # noqa: E402


class GeneratedDataTests(unittest.TestCase):
    def test_required_records_and_reproducibility(self) -> None:
        first = generate_dashboard_transactions(300)
        second = generate_dashboard_transactions(300)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 300)
        self.assertEqual(first[0]["transaccion_id"], "T001")
        self.assertEqual(first[0]["total_clp"], 499_990)
        self.assertEqual(first[1]["transaccion_id"], "T002")
        self.assertEqual(first[1]["total_clp"], 1_199_990)

    def test_catalogs_keep_required_identifiers(self) -> None:
        clients = {row["cliente_id"]: row for row in CLIENTS}
        products = {row["producto_id"]: row for row in PRODUCTS}
        self.assertEqual(clients["001"]["nombre"], "Ana Ruiz")
        self.assertEqual(clients["002"]["nombre"], "Carlos López")
        self.assertEqual(products["P001"]["precio_clp"], 499_990)
        self.assertEqual(products["P002"]["precio_clp"], 1_199_990)

    def test_totals_match_quantity_and_catalog_price(self) -> None:
        prices = {row["producto_id"]: row["precio_clp"] for row in PRODUCTS}
        for row in generate_dashboard_transactions(300):
            self.assertEqual(row["total_clp"], prices[row["producto_id"]] * row["cantidad"])


if __name__ == "__main__":
    unittest.main()
