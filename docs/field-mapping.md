# Field mapping and validation

## Example: An incomplete sinking fund transfer

The Excel review showed six sinking fund transfer candidates. Each row
displayed an extracted transfer date and a note recording the source status
as “Transferred.” All six transfer amount fields were blank, and the review
classified all six records as **Missing info**.

| Field | What appeared in review | How to interpret it |
| --- | --- | --- |
| Transfer date | A populated date, such as `20-02-2026` | The date was available as a proposed value. The reviewer can compare it with the source if needed. |
| Transfer amount | A blank, highlighted amount field | The amount still needed confirmation. A blank amount cannot be interpreted as RM0.00. |
| Source status | `Source transfer status: Transferred.` in Notes | The source records the transfer status, but that status provides no evidence of the amount. |
| Review status | `Missing info` | The candidate is visible for review. A required value remains unresolved. |

This separation preserves the information the report does provide while
keeping the missing amount visible. The reviewer can enter the amount only
after finding it in the source workbook or an authoritative supporting record.

## How to read the workbook warning

The review screen also reported that two cells could not be read across the
workbook. That warning is at workbook level. The screen alone does not show
whether either unreadable cell corresponds to a blank transfer amount. To
establish the cause, check the source cells or the extraction evidence for
the affected rows.

## Design decisions

- Keep a missing value distinct from a confirmed zero.
- Preserve source notes alongside structured values so the reviewer can see
  what the report actually stated.
- Classify completeness at record level while displaying extraction warnings
  at the scope where they occurred.
- Keep the original evidence available when a reviewer confirms or corrects a
  proposed value.

[See the Compliance review example](import-walkthrough.md#example-excel-import-review)
for how the same review interface displays both **Missing info** and
**Needs correction** in one category.
