from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "olist_v2"
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
EVIDENCE = ROOT / "docs" / "evidence"


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(RAW / name, encoding="utf-8")


def write_csv(df: pd.DataFrame, name: str) -> None:
    df.to_csv(PROCESSED / name, index=False, encoding="utf-8-sig")
    df.to_parquet(PROCESSED / name.replace(".csv", ".parquet"), index=False)


def font(size: int):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def evidence_card(path: Path, title: str, lines: list[str], table: list[list[str]] | None = None) -> None:
    width = 1800
    line_h = 34
    height = 180 + (len(lines) + (len(table or []) + 2) * 1) * line_h
    image = Image.new("RGB", (width, max(height, 900)), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, 92), fill=(35, 70, 110))
    draw.text((35, 26), title, fill="white", font=font(34))
    y = 125
    for line in lines:
        draw.text((40, y), line, fill="black", font=font(22))
        y += line_h
    if table:
        y += 15
        for row_i, row in enumerate(table):
            x = 40
            for cell in row:
                draw.text((x, y), str(cell)[:38], fill=(20, 20, 20), font=font(18))
                x += 275
            y += line_h
            if row_i == 0:
                draw.line((35, y - 8, width - 35, y - 8), fill=(80, 80, 80), width=2)
    image.save(path)


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)

    orders = load("olist_orders_dataset.csv")
    customers = load("olist_customers_dataset.csv")
    items = load("olist_order_items_dataset.csv")
    products = load("olist_products_dataset.csv")
    payments = load("olist_order_payments_dataset.csv")
    reviews = load("olist_order_reviews_dataset.csv")
    translations = load("product_category_name_translation.csv")
    geolocation = load("olist_geolocation_dataset.csv")
    products_raw = products.copy()

    orders["order_purchase_timestamp"] = pd.to_datetime(orders["order_purchase_timestamp"], errors="coerce")
    orders["order_approved_at"] = pd.to_datetime(orders["order_approved_at"], errors="coerce")
    orders["order_delivered_customer_date"] = pd.to_datetime(orders["order_delivered_customer_date"], errors="coerce")
    orders["order_estimated_delivery_date"] = pd.to_datetime(orders["order_estimated_delivery_date"], errors="coerce")

    payments_agg = payments.groupby("order_id", as_index=False).agg(
        payment_value_brl=("payment_value", "sum"),
        payment_installments=("payment_installments", "max"),
        payment_types=("payment_type", lambda s: ", ".join(sorted(set(s.dropna().astype(str))))),
    )
    reviews_agg = reviews.groupby("order_id", as_index=False).agg(
        review_score=("review_score", "mean"),
        review_count=("review_id", "nunique"),
    )

    products = products.merge(translations, on="product_category_name", how="left")
    products["category_name_en"] = products["product_category_name_english"].fillna(products["product_category_name"]).fillna("unknown")
    dim_producto = products.rename(columns={
        "product_id": "ProductoID",
        "product_category_name": "CategoriaOriginal",
        "category_name_en": "Categoria",
        "product_name_lenght": "LargoNombre",
        "product_description_lenght": "LargoDescripcion",
        "product_photos_qty": "CantidadFotos",
        "product_weight_g": "PesoGramos",
        "product_length_cm": "LargoCm",
        "product_height_cm": "AltoCm",
        "product_width_cm": "AnchoCm",
    })[["ProductoID", "CategoriaOriginal", "Categoria", "LargoNombre", "LargoDescripcion", "CantidadFotos", "PesoGramos", "LargoCm", "AltoCm", "AnchoCm"]]
    dim_producto["ProductoClave"] = dim_producto["ProductoID"]

    dim_cliente = customers.rename(columns={
        "customer_unique_id": "ClienteID",
        "customer_id": "ClientePedidoID",
        "customer_zip_code_prefix": "CodigoPostalPrefix",
        "customer_city": "Ciudad",
        "customer_state": "Estado",
    })[["ClienteID", "ClientePedidoID", "CodigoPostalPrefix", "Ciudad", "Estado"]]
    dim_cliente["ClienteClave"] = dim_cliente["ClienteID"]

    fact = items.merge(orders, on="order_id", how="left", suffixes=("", "_order"))
    fact = fact.merge(customers, on="customer_id", how="left")
    fact = fact.merge(dim_producto[["ProductoID", "Categoria"]].rename(columns={"ProductoID": "product_id"}), on="product_id", how="left")
    fact = fact.merge(payments_agg, on="order_id", how="left")
    fact = fact.merge(reviews_agg, on="order_id", how="left")
    fact["Fecha"] = fact["order_purchase_timestamp"].dt.date.astype("string")
    fact["FechaClave"] = fact["order_purchase_timestamp"].dt.strftime("%Y%m%d").astype("Int64")
    fact["Periodo"] = fact["order_purchase_timestamp"].dt.strftime("%Y-%m")
    fact["IngresoProductoBRL"] = fact["price"].astype(float) + fact["freight_value"].astype(float)
    fact["Unidades"] = 1
    fact["ClienteID"] = fact["customer_unique_id"]
    fact["ProductoID"] = fact["product_id"]
    fact["EstadoCliente"] = fact["customer_state"]
    fact["CiudadCliente"] = fact["customer_city"]
    fact["GeoClave"] = fact["customer_zip_code_prefix"].astype("Int64").astype(str) + "-" + fact["customer_state"].astype(str)
    fact["PedidoID"] = fact["order_id"]
    fact["LineaPedido"] = fact["order_item_id"]
    fact_out = fact[[
        "PedidoID", "LineaPedido", "ClienteID", "ProductoID", "FechaClave", "Fecha", "Periodo",
        "order_status", "EstadoCliente", "CiudadCliente", "GeoClave", "Categoria", "price", "freight_value",
        "IngresoProductoBRL", "Unidades", "payment_value_brl", "payment_installments", "payment_types",
        "review_score", "review_count", "shipping_limit_date", "seller_id",
    ]].rename(columns={"order_status": "EstadoPedido", "price": "PrecoBRL", "freight_value": "FleteBRL", "seller_id": "VendedorID"})
    write_csv(fact_out, "fact_ventas.csv")

    dim_fecha = pd.DataFrame({"Fecha": pd.date_range(orders["order_purchase_timestamp"].min().date(), orders["order_purchase_timestamp"].max().date(), freq="D")})
    dim_fecha["FechaClave"] = dim_fecha["Fecha"].dt.strftime("%Y%m%d").astype(int)
    dim_fecha["Año"] = dim_fecha["Fecha"].dt.year
    dim_fecha["MesNumero"] = dim_fecha["Fecha"].dt.month
    dim_fecha["Mes"] = dim_fecha["Fecha"].dt.strftime("%Y-%m")
    dim_fecha["Trimestre"] = "T" + dim_fecha["Fecha"].dt.quarter.astype(str)
    dim_fecha["DiaSemana"] = dim_fecha["Fecha"].dt.day_name()
    write_csv(dim_fecha, "dim_fecha.csv")

    geo = customers.rename(columns={"customer_zip_code_prefix": "CodigoPostalPrefix", "customer_city": "Ciudad", "customer_state": "Estado"})
    geo = geo[["CodigoPostalPrefix", "Ciudad", "Estado"]].drop_duplicates()
    # La clave geográfica del modelo es prefijo postal + estado. Olist puede
    # traer variantes ortográficas de una ciudad para la misma clave; se
    # conserva una ciudad representativa para evitar duplicar la dimensión.
    geo["GeoClave"] = geo["CodigoPostalPrefix"].astype(str) + "-" + geo["Estado"].astype(str)
    geo = geo.sort_values(["GeoClave", "Ciudad"]).drop_duplicates("GeoClave", keep="first")
    geo_coords = geolocation.groupby("geolocation_zip_code_prefix", as_index=False).agg(Latitud=("geolocation_lat", "mean"), Longitud=("geolocation_lng", "mean"))
    dim_geo = geo.merge(geo_coords, left_on="CodigoPostalPrefix", right_on="geolocation_zip_code_prefix", how="left").drop(columns=["geolocation_zip_code_prefix"])
    write_csv(dim_geo, "dim_geografia.csv")
    write_csv(dim_cliente.drop_duplicates("ClienteID"), "dim_cliente.csv")
    write_csv(dim_producto.drop_duplicates("ProductoID"), "dim_producto.csv")

    table_frames = {
        "olist_orders_dataset.csv": orders,
        "olist_customers_dataset.csv": customers,
        "olist_order_items_dataset.csv": items,
        "olist_products_dataset.csv": products_raw,
        "olist_order_payments_dataset.csv": payments,
        "olist_order_reviews_dataset.csv": reviews,
        "olist_sellers_dataset.csv": load("olist_sellers_dataset.csv"),
        "olist_geolocation_dataset.csv": geolocation,
        "product_category_name_translation.csv": translations,
        "fact_ventas.csv": fact_out,
        "dim_cliente.csv": pd.read_csv(PROCESSED / "dim_cliente.csv"),
        "dim_producto.csv": pd.read_csv(PROCESSED / "dim_producto.csv"),
        "dim_fecha.csv": dim_fecha,
        "dim_geografia.csv": dim_geo,
    }
    profiles = []
    for name, frame in table_frames.items():
        for col in frame.columns:
            s = frame[col]
            profiles.append({
                "table": name,
                "rows": len(frame),
                "columns": len(frame.columns),
                "column": col,
                "dtype": str(s.dtype),
                "null_count": int(s.isna().sum()),
                "null_rate": round(float(s.isna().mean()), 6),
                "distinct_count": int(s.nunique(dropna=True)),
                "sample_values": " | ".join(map(str, s.dropna().astype(str).head(3).tolist())),
            })
    pd.DataFrame(profiles).to_csv(RESULTS / "profile_summary.csv", index=False, encoding="utf-8-sig")

    dictionary = [
        ["FactVentas", "PedidoID", "string", "Identificador del pedido; grano: una línea de pedido"],
        ["FactVentas", "ClienteID", "string", "Cliente único para análisis de recurrencia"],
        ["FactVentas", "ProductoID", "string", "Producto vendido"],
        ["FactVentas", "FechaClave", "int", "Relación con DimFecha"],
        ["FactVentas", "IngresoProductoBRL", "decimal", "Precio más flete de la línea, en BRL"],
        ["FactVentas", "Unidades", "int", "Una unidad por línea de pedido"],
        ["DimCliente", "ClienteID", "string", "Clave de cliente único"],
        ["DimCliente", "Estado", "string", "Estado brasileño del cliente"],
        ["DimProducto", "ProductoID", "string", "Clave de producto"],
        ["DimProducto", "Categoria", "string", "Categoría traducida al inglés cuando existe"],
        ["DimFecha", "FechaClave", "int", "Clave calendario YYYYMMDD"],
        ["DimGeografia", "Latitud/Longitud", "decimal", "Coordenadas promedio por prefijo postal; uso exploratorio"],
    ]
    pd.DataFrame(dictionary, columns=["tabla", "campo", "tipo", "descripcion"]).to_csv(RESULTS / "data_dictionary.csv", index=False, encoding="utf-8-sig")

    counts = {
        "source_zip_sha256": hashlib.sha256((ROOT / "data" / "raw" / "olist_brazilian_ecommerce_v2.zip").read_bytes()).hexdigest(),
        "raw_tables": {name: {"rows": len(frame), "columns": len(frame.columns)} for name, frame in table_frames.items() if name.endswith(".csv") and name.startswith("olist_")},
        "processed_tables": {name: {"rows": len(frame), "columns": len(frame.columns)} for name, frame in {"fact_ventas": fact_out, "dim_cliente": pd.read_csv(PROCESSED / "dim_cliente.csv"), "dim_producto": pd.read_csv(PROCESSED / "dim_producto.csv"), "dim_fecha": dim_fecha, "dim_geografia": dim_geo}.items()},
        "date_range": [str(orders["order_purchase_timestamp"].min()), str(orders["order_purchase_timestamp"].max())],
        "currency": "BRL",
        "order_statuses": orders["order_status"].value_counts().to_dict(),
        "nulls_fact": {k: int(v) for k, v in fact_out.isna().sum().items() if int(v) > 0},
    }
    (RESULTS / "model_counts.json").write_text(json.dumps(counts, indent=2, ensure_ascii=False), encoding="utf-8")

    top = pd.DataFrame([{"tabla": k, "filas": v["rows"], "columnas": v["columns"]} for k, v in counts["raw_tables"].items()])
    evidence_card(EVIDENCE / "01_dataset_source.png", "01 — Fuente y perfil inicial | Olist v2", [
        "Fuente pública: Kaggle / olistbr / brazilian-ecommerce",
        f"ZIP SHA-256: {counts['source_zip_sha256']}",
        f"Cobertura de compra: {counts['date_range'][0]} a {counts['date_range'][1]}",
        "Dataset anonimizado; moneda original BRL; no se convirtió a CLP.",
    ], [["Archivo", "Filas", "Columnas"]] + top.values.tolist())


if __name__ == "__main__":
    main()
