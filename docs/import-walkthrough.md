# From scanned report to committed records

This walkthrough uses a fictional property report to explain the APEX
Smart Import workflow. The scenario illustrates the application design.
The standalone PostgreSQL demo in the README has its own verified results.

## 1. Verify an uncertain source value

A scanned report contains a collection amount that OCR reads with low
confidence. Smart Import retains the extracted value and its source
reference so the reviewer can compare it with the original page. The
reviewer checks the amount before approving the record for import.

The source reference matters because a plausible-looking number can
still be wrong. It gives the reviewer a specific place to check.

## Example: Excel import review

![Compliance import review showing three records with missing information and five requiring correction](../smart-import-compliance-review.png)

*Smart Import classified eight compliance records during Excel import review.
Three had missing information and five required correction. Highlighted fields
show where the reviewer needs to check or confirm values before saving.*

## 2. Save prerequisite records first

The same report contains earlier and later balances for one unit. The
later balance depends on the earlier one being available. The planner
can put the validated earlier balance in the first batch and queue the
later balance. Once the earlier balance is saved, the later record can
be revalidated against the updated destination.

Independent, eligible records can continue. Unresolved records remain
in review.

## 3. Recover when the result is uncertain

Suppose the connection drops after the user confirms an import. The
client may have missed the response even though the server received the
request. Smart Import retains the exact pending operation so its
outcome can be checked before the workflow decides whether it needs to
be retried.

## 4. Reverse an eligible completed import

If the user later finds that a committed batch should be undone, the
workflow requests a reversal preview. The preview shows the current
values and the values to be restored. After confirmation, the workflow
verifies the reversal receipt.
