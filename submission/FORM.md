# Innodata AI Hackathon: Prototype Submission draft

Form: hack2skill.com/event/innodata/dashboard/submissions → Prototype Submissions. Closes 6 Dec 2026, 11:55 pm IST.

## Challenges
Coding Task Factory

## Prototype Brief (max 1024 characters)
An automated pipeline that turns pallets/click 8.5.1 (commit cf19179e) into realistic feature-development tasks packaged for Harbor 0.25. One model call proposes ideas across 8 variation axes; ideas whose new API names already exist upstream, or that overlap, are dropped. For each idea a model writes the instruction, a reference patch and hidden pytest tests. Each task is proven by execution: the new tests fail without the patch and pass with it, all 2,433 existing tests still pass in the task container, and at least 80% of solution-hunk mutants must make a test fail. A reviewer from another model family checks that every assertion is stated in the instruction. Failures go back with the exact errors. Each package must score nop 0.0, oracle 1.0, and 0.0 on two cheating patches; the grader applies only source changes. Result: 5 tasks on 5 axes, all 18 mutants caught. Judges can re-check it all with Docker alone: a reproduce command replays the logged model replies and rebuilds byte-identical packages.

## Technology Stack being used (max 1024 characters)
Python 3.13 (factory); Python 3.12 (task and runner images); Harbor 0.25 (lint, nop, oracle and tamper runs, separate verifier container); Docker with Compose; pytest 9.2; git. AI models, all declared: Anthropic Claude Sonnet 5.5 generates tasks; NVIDIA Nemotron 3 Ultra 550B reviews fairness (a different family); both via the opencode CLI. Blind-solve panel: Claude Haiku 5.5, Nemotron 3 Ultra, Nemotron 3.5 Lightning 30B, plus Sonnet 5.5 as a labelled self-solve. Independent pre-submission audit of code and docs: OpenAI Codex (GPT-6 Astra) with xAI Grok 4.7 and Google Gemini 4 Carbon. The pipeline was written with Claude Code (Anthropic Claude Opus 5.5). Target: pallets/click 8.5.1 (BSD-3-Clause).

## GitHub Public Repository Link
https://github.com/vishwa724/innodata-coding-task-factory

## Demo Video Link
https://drive.google.com/file/d/1KgHreF-LBzngONUwIxrmbvQADfcPRltl/view?usp=sharing (walkthrough_silent.mp4, anyone with the link)

## Upload your solution deck
submission/deck/Innodata_Coding_Task_Factory.pdf (official template, 11 slides, 0.8 MB)

## Shortlist round: deployed prototype (Google Form from Hack2skill, submitted 8 Dec 2026)
- Deploy Link: https://vishwa724.github.io/innodata-coding-task-factory/ (GitHub Pages, built by scripts/build_site.py)
- Live check: https://github.com/vishwa724/innodata-coding-task-factory/actions/workflows/verify.yml
- Also submitted: name, team, phone, email, the repository link and the demo video link above.
