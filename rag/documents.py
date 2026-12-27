"""Finds documents, reads their text and splits it into chunks."""

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from pypdf import PdfReader

logger = logging.getLogger(__name__)

SUPPORTED_TYPES = {".txt", ".md", ".pdf"}

HEADINGS = [("#", "title"), ("##", "section"), ("###", "subsection")]

# Prefer to cut at paragraphs, then lines, sentences and words.
SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


@dataclass(frozen=True)
class Chunk:
    text: str
    source: str  # path inside the documents folder, e.g. "notes/unit1.pdf"
    page: int  # page number for PDFs, 0 for text files
    position: int  # order of the chunk inside its file


def find_documents(folder: Path) -> list[Path]:
    """Every supported file in the folder and its subfolders, in a fixed order."""
    if not folder.is_dir():
        return []
    return sorted(
        path
        for path in folder.rglob("*")
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_TYPES
        and not path.name.startswith((".", "~$"))
    )


def fingerprint(path: Path, chunk_size: int, chunk_overlap: int) -> str:
    """Changes when the file changes or when the chunk settings change."""
    digest = hashlib.sha256(path.read_bytes())
    digest.update(f"|{chunk_size}|{chunk_overlap}".encode())
    return digest.hexdigest()


@dataclass(frozen=True)
class Section:
    text: str
    heading: str = ""  # e.g. "Conversation memory > Three strategies", Markdown only
    page: int = 0


def read_sections(path: Path) -> list[Section]:
    """Read a file. PDFs are divided into pages and Markdown into headed sections."""
    if path.suffix.lower() == ".pdf":
        sections = [
            Section(page.extract_text() or "", page=number)
            for number, page in enumerate(PdfReader(path).pages, start=1)
        ]
    else:
        # utf-8-sig also handles files saved by Windows Notepad with a BOM.
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if path.suffix.lower() == ".md":
            parts = MarkdownHeaderTextSplitter(HEADINGS).split_text(text)
            sections = [
                Section(part.page_content, heading=" > ".join(part.metadata.values()))
                for part in parts
            ]
        else:
            sections = [Section(text)]
    return [section for section in sections if section.text.strip()]


def split_document(path: Path, folder: Path, chunk_size: int, chunk_overlap: int) -> list[Chunk]:
    """Read one file and cut it into overlapping chunks.

    A file that can't be read is skipped with a warning, so that one bad file
    doesn't stop the rest from being indexed.
    """
    source = path.relative_to(folder).as_posix()
    try:
        sections = read_sections(path)
    except Exception as error:  # damaged PDFs can fail in many different ways
        logger.warning("Skipped %s: %s", source, error)
        return []
    if not sections:
        logger.warning("Skipped %s: no text found (a scanned PDF needs OCR first)", source)
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap, separators=SEPARATORS
    )
    chunks = []
    for section in sections:
        for piece in splitter.split_text(section.text):
            # The heading stays with every chunk. Without it, a passage from the middle
            # of a section no longer says what it is about and is hard to find.
            text = f"{section.heading}\n{piece}" if section.heading else piece
            chunks.append(Chunk(text.strip(), source, section.page, len(chunks)))
    return chunks
