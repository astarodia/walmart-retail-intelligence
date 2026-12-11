# Walmart M5 | Retail Intelligence

Independent retail analytics case study | Power BI · DAX · SQL · Python

> Historical benchmark, not a Walmart commission or a report of current corporate revenue. The analysis uses coded stores and SKUs from the M5 forecasting competition.

## Executive summary

The case explores sales performance across ten stores in California, Texas and Wisconsin, concentration in a fixed product cohort, differences during calendar events, and the accuracy of simple four-week sales forecasts. The observed sample spans January 2011–May 2016 (partial first and final calendar years).

| Finding | Result | Interpretation |
|---|---:|---|
| Observed sales volume | 66,927,173 units | Ten-store historical sample |
| Estimated sales value | $191.58 million | Units × weekly prices; not accounting revenue |
| 2015 vs 2014 volume | +5.43% | Fixed complete calendar years |
| Fixed 60-SKU cohort share | 20.61% | 2014–2015 units relative to all SKUs in matching context |
| Selected baseline validation WAPE | 8.51% | Trailing four-week rule |
| Selected baseline held-out test WAPE | 6.95% | 12 reserved test weeks; not selected on test |
| Selected baseline test bias | −1.34% | Net underforecast |

## Open the interactive report (Windows)

1. Download or clone this repository into a new local folder (extract the ZIP if using Download ZIP). Keep the two Power BI project subfolders beside `PowerBI/WalmartM5.pbip`.
2. Open that PBIP with a recent Power BI Desktop version supporting PBIR 3.3.0. Enable enhanced report metadata (PBIR) if prompted. Refresh the report to load the embedded aggregates; no external path or database is required.
3. Collapse the Filters, Visualizations and Data panes to review the full canvas. If numbers still use a comma decimal separator, this is controlled by Desktop/system regional settings; the semantic model culture is already `en-US`.
4. Review the checks in `VALIDATION.md` before saving or publishing. `Executive_theme.json` is an optional importable theme if you want to apply the full palette; the revised charts also have explicit color settings. This is a PBIP project, not a tested PBIX file.

## Report pages

| Page | Business question | Scope and interaction |
|---|---|---|
| Commercial overview | Which stores and categories drive sales? | Year, state, store and category filters. Store comparison and growth always compare 2014 vs 2015 by design. Monetary headline is expressed in USD millions to avoid clipping. |
| Assortment & concentration | How concentrated is sales volume? | Fixed cohort of 60 SKUs selected by total 2015 units; 2014–2015. Top 10 ranks within the filtered cohort, ordered by units; ties may show more than ten items. |
| Commercial events | What differs on event dates? | 2012–2015. Compare observed volume with 3–4 earlier non-event days of the same weekday; six largest positive/negative ranks separately, with possible ties. Event panels may use different scales. |
| Forecast & validation | Which baseline has the lowest validation error? | Validation and test metrics are explicitly separate, even without filters. The test curve displays the globally selected trailing-four-week baseline. State, store, category and horizon change the reported slice but do not reselect the winner. |

## Dashboard previews

The following screenshots show the four report pages in Power BI Desktop with the default filter context. Numerical separators reflect the local Desktop settings.

### 01 · Commercial overview

![Commercial overview — sales volume, estimated value and store growth](images/01-commercial-overview.png)

### 02 · Assortment & concentration

![Product mix — fixed SKU cohort, volume ranking and department concentration](images/02-product-mix.png)

### 03 · Commercial events

![Commercial events — observed sales against comparable non-event days](images/03-commercial-events.png)

### 04 · Forecast & validation

![Forecast and validation — validation and held-out test WAPE, forecast bias and observed versus predicted units](images/04-forecast-validation.png)

## Data architecture

Four fact tables are kept at distinct grains; shared dimensions prevent accidental fact-to-fact joins.

