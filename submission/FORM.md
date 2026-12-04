# Innodata AI Hackathon: Prototype Submission draft

Form: hack2skill.com/event/innodata/dashboard/submissions → Prototype Submissions. Closes 6 Dec 2026, 11:55 pm IST.

## Challenges
Coding Task Factory

## Prototype Brief (max 1024 characters)
Coding Task Factory: an automated pipeline that turns pallets/click 8.5.1 (commit cf19179e) into realistic feature-development tasks packaged for Harbor 0.25. One model call proposes ideas across 8 variation axes; ideas whose new API names already exist upstream, or that overlap each other, are rejected. For each idea a model writes the instruction, a reference patch and hidden pytest tests. The factory then proves the task: the patch applies, every feature test fails without it and passes with it, all 2,433 existing pass-to-pass tests still pass, and mutation testing removes each solution hunk and requires a test to fail. A second model checks that every assertion is stated in the instruction. Failures go back to the model with the concrete errors, up to 4 attempts. Accepted tasks pass harbor lint, then Harbor's nop agent must score 0.0 and the oracle 1.0. Result: 5 tasks in 5 different categories, every one nop 0.0 / oracle 1.0, with Harbor logs, a report and the full LLM log.

## Technology Stack being used (max 1024 characters)
Python 3.13 (factory) and Python 3.12 (task image); Harbor 0.25.0 (harbor lint, nop and oracle runs); Docker with Compose (Colima on macOS); pytest 9.2; git; uv. AI models, all declared: Anthropic Claude Sonnet 5.5 via the opencode CLI as the task generator; NVIDIA Nemotron 3.5 Lightning 30B via opencode as the fairness reviewer. Earlier trials used NVIDIA Nemotron 3 Ultra (generator) and Claude Haiku 5.5 (reviewer). The pipeline code was written with the help of Claude Code (Anthropic Claude Opus 5.5). Target repository: pallets/click 8.5.1 (BSD-3-Clause).

## GitHub Public Repository Link
https://github.com/vishwa724/innodata-coding-task-factory   (to be created, public, on your approval)

## Demo Video Link
(you record and upload, or I build a silent walkthrough MP4 for you to upload; link goes here)

## Upload your solution deck
submission/Innodata_Coding_Task_Factory.pdf (official template, under 5 MB)
