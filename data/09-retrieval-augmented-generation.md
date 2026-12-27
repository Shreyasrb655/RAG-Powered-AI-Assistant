# Retrieval-Augmented Generation (RAG)

## What problem does RAG solve?

A language model knows only what was in its training data. It hasn't seen your private files or anything written after it was trained, and it may invent an answer that sounds right. Such an invented answer is called a hallucination.

RAG gives the model the right information at the moment of the question. The system searches your documents, puts the best passages in the prompt, and asks the model to answer from them. The answer can then point to its sources.

## The two phases

Indexing happens once, and again whenever a document changes:

1. Load the documents.
2. Split them into chunks.
3. Turn each chunk into an embedding.
4. Store the embeddings, text and metadata in a vector database.

Answering happens for every question:

1. Turn the question into an embedding with the same model.
2. Find the most similar chunks.
3. Put the chunks and the question in a prompt.
4. Let the model write the answer from the chunks.

## Chunking

Documents are split because embedding models accept only a limited length and because one embedding for a whole document is too vague. Chunks that are too large mix several topics and waste tokens. Chunks that are too small lose the context needed to understand them.

Overlap repeats a little text between neighbouring chunks, so a sentence at the border isn't cut off from its meaning. A chunk of 500 to 1000 characters with an overlap of 10 to 20 percent is a reasonable start. The best values depend on the documents, so test them.

## RAG or fine-tuning?

Fine-tuning trains the model further on your examples. It is good for teaching a style, a format or a specialised task. It is a poor way to add facts, because each change needs new training and the model can't show where a fact came from.

RAG is better for facts that change. To update the system, you replace a document and index it again. The two can also be combined.

## When RAG gives a bad answer

First check which chunks were retrieved. If the right passage is missing, the problem is retrieval: look at the chunk size, the number of results or the embedding model. If the right passage was retrieved but the answer is still wrong, the problem is generation: improve the prompt or use a stronger model.

It helps to set a minimum similarity. If nothing in the documents is close enough, the system should say that it doesn't know instead of guessing.
