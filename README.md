# RAG-Powered AI Assistant

Ask questions about your own documents and get answers that show where they came from.

Everything runs on your computer. The language model runs in [Ollama](https://ollama.com), so there are no API keys, no cost per question, and your files never leave your machine.

I built this as the capstone project for Ready Tensor's *Agentic AI Essentials* course.

## What it does

- Reads `.txt`, `.md` and `.pdf` files from the `data` folder
- Finds passages by meaning and by keywords, then answers only from what it found
- Shows the sources under every answer, with page numbers for PDFs
- Says "I couldn't find that in the documents." instead of guessing
- Understands follow-up questions such as "And why do they overlap?"
- Indexes only the files that changed since last time
- Works in the terminal and in the browser

## How it works

```mermaid
flowchart TD
    A[Your documents] --> B[Split into chunks]
    B --> C[Turn chunks into embeddings]
    C --> D[(ChromaDB)]

    Q[Question] --> R[Rewrite it if it is a follow-up]
    R --> S[Hybrid search: meaning + keywords]
    D --> S
    S -->|good matches| P[Prompt with the passages]
    S -->|nothing relevant| N[Say it is not in the documents]
    P --> L[llama3.2 in Ollama]
    L --> O[Answer with sources]
```

This is a workflow, not an agent: every question follows the same steps, which makes it cheaper, faster and easier to test.

## Setup

You need Python 3.12 or 3.13 and [Ollama](https://ollama.com/download).

```bash
ollama pull llama3.2
git clone https://github.com/Shreyasrb655/RAG-Powered-AI-Assistant.git
cd RAG-Powered-AI-Assistant
python -m venv .venv
```

Activate the environment:

- Windows: `.venv\Scripts\activate`
- macOS or Linux: `source .venv/bin/activate`

Then install the packages:

```bash
pip install -r requirements.txt
```

The first run downloads the embedding model (about 80 MB). After that it works offline.

## Usage

In the browser:

```bash
streamlit run web.py
```

In the terminal:

```bash
python cli.py                       # chat
python cli.py "What is chunking?"   # one question
python cli.py -v                    # also show which passages were found
```

To use your own documents, put them in `data`, or upload them in the browser. The nine sample files explain agents, prompting and RAG. Git ignores any other file in `data`, so your own documents won't be uploaded by accident.

Real answers from `llama3.2` on my laptop:

> **You:** How big should my chunks be?
>
> A chunk of 500 to 1000 characters with an overlap of 10 to 20 percent is a reasonable start. [1]
>
> **You:** And why do they overlap?
>
> The overlap repeats a little text between neighbouring chunks, so a sentence at the border isn't cut off from its meaning. [1]
>
> **You:** What is the capital of Australia?
>
> I couldn't find that in the documents.

The full session, with sources, is in [examples/sample_session.md](examples/sample_session.md).

## Settings

Everything is in `config.yaml`:

| Setting | Default | What it changes |
| --- | --- | --- |
| `chunk_size`, `chunk_overlap` | 800, 120 | Size of the pieces in characters, and how much neighbours share |
| `top_k` | 4 | How many passages the model reads |
| `min_score` | 0.25 | Matches below this are ignored |
| `keyword_weight` | 0.25 | Balance between shared words and meaning |
| `model` | llama3.2 | Any chat model you have in Ollama |
| `turns` | 3 | How many past questions it remembers |

## Testing

```bash
python -m pytest          # the code, without needing Ollama
python eval/run_eval.py   # search quality on 52 questions
```

Search results on the sample documents:

| Check | Result |
| --- | --- |
| Right file in the top 4 | 35 of 36 questions |
| Right file ranked first | 33 of 36 questions |
| Off-topic questions refused | 16 of 16 |

I chose the settings using the first 34 questions. The other 18 were added afterwards as a fair check, and all of them passed. This measures the search step only, not the wording of the answers.

The one miss is "Why does an AI make things up?". The documents call this *hallucination* and *inventing an answer*, and the small embedding model doesn't connect the two.

## What I learned from testing

- **Chunks need their headings.** Without them, a passage from the middle of a section doesn't say what it's about. Each Markdown chunk now starts with its title and section.
- **Embeddings are weak on exact terms.** "How is ChromaDB different from FAISS?" scored lower than an off-topic question about mercury. Adding a keyword score fixed that.
- **Refusing is best done in code.** If no passage scores high enough, the model is never called, so it can't guess.

## Project structure

```
cli.py               terminal app
web.py               browser app
config.yaml          all settings
rag/
  config.py          loads and checks the settings
  documents.py       reads files and splits them into chunks
  ranking.py         combines meaning and keywords into one score
  store.py           ChromaDB index and search
  prompts.py         the prompts
  assistant.py       the full question-answering pipeline
  app.py             puts the parts together for both apps
data/                sample documents
eval/                search quality check
examples/            recorded session with real answers, and the script that made it
tests/               automated tests
```

## Limits

- Scanned PDFs have no text to read, so they are skipped. They need OCR first.
- `llama3.2` is a small model. It can still misread a passage, so check the sources for anything important.
- Keyword matching is tuned for English.
- It's made for one person on one computer. There are no user accounts.

## Licence

[MIT](LICENSE)
