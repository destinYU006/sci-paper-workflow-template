# Cumulative Locked Decisions（跨轮次已锁定修改约束）

> **Purpose**: Guarantees that Round $N$ revisions inherit and never silently undo fixes settled in Rounds $1 \dots N-1$.
> - Before editing `manuscript/` in any revision round, read every `LOCKED` row below.
> - If a new reviewer comment conflicts with a `LOCKED` rule, **STOP and ask the user** before editing (`Round X vs Round Y`).
> - Only mark a row `SUPERSEDED_BY_USER` when the user explicitly approves changing an earlier decision.

| Lock ID | Round | Trigger (`Review ID`) | Affected File / Section | Locked Scientific / Structural / Terminology Rule | Status (`LOCKED / SUPERSEDED_BY_USER`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| *(none yet)* | — | — | — | — | — |
