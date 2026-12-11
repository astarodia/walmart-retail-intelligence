# Desktop acceptance checklist | V3

Use a recent Power BI Desktop version supporting PBIR 3.3.0. Clear all slicers unless instructed. Refresh and check all four pages. Model culture is en-US, but local separators and the built-in “All” slicer label may follow Desktop language settings.

| Check | Expected |
|---|---|
| Overview, all filters cleared | 66,927,173 units; $191.58 (USD M); $2.86 per priced unit; 100.0% coverage; 10 stores; 5.4% fixed-year growth |
| Overview, Year = 2015 | 13,800,811 units; $42.42 (USD M); fixed-year growth remains 5.4% |
| Overview, 2015 + CA_2 | 1,208,421 units; growth about 19.6% |
| Assortment, all filters cleared | 60 distinct SKUs; 5,541,400 units; $9.50 (USD M); 20.6% share |
| Assortment, 2015 | Cohort share about 20.0%; rank chart ordered by units descending |
| Events, all cleared | 3,937,093 observed units; approximately 4,100,361 baseline; −4.0%; 116 dates |
| Forecast, all filters cleared | Validation WAPE 8.5%; Test WAPE 6.9%; Test bias −1.3%; test curve has 12 weeks |
| Forecast, comparison table | Trailing 4 weeks: 8.5% validation, 6.9% test; 50/50 blend: 9.6%, 9.6%; 52-week seasonal: 15.1%, 15.9% |

Visual checks: no clipped KPI text; rankings sorted; increases/decreases distinguishable; all ten store columns shown; event charts show up to six ranks each direction (ties may add rows); filters work and return to baseline when cleared. Confirm that event charts have labeled axes and compare magnitudes only using the axis values. The test curve is fixed to the chosen baseline rather than an average of methods. If a visual fails or appears blank unexpectedly, do not publish; capture the page and error details for correction.

Status as of 11 December 2026: V3 opened successfully and all four unfiltered pages were visually reviewed from Desktop screenshots. The embedded arithmetic check passed. Filter-by-filter checks and raw-data reproduction remain pending.

For a GitHub portfolio, capture clean full-page screenshots after confirming the report (avoid account names and local paths), review data permissions, and include the README. Describe only the steps and results that have actually been verified.
