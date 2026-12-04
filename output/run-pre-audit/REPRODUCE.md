# Reproduction without model calls

`python -m factory reproduce output/run-pre-audit --harbor` (2026-12-04 15:44). Each task's accepted draft was found in `llm-log/`, re-applied to a fresh checkout of the base commit, validated again (fail-to-pass, the full pass-to-pass suite, mutation testing), re-packaged and compared file by file with the published package.

| Task | Draft re-applied | Validation | F2P same | P2P same | Mutants (now / published) | Package identical | Harbor (rebuilt package) |
|---|---|---|---|---|---|---|---|
| `click-context-call-on-success` | `007-context-call-on-success-draft3-claude-sonnet-5-5.response.md` | True | True | True | 4/5 / 4/5 | yes | nop 0.0, oracle 1.0 |
| `click-duration-param-type` | `002-duration-param-type-draft1-claude-sonnet-5-5.response.md` | True | True | True | 3/3 / 3/3 | yes | nop 0.0, oracle 1.0 |
| `click-option-conflicts-with` | `003-option-conflicts-with-draft1-claude-sonnet-5-5.response.md` | True | True | True | 6/6 / 6/6 | yes | nop 0.0, oracle 1.0 |
| `click-option-help-groups` | `004-option-help-groups-draft1-claude-sonnet-5-5.response.md` | True | True | True | 4/4 / 4/4 | yes | nop 0.0, oracle 1.0 |
| `click-result-assert-helpers` | `008-result-assert-helpers-draft1-claude-sonnet-5-5.response.md` | True | True | True | 1/1 / 1/1 | yes | nop 0.0, oracle 1.0 |

**5 of 5 tasks reproduced.**
