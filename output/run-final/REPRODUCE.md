# Reproduction without model calls

`python -m factory reproduce output/run-final` (2026-12-04 15:26). Each task's accepted draft was found in `llm-log/`, re-applied to a fresh checkout of the base commit, validated again (fail-to-pass, the full pass-to-pass suite, mutation testing), re-packaged and compared file by file with the published package.

| Task | Draft re-applied | Validation | F2P same | P2P same | Mutants (now / published) | Package identical | Harbor (rebuilt package) |
|---|---|---|---|---|---|---|---|
| `click-bytesize-param-type` | `005-bytesize-param-type-draft3-claude-sonnet-5-5.response.md` | True | True | True | 2/2 / 2/2 | yes | not run |
| `click-group-default-command` | `013-group-default-command-draft4-claude-sonnet-5-5.response.md` | True | True | True | 6/6 / 6/6 | yes | not run |
| `click-option-conflicts-with` | `006-option-conflicts-with-draft2-claude-sonnet-5-5.response.md` | True | True | True | 6/6 / 6/6 | yes | not run |
| `click-option-help-heading` | `010-option-help-heading-draft3-claude-sonnet-5-5.response.md` | True | True | True | 3/3 / 3/3 | yes | not run |
| `click-result-assert-exit-code` | `014-result-assert-exit-code-draft1-claude-sonnet-5-5.response.md` | True | True | True | 1/1 / 1/1 | yes | not run |

**5 of 5 tasks reproduced.**
