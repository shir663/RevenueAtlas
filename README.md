# RevenueAtlas | Revenue, retention and billing exceptions

**Author**  ·  B Mubashshir Alam Khan

[Download the dashboard](https://github.com/shir663/RevenueAtlas/raw/refs/heads/main/Dashboard.html) · [Engineering notes](docs/engineering.md) · [Results](results) · [Reporting guide](bi/README.md)

RevenueAtlas reconciles monthly billings with contracted amounts and separates customer acquisition, retention and reactivation. The simulated subscription ledger contains 36,272 invoices from January 2024 through December 2025 across three regions and three plans.

![Benchmark summary](docs/results.svg)

## Findings from the simulated data

| 2025 KPI | Amount |
|---|---:|
| Billed revenue | $7,517,609.74 |
| Gross profit | $4,215,099.66 |
| Unapproved shortfall | $24,720.96 |
| West region, Team plan shortfall | $16,258.90 |

The West Team plan accounts for 65.8% of the 2025 gap. Review renewal calculations in this segment first, sample the largest exceptions and verify approved credits before making corrections. The generator intentionally increases the probability of a billing error there from period 15 onward. Recoverable revenue is unknown.

## Explore the dashboard

Download Dashboard.html and open it in a modern browser with JavaScript enabled. All data and charts are embedded, so the file works offline. Filter by region and plan, then switch between **Billing exceptions** and **Monthly results**. Export the filtered table to inspect individual differences. [Excel](bi/RevenueAtlas.xlsx) and a [Power BI project](bi/README.md) are included.

## Reproduce the analysis

Use Python 3.11–3.13 in a fresh virtual environment. The reference run used Python 3.13. From the repository root, run the following commands.

```sh
python -m pip install -r requirements.txt
python pipeline.py
python -m unittest -v
python build.py
python build_bi.py
```

The pipeline regenerates the synthetic inputs and result files. The dashboard build embeds results/data.json into the layout and scripts in dashboard/. The local pipeline and tests use the Python standard library. The requirements file includes the optional PostgreSQL driver. To load the same invoices in PostgreSQL, use a fresh, empty schema, define DATABASE_URL outside Git, then run `python pipeline.py --postgres`. The loader creates tables and views and checks that there are 216 result groups. See [analysis.sql](analysis.sql) for the window calculations and [measures.dax](bi/measures.dax) for reporting measures.
