# Sample session

Real output, using llama3.2.

**You:** When should I use an agent instead of a workflow?

You should use an agent when the number of steps can't be known in advance, when the task needs different tools depending on what is found, and when you can accept some unpredictability [2].

*Sources: [1] 01-agents-and-workflows.md (0.70), [2] 01-agents-and-workflows.md (0.66), [3] 01-agents-and-workflows.md (0.61), [4] 01-agents-and-workflows.md (0.61)*

---

**You:** What is an embedding?

An embedding is a list of numbers that represents the meaning of a piece of text. [1]

*Sources: [1] 08-embeddings-and-vector-databases.md (0.77), [2] 08-embeddings-and-vector-databases.md (0.65), [3] 08-embeddings-and-vector-databases.md (0.54), [4] 09-retrieval-augmented-generation.md (0.51)*

---

**You:** How big should my chunks be?

A chunk of 500 to 1000 characters with an overlap of 10 to 20 percent is a reasonable start. [1]

*Sources: [1] 09-retrieval-augmented-generation.md (0.42)*

---

**You:** And why do they overlap?

The overlap repeats a little text between neighbouring chunks, so a sentence at the border isn't cut off from its meaning. [1]

*Sources: [1] 09-retrieval-augmented-generation.md (0.62), [2] 09-retrieval-augmented-generation.md (0.32)*

---

**You:** What is the capital of Australia?

I couldn't find that in the documents.
