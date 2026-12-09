# Public lineage preparation

- repositories: 2
- artifacts: 829
- originals: 530
- archive members: 299
- exact hash groups including singletons: 803
- exact duplicate groups: 24
- exact duplicate members: 50
- candidate groups: 230
- distinct different hash candidate pairs: 1244
- candidate groups with version difference: 13
- conservative lineage groups: 2
- development cases: 11
- development lineage ids: 1
- static membership declarations: 647
- static name gaps: 151

Counts describe the [public inventory](lineage.json); candidate groups overlap and remain unadjudicated. This summary contains no case keys. Hash inequality does not establish independence.

Split is design-reviewed (benchmark/split/, review #273); no evaluation partitions are allocated. Method review #1032 (claude-opus-5-5, Claude family; cross-family only to the GPT-family edits #291/#437) returned VERDICT REVISE. Finding 1 is open and owner-gated: `--check` below fails on current inputs because the owner-accepted lineage.json pins development-case bytes from before #881/#897/#905. Findings 3-8 are open. The lineage.json `status` and `remaining_uncertainty` text predates #1032 and changes only with the owner-gated lineage.json refresh. Missing: restricted store, custodian, private/new cases, native structural comparison and tested isolation. A method re-review after these findings and owner acceptance are still required; no readiness or product claim.

Known detection limits (#1032 finding 3): only artifacts in the pinned coverage.json denominator are inventoried, not every file on disk. Candidates need equal relative paths, static qualified names or basenames, compared case-sensitively: case-only name differences such as Foo.vi and foo.vi are not matched, and renamed-and-edited variants are not matched. No content-similarity or native structural comparison is performed.

Generate: `python3 -I benchmark/scripts/lineage.py`. Verify: `python3 -I benchmark/scripts/lineage.py --check` and `python3 -I policy/evaluator/evaluate.py --check`.
