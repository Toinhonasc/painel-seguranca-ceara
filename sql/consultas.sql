-- Consultas que usei para conferir os números antes de montar o painel.
-- Rodar com: python src/3_conferencia.py

-- CVLI por ano no Ceará
SELECT c.ano, SUM(f.vitimas) AS cvli
FROM fato_vitimas f
JOIN dim_calendario c ON c.data = f.data
JOIN dim_indicador i ON i.id_indicador = f.id_indicador
WHERE i.grupo = 'CVLI'
GROUP BY c.ano
ORDER BY c.ano;

-- CVLI por ano em Fortaleza
SELECT c.ano, SUM(f.vitimas) AS cvli_fortaleza
FROM fato_vitimas f
JOIN dim_calendario c ON c.data = f.data
JOIN dim_indicador i ON i.id_indicador = f.id_indicador
JOIN dim_municipio m ON m.id_municipio = f.id_municipio
WHERE i.grupo = 'CVLI' AND m.municipio = 'Fortaleza'
GROUP BY c.ano
ORDER BY c.ano;

-- mesmo período: janeiro a novembro, com a variação sobre o ano anterior
WITH periodo AS (
    SELECT c.ano, SUM(f.vitimas) AS cvli
    FROM fato_vitimas f
    JOIN dim_calendario c ON c.data = f.data
    JOIN dim_indicador i ON i.id_indicador = f.id_indicador
    WHERE i.grupo = 'CVLI' AND c.mes <= 11
    GROUP BY c.ano
)
SELECT ano, cvli,
       ROUND(100.0 * cvli / LAG(cvli) OVER (ORDER BY ano) - 100, 1) AS variacao_pct
FROM periodo
ORDER BY ano;

-- taxa por 100 mil habitantes em 2025, municípios com mais de 50 mil pessoas
SELECT m.municipio, SUM(f.vitimas) AS cvli, p.populacao,
       ROUND(100000.0 * SUM(f.vitimas) / p.populacao, 1) AS taxa
FROM fato_vitimas f
JOIN dim_calendario c ON c.data = f.data
JOIN dim_indicador i ON i.id_indicador = f.id_indicador
JOIN dim_municipio m ON m.id_municipio = f.id_municipio
JOIN fato_populacao p ON p.id_municipio = f.id_municipio AND p.ano = c.ano
WHERE i.grupo = 'CVLI' AND c.ano = 2025 AND p.populacao > 50000
GROUP BY m.municipio, p.populacao
ORDER BY taxa DESC
LIMIT 10;

-- taxa do estado por ano
SELECT c.ano, SUM(f.vitimas) AS cvli, p.populacao,
       ROUND(100000.0 * SUM(f.vitimas) / p.populacao, 1) AS taxa
FROM fato_vitimas f
JOIN dim_calendario c ON c.data = f.data
JOIN dim_indicador i ON i.id_indicador = f.id_indicador
JOIN (SELECT ano, SUM(populacao) AS populacao
      FROM fato_populacao GROUP BY ano) p ON p.ano = c.ano
WHERE i.grupo = 'CVLI'
GROUP BY c.ano, p.populacao
ORDER BY c.ano;

-- municípios sem nenhum CVLI em 2025
SELECT COUNT(*) AS municipios_sem_cvli
FROM dim_municipio m
WHERE m.id_municipio <> 0
  AND NOT EXISTS (
      SELECT 1
      FROM fato_vitimas f
      JOIN dim_indicador i ON i.id_indicador = f.id_indicador
      WHERE f.id_municipio = m.id_municipio
        AND i.grupo = 'CVLI'
        AND f.data BETWEEN '2025-01-01' AND '2025-12-31'
  );
