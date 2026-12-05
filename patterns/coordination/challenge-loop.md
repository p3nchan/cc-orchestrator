# Challenge Loop

> When one agent reviews another's output, politeness is the default failure mode. A challenge loop forces review to produce evidence, not vibes.

**Category**: Quality Control | **Complexity**: High | **Prerequisite**: [Task Envelope](task-envelope.md)

---

## Problem

You ask Agent B to review Agent A's work. Agent B says "looks good" or raises vague concerns like "this might be risky." Nothing is falsifiable. Nothing changes. The system feels rigorous because two agents looked at the same artifact, but the review loop is mostly theater.

This gets worse when both agents share the same style, training priors, or desire to be agreeable. [SycEval](https://arxiv.org/abs/2502.08177) (AIES 2025) observed sycophantic behavior in 58% of the cases it tested. If your review stage is not explicitly adversarial, it will drift toward rubber-stamping.

## Solution

Run review as a **Challenge Loop**:

```
Producer (Agent A) → Challenger (Agent B, different model family) → Judge (orchestrator)
```

The rule is simple: every challenge must come with **testable evidence**. No evidence, no challenge.

### Acceptable evidence

| Evidence Type | What It Looks Like |
|---------------|--------------------|
| **Failing test** | "This input should return 400. It returns 200." |
| **Reproducible counterexample** | "This strategy loses money when slippage is > 10 bps." |
| **Spec violation** | "Acceptance criterion 3 requires idempotency. The handler mutates state on retry." |
| **Measurable regression** | "Latency increased from 120ms to 480ms on the benchmark fixture." |

If the challenger cannot produce one of these, the orchestrator should treat the feedback as weak by default.

## How It Works

### 1. Use role separation on purpose

The producer is trying to finish the work. The challenger is trying to break it. The judge decides what matters.

Use a different model family for the challenger. Models are weak at catching their own mistakes: [Huang et al.](https://arxiv.org/abs/2310.01798) (ICLR 2024) found LLMs struggle to self-correct without external feedback, and [Self-Correction Bench](https://arxiv.org/abs/2507.02778) saw the same pattern in open-source models. Two agents that share the same training and the same blind spots mostly agree with each other. Cross-family disagreement is the signal you want.

### 2. Make the judge decide after an independent read

Before reading the challenger's notes, the judge should form an independent assessment of the artifact. This is the easiest anti-sycophancy control. Otherwise, the judge gets anchored by the first critique it sees.

After that, classify each challenge:

| Verdict | Meaning | Action |
|---------|---------|--------|
| **VALID** | The evidence proves a real issue | Fix it |
| **PARTIAL** | The concern is directionally right, but the evidence is incomplete or overstated | Narrow the issue, then fix or re-test |
| **NOISE** | The challenge is not supported, not relevant, or already handled | Discard it |

### 3. Don't ask for a quota of findings

Zero findings is a valid review. A challenger told to "list 3 ways this will fail" will find three, real or not. Ask instead for every failure mode it can support, each with a trigger, a likelihood, and a fix cost. If, over a few reviews, almost everything it raises is ruled NOISE, change the prompt or the reviewer.

### 4. Converge on the ledger, not on a quiet round

Keep a short ledger: each challenge, its ruling, and its status. Stop the loop when both are true:

1. Nothing is open: every VALID is fixed, and every PARTIAL is fixed, re-tested, or accepted as a named risk
2. All external tests pass

A round with zero new VALID challenges doesn't close a PARTIAL from an earlier round. Do not keep looping just because another round is available.

### 5. Cap the loop

Use two caps:

| Cap | Rule | Why |
|-----|------|-----|
| **Soft cap: 3 rounds** | If round 2 made no progress, stop and diagnose. If round 3 still finds Bugs in the same feature, decide whether to cut or defer that feature before fixing again | Repeated bugs in one place usually mean a wrong spec or abstraction, not a missing patch |
| **Hard cap: 10 rounds** | Escalate to a human with the best current state and unresolved issues | Beyond this point, the loop is no longer quality control. It is churn. |

### 6. Escalate to Expert-Executor early

If the loop stalls at round 2, do not let the executor keep trying random fixes. Switch patterns:

```
Executor stalls → Senior agent diagnoses → Executor applies narrowed fix
```

When the loop stalls, the problem is usually strategic: bad spec, wrong abstraction, or the wrong test target.

## Anti-Patterns

### DOT (Degeneration-of-Thought)

Each round gets longer, more complicated, and less grounded in evidence.

**Fix**: Force the challenger to attach one testable artifact per claim.

### Mirror Loop

Producer and reviewer share the same model family and mostly restate each other in different words.

**Fix**: Switch reviewer family. Similar priors create similar blind spots.

### Rubber-stamping

The reviewer approves because the output looks polished.

**Fix**: Review against the spec and tests, not tone or confidence.

### Sycophantic challenge theater

The reviewer tries to sound critical but raises low-value objections that never survive validation.

**Fix**: Rule every challenge VALID, PARTIAL, or NOISE and look at the mix across a few reviews. Mostly NOISE means the prompt or the reviewer needs to change.

## Example (illustrative)

A team used a challenge loop to pressure-test the spec for a nightly data-import job:

| Round | VALID | NOISE | What Happened |
|-------|:---:|:---:|---------------|
| R1 | 3 | 7 | Challenger found a timezone bug in date parsing, a missing retry limit, and an unbounded file read |
| R2 | 2 | 4 | Producer fixed all three; reviewer found a path that inserts duplicate rows |
| R3 | 1 | 2 | Only the batch-split logic remained broken |
| R4 | 1 | 1 | Judge marked one claim PARTIAL and narrowed it to a single fixture |
| R5 | 0 | 1 | No new VALID, but the PARTIAL fixture still failed, so the loop continued |
| R6 | 0 | 0 | Fixture fixed, ledger empty, external tests green → ACCEPT |

The key was not "six rounds." The key was that every accepted challenge came with evidence the judge could test.

---

*See also: [Task Envelope](task-envelope.md), [Model Selection](../../guides/model-selection.md), [Error Handling](../../guides/error-handling.md)*
