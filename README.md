# Smart Import ETL

A data engineering case study on turning property management reports into reviewed, traceable database records.

APEX Smart Import takes reports in PDF, Excel, CSV, and Word formats and prepares their contents for a monthly property management system. It preserves source evidence during extraction, validates proposed changes before saving them, and handles dependencies between records. The workflow also supports recovery after an interrupted import and reversal of eligible committed changes.

## The problem

A single monthly report can contain billing and collection figures, arrears balances, maintenance updates, and other property records. Fields may be missing, scanned pages may contain OCR errors, and some records depend on earlier entries. A user may also submit an updated report after the original was imported.

The workflow needs to answer three questions before it writes to the database:

- Where did each proposed value come from, and can a reviewer verify it?
- Which records can be imported now, and which need a correction or a prerequisite?
- How can a user recover an interrupted operation or reverse eligible changes after a commit?

## The APEX Smart Import workflow

```mermaid
flowchart TD
    A["Property management report"] --> B["Document extraction and OCR"]
    B --> C["Field mapping and source evidence"]
    C --> D["Staging and review"]
    D --> E["Dependency-aware batch planning"]
    E --> F["Server validation and commit"]
```

| Stage | Engineering decision |
| --- | --- |
| **Extract** | Use format-specific parsers. The web OCR path uses Tesseract.js with English and Malay language data to extract text from scanned pages. |
| **Map** | Convert extracted values into typed fields and retain available source evidence, such as a page or row reference. Flag uncertain values, including low-confidence OCR results, for review. |
| **Review** | Check the proposed values, property scope, reporting month, and match status before a record can be selected for import. |
| **Plan** | Separate ready, queued, and blocked records. Records that depend on an earlier change wait until that prerequisite has been saved and the dependent records can be revalidated. |
| **Commit** | Revalidate each batch on the server using the approved selection and current record revisions. Record the outcome so it can be checked later. |

### Example: Importing balances in the right order

If a report contains earlier and later balances for the same unit, the later record may depend on the earlier one. The planner can admit the validated earlier balance first, then queue the later balance for another validation pass after the earlier one is saved. Independent records can continue when eligible. Records with unresolved issues stay in review.

This is why the workflow separates approval from commit. A reviewer can approve the intended records, and the system can still check whether each destination is ready at the time of the write.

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
