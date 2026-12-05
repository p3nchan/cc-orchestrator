# Task Envelope Template (Full)

Copy and fill in for each worker task. This is the **worker** shape; the advisor shape is at the bottom.

---

```markdown
## Task: {task-id}

- **Goal**: {One sentence describing the desired outcome}
- **Acceptance Criteria**:
  - {Criterion 1 — objective, verifiable}
  - {Criterion 2}
  - {Criterion 3}
- **Inputs**:
  - `{file-path}` — {one-line description of what this file contains}
  - `{file-path}` — {one-line description}
- **Allowed Tools**: {explicit list: read files, write files, run tests, web search, etc.}
- **Forbidden**: {explicit list: do not delete files, do not access paths outside X, etc.}
- **Risk Level**: {low / medium / high}
- **Deadline**: {when to stop and report where you are}
- **Checkpoint**: {When to save progress — e.g., "after data collection, before analysis"}
- **Stop Conditions**:
  - {Condition that means "give up" — e.g., "input file is missing or malformed"}
  - {Condition — e.g., "the same step fails twice"}
- **Output**:
  - Path: `{output-file-path}`
  - Format: {markdown / JSON / CSV / etc.}
- **Output Protocol**: Your FIRST line must be one of:
  - `COMPLETED: {summary}` if successful
  - `FAILED: {reason}` if unsuccessful
  - `BLOCKED: {reason}` if you cannot proceed
```

---

## Usage Notes

- **Goal**: Should be achievable in a single agent session. If it needs multiple phases, split into separate envelopes.
- **Acceptance Criteria**: Must be objectively verifiable. "Good analysis" is not verifiable. "Contains >= 3 comparison dimensions with data sources cited" is.
- **Inputs**: Always provide paths + brief descriptions. Never paste full file contents into the envelope.
- **Allowed Tools**: Be explicit. Omissions are ambiguous. The brief guides an honest worker; the sandbox is what stops a confused one (see [Security Guardrails](../guides/security-guardrails.md)).
- **Deadline**: A prompt can't enforce a tool-call budget; a deadline plus a stop condition is what keeps a run bounded. Enforce the deadline from the orchestrator side.
- **Stop Conditions**: Tell the agent when to give up. Without this, agents will retry forever or hallucinate a result.

---

## Advisor brief

For a plan or spec you want challenged before anything gets built.

```markdown
## Advice: {decision-id}

- **Decision context**: {What is being decided, and why now}
- **What you need**: {The questions; attach a concrete proposal to attack, not an open question}
- **Constraints**: {What can't change}
- **What would change your mind**: {Evidence that would flip the decision}
- **Output**: {Path and format; every claim cites file:line or a URL}
```

For mechanical batches, cut the brief down to exact input, exact output format, and what to do on an error. No creative latitude.
