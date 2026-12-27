"""Runs the terminal app and the web app with a fake LLM."""

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from streamlit.testing.v1 import AppTest

import cli
import rag.app
from rag.assistant import Assistant, LLMError
from rag.prompts import NOT_FOUND
from tests.conftest import ROOT


@pytest.fixture
def use_replies(monkeypatch, settings, store, folder):
    """Make both apps use the test folder and these replies."""
    (folder / "cats.txt").write_text("Cats sleep most of the day and eat fish.", encoding="utf-8")

    def apply(*replies):
        llm = GenericFakeChatModel(messages=iter([AIMessage(reply) for reply in replies]))
        assistant = Assistant(settings, store, llm)
        monkeypatch.setattr(rag.app, "build_assistant", lambda *args: assistant)
        monkeypatch.setattr(cli, "build_assistant", lambda *args: assistant)
        return assistant

    return apply


def run_cli(monkeypatch, *arguments, typed=()):
    monkeypatch.setattr("sys.argv", ["cli.py", *arguments])
    lines = iter(typed)

    def fake_input(prompt=""):
        try:
            return next(lines)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr("builtins.input", fake_input)
    return cli.main()


def test_cli_one_question(use_replies, monkeypatch, capsys):
    use_replies("Cats eat fish [1].")
    assert run_cli(monkeypatch, "What do cats eat?") == 0
    output = capsys.readouterr().out
    assert "1 added. 1 files ready." in output
    assert "Cats eat fish [1]." in output
    assert "[1] cats.txt (score" in output


def test_cli_chat(use_replies, monkeypatch, capsys):
    use_replies("Fish [1].", "What do cats eat?", "Yes, fish [1].")
    typed = ["What do cats eat?", "", "Do cats eat fish?", "clear", "How are volcanoes formed?"]
    assert run_cli(monkeypatch, typed=[*typed, "quit"]) == 0
    output = capsys.readouterr().out
    assert "Yes, fish [1]." in output
    assert "Conversation cleared." in output
    assert NOT_FOUND in output


def test_cli_without_documents(use_replies, monkeypatch, capsys, folder):
    use_replies()
    (folder / "cats.txt").unlink()
    assert run_cli(monkeypatch, "Hello?") == 1
    assert "No documents to search" in capsys.readouterr().out


def test_cli_explains_llm_problems(use_replies, monkeypatch, capsys):
    assistant = use_replies()

    def fail(*args):
        raise LLMError("Can't reach Ollama")

    monkeypatch.setattr(assistant, "stream", fail)
    assert run_cli(monkeypatch, "What do cats eat?") == 1
    assert "Can't reach Ollama" in capsys.readouterr().err


@pytest.fixture
def web(use_replies):
    import streamlit as st

    def start(*replies):
        st.cache_resource.clear()
        assistant = use_replies(*replies)
        app = AppTest.from_file(str(ROOT / "web.py"), default_timeout=30).run()
        assert not app.exception
        return app, assistant

    yield start
    st.cache_resource.clear()


def page_text(app):
    return "\n".join(item.value for item in [*app.markdown, *app.caption, *app.text])


def test_web_question_and_sources(web):
    app, _ = web("Cats eat fish [1].", "What do cats eat?", "Mostly fish [1].")
    assert "cats.txt" in page_text(app)
    app.chat_input[0].set_value("What do cats eat?").run()
    assert not app.exception
    assert "Cats eat fish [1]." in page_text(app)
    assert app.expander[0].label == "Sources (1)"

    app.chat_input[0].set_value("Do cats eat anything else?").run()
    text = page_text(app)
    assert not app.exception
    assert "Cats eat fish [1]." in text and "Mostly fish [1]." in text

    next(button for button in app.button if button.label == "Clear conversation").click().run()
    assert "Cats eat fish [1]." not in page_text(app)


def test_web_nothing_found(web):
    app, _ = web()
    app.chat_input[0].set_value("How are volcanoes formed?").run()
    assert NOT_FOUND in page_text(app)
    assert not app.expander


def test_web_explains_llm_problems(web, monkeypatch):
    app, assistant = web()

    def fail(*args):
        raise LLMError("Can't reach Ollama")

    monkeypatch.setattr(assistant, "stream", fail)
    app.chat_input[0].set_value("What do cats eat?").run()
    assert not app.exception
    assert "Can't reach Ollama" in app.error[0].value


def test_web_picks_up_new_files(web, folder):
    app, _ = web()
    (folder / "dogs.txt").write_text("Dogs like long walks.", encoding="utf-8")
    label = "Check folder for changes"
    next(button for button in app.button if button.label == label).click().run()
    assert "1 added" in app.info[0].value
    assert "dogs.txt" in page_text(app)
