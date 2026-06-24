## FRS-005

Category: eval_oracle_issue
Prompt summary: Approved assets under a campaign folder with generic brand wording.
Issue: The expected body adds a created-date descending sort, but the prompt does not ask for newest/latest/recent ordering or any explicit ranking.
Why not fixed in skill: Adding default recency sorting to ordinary approved asset listings would overfit this case and could change broad listing/report behavior that should remain relevance or API-default ordered.
Suggested corpus/harness action: Either add explicit recency/sort wording to the prompt or remove the expected sort from the oracle.

## FRS-051

Category: harness_issue
Prompt summary: Stock images under a folder sorted by file size.
Issue: The selected final asset search body matched the expected query, projection, limit, and sort, but the task failed because the stream timed out after 300 seconds.
Why not fixed in skill: The query construction already satisfied the oracle; changing skill guidance would not address a post-query streaming timeout.
Suggested corpus/harness action: Treat matching-body timeouts separately from query-body failures or extend/debug the harness completion path.

## FRS-069

Category: harness_issue
Prompt summary: Stock folder custom metadata compliance audit.
Issue: The selected final asset search body matched the expected query, projection, and limit, but the task failed because the stream timed out after 300 seconds.
Why not fixed in skill: The query construction already satisfied the oracle; changing skill guidance would not address a post-query streaming timeout.
Suggested corpus/harness action: Treat matching-body timeouts separately from query-body failures or extend/debug the harness completion path.
