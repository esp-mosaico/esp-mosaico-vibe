# Independent delivery report

Use NOTES to supplement [report.py](../scripts/report.py). Cite actual
artifacts. In a manual report include the original source, delivery path,
source and build commits, workspace lock and repository layout.

Lead with the latest `release-check` checklist. Separate open questions from
reused choices, pending work and transfer checks. Include the exact preview
and target. Never equate exit 0 with approval.

| Scope | Evidence to record |
| --- | --- |
| Application | Features, baseline, repairs, changed behavior and unresolved risks |
| Storage and dependencies | NVS ownership, partition layout, actual SDK, BSP, Utils and engine inputs |
| UI | Language policy, rendered text and assets, hashes, simulator commands, input and state transitions |
| Hardware | Board, slot, observed input and output, regression results, pending checks and reasons |
| Capacity | Firmware and resource sizes, load failures and device-only memory measurements |
| Distribution | Code and asset notices, rights questions, privacy review, tested firmware and ZIP hashes |
| Cleanup | Kept or moved files, recovery path and exceptions |

Separate source inspection, host, simulation, build and hardware evidence.
Label each passed, failed, unverified or not applicable. State the actual
outcome (local package, draft, submitted or published) and any remaining action.
Do not infer hardware success from a receipt.
