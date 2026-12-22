# Smart Import pipeline architecture

APEX Smart Import converts property reports into proposed changes to monthly
report records. A single workbook can contain financial, operational, and
compliance records with different required fields and matching rules. The
pipeline preserves evidence from the original report, gives a reviewer a chance
to resolve uncertainty, and checks that approved changes can still be applied
when the system commits them.

## From source document to database

```mermaid
flowchart TD
    A["PDF, Excel, CSV or Word report"] --> B["Extract text and table data"]
    B --> C["Map fields and retain source evidence"]
    C --> D["Stage candidates for review"]
    D --> E["Plan eligible batches"]
    E --> F["Revalidate and commit on the server"]
```

| Stage | What happens | What moves forward |
| --- | --- | --- |
| **Extract** | Format-specific parsers read text and tables. The web OCR path uses Tesseract.js for scanned pages. | Extracted content with available source references |
| **Map** | The mapper converts source content into proposed field values. It preserves source evidence and flags values that need verification. | Candidate records with proposed values and field issues |
| **Review** | The reviewer checks the destination property and reporting month, resolves field issues, and confirms which candidates to include. | Reviewed records and the approved selection |
| **Plan** | The planner groups eligible records into batches and separates records that are ready, waiting on prerequisites, or blocked by an issue. | The next eligible batch |
| **Commit** | The server rechecks the submitted selection, record revisions, and destination state before applying the changes. | Committed changes and an operation record |

## Source, proposed, and reviewed values

A source value is what the report shows. A proposed value is what Smart Import
derives for a destination field. A reviewed value is what the reviewer has
checked or corrected. Keeping those stages distinct makes it possible to
explain where a value came from and why it was accepted.

For example, an Excel workbook can contain a transfer date and mark a transfer
as completed while leaving the amount blank. The date can still populate the
candidate, while the missing amount is flagged for review. This lets the
reviewer focus on the specific field that needs evidence.

[See the Excel review screenshot in the import walkthrough](import-walkthrough.md#example-excel-import-review).

## Why the pipeline uses batches

Some records depend on earlier changes. For example, a later balance for a
unit may require an earlier balance to be saved first. The planner can queue
the later record while allowing eligible independent records to move forward.
After the earlier balance is committed, the dependent record can be
revalidated against the updated destination.

The review selection and the state of the destination can change over time.
Server-side revalidation at commit protects the approved operation when the
underlying records have changed since review.

## After a commit request

| Situation | How the workflow handles it |
| --- | --- |
| The client loses the response after submitting a request. | The recovery workflow retains the exact pending operation so its outcome can be checked before any retry. |
| A confirmed batch needs to be undone. | The reversal workflow requests a preview for an eligible batch, shows the affected values, and verifies the result after confirmation. |

This page describes the APEX application workflow. The runnable
[Python and PostgreSQL demo](../README.md#optional-runnable-demo) verifies a
smaller set of scenarios: CSV validation, exact re-uploads, and report
corrections.
