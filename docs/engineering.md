# RevenueAtlas engineering notes

## Invoice model

The local pipeline creates an in-memory SQLite database. [analysis.sql](../analysis.sql) creates a ledger, an exception view and a complete period-by-region-by-plan table. Window functions identify the preceding invoice for each account. The simulator keeps plan and region fixed per account. If customers can migrate plans, define attribution for both ends of a transition before using plan retention.

| Measure | Definition |
|---|---|
| Revenue | Amount billed in the period |
| Gross profit | Billed amount less direct costs |
| Gross margin | Aggregate profit divided by aggregate revenue |
| Expected billing | List value less approved credits |
| Leakage | Expected billing less billed amount under the simulated no-overbilling constraint |
| Acquired | First observed invoice |
| Retained | An invoice exists in the immediately preceding month |
| Reactivated | A previous invoice exists but there was a gap |
| Retention | Retained accounts divided by accounts active in the previous month |

Invoice values are stored as integer cents. The dashboard converts them to US dollars. Active accounts are a monthly stock and should not be summed to estimate annual distinct customers. The first period has no prior denominator. Annual weighted retention divides total retained by eligible prior account-months.

## Reconciliation and debugging

A calendar grid fills empty segment-months before the lag calculation. Otherwise a gap could compare a month to the last nonempty month. A fixture with an account that returns after an absence tests this boundary. The primary key rejects repeated account-period invoices.

A resource warning exposed an unclosed SQLite connection during testing. Wrapping the connection with contextlib.closing releases it after each run. The ledger checks now reconcile every monthly group and the detail file. Across both years there were 755 billing exceptions. A separate PostgreSQL-compatible PGlite check exercised SQL calculations. The optional network driver was not tested against a managed server.

## Review trail

Use [performance.csv](../results/performance.csv) for the 216 monthly groups, [exceptions.csv](../results/exceptions.csv) to investigate individual invoice gaps and [invoices_sample.csv](../results/invoices_sample.csv) to inspect example ledger columns. The generator recreates the full invoice table. Billings and delivery costs alone cannot establish recognized revenue or net profit.
