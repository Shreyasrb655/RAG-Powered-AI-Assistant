# Structured output and chaining

## Why programs need structured output

People can read a paragraph, but a program needs fields it can rely on. If a model describes a product in free text, the code that fills a database has to guess where the price is. Structured output solves this by returning data in a fixed shape, usually JSON.

## Two ways to get structured output

The first way is to ask for it in the prompt: describe the fields and show an example. This works with any model, but the model may add extra words, miss a field or return broken JSON. The program must check the result.

The second way is to give the model a schema, for example a Pydantic class, through a feature such as LangChain's with_structured_output. The reply is then returned as an object with the right fields and types. This is more reliable, but the model must support it. A schema checks the shape, not the truth: a price can have the right type and still be wrong.

## Chaining

Chaining connects several small model calls so that the output of one becomes the input of the next. For example, one call writes questions about a topic and a second call answers them.

Small steps are easier to test than one large prompt, and each step can use a different model. The drawbacks are extra delay, extra cost, and the fact that a mistake in an early step is passed on to every later step. Checking the output between steps stops errors from spreading.

## LCEL

LCEL, the LangChain Expression Language, joins components with the pipe symbol. In `prompt | llm | parser`, the prompt template is filled in, the model is called, and the parser turns the reply into plain text or data. Every part follows the same interface, so parts can be swapped easily.
