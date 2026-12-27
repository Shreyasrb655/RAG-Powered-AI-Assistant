"""Asks a few questions and saves the real answers: python examples/record_session.py"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag.app import build_assistant, sync_documents  # noqa: E402
from rag.assistant import LLMError, Turn  # noqa: E402
from rag.config import ConfigError  # noqa: E402

OUTPUT = Path(__file__).with_name("sample_session.md")
QUESTIONS = [
    "When should I use an agent instead of a workflow?",
    "What is an embedding?",
    "How big should my chunks be?",
    "And why do they overlap?",  # a follow-up that needs the previous question
    "What is the capital of Australia?",  # not in the documents
]


def main() -> int:
    try:
        assistant = build_assistant()
        sync_documents(assistant)
        history: list[Turn] = []
        lines = ["# Sample session", "", f"Real output, using {assistant.settings.model}.", ""]
        for question in QUESTIONS:
            print(f"Asking: {question}", flush=True)
            answer = assistant.ask(question, history)
            history.append(Turn(question, answer.text))
            lines += [f"**You:** {question}", "", answer.text, ""]
            if answer.found:
                sources = [
                    f"[{number}] {match.label} ({match.score:.2f})"
                    for number, match in enumerate(answer.matches, start=1)
                ]
                lines += [f"*Sources: {', '.join(sources)}*", ""]
            lines += ["---", ""]
    except (ConfigError, LLMError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    OUTPUT.write_text("\n".join(lines[:-2]).rstrip() + "\n", encoding="utf-8")
    print(f"Saved to {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
