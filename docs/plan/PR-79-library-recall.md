# PR-79 - Answer ordinary Library questions more accurately

After PR-78 and the separate PDF lock update, improve CLI and local tool
recall. Amend ADR-0008 section 5 and the matching specifications. A miss
reports the result of this query. Coverage still describes source availability.

Keep the original full-text query first. Only after zero hits, allow one
disclosed phrase retry for a small set of simple English questions. Preserve
all subject terms, numbers and identifiers. Decline ambiguous or negative
rewrites. Keep the original question, score threshold, citation shape, final
source validation and task retention. Leave literal Library search unchanged.

Exercise the three known question and keyword pairs, unsupported and
wrong-code controls, exact hits, threshold, partial coverage, source changes,
ignore rules, no-save and local tool read-only behavior. Run the full suite,
review the diff independently and require passing CI before remote merge.
No new dependencies, stored questions, remote retrieval or version bump.
