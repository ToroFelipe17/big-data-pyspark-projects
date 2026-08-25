from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_FILES = {
    "Native": PROJECT_ROOT / "results" / "benchmark_results.csv",
    "Docker": PROJECT_ROOT / "results" / "benchmark_results_docker.csv",
}
LABELS = {
    "insert": "Inserción del dataset",
    "query_client": "Consulta por cliente",
    "query_client_period": "Consulta por cliente y período",
}

st.set_page_config(page_title="eComTech | Benchmark", page_icon="⏱️", layout="wide")
st.title("Benchmark local: MongoDB vs Cassandra")
st.caption("Medianas reales del prototipo local. Una instancia/nodo por motor; no representa un clúster distribuido productivo.")

source = st.radio("Fuente de resultados", options=list(RESULTS_FILES), horizontal=True)
results_file = RESULTS_FILES[source]
if not results_file.exists():
    st.error(f"No existe {results_file.relative_to(PROJECT_ROOT)}. Ejecute primero el benchmark {source.lower()}.")
    st.stop()

frame = pd.read_csv(results_file)
st.caption(f"Fuente seleccionada: {source} · {results_file.relative_to(PROJECT_ROOT)}")
frame["Operación"] = frame["operation"].map(LABELS)
frame["Volumen"] = frame["volume"].map(lambda value: f"{value:,}".replace(",", "."))

operation = st.selectbox("Operación", options=list(LABELS), format_func=LABELS.get)
selected = frame[frame["operation"] == operation].copy()
chart = px.bar(
    selected,
    x="Volumen",
    y="median_ms",
    color="engine",
    barmode="group",
    text_auto=".3f",
    color_discrete_map={"MongoDB": "#2f855a", "Cassandra": "#5965a8"},
    labels={"median_ms": "Mediana (ms)", "engine": "Motor"},
)
chart.update_layout(height=430, margin=dict(l=10, r=10, t=20, b=10))
st.plotly_chart(chart, width="stretch")

display = frame.rename(
    columns={
        "engine": "Motor",
        "median_ms": "Mediana (ms)",
        "mean_ms": "Promedio (ms)",
        "min_ms": "Mínimo (ms)",
        "max_ms": "Máximo (ms)",
        "repetitions": "Repeticiones",
    }
)[["Volumen", "Operación", "Motor", "Mediana (ms)", "Promedio (ms)", "Mínimo (ms)", "Máximo (ms)", "Repeticiones"]]
st.subheader("Resultados completos")
st.dataframe(display, hide_index=True, width="stretch")
