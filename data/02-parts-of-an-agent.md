# The parts of an AI agent

## Three building blocks

Most agents are built from three parts:

- The language model reads the situation and decides what to do. It is often called the brain of the agent.
- Tools let the agent act outside the chat. Examples are web search, a calculator, a database query or sending an email.
- Memory keeps information that later steps need. Short-term memory holds the current conversation. Long-term memory stores facts between sessions, often in a database.

## Four behaviours

The parts alone don't make an agent. Its behaviour matters too:

- Planning: breaking a goal into smaller steps.
- Reasoning: thinking through what is known before acting.
- Decision making: picking one action or tool from several.
- Self-critique: checking its own work and fixing problems.

These behaviours don't appear by themselves. The developer brings them out through prompts, tools and the code around the model.

## Orchestration

Orchestration is the logic that connects everything. It controls what runs, in which order, what is passed between steps, and what happens after a failure. It can be plain Python code, a framework such as LangGraph, or a visual tool such as n8n.

## Tools and tool calling

With tool calling, the developer describes each tool to the model: its name, what it does and what input it needs. The model doesn't run the tool. It replies with the tool name and the input, the program runs the tool, and the result goes back to the model.

Clear tool descriptions matter, because the model chooses a tool only from its description. Two tools with similar descriptions are easily mixed up.
