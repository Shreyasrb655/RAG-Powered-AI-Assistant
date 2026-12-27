"""Joins retrieval, prompts, memory and the LLM into one question-answering pipeline."""

import logging
import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import httpx
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama
from ollama import ResponseError

from rag.config import Settings
from rag.prompts import ANSWER_PROMPT, NOT_FOUND, REWRITE_PROMPT
from rag.store import DocumentStore, Match

logger = logging.getLogger(__name__)

LONGEST_REWRITE = 300  # a longer "question" means the model answered instead


class LLMError(RuntimeError):
    """The language model couldn't be used. The message says how to fix it."""


@dataclass(frozen=True)
class Turn:
    question: str
    answer: str


@dataclass(frozen=True)
class Answer:
    text: str
    matches: tuple[Match, ...] = ()

    @property
    def found(self) -> bool:
        plain = self.text.replace("\u2019", "'")  # models sometimes write a curly apostrophe
        return bool(self.matches) and not plain.startswith(NOT_FOUND)


def create_llm(settings: Settings) -> ChatOllama:
    return ChatOllama(
        model=settings.model,
        temperature=settings.temperature,
        num_ctx=settings.context_window,
        base_url=settings.base_url,
    )


class Assistant:
    def __init__(self, settings: Settings, store: DocumentStore, llm: BaseChatModel):
        self.settings = settings
        self.store = store
        self._answer_chain = ANSWER_PROMPT | llm | StrOutputParser()
        self._rewrite_chain = REWRITE_PROMPT | llm | StrOutputParser()

    def ask(self, question: str, history: Sequence[Turn] = ()) -> Answer:
        """Answer one question and return the full text at once."""
        matches, words = self.stream(question, history)
        return Answer("".join(words).strip(), tuple(matches))

    def stream(
        self, question: str, history: Sequence[Turn] = ()
    ) -> tuple[list[Match], Iterator[str]]:
        """Return the passages found and an iterator that gives the answer bit by bit."""
        question = question.strip()
        if not question:
            raise ValueError("The question is empty.")
        recent = list(history)[-self.settings.memory_turns :] if self.settings.memory_turns else []

        matches = self._retrieve(question, recent)
        if not matches:
            # Nothing relevant was found, so the LLM never gets a chance to guess.
            return [], iter([NOT_FOUND])

        inputs = {
            "history": _as_messages(recent),
            "passages": _number_passages(matches),
            "question": question,
        }
        return matches, self._run(self._answer_chain, inputs)

    def _retrieve(self, question: str, recent: list[Turn]) -> list[Match]:
        """Search with the question. For a follow-up, also search with a rewritten version."""
        matches = self._search(question)
        if recent:
            rewritten = self._rewrite(question, recent)
            if rewritten != question:
                logger.info("Follow-up rewritten as: %s", rewritten)
                matches = _merge(matches, self._search(rewritten))[: self.settings.top_k]
        for match in matches:
            logger.info("Found %s (score %.2f)", match.label, match.score)
        return matches

    def _search(self, text: str) -> list[Match]:
        settings = self.settings
        return self.store.search(text, settings.top_k, settings.min_score, settings.keyword_weight)

    def _rewrite(self, question: str, recent: list[Turn]) -> str:
        conversation = "\n".join(
            f"User: {turn.question}\nAssistant: {_without_citations(turn.answer)}"
            for turn in recent
        )
        inputs = {"conversation": conversation, "question": question}
        rewritten = "".join(self._run(self._rewrite_chain, inputs)).strip().strip('"')
        usable = rewritten and "\n" not in rewritten and len(rewritten) <= LONGEST_REWRITE
        return rewritten if usable else question

    def _run(self, chain, inputs: dict) -> Iterator[str]:
        """Stream a chain, turning Ollama's errors into messages that say what to do."""
        model, address = self.settings.model, self.settings.base_url
        try:
            yield from chain.stream(inputs)
        except (ConnectionError, httpx.TransportError) as error:
            raise LLMError(
                f"Can't reach Ollama at {address}. Open the Ollama app, or run: ollama serve"
            ) from error
        except ResponseError as error:
            if error.status_code == 404:
                raise LLMError(
                    f"The model '{model}' isn't installed. Run: ollama pull {model}"
                ) from error
            raise LLMError(f"Ollama returned an error: {error.error}") from error


def _without_citations(text: str) -> str:
    """Old [1] marks point at old passages, so they would confuse the next answer."""
    return re.sub(r"\s*\[\d+\]", "", text)


def _as_messages(turns: list[Turn]) -> list:
    messages = []
    for turn in turns:
        messages += [HumanMessage(turn.question), AIMessage(_without_citations(turn.answer))]
    return messages


def _number_passages(matches: list[Match]) -> str:
    return "\n\n".join(
        f"[{number}] (from {match.label})\n{match.text}"
        for number, match in enumerate(matches, start=1)
    )


def _merge(first: list[Match], second: list[Match]) -> list[Match]:
    """Combine two result lists without repeats, best score first."""
    best: dict[tuple[str, int, str], Match] = {}
    for match in first + second:
        key = (match.source, match.page, match.text)
        if key not in best or match.score > best[key].score:
            best[key] = match
    return sorted(best.values(), key=lambda match: match.score, reverse=True)
