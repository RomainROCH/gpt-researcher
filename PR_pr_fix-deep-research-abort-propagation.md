# One-line summary

Propagate `RetrievalFailureError` out of deep research and cancel sibling tasks instead of swallowing the abort condition.

## Problem

Deep research launched nested researchers concurrently, but `process_query()` swallowed `RetrievalFailureError` inside a broad exception handler. That meant fail-fast retrieval safeguards could disappear inside deep-research subqueries instead of aborting the run cleanly.

Depends on PR #TBD (`pr/feat-preflight-and-budget-safeguards` branch in this fork).

## Solution

- re-raise `RetrievalFailureError` inside deep-research query processing
- cancel sibling tasks when one subquery raises, so the abort path stops further work promptly
- add a focused regression test showing that the retrieval abort propagates through deep research when the safeguard dependency is present

## Testing

Verified locally with:

- `uv run python -c "import gpt_researcher; print('ok')"`
- `uv run python -m unittest tests.test_deep_research_fail_fast tests.test_budget_cap_binding`

## Breaking changes

None.

## Related issues

None identified.
