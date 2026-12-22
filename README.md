# Smart Import ETL

A data engineering case study based on APEX Smart Import, a workflow
for loading property management reports into a monthly reporting system.

This repository includes a standalone Python and PostgreSQL demo that
uses synthetic property-finance data. It demonstrates how the loader
validates a report, handles re-uploads, and preserves corrections.

## The problem

A property team may upload the same monthly report twice, submit a
correction, or resend an older copy after the correction has been loaded.
The pipeline must keep one current report per property and month while
preserving the accepted revisions.

## What the demo verifies

Tested on PostgreSQL 17 with the included synthetic reports.

| Scenario | Result | Current reports | Stored revisions |
| --- | --- | ---: | ---: |
| Load the original report | Inserted revision 1 | 1 | 1 |
| Upload the same report again | Added zero rows | 1 | 1 |
| Load the corrected report | Made revision 2 current | 1 | 2 |
| Re-upload the older report | Kept revision 2 current | 1 | 2 |
| Upload a report with a missing amount | Rejected before loading | 1 | 2 |

A conflicting payload using the current revision number was also
rejected. The final current report was revision 2, with collections of
RM24,500.00 and closing arrears of RM40,500.00.

## How the demo works

```mermaid
flowchart LR
    A["Monthly report CSV"] --> B["Python validation"]
    B --> C["PostgreSQL loader"]
    C --> D["Stored revisions"]
    D --> E["Current report view"]
```

Python validates and normalises the input. PostgreSQL serialises
competing writes for the same property and month. The revision table
keeps accepted versions, and the current-report view returns the latest
revision for each property and month.

## Engineering decisions in APEX Smart Import

The broader APEX workflow extracts candidate records from property
reports and stages them for review. It retains source evidence such as
row or page references so a reviewer can check ambiguous values.

- **Dependency-aware batches.** The planner separates ready records from
  records that depend on an earlier import. For example, an earlier unit
  balance may need to be confirmed before a later balance can proceed.
- **Recovery after interruption.** The workflow retains the exact pending
  request so its outcome can be checked before retrying.
- **Import reversal.** A reviewer can preview the changes before
  reversing an eligible committed batch.

These are features of the APEX workflow. The standalone demo focuses on
CSV validation, repeat uploads, and corrections.

## Try the demo

The Python validator only uses the standard library. From the repository
root, run the following command in Windows PowerShell:

```powershell
py -3 .\etl.py .\samples\original.csv
```

This prints the generated SQL without writing to a database.

To test the database load, connect `psql` to a disposable PostgreSQL
database, apply `schema.sql`, and run the statements produced by
`etl.py` for the scenarios above in order.

## Repository contents

| Path | Purpose |
| --- | --- |
| `etl.py` | Reads and validates a monthly-report CSV and generates the load statement |
| `schema.sql` | Creates the revision table, current-report view, and load function |
| `samples/` | Contains synthetic original, corrected, and invalid reports |
