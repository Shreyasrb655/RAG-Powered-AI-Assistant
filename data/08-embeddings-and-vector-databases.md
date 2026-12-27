# Embeddings and vector databases

## What is an embedding?

An embedding is a list of numbers that represents the meaning of a piece of text. Texts with similar meanings get similar numbers, even if they share no words. "How do I stop my model from overfitting?" and "Using dropout and regularisation" end up close together, although the words are different.

The model all-MiniLM-L6-v2 is a popular choice for small projects. It turns a text into 384 numbers, is about 90 MB in size and runs well on a normal CPU.

## Why not just use keyword search?

Keyword search looks for the same words. It misses synonyms and differently worded questions. Semantic search compares meanings, so it finds the right text even when the wording differs. Keyword search is still better for exact terms such as product codes, names and error numbers. Many systems use both together, which is called hybrid search.

## Measuring similarity

Cosine similarity compares the direction of two vectors. A value of 1 means the same direction, and a value near 0 means the texts are unrelated. Some databases return a distance instead. With a distance, a smaller number means a better match.

The question and the documents must be embedded with the same model. If you change the embedding model, every document has to be embedded again.

## What a vector database does

A vector database stores embeddings with the original text and extra details called metadata, such as the file name or page number. It finds the nearest vectors quickly by using an index, so it doesn't have to compare the question with every item. Metadata can also be used to filter results, for example to search only one file.

ChromaDB is easy to start with, because it runs inside a Python program and saves to a local folder. FAISS is a fast search library, but it leaves storage and metadata to you. Pinecone is a managed cloud service. pgvector adds vector search to PostgreSQL.
