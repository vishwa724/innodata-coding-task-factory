# Blind-solve evaluation

Each model saw `instruction.md` plus the source files it names and the files the reference solution edits (a file hint; never the hidden tests or the reference patch). It wrote a patch in one shot (one retry allowed only if its edits did not apply), and the task's own Harbor verifier graded it (`harbor run -a oracle` with the model's patch as the solution).

| Task | anthropic-claude-haiku-5-5 | anthropic-claude-sonnet-5-5 | nvidia-nvidia-nemotron-3-ultra-550b-a55b | nvidia-nvidia-nemotron-3.5-lightning-30b-a3b |
|---|---|---|---|---|
| `click-context-call-on-error` | 1.00 (F2P 16/16, regressions 0) | 1.00 (F2P 16/16, regressions 0) | 0.00 (edits did not apply) | 0.00 (F2P 0/16, regressions 0) |
| `click-duration-param-type` | 1.00 (F2P 45/45, regressions 0) | 0.00 (F2P 45/45, regressions 1) | 0.00 (F2P 0/45, regressions 0) | 0.00 (F2P 0/45, regressions 0) |
| `click-option-conflicts-with` | 1.00 (F2P 16/16, regressions 0) | 1.00 (F2P 16/16, regressions 0) | 0.44 (F2P 7/16, regressions 0) | 0.00 (edits did not apply) |
| `click-option-help-groups` | 1.00 (F2P 14/14, regressions 0) | 1.00 (F2P 14/14, regressions 0) | 0.00 (edits did not apply) | 0.00 (edits did not apply) |
| `click-result-assertions` | 1.00 (F2P 19/19, regressions 0) | 1.00 (F2P 19/19, regressions 0) | 1.00 (F2P 19/19, regressions 0) | 0.00 (F2P 0/19, regressions 0) |
| **Mean** | **1.00** | **0.80** | **0.29** | **0.00** |

`anthropic-claude-sonnet-5-5` also generated these tasks (`opencode:anthropic/claude-sonnet-5-5`), so its column is a self-solve: it wrote the reference solutions it is now asked to match, though it never saw them or the tests here.
