# Walkthrough video: voice-over script

About 3 min 12 s in total. Each block plays over the scene named in its heading; the times are where
the scene starts and how long it lasts. Speak at a relaxed pace (about 130 words a minute). If a
block runs long, the scene can be stretched later when we add your voice.

---

**1. Title slide, 0:00 (8 s)**
Hi, I'm Vishwa Ranjan. This is my solo entry for Track 1 of the Innodata AI Hackathon: the Coding Task Factory.

**2. Brief slide, 0:08 (14 s)**
It's an automated pipeline. It reads the pallets/click repository at release 8.5.1 and turns it into realistic feature-development tasks for testing AI coding agents. Every task is packaged for Harbor 0.25, and it's only accepted after it proves itself.

**3. Process flow slide, 0:22 (18 s)**
There are eight stages. Prepare pins the commit and checks that click's own tests pass. Baseline runs those tests inside the task's container. Then one model call proposes ideas across eight kinds of feature, and for each idea the model writes the instruction, a reference patch and hidden tests.

**4. Architecture slide, 0:40 (16 s)**
The factory is plain Python. It reaches models through the opencode CLI, the Anthropic API, or any OpenAI-compatible endpoint. Harbor runs each task in Docker, and the grader runs in a separate container from the agent. It applies only the agent's source changes, so an agent can't touch the tests.

**5. Terminal: one command, 0:56 (8 s)**
Everything runs from one command. Claude Sonnet 5.5 writes the tasks, and NVIDIA Nemotron 3 Ultra, from a different model family, reviews them.

**6. Terminal: prepare and ideas, 1:04 (12 s)**
The log shows the pinned commit, the 2,459 existing tests, and the ideas the model proposed. Ideas that already exist upstream, or that overlap each other, are thrown out.

**7. Terminal: author, validate, repair, 1:16 (16 s)**
Each draft is executed, not trusted. The new tests must fail without the patch and pass with it, and the whole existing suite must still pass. Mutation testing removes each part of the solution in turn, and at least eighty percent of those cuts must make a test fail. Mutation and the fairness review are hard gates: anything that fails goes back to the model with the exact errors.

**8. Terminal: task package, 1:32 (9 s)**
This is one finished task package. The agent being tested only ever sees instruction.md.

**9. Terminal: instruction.md, 1:41 (12 s)**
The instruction reads like a real feature request: what to build, how it should behave, and the edge cases the hidden tests check.

**10. Terminal: task.toml, 1:53 (8 s)**
task.toml records the forty-character base commit and sets up the separate verifier.

**11. Terminal: validation matrix, 2:01 (14 s)**
Here's the validation matrix. Every task scores zero with Harbor's no-op agent and one with the oracle. Two more runs try to cheat: one plants a fake test hook, the other hides code that rewrites the grader's record. Both score zero.

**12. Terminal: Harbor output, 2:15 (10 s)**
And this is Harbor's own output for one task: a mean reward of zero for nop, and one for oracle.

**13. Terminal: reproduce, 2:25 (13 s)**
Anyone can check this without model keys. The reproduce command replays the logged model replies, runs every check again, and rebuilds packages that are byte-for-byte identical to the published ones.

**14. Terminal: blind solve by four models, 2:38 (14 s)**
Then four models tried to solve the tasks blind, from the instruction and the source alone. Claude Haiku solved all five, and Nemotron 3 Ultra solved one. Even Sonnet, which wrote the tasks, lost one: its patch broke one of click's own tests.

**15. Results slide, 2:52 (10 s)**
The repository has the task packages, every Harbor job log, the evidence report with every failure case, and every prompt and response the models saw.

**16. Technologies slide, 3:02 (10 s)**
All the models and tools are declared in the README and in the deck. Thanks for watching.

---

## Recording tips (for later)
- Record in a quiet room, phone or laptop mic about 20 cm away. QuickTime (File → New Audio Recording) is enough.
- Record one block at a time, or the whole thing in one take; either works. Send me the file(s) and I'll
  fit them to the scenes with ffmpeg and stretch any scene your voice runs over.
