-- Modelo estrela do painel (SQLite)
-- Entrada: bruto_sinesp, bruto_municipio, bruto_populacao

CREATE TABLE dim_municipio AS
SELECT id_municipio, municipio, regiao_imediata, regiao_intermediaria,
       latitude, longitude   -- centro do município, para o mapa
FROM bruto_municipio
UNION ALL
-- registros que a fonte publica sem município
SELECT 0, 'Não informado', 'Não informado', 'Não informado', NULL, NULL;

CREATE TABLE dim_indicador (
    id_indicador INTEGER PRIMARY KEY,
    evento       TEXT,   -- nome usado na planilha do Sinesp
    indicador    TEXT,   -- nome curto para o painel
    grupo        TEXT    -- CVLI = crimes violentos letais intencionais
);
INSERT INTO dim_indicador VALUES
    (1, 'Homicídio doloso',                    'Homicídio doloso',         'CVLI'),
    (2, 'Feminicídio',                         'Feminicídio',              'CVLI'),
    (3, 'Roubo seguido de morte (latrocínio)', 'Latrocínio',               'CVLI'),
    (4, 'Lesão corporal seguida de morte',     'Lesão seguida de morte',   'CVLI'),
    (5, 'Tentativa de homicídio',              'Tentativa de homicídio',   'Tentativa'),
    (6, 'Tentativa de feminicídio',            'Tentativa de feminicídio', 'Tentativa');

-- uma linha por dia, até o fim do último ano, como o Power BI pede
-- para as funções de data. tem_dado marca os meses já publicados.
CREATE TABLE dim_calendario AS
WITH RECURSIVE limites AS (
    SELECT MIN(data_referencia) AS inicio,
           MAX(data_referencia) AS ultimo_mes,
           strftime('%Y', MAX(data_referencia)) || '-12-31' AS fim
    FROM bruto_sinesp
),
dias AS (
    SELECT inicio AS data FROM limites
    UNION ALL
    SELECT date(data, '+1 day') FROM dias, limites WHERE data < fim
)
SELECT data,
       CAST(strftime('%Y', data) AS INTEGER) AS ano,
       CAST(strftime('%m', data) AS INTEGER) AS mes,
       substr('janfevmarabrmaijunjulagosetoutnovdez',
              3 * CAST(strftime('%m', data) AS INTEGER) - 2, 3) AS mes_nome,
       strftime('%Y-%m', data) AS ano_mes,
       CASE WHEN strftime('%Y-%m', data) <= strftime('%Y-%m', ultimo_mes)
            THEN 1 ELSE 0 END AS tem_dado
FROM dias, limites;

-- uma linha por mês, município e indicador, só quando houve vítima
CREATE TABLE fato_vitimas AS
SELECT b.data_referencia           AS data,
       COALESCE(m.id_municipio, 0) AS id_municipio,
       i.id_indicador,
       CAST(SUM(COALESCE(b.feminino, 0)) AS INTEGER)      AS feminino,
       CAST(SUM(COALESCE(b.masculino, 0)) AS INTEGER)     AS masculino,
       CAST(SUM(COALESCE(b.nao_informado, 0)) AS INTEGER) AS sexo_nao_informado,
       CAST(SUM(b.total_vitima) AS INTEGER)               AS vitimas
FROM bruto_sinesp b
JOIN dim_indicador i ON i.evento = b.evento
LEFT JOIN bruto_municipio m ON m.chave = b.chave
GROUP BY 1, 2, 3
HAVING SUM(b.total_vitima) > 0;

-- o IBGE não publicou estimativa municipal para 2023:
-- uso a média entre o Censo 2022 e a estimativa de 2024
CREATE TABLE fato_populacao AS
SELECT id_municipio, ano, populacao,
       CASE ano WHEN 2022 THEN 'Censo' ELSE 'Estimativa IBGE' END AS origem
FROM bruto_populacao
UNION ALL
SELECT a.id_municipio, 2023,
       CAST(ROUND((a.populacao + b.populacao) / 2.0) AS INTEGER),
       'Média 2022 e 2024'
FROM bruto_populacao a
JOIN bruto_populacao b ON b.id_municipio = a.id_municipio AND b.ano = 2024
WHERE a.ano = 2022
ORDER BY 1, 2;
