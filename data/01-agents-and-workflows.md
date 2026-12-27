# Agents and workflows

## What is an LLM workflow?

A workflow is a fixed series of steps that includes one or more calls to a language model. The developer decides the order in advance, so every request follows the same path. A typical example is a question-answering pipeline: take the question, search a database, add the results to a prompt, and return the model's answer.

Workflows are predictable, quick, cheap to run and easy to test. When something goes wrong, you can find the step that failed. For most business tasks a workflow is enough.

## What is an AI agent?

An agent is given a goal instead of a list of steps. It decides what to do next, uses tools, looks at the result and changes its plan if something didn't work. The language model controls the path, not the developer.

This makes agents flexible, but it has a price. They make more model calls, cost more, take longer and are harder to debug, because two runs can take different paths.

## The OODA loop

The OODA loop is a simple way to picture how an agent works. It has four stages:

1. Observe: take in new information, such as a user request or a tool result.
2. Orient: work out what the information means for the goal.
3. Decide: choose the next action.
4. Act: carry it out, then go back to observing.

## How to choose between them

Start with the simplest thing that could work. If you can write the steps down before the program runs, build a workflow. Use an agent when the number of steps can't be known in advance, when the task needs different tools depending on what is found, and when you can accept some unpredictability.

If a mistake would be serious, such as sending money or giving medical advice, keep a person in the loop to approve the action, whichever design you choose.

## Multi-agent patterns

Several agents can share one task. Common patterns are:

- Assembly line: each agent finishes its part and hands the work to the next one.
- Reflection: one agent writes a draft, another reviews it, and the draft is improved.
- Supervisor: one agent gives work to specialist agents and collects the results.
- Hierarchy: supervisors manage other supervisors, like the levels in a company.
- Network: any agent can talk to any other agent.
