# Designing prompts

## Build prompts from parts

A long prompt written as one block is hard to change. A modular prompt is built from separate parts, so one part can be edited or tested without touching the others. Useful parts are:

- Role: who the model should act as.
- Task: what it must do. This is the only part that is always needed.
- Context: background information or the text to work on.
- Constraints: limits, such as length or topics to avoid.
- Style: the tone and the reader's level.
- Output format: for example a bullet list or JSON.
- Examples: one or more sample inputs with the output you want.

Keeping prompts in configuration files, away from the code, means they can be changed without editing the program.

## System prompts and user prompts

A system prompt sets the rules for the whole conversation: the role, the limits and the tone. The user prompt carries the current question. The system prompt is sent with every call, because the model doesn't remember earlier calls.

A system prompt guides the model but doesn't guarantee anything. A determined user may still get around it, so important rules should also be checked in code.

## Prompt injection

Prompt injection happens when text from a user, a web page or a document contains instructions that try to change what the model does, for example "ignore your previous instructions". To lower the risk, tell the model to treat outside text as data, keep that text clearly separated, give the system only the permissions it needs, and ask a person to approve risky actions.

## Temperature

Temperature controls how random the output is. A value near 0 gives the most likely words, which suits facts, code and data extraction. Higher values give more variety, which suits brainstorming and creative writing. Even at 0, two runs are not always identical.

## Zero-shot and few-shot prompting

A zero-shot prompt gives only the instruction. A few-shot prompt also includes a handful of examples. Few-shot prompting helps when the format is unusual or hard to describe, but every example adds tokens to each call.
