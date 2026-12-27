# Prompt caching

## What it is

Before a model can answer, it has to process every token in the prompt. Prompt caching stores that processed work, so that a later request with the same beginning can skip it. What is stored is the model's internal state for those tokens, not the text and not the answer.

## Why order matters

Caching works on the prefix, which means the start of the prompt. The new prompt is compared with the stored one from the very first token. At the first difference the match ends, and everything after it is processed again, even if the rest is identical.

So the parts that never change should come first and the parts that change should come last:

1. System prompt and rules
2. Tool descriptions and fixed reference text
3. Examples
4. Conversation history
5. The user's new question

Putting a date, a user name or a request ID at the top of the prompt breaks the cache on every call.

## Benefits and limits

A cache hit lowers the cost and shortens the time to the first word. Large providers charge much less for cached input tokens than for normal ones.

Cached prefixes are removed after they haven't been used for a while. No error appears when this happens. The only signs are a slower reply and a higher bill, so it's worth logging how many tokens were read from the cache.
