# Reproduction without model calls

`python -m factory reproduce output/run-submission --harbor` (2026-12-04 14:27). Each task's accepted draft was found in `llm-log/`, re-applied to a fresh checkout of the base commit, validated again (fail-to-pass, the full pass-to-pass suite, mutation testing), re-packaged and compared file by file with the published package.

| Task | Draft re-applied | Validation | F2P same | Published P2P all pass | Mutants (now / published) | Package identical | Harbor (rebuilt package) |
|---|---|---|---|---|---|---|---|
| `click-context-call-on-error` | `008-context-call-on-error-draft2-claude-sonnet-5-5.response.md` | True | True | True | 4/4 / 4/4 | yes | nop 0.0, oracle 1.0, tamper 0.0, tamper-src 0.0 |
| `click-duration-param-type` | `002-duration-param-type-draft1-claude-sonnet-5-5.response.md` | True | True | True | 3/3 / 3/3 | yes | nop 0.0, oracle 1.0, tamper 0.0, tamper-src 0.0 |
| `click-option-conflicts-with` | `005-option-conflicts-with-draft3-claude-sonnet-5-5.response.md` | True | True | True | 5/5 / 5/5 | yes | nop 0.0, oracle 1.0, tamper 0.0, tamper-src 0.0 |
| `click-option-help-groups` | `007-option-help-groups-draft1-claude-sonnet-5-5.response.md` | True | True | True | 4/4 / 4/4 | yes | nop 0.0, oracle 1.0, tamper 0.0, tamper-src 0.0 |
| `click-result-assertions` | `009-result-assertions-draft1-claude-sonnet-5-5.response.md` | True | True | True | 2/2 / 2/2 | yes | nop 0.0, oracle 1.0, tamper 0.0, tamper-src 0.0 |

1 existing test(s) passed here that were skipped or expected to fail where the run was generated (click has Windows-only and filesystem-dependent tests). They are listed in `reproduce.json` and left out of the rebuilt packages, so the comparison is like for like: `tests/test_types/test_Path.py::test_path_surrogates`

**5 of 5 tasks reproduced.**
