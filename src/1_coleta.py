"""Baixa as planilhas do Sinesp (Ministério da Justiça) e os dados do IBGE.

Uso: python src/1_coleta.py
Os arquivos ficam em dados/brutos, que não vai para o GitHub.
"""
import json
from pathlib import Path

import requests

BRUTOS = Path(__file__).resolve().parent.parent / "dados" / "brutos"
ANOS = range(2022, 2027)
UF_CEARA = 23

URL_SINESP = (
    "https://www.gov.br/mj/pt-br/assuntos/sua-seguranca/seguranca-publica/"
    "estatistica/download/dnsp-base-de-dados/bancovde-{ano}.xlsx/@@download/file"
)
URL_MUNICIPIOS = (
    f"https://servicodados.ibge.gov.br/api/v1/localidades/estados/{UF_CEARA}/municipios"
)
URL_IBGE = "https://servicodados.ibge.gov.br/api/v3/agregados"
LOCAIS = f"localidades=N6[N3[{UF_CEARA}]]"
URL_MALHA = "https://servicodados.ibge.gov.br/api/v4/malhas/municipios/{id}/metadados"
# 4709 = Censo 2022; 6579 = estimativas anuais
URL_CENSO = f"{URL_IBGE}/4709/periodos/2022/variaveis/93?{LOCAIS}"
URL_ESTIMATIVAS = f"{URL_IBGE}/6579/periodos/2024|2025|2026/variaveis/9324?{LOCAIS}"


def baixar(url, destino):
    if destino.exists():
        print("já existe:", destino.name)
        return
    # o gov.br recusa pedidos sem um navegador no cabeçalho
    resposta = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=180)
    resposta.raise_for_status()
    destino.write_bytes(resposta.content)
    print("baixado:", destino.name, f"({len(resposta.content) / 1e6:.1f} MB)")


def baixar_centroides(destino):
    """Um ponto por município, para o mapa de bolhas do painel."""
    if destino.exists():
        print("já existe:", destino.name)
        return
    pontos = {}
    for m in json.loads((BRUTOS / "municipios.json").read_text()):
        resposta = requests.get(URL_MALHA.format(id=m["id"]), timeout=60)
        resposta.raise_for_status()
        pontos[m["id"]] = resposta.json()[0]["centroide"]
    destino.write_text(json.dumps(pontos))
    print("baixado:", destino.name, f"({len(pontos)} municípios)")


if __name__ == "__main__":
    BRUTOS.mkdir(parents=True, exist_ok=True)
    for ano in ANOS:
        baixar(URL_SINESP.format(ano=ano), BRUTOS / f"sinesp_{ano}.xlsx")
    baixar(URL_MUNICIPIOS, BRUTOS / "municipios.json")
    baixar(URL_CENSO, BRUTOS / "populacao_censo.json")
    baixar(URL_ESTIMATIVAS, BRUTOS / "populacao_estimativas.json")

    baixar_centroides(BRUTOS / "centroides.json")

    qtd = len(json.loads((BRUTOS / "municipios.json").read_text()))
    print("municípios do Ceará:", qtd)
