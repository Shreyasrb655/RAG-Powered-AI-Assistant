# Reasoning techniques

## Chain-of-Thought

Chain-of-Thought prompting asks the model to work through a problem in steps before it gives the final answer. It was introduced by Wei and colleagues in 2022. It suits maths, logic and other problems where each step depends on the one before. The cost is a longer output, which means more tokens and more waiting.

## ReAct

ReAct stands for Reason and Act. The model switches between thinking and using tools: it writes a thought, takes an action such as a search, reads the observation, and repeats until it can answer. It was introduced by Yao and colleagues in 2022.

ReAct suits tasks that need outside information or several tools. It needs code that runs the tools, plus a limit on the number of steps, or it can loop forever.

## Self-Ask

With Self-Ask, the model splits a question into smaller follow-up questions, answers each one, and combines the results. For "Who was the president when the Eiffel Tower opened?", it would first ask when the tower opened, and then who was president of France in that year. It suits questions that hide several facts.

## Choosing a technique

- One logical problem with several steps: Chain-of-Thought.
- A task that needs tools or fresh information: ReAct.
- A question made of several smaller questions: Self-Ask.
- A simple task: a direct prompt. Extra reasoning only adds cost.

A reasoning prompt makes the output more structured, but it doesn't guarantee a correct answer. A model can write convincing steps that lead to a wrong result, so important answers still need checking.
