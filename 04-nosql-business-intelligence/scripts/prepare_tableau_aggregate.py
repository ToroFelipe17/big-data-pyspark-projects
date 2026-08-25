"""Fuente Tableau agregada, derivada únicamente de FactVentas procesada."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
processed = ROOT / "data" / "processed"
fact = pd.read_csv(processed / "fact_ventas.csv")
geo = pd.read_csv(processed / "dim_geografia.csv")[["GeoClave", "Latitud", "Longitud"]]
fact["VentasBRL_Centavos"] = (fact["IngresoProductoBRL"] * 100).round().astype("int64")
fact["Pais"] = "Brazil"
state_names = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas",
    "BA": "Bahia", "CE": "Ceará", "DF": "Federal District", "ES": "Espírito Santo",
    "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul",
    "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
    "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina",
    "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins",
}
fact["EstadoCliente"] = fact["EstadoCliente"].map(state_names).fillna(fact["EstadoCliente"])

group_cols = ["Periodo", "EstadoCliente", "CiudadCliente", "GeoClave", "Pais", "Categoria"]
out = fact.groupby(group_cols, dropna=False, as_index=False).agg(
    VentasBRL_Centavos=("VentasBRL_Centavos", "sum"),
    UnidadesVendidas=("Unidades", "sum"),
    LineasVenta=("PedidoID", "size"),
    Pedidos=("PedidoID", "nunique"),
    ClientesUnicos=("ClienteID", "nunique"),
)
out = out.merge(geo, on="GeoClave", how="left", validate="many_to_one")
# La hoja geográfica requiere coordenadas válidas; el modelo analítico principal
# conserva todas las filas y este descarte afecta únicamente a la fuente auxiliar.
out = out.dropna(subset=["Latitud", "Longitud"]).copy()
out["Latitud"] = out["Latitud"].astype("float64")
out["Longitud"] = out["Longitud"].astype("float64")
target = processed / "tableau_dashboard_source.tsv"
out.to_csv(target, sep="\t", index=False, encoding="utf-8")
map_target = processed / "tableau_map_source.tsv"
out.rename(columns={"Latitud": "Latitude", "Longitud": "Longitude"}).to_csv(
    map_target, sep="\t", index=False, encoding="utf-8", decimal=","
)
print({"path": str(target), "map_path": str(map_target), "rows": len(out), "columns": len(out.columns), "source_fact_rows": len(fact)})
