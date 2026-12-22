# Monthly Report ETL

Load synthetic property-finance CSV reports into PostgreSQL. The natural key is
property code and reporting month. A source-supplied revision identifies each
version of that report.

Python validates and normalises each CSV before generating one SQL statement.
PostgreSQL serialises uploads for the same report key and retains revision
history. The current-report view exposes one record per property and month.

## Run

Requires Python 3.10+ and PostgreSQL with the psql client. Run in the repository
root. Set PGDATABASE to a **disposable database** and configure PGHOST, PGPORT,
PGUSER and authentication as needed. The script uses the monthly_etl schema.

~~~powershell
psql -X -v ON_ERROR_STOP=1 -f schema.sql
foreach ($file in 'original','original','corrected','original','invalid') {
    $sql = python etl.py "samples/$file.csv"
    if ($LASTEXITCODE -ne 0) { continue }
    psql -X -v ON_ERROR_STOP=1 -At -c $sql
    if ($LASTEXITCODE -ne 0) { throw "Load failed for $file" }
}
psql -X -c "TABLE monthly_etl.current_report"
psql -X -c "SELECT count(*) FROM monthly_etl.report_revision"
~~~

| Upload | Expected result | Current rows | Stored revisions |
|---|---|---:|---:|
| Original revision 1 | Inserted | 1 | 1 |
| Exact re-upload | Duplicate | 1 | 1 |
| Corrected revision 2 | Corrected | 1 | 2 |
| Late re-upload of revision 1 | Stale | 1 | 2 |
| Missing collections | Rejected before SQL | 1 | 2 |

A different payload using the same current revision fails without writing.
Missing values are rejected rather than silently converted to zero. Revisions
are full monthly snapshots. Monetary values are stored as exact decimals.

This standalone portfolio project starts with an exported CSV. It uses synthetic
records and has no dependency on APEX CHOICE or its production database.

## Verified result

Validated on PostgreSQL 17 with the bundled synthetic reports. The final result
was one current row and two stored revisions. The current row was revision 2,
with collections of RM24,500.00 and closing arrears of RM40,500.00. An invalid
CSV and a same-revision payload conflict did not modify the result.

