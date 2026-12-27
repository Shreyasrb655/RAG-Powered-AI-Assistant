"""Keeps the document chunks in ChromaDB and finds the ones closest to a question."""

import logging
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from rag.documents import Chunk, find_documents, fingerprint, split_document
from rag.ranking import hybrid_score, keywords

logger = logging.getLogger(__name__)

COLLECTION = "documents"
BATCH_SIZE = 64
CANDIDATES = 100  # closest chunks by meaning, which are then re-ranked with keywords


@dataclass(frozen=True)
class Match:
    text: str
    source: str
    page: int
    score: float  # higher is better, 1 is the most a passage can get

    @property
    def label(self) -> str:
        return f"{self.source}, page {self.page}" if self.page else self.source


@dataclass(frozen=True)
class SyncReport:
    added: tuple[str, ...] = ()
    updated: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    skipped: tuple[str, ...] = ()

    @property
    def changed(self) -> bool:
        return bool(self.added or self.updated or self.removed)


class DocumentStore:
    """Embeds with all-MiniLM-L6-v2, which ChromaDB runs on the CPU through ONNX."""

    def __init__(self, index_folder: Path, embedding_function=None):
        self._client = chromadb.PersistentClient(
            path=str(index_folder), settings=ChromaSettings(anonymized_telemetry=False)
        )
        options = {"embedding_function": embedding_function} if embedding_function else {}
        self._collection = self._client.get_or_create_collection(
            COLLECTION, metadata={"hnsw:space": "cosine"}, **options
        )

    def __len__(self) -> int:
        return self._collection.count()

    def sources(self) -> list[str]:
        """Names of the files that are in the index."""
        return sorted(self._indexed_files())

    def sync(self, folder: Path, chunk_size: int, chunk_overlap: int) -> SyncReport:
        """Make the index match the folder. Files that haven't changed are left alone."""
        indexed = self._indexed_files()
        on_disk = {path.relative_to(folder).as_posix(): path for path in find_documents(folder)}
        added, updated, skipped = [], [], []

        removed = sorted(set(indexed) - set(on_disk))
        for source in removed:
            self._collection.delete(where={"source": source})

        for source, path in on_disk.items():
            file_hash = fingerprint(path, chunk_size, chunk_overlap)
            if indexed.get(source) == file_hash:
                continue
            chunks = split_document(path, folder, chunk_size, chunk_overlap)
            if source in indexed:
                self._collection.delete(where={"source": source})
            if not chunks:
                skipped.append(source)
                continue
            self._add(chunks, file_hash)
            (updated if source in indexed else added).append(source)
            logger.info("Indexed %s (%d chunks)", source, len(chunks))

        return SyncReport(tuple(added), tuple(updated), tuple(removed), tuple(skipped))

    def search(
        self, question: str, top_k: int, min_score: float, keyword_weight: float
    ) -> list[Match]:
        """The best chunks for a question, best first. Weak matches are dropped."""
        if not question.strip() or not len(self):
            return []
        found = self._collection.query(
            query_texts=[question],
            n_results=min(max(CANDIDATES, top_k), len(self)),
            include=["documents", "metadatas", "distances"],
        )
        wanted = keywords(question)
        matches = [
            Match(
                text,
                meta["source"],
                meta["page"],
                round(hybrid_score(1 - distance, wanted, text, keyword_weight), 4),
            )
            for text, meta, distance in zip(
                found["documents"][0], found["metadatas"][0], found["distances"][0], strict=True
            )
        ]
        matches.sort(key=lambda match: match.score, reverse=True)
        return [match for match in matches[:top_k] if match.score >= min_score]

    def _indexed_files(self) -> dict[str, str]:
        """File name -> hash. The hash is blank if indexing was cut off partway."""
        rows = self._collection.get(include=["metadatas"])["metadatas"]
        stored = Counter(row["source"] for row in rows)
        return {
            row["source"]: row["file_hash"] if stored[row["source"]] == row["chunks"] else ""
            for row in rows
        }

    def _add(self, chunks: list[Chunk], file_hash: str) -> None:
        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start : start + BATCH_SIZE]
            self._collection.add(
                ids=[f"{chunk.source}#{chunk.position}" for chunk in batch],
                documents=[chunk.text for chunk in batch],
                metadatas=[
                    {
                        "source": chunk.source,
                        "page": chunk.page,
                        "chunks": len(chunks),
                        "file_hash": file_hash,
                    }
                    for chunk in batch
                ],
            )
