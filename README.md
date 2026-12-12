# Service Cost-to-Serve | Power BI

**Question:** Should service operations send more customers to self-service if the entry contact is cheaper?

Across **240,000 simulated journeys and 357,860 service contacts**, total labor cost fell by only **$2,540.61** between the two halves, while the seven-day repeat rate rose from **35.3% to 39.0%**. The mix shift would have cut labor cost by **$198,183** at baseline cohort unit costs; higher within-cohort costs offset **$195,642** of that change. Volume was unchanged.

Monitor cost and repeat rate together. Start reviewing **Digital access / self-service** journeys: their seven-day repeat rate rose from 57.0% to 67.2%, along with the case count. Inspect a sample before treating the repeat handling as avoidable or changing routing policy. These are simulated findings, not a company outcome, causal estimate, or budget forecast.

## Native Power BI project

[Download the editable Power BI project](./ServiceCost-PowerBI.zip) · [Open the interactive browser report](https://rpate2000.github.io/service-cost-to-serve-powerbi/). The ZIP contains the `.pbip` launcher, three native enhanced report pages, the TMDL semantic model plus Power Query M and DAX, and the data generator. It contains no cache, credentials, proprietary records, or fabricated `.pbix`. The report uses native visuals: overview with a KPI rail, a variance waterfall with cohort evidence, and a repeat-contact investigation view. Visual language: glacier white, deep blue, and cyan, with a vertical instrument rail and a larger variance stage.

1. Unzip into a short path, for example `C:\ServiceCost`. Open a terminal in that folder and run `python simulate.py --data C:/ServiceCost/data` (Python 3.10+). Fully generated data is about 18 MB; for a connectivity smoke check, use `--per-month 100`.
2. Use a recent **Windows Power BI Desktop** version. Enable Power BI Project/Enhanced Report Format preview features if your version requires it, then open `ServiceCost.pbip`.
3. In Power Query, update the text parameter `DataRoot` if you chose a different absolute data path; apply changes and select **Refresh**. Reload the full dataset before comparing to the reference figures.
4. Start in **Cost observatory**. In **Variance bridge**, filter Entry channel and Service family; the H1/H2 comparison ignores Date filters by design, while respecting those two cohort filters. In **Repeat-contact evidence**, inspect ratios, repeat labor and the zero-dollar tie-out. Verify the figures below in unfiltered mode.

| Reference check | H1 | H2 |
|---|---:|---:|
| Journeys | 120,000 | 120,000 |
| Activity rows | 175,178 | 182,682 |
| Labor cost | $2,476,458.80 | $2,473,918.19 |
| Repeat journeys | 42,392 | 46,793 |
| Seven-day repeat labor | $904,114.60 | $1,073,206.07 |

### Browser scenario workbench

[Open the interactive browser report](https://rpate2000.github.io/service-cost-to-serve-powerbi/). Change the opening period, service family, and entry channel to recalculate the monthly chart and weighted seven-day repeat rate. Move the handling-time slider from 0% to 50% to model reduced labor on **already observed** seven-day repeat contacts. It holds contact counts, hourly cost rates, original contacts, and work after day seven fixed. The what-if is arithmetic, not a forecast or measured savings. Export the exact selected period and scenario as a monthly CSV, or use **Reset filters** to restore the full-year baseline.

The browser values are generated from the same 240,000 synthetic journeys and 357,860 touches as the native Power BI project. To regenerate the 240 observation cohorts, run `python build_live_data.py` from the repository root. Run `node --test test_scenario.cjs` to check the full-year tie-out, filtered cohorts, scenario invariants and export.

## Report page previews

These images were rendered from the editable Power BI project's page layouts and the independently checked synthetic figures. They are **not Power BI Desktop screenshots**. Download the project above to use the report filters in Power BI Desktop.

### 1. Cost observatory

![Rendered preview of the cost observatory: a KPI rail, monthly cost-per-journey trend, and repeat labor by entry channel.](./preview-cost-observatory.svg)

### 2. Variance bridge

![Rendered preview of the cost bridge: the $198,183 mix benefit is mostly offset by $195,642 of higher unit cost.](./preview-variance-bridge.svg)

### 3. Repeat-contact evidence

![Rendered preview of seven-day follow-up rates and cohort-level labor-cost reconciliation.](./preview-repeat-contact-evidence.svg)

Rebuild the images after extracting the native project with `python render_previews.py`.

## Technical skills and evidence

| Skill | Verifiable implementation |
|---|---|
| Power BI semantic modeling | Native model: two fact grains with single-direction shared Month, Origin and Service dimensions; an intentionally disconnected bridge-stage dimension. No fact-to-fact filter path or many-to-many joins. |
| Power Query (M) | Each imported TMDL partition contains edited M for parameterized folder access, UTF-8 CSV parsing and explicit column typing. |
| DAX and filter context | Distinct episode-grain counts and weighted ratios; `CALCULATE`, `REMOVEFILTERS`, cohort iteration, `SELECTEDVALUE`, and zero-residual tie-outs. See `model_source.py` and the native model inside the project. |
| Dashboard and storytelling | Three enhanced PBIR pages with native slicers, trend and comparative charts, a cost waterfall, and a cohort audit table. See `build_report.py` and the editable report. |
| Python and SQL | `simulate.py` generates the synthetic episode and activity facts with deterministic seeds; `audit.sql` independently recomputes labor and recontacts from event-level rows. |
| Test design and data quality | `test_project.py` checks scale, ratio denominators, variance identity across all filters, inclusive seven-day boundary, exact full-scale SQL/Python parity, and report field-to-model bindings. |

## Method and limitations

- **Episode grain:** one service journey, classified by the channel/service/month of first contact. **Activity grain:** one touch within a journey, retaining its handling channel and lag from opening. Episodes are not customers; follow-ups after seven days still count toward total labor but not short-window repeats. Cohorts are fully simulated through the last possible follow-up, including those that cross year end.
- **Activity cost:** handling minutes × synthetic channel-and-period labor rate in integer cents. Allocated to the originating journey, not double-counted through joins. No fixed overhead, wage burden, or elasticity modeled.
- **Repeat rate:** number of journeys with at least one follow-up within seven days ÷ all journeys, not the simple average of subgroup percentages. Labor from follow-ups is expenditure, not established savings potential.
- **Additive bridge:** volume = change in total count × H1 average cost; mix = H2 cohort counts × H1 cohort rates less H1 total and volume effect; unit cost = H2 actual less H2 cohort counts × H1 rates. Newly observed cohorts use H2 rate as the fallback, assigning that difference to mix. Decomposition is order-dependent.

## Reproduce and verify

From the repository root run `python -m zipfile -e ServiceCost-PowerBI.zip native`, then run `python -m unittest -v test_project.py`. The Microsoft Power BI Report Author CLI was used for PBIR validation; Windows Desktop launch, M refresh, interactive render and DAX execution were **not** available in the Linux verification environment. Independent Python/SQLite results are reference values, not claims of a rendered Power BI run.

Format references: [Power BI Project format](https://learn.microsoft.com/power-bi/developer/projects/projects-overview), [Enhanced PBIR](https://learn.microsoft.com/power-bi/developer/projects/projects-report), and [TMDL documentation](https://learn.microsoft.com/analysis-services/tmdl/tmdl-overview).
