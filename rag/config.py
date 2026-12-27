"""Reads config.yaml and checks the values before anything else runs."""

from dataclasses import dataclass
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config.yaml"


class ConfigError(ValueError):
    """config.yaml is missing something or has a value that can't work."""


@dataclass(frozen=True)
class Settings:
    documents_folder: Path
    chunk_size: int
    chunk_overlap: int
    index_folder: Path
    top_k: int
    min_score: float
    keyword_weight: float
    model: str
    temperature: float
    context_window: int
    base_url: str
    memory_turns: int

    def __post_init__(self):
        checks = [
            (self.chunk_size > 0, "documents.chunk_size must be above 0"),
            (
                0 <= self.chunk_overlap < self.chunk_size,
                "documents.chunk_overlap must be 0 or more, and smaller than chunk_size",
            ),
            (self.top_k > 0, "retrieval.top_k must be above 0"),
            (0 <= self.min_score <= 1, "retrieval.min_score must be from 0 to 1"),
            (0 <= self.keyword_weight <= 1, "retrieval.keyword_weight must be from 0 to 1"),
            (self.context_window > 0, "llm.context_window must be above 0"),
            (self.memory_turns >= 0, "memory.turns must be 0 or more"),
            (bool(self.model), "llm.model must not be empty"),
        ]
        for passed, message in checks:
            if not passed:
                raise ConfigError(message)


def load_settings(path: Path = DEFAULT_CONFIG) -> Settings:
    """Load settings. Relative folders are resolved from the config file's folder."""
    path = Path(path)
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        documents, retrieval = raw["documents"], raw["retrieval"]
        llm, memory = raw["llm"], raw["memory"]
        base = path.resolve().parent
        return Settings(
            documents_folder=base / documents["folder"],
            chunk_size=int(documents["chunk_size"]),
            chunk_overlap=int(documents["chunk_overlap"]),
            index_folder=base / retrieval["index_folder"],
            top_k=int(retrieval["top_k"]),
            min_score=float(retrieval["min_score"]),
            keyword_weight=float(retrieval["keyword_weight"]),
            model=str(llm["model"] or "").strip(),
            temperature=float(llm["temperature"]),
            context_window=int(llm["context_window"]),
            base_url=str(llm["base_url"]),
            memory_turns=int(memory["turns"]),
        )
    except FileNotFoundError as error:
        raise ConfigError(f"Config file not found: {path}") from error
    except KeyError as error:
        raise ConfigError(f"{path.name} is missing the setting {error}") from error
    except ConfigError:
        raise
    except (TypeError, ValueError, yaml.YAMLError) as error:
        raise ConfigError(f"{path.name} has a value that can't be read: {error}") from error
