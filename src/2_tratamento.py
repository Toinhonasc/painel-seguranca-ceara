"""Lê as planilhas brutas, monta o modelo estrela em SQLite e exporta os CSVs.

Uso: python src/2_tratamento.py
"""
import json
import sqlite3
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
TRATADOS = RAIZ / "dados" / "tratados"

# indicadores que têm dado por município na base do Sinesp
INDICADORES = [
    "Homicídio doloso",
    "Feminicídio",
    "Roubo seguido de morte (latrocínio)",
    "Lesão corporal seguida de morte",
    "Tentativa de homicídio",
    "Tentativa de feminicídio",
]


def sem_acento(texto):
    texto = unicodedata.normalize("NFKD", str(texto).strip().upper())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.replace("-", " ").replace("'", " ").split())


def ler_planilha(arquivo):
    df = pd.read_excel(arquivo)
    return df[(df["uf"] == "CE") & df["evento"].isin(INDICADORES)]


def ler_sinesp():
    # cada planilha tem mais de 700 mil linhas, então leio todas em paralelo
    with ProcessPoolExecutor() as executor:
        partes = list(executor.map(ler_planilha, sorted(BRUTOS.glob("sinesp_*.xlsx"))))
    df = pd.concat(partes, ignore_index=True)
    df["chave"] = df["municipio"].map(sem_acento)
    df["data_referencia"] = pd.to_datetime(df["data_referencia"]).dt.strftime("%Y-%m-%d")
    colunas = ["chave", "evento", "data_referencia",
               "feminino", "masculino", "nao_informado", "total_vitima"]
    return df[colunas]


def ler_municipios():
    centroides = json.loads((BRUTOS / "centroides.json").read_text())
    linhas = []
    for m in json.loads((BRUTOS / "municipios.json").read_text()):
        imediata = m["regiao-imediata"]
        linhas.append({
            "id_municipio": m["id"],
            "municipio": m["nome"],
            "chave": sem_acento(m["nome"]),
            "regiao_imediata": imediata["nome"],
            "regiao_intermediaria": imediata["regiao-intermediaria"]["nome"],
            "latitude": centroides[str(m["id"])]["latitude"],
            "longitude": centroides[str(m["id"])]["longitude"],
        })
    return pd.DataFrame(linhas)


def ler_populacao():
    linhas = []
    for nome in ("censo", "estimativas"):
        dados = json.loads((BRUTOS / f"populacao_{nome}.json").read_text())
        for serie in dados[0]["resultados"][0]["series"]:
            for ano, valor in serie["serie"].items():
                linhas.append((int(serie["localidade"]["id"]), int(ano), int(valor)))
    return pd.DataFrame(linhas, columns=["id_municipio", "ano", "populacao"])


if __name__ == "__main__":
    TRATADOS.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(":memory:")
    ler_sinesp().to_sql("bruto_sinesp", con, index=False)
    ler_municipios().to_sql("bruto_municipio", con, index=False)
    ler_populacao().to_sql("bruto_populacao", con, index=False)

    con.executescript((RAIZ / "sql" / "modelo.sql").read_text())

    for tabela in ("dim_calendario", "dim_municipio", "dim_indicador",
                   "fato_vitimas", "fato_populacao"):
        df = pd.read_sql(f"SELECT * FROM {tabela}", con)
        df.to_csv(TRATADOS / f"{tabela}.csv", index=False, encoding="utf-8")
        print(f"{tabela}: {len(df)} linhas")

    sobra = con.execute("""
        SELECT DISTINCT b.chave FROM bruto_sinesp b
        LEFT JOIN bruto_municipio m ON m.chave = b.chave
        WHERE m.chave IS NULL
    """).fetchall()
    print("nomes sem código do IBGE:", [s[0] for s in sobra])
