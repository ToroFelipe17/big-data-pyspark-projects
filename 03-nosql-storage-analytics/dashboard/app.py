from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from common import CASSANDRA_KEYSPACE, MONGO_DB, cassandra_cluster, clp, mongo_client  # noqa: E402


st.set_page_config(page_title="eComTech | Dashboard NoSQL", page_icon="📊", layout="wide")

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.4rem; padding-bottom: 2rem;}
      [data-testid="stMetric"] {background: #ffffff; border: 1px solid #e6e9ef; padding: 1rem; border-radius: .65rem;}
      [data-testid="stMetricLabel"] {color: #52606d;}
      h1, h2, h3 {color: #172b4d;}
      .subtitle {color: #52606d; margin-top: -.65rem; margin-bottom: 1.2rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=30, show_spinner=False)
def load_catalogs() -> tuple[pd.DataFrame, pd.DataFrame]:
    with mongo_client() as client:
        db = client[MONGO_DB]
        clients = list(db.clientes.find({}, {"_id": 0}).sort("cliente_id", 1))
        products = list(db.productos.find({}, {"_id": 0}).sort("producto_id", 1))
    return pd.DataFrame(clients), pd.DataFrame(products)


@st.cache_data(ttl=30, show_spinner=False)
def load_transactions() -> pd.DataFrame:
    cluster = cassandra_cluster()
    rows: list[dict[str, object]] = []
    try:
        session = cluster.connect(CASSANDRA_KEYSPACE)
        for period in ("202606", "202607", "202608"):
            result = session.execute(
                "SELECT transaccion_id, cliente_id, producto_id, fecha, cantidad, total_clp "
                "FROM transacciones_por_mes WHERE periodo_yyyymm = %s",
                [period],
            )
            rows.extend(dict(row._asdict()) for row in result)
    finally:
        cluster.shutdown()
    frame = pd.DataFrame(rows)
    if not frame.empty:
        frame["fecha"] = pd.to_datetime(frame["fecha"], utc=True).dt.tz_localize(None)
    return frame


def apply_clp_axis(figure, values: pd.Series) -> None:
    maximum = int(values.max()) if not values.empty else 0
    if maximum <= 0:
        return
    step = max(1, maximum // 4)
    ticks = list(range(0, maximum + step, step))
    figure.update_yaxes(tickmode="array", tickvals=ticks, ticktext=[clp(value) for value in ticks])


def main() -> None:
    st.title("Dashboard de ventas eComTech")
    st.markdown('<div class="subtitle">Prototipo académico NoSQL · Valores en pesos chilenos (CLP)</div>', unsafe_allow_html=True)

    try:
        clients, products = load_catalogs()
        transactions = load_transactions()
    except Exception as exc:
        st.error("No fue posible leer MongoDB o Cassandra. Ejecute primero los servicios y la carga de datos.")
        st.exception(exc)
        st.stop()

    if transactions.empty:
        st.warning("Cassandra no contiene transacciones para el dashboard.")
        st.stop()

    client_names = dict(zip(clients["cliente_id"], clients["nombre"]))
    product_names = dict(zip(products["producto_id"], products["nombre"]))
    transactions["cliente"] = transactions["cliente_id"].map(client_names)
    transactions["producto"] = transactions["producto_id"].map(product_names)

    min_date = transactions["fecha"].min().date()
    max_date = transactions["fecha"].max().date()
    with st.sidebar:
        st.header("Filtros")
        selected_dates = st.date_input(
            "Rango de fechas",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )
        selected_clients = st.multiselect(
            "Clientes",
            options=clients["cliente_id"].tolist(),
            format_func=lambda identifier: f"{identifier} · {client_names[identifier]}",
        )
        selected_products = st.multiselect(
            "Productos",
            options=products["producto_id"].tolist(),
            format_func=lambda identifier: f"{identifier} · {product_names[identifier]}",
        )
        if st.button("Restablecer filtros", width="stretch"):
            st.cache_data.clear()
            st.rerun()
        st.caption("Fuente: MongoDB (catálogos) + Cassandra (transacciones).")

    if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
        start_date, end_date = selected_dates
    else:
        start_date = end_date = selected_dates if isinstance(selected_dates, date) else min_date

    filtered = transactions[
        (transactions["fecha"].dt.date >= start_date)
        & (transactions["fecha"].dt.date <= end_date)
    ].copy()
    if selected_clients:
        filtered = filtered[filtered["cliente_id"].isin(selected_clients)]
    if selected_products:
        filtered = filtered[filtered["producto_id"].isin(selected_products)]

    total_sales = int(filtered["total_clp"].sum())
    transaction_count = len(filtered)
    active_clients = int(filtered["cliente_id"].nunique())
    average_ticket = round(total_sales / transaction_count) if transaction_count else 0

    columns = st.columns(4)
    columns[0].metric("Ventas totales", clp(total_sales))
    columns[1].metric("Transacciones", f"{transaction_count:,}".replace(",", "."))
    columns[2].metric("Clientes activos", active_clients)
    columns[3].metric("Ticket promedio", clp(average_ticket))

    if filtered.empty:
        st.info("No hay transacciones para la combinación de filtros seleccionada.")
        st.stop()

    daily = filtered.assign(dia=filtered["fecha"].dt.date).groupby("dia", as_index=False)["total_clp"].sum()
    daily["total_formateado"] = daily["total_clp"].map(clp)
    by_product = filtered.groupby(["producto_id", "producto"], as_index=False)["total_clp"].sum().sort_values("total_clp", ascending=False)
    by_product["total_formateado"] = by_product["total_clp"].map(clp)
    by_client = filtered.groupby(["cliente_id", "cliente"], as_index=False)["total_clp"].sum().sort_values("total_clp", ascending=True)
    by_client["total_formateado"] = by_client["total_clp"].map(clp)

    left, right = st.columns([1.35, 1])
    with left:
        st.subheader("Evolución de ventas por fecha")
        trend = px.line(daily, x="dia", y="total_clp", markers=True, custom_data=["total_formateado"])
        trend.update_traces(line_color="#2f6f8f", hovertemplate="%{x|%d-%m-%Y}<br>%{customdata[0]} CLP<extra></extra>")
        trend.update_layout(xaxis_title=None, yaxis_title="Ventas CLP", margin=dict(l=10, r=10, t=10, b=10), height=360)
        apply_clp_axis(trend, daily["total_clp"])
        st.plotly_chart(trend, width="stretch")

    with right:
        st.subheader("Ingresos por producto")
        product_chart = px.bar(by_product, x="producto", y="total_clp", custom_data=["producto_id", "total_formateado"], color="producto", color_discrete_sequence=px.colors.qualitative.Safe)
        product_chart.update_traces(hovertemplate="%{customdata[0]} · %{x}<br>%{customdata[1]} CLP<extra></extra>")
        product_chart.update_layout(showlegend=False, xaxis_title=None, yaxis_title="Ventas CLP", margin=dict(l=10, r=10, t=10, b=10), height=360)
        product_chart.update_xaxes(tickangle=-20)
        apply_clp_axis(product_chart, by_product["total_clp"])
        st.plotly_chart(product_chart, width="stretch")

    st.subheader("Gasto por cliente")
    client_chart = px.bar(by_client, x="total_clp", y="cliente", orientation="h", custom_data=["cliente_id", "total_formateado"], color_discrete_sequence=["#e18f5b"])
    client_chart.update_traces(hovertemplate="%{customdata[0]} · %{y}<br>%{customdata[1]} CLP<extra></extra>")
    client_chart.update_layout(xaxis_title="Gasto CLP", yaxis_title=None, margin=dict(l=10, r=10, t=10, b=10), height=360)
    st.plotly_chart(client_chart, width="stretch")

    st.subheader("Últimas transacciones")
    latest = filtered.sort_values(["fecha", "transaccion_id"], ascending=False).head(20).copy()
    latest["Fecha"] = latest["fecha"].dt.strftime("%d-%m-%Y")
    latest["Total CLP"] = latest["total_clp"].map(clp)
    latest = latest.rename(
        columns={
            "transaccion_id": "Transacción",
            "cliente": "Cliente",
            "producto": "Producto",
            "cantidad": "Cantidad",
        }
    )[["Transacción", "Fecha", "Cliente", "Producto", "Cantidad", "Total CLP"]]
    st.dataframe(latest, hide_index=True, width="stretch")
    st.caption(f"Mostrando datos entre {start_date:%d-%m-%Y} y {end_date:%d-%m-%Y}. Dataset académico ficticio y reproducible.")


if __name__ == "__main__":
    main()
