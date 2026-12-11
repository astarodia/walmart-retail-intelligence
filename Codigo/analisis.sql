-- SQLite. Genera m5_auditoria.sqlite con preparar_m5.py.
-- 1) Conciliación entre granos: resultados idénticos.
SELECT 'día' AS grano, SUM(Units) AS unidades, SUM(ValueCents) AS centavos
  FROM ventas_dia
UNION ALL
SELECT 'mes', SUM(Units), SUM(ValueCents) FROM ventas_mes;

-- 2) ¿Qué tiendas aportaron más al cambio de 2014 a 2015?
WITH comparables AS (
  SELECT Store, SUM(CASE WHEN Year=2014 THEN Units ELSE 0 END) AS u2014,
                SUM(CASE WHEN Year=2015 THEN Units ELSE 0 END) AS u2015
    FROM ventas_mes WHERE Year IN (2014,2015) GROUP BY Store
)
SELECT *, u2015-u2014 AS unidades_adicionales,
       ROUND(100.0*(u2015-u2014)/NULLIF(u2014,0),2) AS crecimiento_pct
FROM comparables ORDER BY unidades_adicionales DESC;

-- 3) Concentración de 2015: ranking de SKU por tienda y cuota acumulada.
WITH sku AS (
  SELECT Store, SKU, SUM(Units) AS volumen FROM productos_anio
  WHERE Year=2015 GROUP BY Store,SKU
), ranking AS (
  SELECT *, ROW_NUMBER() OVER(PARTITION BY Store ORDER BY volumen DESC, SKU) AS puesto,
      SUM(volumen) OVER(PARTITION BY Store ORDER BY volumen DESC, SKU
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS acumulado,
      SUM(volumen) OVER(PARTITION BY Store) AS total
  FROM sku
)
SELECT Store,SKU,puesto,volumen,ROUND(100.0*acumulado/NULLIF(total,0),2) AS cuota_acumulada
FROM ranking WHERE puesto<=20 ORDER BY Store,puesto;

-- 4) Comparación descriptiva de eventos. Evitar promediar porcentajes.
SELECT Event, COUNT(DISTINCT Day) AS fechas, SUM(Units) AS observado,
       ROUND(SUM(Baseline)) AS base,
       ROUND(100.0*(SUM(Units)-SUM(Baseline))/NULLIF(SUM(Baseline),0),1) AS dif_pct
FROM eventos GROUP BY Event HAVING fechas>=3 ORDER BY dif_pct DESC;

-- 5) Validación / prueba final. El ranking de validación gobierna la selección.
WITH metricas AS (
  SELECT Sample, Method, SUM(AbsoluteError)/NULLIF(SUM(Actual),0) AS wape,
         SUM(SignedError)/NULLIF(SUM(Actual),0) AS sesgo
  FROM pronostico GROUP BY Sample,Method
)
SELECT Sample, Method, ROUND(100*wape,2) AS wape_pct, ROUND(100*sesgo,2) AS sesgo_pct,
       DENSE_RANK() OVER(PARTITION BY Sample ORDER BY wape) AS puesto
FROM metricas ORDER BY Sample,puesto;

-- 6) Precio: cobertura por categoría; comparar precio ponderado con cuidado.
SELECT Category, SUM(Units) AS unidades,
       ROUND(SUM(ValueCents)/100.0,2) AS valor_estimado_usd,
       ROUND(SUM(ValueCents)/100.0/NULLIF(SUM(PricedUnits),0),2) AS valor_por_unidad_con_precio,
       ROUND(100.0*SUM(PricedUnits)/NULLIF(SUM(Units),0),4) AS cobertura_pct
FROM ventas_mes GROUP BY Category ORDER BY unidades DESC;

-- 7) ¿En qué tiendas falló más cada método sobre el corte reservado?
SELECT Store, Method, ROUND(100.0*SUM(AbsoluteError)/NULLIF(SUM(Actual),0),2) AS wape_pct,
       ROUND(100.0*SUM(SignedError)/NULLIF(SUM(Actual),0),2) AS sesgo_pct
FROM pronostico WHERE Sample='Prueba'
GROUP BY Store,Method ORDER BY Store,wape_pct;
