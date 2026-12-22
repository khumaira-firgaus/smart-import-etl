# Smart Import ETL

A data engineering case study on turning property management reports into reviewed, traceable database records.

APEX Smart Import takes reports in PDF, Excel, CSV, and Word formats and prepares their contents for a monthly property management system. It preserves source evidence during extraction, validates proposed changes before saving them, and handles dependencies between records. The workflow also supports recovery after an interrupted import and reversal of eligible committed changes.

## The problem

A single monthly report can contain billing and collection figures, arrears balances, maintenance updates, and other property records. Fields may be missing, scanned pages may contain OCR errors, and some records depend on earlier entries. A user may also submit an updated report after the original was imported.

The workflow needs to answer three questions before it writes to the database:

- Where did each proposed value come from, and can a reviewer verify it?
- Which records can be imported now, and which need a correction or a prerequisite?
- How can a user recover an interrupted operation or reverse eligible changes after a commit?

## How Smart Import decides what to commit

A monthly report can contain usable records alongside incomplete values
and records that depend on earlier entries. Smart Import stages
candidates for review, then processes approved records in batches as
their prerequisites become available.

```mermaid
flowchart TD
    A["Extract and map report data"] --> B["Review candidates against the source"]
    B --> C{"Approved and eligible?"}
    C -->|Field needs attention| D["Keep in review"]
    D -->|After verification| B
    C -->|Prerequisite pending| E["Queue and revalidate"]
    E -->|After prerequisite commits| C
    C -->|Ready| F["Server revalidation and commit"]
```

For scanned pages, the web extractor uses Tesseract.js. Low-confidence
values are flagged for review alongside available source evidence.
The Excel example shows a different validation case: the source
records a transfer date and status, but the amount still needs
verification.

[See the field-mapping example](docs/field-mapping.md) ·
[See what each pipeline stage passes forward](docs/pipeline-architecture.md)

## Recovery and reversal

| Situation | How the workflow handles it |
| --- | --- |
| The connection drops before the user receives confirmation. | The recovery layer retains the exact pending request so the workflow can check its outcome before treating the operation as failed or attempting it again. |
| A completed import needs to be undone. | The reversal flow requests a server preview for eligible batches, shows the current and proposed restore values, and verifies the reversal receipt after confirmation. |

These controls address different stages of an import. Recovery resolves uncertainty about whether an operation completed. Reversal acts on an operation that has already been committed.

## Explore the case study

| Page | What you'll see |
| --- | --- |
| [Import walkthrough](docs/import-walkthrough.md) | The Excel review screen, including how Smart Import presents records with missing information or values requiring correction. |
| [Pipeline architecture](docs/pipeline-architecture.md) | What each stage passes forward, from extracted source evidence to an approved batch that the server can revalidate. |
| [Field mapping and validation](docs/field-mapping.md) | A sinking fund transfer example showing why a recorded transfer date and status are insufficient to infer a missing amount. |
| [Import transaction lifecycle](docs/import-transaction-lifecycle.md) | How the planner handles prerequisite records, how the app checks an interrupted commit, and how a reviewer previews a reversal. |

## Optional runnable demo

The files in this repository implement a small Python and PostgreSQL example with synthetic financial reports. The example covers CSV validation, repeat uploads, and report corrections. The OCR, dependency planning, recovery, and reversal sections above describe the broader APEX workflow.

In the demo, **property code and reporting month** identify a report. A source-supplied **revision number** identifies a version of that report. PostgreSQL stores accepted revisions and exposes the newest revision in a current-report view.

### Verified results

The following scenarios were verified on PostgreSQL 17 using the included sample files.

| Scenario | Result | Current reports | Stored revisions |
| --- | --- | ---: | ---: |
| Upload the original report | Revision 1 inserted | 1 | 1 |
| Upload the original report again | Duplicate detected, zero rows added | 1 | 1 |
| Upload the corrected report | Revision 2 becomes current | 1 | 2 |
| Re-upload revision 1 | Older revision skipped | 1 | 2 |
| Upload a report with a missing collections amount | Rejected before loading | 1 | 2 |

A different payload submitted under the current revision number was also rejected. The current report remained at revision 2, with collections of **RM24,500.00** and closing arrears of **RM40,500.00**.

### Run the demo

You need Python 3.10 or later to validate the files. To run the database examples, you also need `psql` and access to a disposable PostgreSQL database. Configure `psql` to connect to that database before running the load commands.

From the repository root in Windows PowerShell, preview the original report's load statement:

```powershell
py -3 .\etl.py .\samples\original.csv
```

The validator uses the Python standard library. It prints SQL after validation and leaves execution to `psql`.

To reproduce the upload sequence, initialise the schema in a fresh demo database, then run the sample inputs in order:

```powershell
psql -X -v ON_ERROR_STOP=1 -f .\schema.sql
if ($LASTEXITCODE -ne 0) { throw 'Schema setup failed.' }

foreach ($sample in 'original', 'original', 'corrected', 'original', 'invalid') {
    Write-Host "Checking $sample.csv"
    $sql = py -3 .\etl.py ".\samples\$sample.csv"

    if ($LASTEXITCODE -ne 0) {
        if ($sample -eq 'invalid') { continue }
        throw "Validation failed for $sample.csv."
    }

    if ($sample -eq 'invalid') { throw 'The invalid sample unexpectedly passed.' }

    psql -X -v ON_ERROR_STOP=1 -At -c $sql
    if ($LASTEXITCODE -ne 0) { throw "Load failed for $sample.csv." }
}
```

Inspect the current report and its stored revisions:

```powershell
psql -X -c "TABLE monthly_etl.current_report"
psql -X -c "SELECT property_code, report_month, revision, collections, closing_arrears FROM monthly_etl.report_revision ORDER BY property_code, report_month, revision"
```

### Repository contents

| Path | Purpose |
| --- | --- |
| `etl.py` | Validates and normalises a report CSV, then generates its PostgreSQL load statement |
| `schema.sql` | Defines the revision table, current-report view, and load function |
| `samples/original.csv` | First report version and the input for the duplicate-upload test |
| `samples/corrected.csv` | Corrected values for the same property and reporting month |
| `samples/invalid.csv` | A report with a missing collections amount |
