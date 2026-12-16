### 📊 PR Evaluation Score
**Score:** 91/100

| Metric | Status |
|---|---|
| Security | Pass |
| Code Quality | Pass |
| Edge Cases | Pass |

**Brief Rationale:** The security design is solid: API keys are compared in constant time across all keys, the app won't start without strong keys, docs and CORS are off by default, there's one error envelope with generic 500s, and tests check that keys never leak. The search core is pure and well tested, with deterministic tiebreaks and careful boundary checks. Points come off for a few small issues: the search service imports `ApiError` and the schemas from the API layer, and unauthenticated callers get 404/405 on `/v1`, so they can tell which routes exist. Also, the decoded URL path is logged unescaped, so a `%0A` in a path can forge log lines, and every request loads all listings into memory (the README already notes this trade-off).
