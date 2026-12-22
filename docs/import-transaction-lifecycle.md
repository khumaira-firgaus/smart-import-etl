# Import transaction lifecycle

A reviewer can approve several records from the same report, but those
records may need to be saved in a particular order. The application may
also lose its connection after submitting a batch, before confirming
whether it was committed. APEX Smart Import handles batch planning,
commit recovery, and reversal as separate decisions.

## 1. Plan which records can be saved together

Consider an illustrative import with an earlier balance and a later
balance for the same unit, plus an independent transfer record.

| Candidate | Initial decision | Reason |
| --- | --- | --- |
| Earlier balance | Ready, if validated | It can be saved without waiting for the later balance. |
| Later balance | Queued | It depends on the earlier balance being saved. |
| Independent transfer | Ready, if validated | It does not depend on either balance. |

After the earlier balance is saved, the later balance is revalidated
against the updated destination before it can be included in a later
batch. The planner determines the order. The server makes the final
decision about whether the proposed changes can be committed.

## 2. Recover when the commit outcome is uncertain

Suppose the connection drops after a batch is submitted. The caller
has no confirmation, but the server may already have completed the
write.

Smart Import retains the exact pending request and its operation ID.
On recovery, it checks the operation against the server's transaction
record. A matching receipt confirms the outcome. If the outcome is
still unresolved, the pending request remains available for recovery
without silently replacing it with a different batch.

## 3. Reverse an eligible committed batch

Start from the committed import in the import history. The system
requests a reversal preview so the reviewer can inspect affected
records and compare current values with the proposed restore values.

On confirmation, the application submits a reversal request and checks
its receipt. The reversal refers back to the original import batch,
making it possible to trace the relationship between the original
operation and its reversal.

## Evidence and scope

This page describes behavior implemented in the APEX Smart Import
batch planner, transaction workflow, and recovery journal. The examples
illustrate the application design. The standalone demo verifies CSV
validation, duplicate uploads, and revisions separately.

[Pipeline architecture](pipeline-architecture.md) ·
[Import walkthrough](import-walkthrough.md)
