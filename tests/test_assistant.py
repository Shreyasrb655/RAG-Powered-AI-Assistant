import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from rag.assistant import Answer, Assistant, LLMError, Turn, create_llm
from rag.prompts import NOT_FOUND


class RecordingLLM(GenericFakeChatModel):
    """Gives prepared replies and remembers the prompts it received."""

    prompts: list = []

    def _generate(self, messages, *args, **kwargs):
        self.prompts.append(messages)
        return super()._generate(messages, *args, **kwargs)


def make_llm(*replies):
    return RecordingLLM(messages=iter([AIMessage(reply) for reply in replies]), prompts=[])


@pytest.fixture
def filled_store(folder, store):
    (folder / "cats.txt").write_text("Cats sleep most of the day and eat fish.", encoding="utf-8")
    (folder / "trains.txt").write_text("Trains run on steel rails.", encoding="utf-8")
    store.sync(folder, 200, 40)
    return store


def test_the_answer_is_based_on_the_passages(settings, filled_store):
    llm = make_llm("Cats eat fish [1].")
    answer = Assistant(settings, filled_store, llm).ask("What do cats eat?")
    assert answer.text == "Cats eat fish [1]."
    assert answer.found
    assert [match.source for match in answer.matches] == ["cats.txt"]
    prompt = llm.prompts[0][-1].content
    assert "[1] (from cats.txt)\nCats sleep" in prompt
    assert "Trains" not in prompt


def test_the_llm_is_not_called_when_nothing_matches(settings, filled_store):
    llm = make_llm("This must not be used.")
    answer = Assistant(settings, filled_store, llm).ask("How are volcanoes formed?")
    assert answer == Answer(NOT_FOUND)
    assert not answer.found
    assert llm.prompts == []


def test_a_not_found_reply_shows_no_sources(settings, filled_store):
    for reply in [NOT_FOUND, NOT_FOUND.replace("'", "\u2019")]:
        answer = Assistant(settings, filled_store, make_llm(reply)).ask("Do cats eat cake?")
        assert not answer.found


def test_a_follow_up_is_rewritten_before_searching(settings, filled_store):
    llm = make_llm("What do cats eat?", "Fish [1].")
    history = [Turn("Tell me about cats", "Cats sleep a lot [1].")]
    answer = Assistant(settings, filled_store, llm).ask("What do they eat?", history)
    assert answer.text == "Fish [1]."
    assert answer.matches[0].source == "cats.txt"
    final_prompt = llm.prompts[1]
    assert [message.type for message in final_prompt] == ["system", "human", "ai", "human"]
    assert final_prompt[2].content == "Cats sleep a lot."  # the old [1] is removed


@pytest.mark.parametrize("bad_rewrite", [" ", "one\ntwo", "word " * 100])
def test_a_useless_rewrite_is_ignored(settings, filled_store, bad_rewrite):
    llm = make_llm(bad_rewrite, "Fish [1].")
    answer = Assistant(settings, filled_store, llm).ask("What do cats eat?", [Turn("Hi", "Hello")])
    assert answer.matches[0].source == "cats.txt"


def test_only_recent_turns_are_sent(settings, filled_store):
    llm = make_llm("What do cats eat?", "Fish.")
    history = [Turn(f"question {i}", f"answer {i}") for i in range(5)]
    Assistant(settings, filled_store, llm).ask("What do cats eat?", history)
    sent = " ".join(str(message.content) for prompt in llm.prompts for message in prompt)
    assert "question 4" in sent and "question 3" in sent
    assert "question 2" not in sent


def test_curly_brackets_in_text_are_safe(folder, settings, store):
    (folder / "code.txt").write_text("Use {braces} like {this} in JSON.", encoding="utf-8")
    store.sync(folder, 200, 40)
    llm = make_llm("Done.")
    Assistant(settings, store, llm).ask("How do I use {braces} in JSON?")
    assert "{braces} like {this}" in llm.prompts[0][-1].content


def test_an_empty_question_is_rejected(settings, filled_store):
    with pytest.raises(ValueError):
        Assistant(settings, filled_store, make_llm()).ask("   ")


# The tests below use the real Ollama client against a small fake Ollama server.


def start_server(status, lines):
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            size = int(self.headers["Content-Length"])
            received.append(json.loads(self.rfile.read(size)))
            self.send_response(status)
            self.end_headers()
            for line in lines:
                self.wfile.write(json.dumps(line).encode() + b"\n")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, received


def with_address(settings, server):
    fields = {**settings.__dict__, "base_url": f"http://127.0.0.1:{server.server_port}"}
    return type(settings)(**fields)


def test_answers_stream_from_ollama(settings, filled_store):
    words = ["Cats ", "eat ", "fish [1]."]
    lines = [
        {"model": "m", "message": {"role": "assistant", "content": word}, "done": False}
        for word in words
    ]
    lines.append(
        {
            "model": "m",
            "message": {"role": "assistant", "content": ""},
            "done": True,
            "done_reason": "stop",
        }
    )
    server, received = start_server(200, lines)
    settings = with_address(settings, server)
    _, pieces = Assistant(settings, filled_store, create_llm(settings)).stream("What do cats eat?")
    assert [piece for piece in pieces if piece] == words
    assert received[0]["model"] == "test-model"
    assert received[0]["options"]["num_ctx"] == 2048
    assert received[0]["options"]["temperature"] == 0
    server.shutdown()


def test_a_missing_model_is_explained(settings, filled_store):
    server, _ = start_server(404, [{"error": "model 'test-model' not found"}])
    settings = with_address(settings, server)
    with pytest.raises(LLMError, match="ollama pull test-model"):
        Assistant(settings, filled_store, create_llm(settings)).ask("What do cats eat?")
    server.shutdown()


def test_ollama_not_running_is_explained(settings, filled_store):
    with pytest.raises(LLMError, match="Can't reach Ollama"):
        Assistant(settings, filled_store, create_llm(settings)).ask("What do cats eat?")