| Table | Grain | Rows in demo |
|---|---|---:|
| Ventas | Month × store × department | 4,550 |
| Productos | Year × store × selected SKU | 1,200 |
| Eventos | Event date × store × department | 8,120 |
| Pronostico | Forecast week × store × department × method | 12,600 |
| Tiendas | Store | 10 |
| Departamentos | Department | 7 |
| Anios | Calendar year | 6 |

The raw-data preparation joins prices by store, SKU and commercial week, calculates monetary estimates in integer cents, aggregates at the required grain and checks unit conservation and unique keys. Forecast origins use only previous observations. Validation contains 48 weeks and test contains 12 weeks, with non-overlapping four-week windows.

WAPE = sum of absolute errors / sum of actual units. Bias = sum of signed errors (prediction minus actual) / sum of actual units. Both errors are calculated at the store × department × week grain before aggregation. The three methods are simple reference rules, not advanced econometric models.

## Reproduce the analysis

The original pipeline is retained unchanged. Download the historical competition archive from the source below, then run:

```sh
python -m pip install -r Codigo/requirements.txt
python Codigo/preparar_m5.py /path/to/m5-forecasting-accuracy.zip output
python Codigo/verificacion_independiente.py /path/to/m5-forecasting-accuracy.zip output
```

Execute `Codigo/analisis.sql` against `output/m5_auditoria.sqlite` with a SQLite client. The original pipeline and its labels remain in Spanish; the interactive V3 presentation and current measures are in English. `Codigo/Measures_V3.dax` is the current measure catalog. Earlier measure catalogs and draft presentation notes are retained in the local project archive, not in this repository.

To verify the self-contained aggregates without downloading the raw archive or installing packages:

```sh
python Codigo/check_embedded.py
```

This script independently recalculates headline figures from the embedded rows. It does not execute the Power Query or DAX engines. The output snapshot is `Data/qa_v3.json`.

## Data source and rights

- Kaggle, *M5 Forecasting Accuracy dataset*, Zenodo (2024), DOI: [10.5281/zenodo.12636070](https://doi.org/10.5281/zenodo.12636070). The Zenodo record lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); it is a copy of the Kaggle competition dataset. Changes in this project: aggregation, fixed cohort selection, derived event baselines, forecasts and visualizations.
- [M5 organizers and methods](https://github.com/Mcompetitions/M5-methods)
- [Kaggle competition data](https://www.kaggle.com/competitions/m5-forecasting-accuracy/data)

The original pipeline documentation identifies the Zenodo archive as its source. This revision has not independently verified the raw archive or all upstream competition terms. Before making the embedded model public, confirm the original data redistribution terms. If uncertain, publish code, methodology and independently permitted summary images only. No license is asserted for third-party trademarks, Power BI components or the original dataset beyond the cited source notice. Keep local caches, credentials and raw archives out of the repository.

## Limitations

Historical coded sample, not all Walmart stores; no transaction-level, stock, cost or audited revenue information. Sales are observed volume, not unconstrained demand. Calendar comparisons do not identify causal effects. The product cohort is selected using 2015, so descriptive comparisons are not a prospective selection exercise. Forecasts are retrospective benchmarks; the reserved test results should not drive further tuning. Use a new holdout for a calendar-aware model.

## Validation status

V3 was opened successfully in Power BI Desktop on 11 December 2026. Screenshots of all four pages show populated visuals, headline KPIs, sorted product rankings, differentiated positive/negative event charts, and separate validation and test forecast metrics. The embedded-data verification script also reproduces the headline figures. Regional number separators and a scrollbar on the product ranking remain minor presentation limitations. Full filter-by-filter acceptance testing and raw-source reproduction have not yet been completed. The project remains private pending confirmation of upstream data redistribution rights.


## Project scope and verification

This independent portfolio case is not affiliated with Walmart. The report was opened and refreshed in Power BI Desktop, and all four dashboard pages were visually reviewed. The year filter was tested in the original version. Further code review and comprehensive filter testing are pending.
