import dataclasses

import pytest

from rag.config import DEFAULT_CONFIG, ConfigError, load_settings


def test_the_shipped_config_is_valid():
    settings = load_settings()
    assert settings.documents_folder == DEFAULT_CONFIG.parent / "data"
    assert settings.documents_folder.is_dir()


@pytest.mark.parametrize(
    "change",
    [
        {"chunk_size": 0},
        {"chunk_overlap": 200},
        {"top_k": 0},
        {"min_score": 1.5},
        {"keyword_weight": -0.1},
        {"memory_turns": -1},
        {"model": ""},
    ],
)
def test_impossible_values_are_rejected(settings, change):
    with pytest.raises(ConfigError):
        dataclasses.replace(settings, **change)


def test_missing_file_and_missing_setting(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_settings(tmp_path / "nothing.yaml")
    path = tmp_path / "config.yaml"
    path.write_text("documents:\n  folder: data\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="missing the setting"):
        load_settings(path)


def test_a_value_of_the_wrong_type(tmp_path):
    text = DEFAULT_CONFIG.read_text(encoding="utf-8").replace("top_k: 4", "top_k: many")
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="can't be read"):
        load_settings(path)
