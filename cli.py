"""Ask questions in the terminal.

python cli.py                      chat with your documents
python cli.py "What is chunking?"  ask one question and exit
"""

import argparse
import logging
import sys

from rag.app import build_assistant, describe, sync_documents
from rag.assistant import Answer, Assistant, LLMError, Turn
from rag.config import ConfigError


def answer_question(assistant: Assistant, question: str, history: list[Turn]) -> None:
    """Print the answer as it arrives, then the passages it was based on."""
    matches, words = assistant.stream(question, history)
    pieces = []
    for word in words:
        print(word, end="", flush=True)
        pieces.append(word)
    print()

    answer = Answer("".join(pieces).strip(), tuple(matches))
    if answer.found:
        print("\nSources:")
        for number, match in enumerate(answer.matches, start=1):
            print(f"  [{number}] {match.label} (score {match.score:.2f})")
    history.append(Turn(question, answer.text))


def chat(assistant: Assistant) -> None:
    print("Ask a question. Type 'clear' to forget the conversation, or 'quit' to leave.")
    history: list[Turn] = []
    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if question.lower() in {"quit", "exit"}:
            return
        if question.lower() == "clear":
            history.clear()
            print("Conversation cleared.")
        elif question:
            print()
            try:
                answer_question(assistant, question, history)
            except LLMError as error:
                print(f"\n{error}")
            except KeyboardInterrupt:
                print("\n(stopped)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Ask questions about your own documents.")
    parser.add_argument("question", nargs="?", help="leave empty to start a chat")
    parser.add_argument("-v", "--verbose", action="store_true", help="show what is retrieved")
    args = parser.parse_args()

    for stream in (sys.stdout, sys.stderr):  # Windows terminals may not default to UTF-8
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(format="%(message)s", level=logging.WARNING)
    logging.getLogger("rag").setLevel(logging.INFO if args.verbose else logging.WARNING)

    try:
        assistant = build_assistant()
        print("Checking documents...", end=" ", flush=True)
        report = sync_documents(assistant)
        print(f"{describe(report)}. {len(assistant.store.sources())} files ready.")
        if not len(assistant.store):
            folder = assistant.settings.documents_folder
            print(f"No documents to search. Add .txt, .md or .pdf files to {folder}")
            return 1
        if args.question is None:
            chat(assistant)
        else:
            print()
            answer_question(assistant, args.question, [])
    except (ConfigError, LLMError, ValueError) as error:
        print(f"\nError: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
