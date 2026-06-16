# Loop Engineering

Prompt engineering focuses on better one-shot instructions.

Loop engineering focuses on the repeatable system around an agent: plan, act, test, review, fix, and repeat.

Runbraid treats that system as a first-class artifact. A loop file records the goal, prompts, checks, retry behavior, exit conditions, safety limits, and report paths. The same loop can be run again for similar work without rebuilding the workflow by hand.

## Why Loops Matter

Manual agent use often looks like this:

1. Write a prompt.
2. Wait for code.
3. Run tests.
4. Paste failures back.
5. Ask for another attempt.
6. Repeat until it works or time runs out.

Runbraid makes those decisions explicit. The loop says which checks matter, when failures should be retried, and when to stop safely.

## What Belongs In A Loop

- a concrete goal
- step prompts that can be reused
- checks that prove useful progress
- retry rules for check failures
- exit conditions for success and failure
- safety limits that prevent runaway execution
- reports for later review

## What Does Not Belong In v0.3

Runbraid v0.3 does not pretend to be an agent and does not include fake hosted integrations. The manual provider prints prompts for human-driven loops. The command provider runs configured local commands, but it does not assume a specific Codex, Claude Code, or Aider command shape.
