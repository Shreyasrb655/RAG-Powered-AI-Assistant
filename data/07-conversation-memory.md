# Conversation memory

## Why memory is needed

A language model doesn't remember earlier calls. A chatbot seems to remember only because the program sends the past messages again with each new question. As the conversation grows, so do the number of tokens, the cost and the delay, until the history no longer fits in the context window.

## Three strategies

- Full history: send every message. Nothing is lost, but cost keeps rising. Good for short chats.
- Sliding window: send only the last few turns. The cost stays steady, but older details are forgotten.
- Summary: replace old messages with a short summary and keep the recent ones in full. It keeps the main points of a long chat, but it needs an extra model call and small details can be lost.

The system prompt should be sent every time, whichever strategy is used.

## Follow-up questions in a RAG chat

Follow-up questions are a special problem for search. "Why is it cheaper?" doesn't say what "it" is, so searching for that sentence finds nothing useful. A common fix is to ask the model to rewrite the follow-up as a full question, using the recent conversation, and then search with the rewritten version.

## Saving conversations

Memory held by a running program disappears when it stops. To keep it, save the messages with a user ID and a session ID. A JSON file is fine for a prototype with one user. A database such as SQLite or PostgreSQL is better when many users are active at the same time.

## Private data

People type private things into chatbots. The safest choice is not to store sensitive data at all. Remove or mask items such as card numbers, passwords, government ID numbers and health details before saving a message. Tell users what is kept, delete old data on a schedule, and check the law that applies to your users.
