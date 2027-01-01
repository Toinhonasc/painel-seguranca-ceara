"""Confere os CSVs tratados e mostra o resultado de sql/consultas.sql.

Uso: python src/3_conferencia.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
TRATADOS = RAIZ / "dados" / "tratados"

# CVLI divulgado pela SSPDS e noticiado pelo O Povo em 09/01/2026
PUBLICADO = {
    ("Ceará", 2024): 3272,
    ("Ceará", 2025): 3021,
    ("Fortaleza", 2024): 834,
    ("Fortaleza", 2025): 742,
}

con = sqlite3.connect(":memory:")
for arquivo in TRATADOS.glob("*.csv"):
    pd.read_csv(arquivo).to_sql(arquivo.stem, con, index=False)

fato = pd.read_sql("""
    SELECT f.*, c.ano, m.municipio, i.grupo
    FROM fato_vitimas f
    JOIN dim_calendario c ON c.data = f.data
    JOIN dim_municipio m ON m.id_municipio = f.id_municipio
    JOIN dim_indicador i ON i.id_indicador = f.id_indicador
""", con)
total = pd.read_sql("SELECT COUNT(*) AS n FROM fato_vitimas", con)["n"][0]
assert len(fato) == total, "há linha da fato sem par em alguma dimensão"
assert not fato.duplicated(["data", "id_municipio", "id_indicador"]).any()
por_sexo = fato["feminino"] + fato["masculino"] + fato["sexo_nao_informado"]
assert (por_sexo == fato["vitimas"]).all(), "soma por sexo diferente do total"

cvli = fato[fato["grupo"] == "CVLI"]
for (local, ano), esperado in PUBLICADO.items():
    recorte = cvli[cvli["ano"] == ano]
    if local != "Ceará":
        recorte = recorte[recorte["municipio"] == local]
    obtido = recorte["vitimas"].sum()
    situacao = "ok" if obtido == esperado else "DIFERENTE"
    print(f"{local} {ano}: {obtido} (publicado: {esperado}) {situacao}")

for consulta in (RAIZ / "sql" / "consultas.sql").read_text().split(";"):
    if "SELECT" in consulta:
        print()
        print(pd.read_sql(consulta, con).to_string(index=False))
