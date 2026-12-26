uncommitted_changes is true in the header because the runner created
results.jsonl before checking git status, so it detected its own output.
Immediately after the run, `git status --short` showed only `?? results/`
and `git diff HEAD --stat` was empty: no tracked file differed from commit
90d1f93. The input hashes in the header match
baseline-v1.1.

?? results/

