"""Checks retrieval without using the LLM: python eval/run_eval.py

Measures two things:
- Does the right file appear in the results for questions the documents can answer?
- Are off-topic questions left without any results?
"""

import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag.config import Settings, load_settings  # noqa: E402
from rag.store import DocumentStore, Match  # noqa: E402


def evaluate(store: DocumentStore, questions: dict, settings: Settings) -> dict:
    def search(question: str) -> list[Match]:
        return store.search(question, settings.top_k, settings.min_score, settings.keyword_weight)

    first = found = refused = 0
    problems = []
    for item in questions["in_documents"]:
        matches = search(item["question"])
        files = [match.source for match in matches]
        first += files[:1] == [item["answer_in"]]
        if item["answer_in"] in files:
            found += 1
        else:
            problems.append(f"missed: {item['question']}")
    for question in questions["not_in_documents"]:
        matches = search(question)
        if matches:
            problems.append(f"not refused: {question} ({matches[0].score:.2f})")
        else:
            refused += 1
    return {"first": first, "found": found, "refused": refused, "problems": problems}


def main() -> None:
    settings = load_settings()
    path = Path(__file__).with_name("questions.yaml")
    questions = yaml.safe_load(path.read_text(encoding="utf-8"))

    # A temporary index of the sample documents keeps your own index out of the results.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        store = DocumentStore(Path(folder))
        store.sync(ROOT / "data", settings.chunk_size, settings.chunk_overlap)
        result = evaluate(store, questions, settings)

    answerable, off_topic = len(questions["in_documents"]), len(questions["not_in_documents"])
    print(f"Right file in the top {settings.top_k}: {result['found']} of {answerable}")
    print(f"Right file ranked first: {result['first']} of {answerable}")
    print(f"Off-topic questions refused: {result['refused']} of {off_topic}")
    for problem in result["problems"]:
        print(f"  {problem}")


if __name__ == "__main__":
    main()
