# Task Envelope Template (Lightweight)

*Background file from March–April 2026, not re-verified. Where it differs from the [maintained files](../README.md#maintained-re-checked-december-2026), they win.*

For small, well-understood tasks. Use the [full template](task-envelope.md) for anything more complex.

---

```markdown
## Task: {task-id}

- **Goal**: {One sentence}
- **Inputs**: `{file-path}` — {brief description}
- **Output**: `{output-file-path}` — {expected format}
- **Stop if**: {condition to bail out}
```

---

## When to Use Lightweight vs Full

| Signal | Template |
|--------|----------|
| One file, known fix | Lightweight |
| Single clear objective | Lightweight |
| No risk of side effects | Lightweight |
| Multiple acceptance criteria | Full |
| Needs explicit tool restrictions | Full |
| Risk level medium or high | Full |
| Depends on other tasks | Full |
