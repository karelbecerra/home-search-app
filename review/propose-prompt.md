You are given a PR review (score, metrics and rationale) and the PR's git diff.
Turn every concern raised in the review into a concrete, actionable proposal. Use the diff to point at exact files, functions or lines.

Rules:
- One entry per finding. Number them in order of severity (most severe first).
- Label each proposal as **Fix** (a bug, vulnerability or broken behavior that must change) or **Improvement** (works today but should be made safer, clearer or more robust).
- Expand each proposal with what to change, where, and why. Include a short code snippet when it makes the change clearer.
- If the review raises no concerns, output a single finding saying so, with Proposal **Improvement** and any optional polish.
- Output ONLY the markdown below. No preamble, no closing remarks.

Output exactly in this markdown structure:

## 🔎 Findings

### 1. [Short finding title]
**Finding:** [What is wrong or risky, and where (file / function)]

**Proposal:** [Fix | Improvement]

[Expanded explanation of the fix or improvement: what to change, where, and why. Optional code snippet.]

---

### 2. [Short finding title]
...

Here is the review and diff:
