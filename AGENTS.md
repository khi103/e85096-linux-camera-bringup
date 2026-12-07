# Repository collaboration and session continuity

This repository records student E850-96 Linux, OV5647 and DVS bring-up. It is not a complete upstream kernel or bootloader tree.

## Required start of a new session

- Read [docs/HANDOFF_KO.md](docs/HANDOFF_KO.md) first from the current main branch; record the actual HEAD and compare the checkpoint with the latest experiment-log entry. Read README and only the relevant sections of the larger documents and code. Do not assume all prior chats or local files are accessible.
- Resume from the next unresolved gate, not from an old chat title. If the board state or artifact identity has changed, verify only the changed dependency before proceeding.
- Distinguish student board observations, host-only tests, upstream/professor results, analysis, and untested plans. A generated script or supplied command is not an executed test.
- Respond in Korean. Label commands by Windows PowerShell, WSL Ubuntu, U-Boot Minicom, or target Linux shell. Prefer one bounded, evidence-producing batch per safe validation gate with explicit stop conditions; do not break a safe batch into unnecessary turns. Use English for code identifiers and technical labels; for report English use engineering academic/IEEE style and provide Korean nuance when requested.

## Required checkpoint updates during active work

- After each substantive user experiment result, analysis that changes a decision, code/artifact change, or safety-gate change, persist the result in docs/EXPERIMENT_LOG.md and relevant status/design documents as appropriate and update docs/HANDOFF_KO.md **in the same turn before issuing the next experimental step**, preferably in one commit. Update HANDOFF even for FAIL, BLOCKED, or pending results that alter the next action. Do not wait for conversation length warnings or ask for permission again for routine documentation commits.
- Keep HANDOFF concise (target approximately 150 lines or fewer), replacing the current state/next action rather than appending an entire transcript. Preserve history in EXPERIMENT_LOG and Git history. Include KST date/time if known, last completed step, evidence references and scope, current environment, actual artifact identifiers, unresolved risks, next exact commands and expected results, stop conditions, and the last evidence commit or source references. If a command is merely proposed, say NOT RUN.
- Fetch the current file SHA/branch HEAD before updating; preserve existing records and avoid destructive history edits. Prefer fast-forward/non-force commits on the existing main workflow for routine documentation. If a concurrent change is detected, reread/reconcile rather than overwrite. Verify resulting remote commit and HANDOFF contents; report the commit link or explicit failure. Do not say saved unless verified.
- Never publish original personal/device-identifying logs, credentials, firmware, licensed course materials, vendor images or source without appropriate permission. Record sanitized evidence, sizes/hashes and local paths instead. Keep report files unchanged unless requested.
- GitHub is an external checkpoint, not background synchronization of ChatGPT conversations. If repository write access is unavailable, tell the user what was not saved and provide a compact handoff they can preserve. New chat must be given this repository or its handoff link and have access.

## Hardware safety

Follow the latest HANDOFF and installation gate. Keep verified recovery inputs and current working connection. No unapproved flash, erase, GPT repair, boot0/boot1 write, saveenv, firmware load/copy, rw mount, switch_root, power cycle or risky driver probe. Existing userdata installation authorization is not authorization for other changes. Review write/recovery risk and obtain specific authorization where required before entering a new write-capable stage. Stop on mismatches, unexpected device state or I/O errors; do not auto-retry. Do not silently treat upstream reference behavior as proof of student board behavior.
