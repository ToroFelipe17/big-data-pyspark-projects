"""Exporta una fuente tabulada para Tableau cuando la configuración regional
interpreta la coma como separador decimal. El CSV original permanece intacto.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
processed = ROOT / "data" / "processed"
source = pd.read_csv(processed / "fact_ventas.csv")
target = processed / "fact_ventas_tableau.tsv"
source.to_csv(target, sep="\t", index=False, encoding="utf-8")
target_local = processed / "fact_ventas_tableau_local.tsv"
source.to_csv(target_local, sep="\t", index=False, encoding="utf-8", decimal=",")
print({"paths": [str(target), str(target_local)], "rows": len(source), "columns": len(source.columns)})
