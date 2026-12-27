"""Shared test helpers. No test needs Ollama or an internet connection."""

import sys
import zlib
from pathlib import Path

import pytest
from chromadb import Documents, EmbeddingFunction, Embeddings

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag.config import Settings  # noqa: E402
from rag.ranking import keywords  # noqa: E402
from rag.store import DocumentStore  # noqa: E402


class WordEmbedding(EmbeddingFunction[Documents]):
    """Stands in for the real model: texts that share words get similar vectors."""

    def __init__(self):
        pass

    def __call__(self, input: Documents) -> Embeddings:
        vectors = []
        for text in input:
            vector = [0.001] * 256
            for word in keywords(text):
                vector[zlib.crc32(word.encode()) % 256] += 1.0
            vectors.append(vector)
        return vectors

    @staticmethod
    def name() -> str:
        return "word-embedding-for-tests"

    def get_config(self) -> dict:
        return {}

    @staticmethod
    def build_from_config(config: dict) -> "WordEmbedding":
        return WordEmbedding()


@pytest.fixture
def folder(tmp_path) -> Path:
    path = tmp_path / "docs"
    path.mkdir()
    return path


@pytest.fixture
def store(tmp_path) -> DocumentStore:
    return DocumentStore(tmp_path / "index", WordEmbedding())


@pytest.fixture
def settings(tmp_path, folder) -> Settings:
    return Settings(
        documents_folder=folder,
        chunk_size=200,
        chunk_overlap=40,
        index_folder=tmp_path / "index",
        top_k=3,
        min_score=0.25,
        keyword_weight=0.25,
        model="test-model",
        temperature=0,
        context_window=2048,
        base_url="http://127.0.0.1:9",
        memory_turns=2,
    )
