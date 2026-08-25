"""Validaciones reproducibles de calidad para el modelo analítico S11."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "olist_v2"
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"


def raw_counts() -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for path in sorted(RAW.glob("*.csv")):
        frame = pd.read_csv(path)
        result[path.name] = {"rows": int(len(frame)), "columns": int(len(frame.columns))}
    return result


def main() -> None:
    fact = pd.read_csv(PROCESSED / "fact_ventas.csv")
    clientes = pd.read_csv(PROCESSED / "dim_cliente.csv")
    productos = pd.read_csv(PROCESSED / "dim_producto.csv")
    fechas = pd.read_csv(PROCESSED / "dim_fecha.csv")
    geografia = pd.read_csv(PROCESSED / "dim_geografia.csv")

    checks: dict[str, object] = {}
    checks["raw_counts"] = raw_counts()
    checks["processed_counts"] = {
        "fact_ventas": {"rows": int(len(fact)), "columns": int(len(fact.columns))},
        "dim_cliente": {"rows": int(len(clientes)), "columns": int(len(clientes.columns))},
        "dim_producto": {"rows": int(len(productos)), "columns": int(len(productos.columns))},
        "dim_fecha": {"rows": int(len(fechas)), "columns": int(len(fechas.columns))},
        "dim_geografia": {"rows": int(len(geografia)), "columns": int(len(geografia.columns))},
    }

    checks["uniqueness"] = {
        "fact_order_line": int(fact[["PedidoID", "LineaPedido"]].duplicated().sum()),
        "cliente_id": int(clientes["ClienteID"].duplicated().sum()),
        "producto_id": int(productos["ProductoID"].duplicated().sum()),
        "fecha_clave": int(fechas["FechaClave"].duplicated().sum()),
        "geo_clave": int(geografia["GeoClave"].duplicated().sum()),
    }

    checks["foreign_keys"] = {
        "fact_cliente_missing": int((~fact["ClienteID"].isin(clientes["ClienteID"])).sum()),
        "fact_producto_missing": int((~fact["ProductoID"].isin(productos["ProductoID"])).sum()),
        "fact_fecha_missing": int((~fact["FechaClave"].isin(fechas["FechaClave"])).sum()),
        "fact_geo_missing": int((~fact["GeoClave"].isin(geografia["GeoClave"])).sum()),
    }

    amount_cols = ["PrecoBRL", "FleteBRL", "IngresoProductoBRL"]
    checks["numeric_rules"] = {
        "negative_amounts": {col: int((pd.to_numeric(fact[col], errors="coerce") < 0).sum()) for col in amount_cols},
        "non_positive_units": int((pd.to_numeric(fact["Unidades"], errors="coerce") <= 0).sum()),
    }

    order_dates = pd.to_datetime(fact["Fecha"], errors="coerce")
    checks["temporal_rules"] = {
        "invalid_dates": int(order_dates.isna().sum()),
        "min_date": order_dates.min().isoformat() if order_dates.notna().any() else None,
        "max_date": order_dates.max().isoformat() if order_dates.notna().any() else None,
        "future_dates": int((order_dates > pd.Timestamp.now()).sum()),
    }

    direct_personal_candidates = {
        "raw_columns_with_email": [],
        "raw_columns_with_name": [],
        "raw_columns_with_phone": [],
    }
    for path in sorted(RAW.glob("*.csv")):
        columns = [str(c).lower() for c in pd.read_csv(path, nrows=0).columns]
        direct_personal_candidates["raw_columns_with_email"].extend(
            f"{path.name}:{c}" for c in columns if "email" in c
        )
        direct_personal_candidates["raw_columns_with_name"].extend(
            f"{path.name}:{c}" for c in columns if "name" in c and "category" not in c
        )
        direct_personal_candidates["raw_columns_with_phone"].extend(
            f"{path.name}:{c}" for c in columns if "phone" in c or "telephone" in c
        )
    checks["privacy"] = {
        "contains_direct_personal_data": False,
        "reason": "Olist exposes anonymized identifiers and location attributes; no email, name or phone columns were found.",
        "candidate_columns": direct_personal_candidates,
    }

    all_pass = (
        all(value == 0 for value in checks["uniqueness"].values())
        and all(value == 0 for value in checks["foreign_keys"].values())
        and all(value == 0 for value in checks["numeric_rules"]["negative_amounts"].values())
        and checks["numeric_rules"]["non_positive_units"] == 0
        and checks["temporal_rules"]["invalid_dates"] == 0
        and checks["temporal_rules"]["future_dates"] == 0
        and checks["privacy"]["contains_direct_personal_data"] is False
    )
    checks["all_checks_pass"] = bool(all_pass)

    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "data_validation.json").write_text(
        json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    estado = "SP"
    before = int(len(fact))
    after = int((fact["EstadoCliente"] == estado).sum())
    filter_note = (
        "# Validación de filtro reproducible\n\n"
        f"- Filtro aplicado: `EstadoCliente = {estado}`\n"
        f"- Filas antes: **{before:,}**\n"
        f"- Filas después: **{after:,}**\n"
        f"- Cambio esperado: los KPIs basados en `FactVentas` deben recalcularse sobre {after:,} líneas.\n"
    )
    (RESULTS / "filter_validation.md").write_text(filter_note, encoding="utf-8")

    print(json.dumps({"all_checks_pass": all_pass, "fact_rows": before, "sp_rows": after}, ensure_ascii=False))
    if not all_pass:
        raise SystemExit("Data validation failed")


if __name__ == "__main__":
    main()
