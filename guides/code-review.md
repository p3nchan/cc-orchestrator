# Code Review Guide

> Self-review catches surface bugs. Independent review catches the bugs that survive generation. Spend your review budget on independence, not ritual.

---

## Problem

Most AI coding workflows generate code, then ask the same model to "review" it. That feels disciplined, but the review is structurally weak: if the reviewer shares the generator's assumptions, the important mistakes are the ones most likely to survive. Research shows the same shape in a narrower setting: [Self-Correction Bench](https://arxiv.org/abs/2507.02778) found 14 open-source, non-reasoning models fixed errors far more often when the errors came from outside than when identical errors were their own (a 64.5% "blind spot"). That's self-correction, not code review, so read it as a direction, not a rate.

## The Core Shift

Skip self-review. Go straight to **cross-family review**.

Self-review still costs tokens. It just does not buy much independence. That budget is better spent on a genuinely separate reviewer with different priors, training data, and failure modes.

## How It Works

### 1. Review against executable criteria

Every review should start from:

- acceptance criteria
- interface contract
- tests or scenarios

Without that, the process becomes circular: generator and reviewer both reason from the same artifact and the same unstated intent, so the reviewer can only check the code against itself. Tests and scenarios give the review something outside both models to check against.

### 2. Use a different model family for review

Models tend to make the same mistakes as their relatives: models from the same provider, or with the same base architecture, have more correlated errors (Kim et al., ["Correlated Errors in Large Language Models"](https://proceedings.mlr.press/v267/kim25e.html), ICML 2025). That is the practical reason to have Claude review GPT code, or GPT review Claude code.

There is a limit, though. As models get more capable, their mistakes get more similar (Goel et al., ["Great Models Think Alike and this Undermines AI Oversight"](https://proceedings.mlr.press/v267/goel25b.html), ICML 2025). Cross-family review helps; it doesn't erase blind spots every model shares, which is why the executable criteria in step 1 come first.

### 3. Keep the review team small

Two reviewers is the practical ceiling. In a large inspection experiment, four reviewers took significantly more effort than two ([Porter et al., 1997](https://users.ece.utexas.edu/~perry/education/SE-Intro/porter-tse23.pdf)). Reviewers also find fewer defects per line once a review runs past about 200 lines (SmartBear, *Best Practices for Peer Code Review*, reporting its study of code review at Cisco). Keep each review small.

In practice:

| Setup | Use It When |
|-------|-------------|
| **1 reviewer** | Normal code changes with strong tests |
| **2 reviewers** | Security-sensitive code, ambiguous logic, or weak test coverage |
| **3+ reviewers** | Usually overhead unless you are doing human-facing signoff |

### 4. Watch for Validation Retreat

One of the easiest ways for an AI fix loop to look successful is to modify tests until they pass. Surface looks green. The bug is still there.

That failure mode deserves a name: **Validation Retreat**.

Every review pass should check:

1. Did tests change during the fix loop?
2. If yes, did the spec justify the change?
3. Did the code get more correct, or did the benchmark get easier?

### 5. Minimize stages

Review pipelines have a compound reliability problem. If each step is 95% reliable, the total pipeline is:

| Steps | End-to-End Reliability |
|-------|------------------------|
| 4 | 81.5% |
| 7 | 69.8% |

Fewer stages with higher independence beat more stages with weak independence. That is why "generate → self-review → self-fix → self-review again" often underperforms "generate → cross-family review → fix → accept."

### 6. Use ensembles only when the task justifies it

Ensembles of generators or reviewers can beat the best single model, but the gain comes from designed independence plus validation, not from adding reviewers indefinitely. One fresh cross-family reviewer covers most work; save a second, blind reviewer for changes that are irreversible or security-sensitive.

### 7. What the reviewer returns

Give the reviewer the artifact itself, not the writer's summary: a summary carries the writer's blind spots into the review. Ask for a verdict per finding:

| Verdict | Meaning |
|---|---|
| **LGTM** | Checked, nothing found. Zero findings is a valid result. |
| **Concern** | A plausible risk the evidence doesn't establish. You may accept it as a named risk. |
| **Bug** | Blocks acceptance. Needs a supported counterexample, a violated requirement, or a trust-boundary, data-loss or security defect. |
| **Escalate** | A decision the reviewer can't make: scope, trade-off, or something only the owner knows. |

Each finding names its trigger, how likely it is, the fix cost, and the `file:line` it rests on. Over-building is a finding too.

## Practical Review Checklist

Use a checklist built from the spec, not from reviewer intuition:

| Check | Example |
|------|---------|
| **Acceptance criteria** | "Does invalid date input return the documented error?" |
| **Interface contract** | "Did the function signature or response schema change?" |
| **Regression risk** | "What existing path breaks if this branch executes?" |
| **Test integrity** | "Were tests weakened to get green?" |
| **Operational impact** | "Did latency, retries, or cost get worse?" |

## Anti-Patterns

### Same-model self-review as a security check

This is the highest-cost low-value review pattern.

**Fix**: Use cross-family review or skip the review stage entirely if the change is trivial and fully testable.

### Review without specs

The reviewer can only comment on style and plausibility.

**Fix**: Attach executable acceptance criteria first.

### Unlimited fix loops

Repeated review without new information just compounds the failure rate.

**Fix**: Cap review loops. Escalate when the loop stops adding evidence.

## Example (illustrative)

A team shipping a webhook deduplication fix skipped self-review and went straight to cross-family review:

1. Generator implemented the patch and added tests for duplicate webhook deliveries.
2. Reviewer from a different family ignored the prose and checked the acceptance criteria line by line.
3. Review caught one real issue: the "idempotent" handler still wrote a second order row on retry.
4. The fix loop changed one code path, not the tests.
5. Second review pass found no further spec violations, and the patch shipped.

That workflow used one generation step, one review step, one fix step, and one acceptance step. Short pipeline, independent review, no ceremonial self-approval.

---

*See also: [Spec-Driven Development](spec-driven-development.md), [Model Selection](model-selection.md), [Error Handling](error-handling.md)*
