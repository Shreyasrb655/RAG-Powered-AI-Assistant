"""Builds a ready-to-use assistant. Both the command line and the web app start here."""

from pathlib import Path

from rag.assistant import Assistant, create_llm
from rag.config import DEFAULT_CONFIG, load_settings
from rag.store import DocumentStore, SyncReport


def build_assistant(config_path: Path = DEFAULT_CONFIG) -> Assistant:
    settings = load_settings(config_path)
    return Assistant(settings, DocumentStore(settings.index_folder), create_llm(settings))


def sync_documents(assistant: Assistant) -> SyncReport:
    """Pick up files that were added, changed or deleted since last time."""
    settings = assistant.settings
    return assistant.store.sync(
        settings.documents_folder, settings.chunk_size, settings.chunk_overlap
    )


def describe(report: SyncReport) -> str:
    parts = [
        f"{len(files)} {name}"
        for name, files in (
            ("added", report.added),
            ("updated", report.updated),
            ("removed", report.removed),
            ("skipped", report.skipped),
        )
        if files
    ]
    return ", ".join(parts) or "no changes"
