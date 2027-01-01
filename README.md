# Mortes violentas no Ceará, 2022 a 2026

Projeto de BI com dados públicos: coleta em Python, modelo de dados em SQL e painel em Power BI.

Trabalho como consultor no PReVio, com dados de segurança pública, e esse material não pode ser publicado. Montei este projeto para servir de exemplo do mesmo tipo de trabalho. Ele não é usado no PReVio e não tem nenhum dado, tela ou documento de lá.

## Painel

Visão geral, com o ano de 2025 selecionado:

![Cartões com CVLI, variação e taxa, e linha do CVLI acumulado em 12 meses](imagens/visao_geral.png)

Municípios:

![Barras com a taxa por 100 mil e tabela com todos os municípios](imagens/municipios.png)

Mulheres e tentativas:

![Feminicídio e tentativa de feminicídio por ano, vítimas por tipo de crime e mulheres vítimas de CVLI](imagens/mulheres_e_tentativas.png)

## Perguntas que o painel responde

- As mortes violentas estão subindo ou caindo no Ceará?
- Quais municípios têm as maiores taxas por 100 mil habitantes?
- Como este ano está em relação ao mesmo período do ano passado?
- Quanto o feminicídio e as tentativas pesam no total?

## O que os dados mostram

CVLI são os crimes violentos letais intencionais: homicídio doloso, feminicídio, latrocínio e lesão corporal seguida de morte.

| Ano | CVLI | Taxa por 100 mil | Janeiro a novembro |
|---|---|---|---|
| 2022 | 2.970 | 33,8 | 2.722 |
| 2023 | 2.970 | 32,9 | 2.704 |
| 2024 | 3.272 | 35,4 | 2.983 |
| 2025 | 3.021 | 32,6 | 2.786 |
| 2026 | 1.497 até novembro | ano incompleto | 1.497 |

De janeiro a novembro de 2026 foram 46,3% menos vítimas que no mesmo período de 2025. Em 2025, 15 dos 184 municípios não tiveram nenhum registro.

## Fontes

- [Sinesp, Ministério da Justiça e Segurança Pública](https://www.gov.br/mj/pt-br/assuntos/sua-seguranca/seguranca-publica/estatistica/dados_nacionais_de_seguranca_publica): vítimas por mês e município. Baixado em 01/01/2027.
- [IBGE](https://servicodados.ibge.gov.br/api/docs/): municípios, Censo 2022 e estimativas de população de 2024 a 2026.

## Modelo

Modelo estrela, com duas tabelas fato e três dimensões. O SQL está em `sql/modelo.sql` e as medidas em DAX estão em `powerbi/medidas.dax`. O Power BI lê os CSVs direto deste repositório.

| Tabela | O que tem | Liga com |
|---|---|---|
| `fato_vitimas` | vítimas por mês, município e indicador | calendário, município, indicador |
| `fato_populacao` | população por município e ano | município |
| `dim_calendario` | uma linha por dia | |
| `dim_municipio` | município e regiões do IBGE | |
| `dim_indicador` | tipo de crime e grupo | |

## Como rodar

```bash
pip install -r requirements.txt
python src/1_coleta.py        # baixa cerca de 125 MB
python src/2_tratamento.py    # gera os CSVs, leva alguns minutos
python src/3_conferencia.py   # confere os totais
```

Os CSVs prontos já estão em `dados/tratados`.

## Cuidados com os números

- Comparei os totais com os divulgados pela SSPDS. Ceará em 2024 e 2025 e Fortaleza em 2024 batem. Fortaleza em 2025 tem 743 na base do Sinesp e 742 na divulgação de janeiro de 2026.
- O IBGE não publicou estimativa municipal para 2023. Usei a média entre 2022 e 2024.
- A população de 2022 vem do Censo e a de 2024 em diante vem de estimativas, que são métodos diferentes. Por isso, diferenças pequenas de taxa entre 2022 e os outros anos pedem cautela.
- Mortes por intervenção policial não entram no CVLI. A fonte só publica esse dado para o estado todo.
- Em município pequeno, uma ou duas mortes mudam muito a taxa. No gráfico de taxas, uso só municípios com mais de 50 mil habitantes.
- Os dados mais recentes podem ser revisados pela fonte.

## Autor

Francisco Antonio Nascimento
