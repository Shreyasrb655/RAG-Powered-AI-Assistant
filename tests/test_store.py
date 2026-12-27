from rag.ranking import hybrid_score, keywords
from rag.store import DocumentStore
from tests.conftest import WordEmbedding


def write(folder, name, text):
    (folder / name).write_text(text, encoding="utf-8")


def test_keywords_and_score():
    assert keywords("How do the Agents use TOOLS in class?") == {"agent", "tool", "class"}
    assert hybrid_score(0.4, {"faiss"}, "FAISS is fast", 0.25) == 0.75 * 0.4 + 0.25
    assert hybrid_score(0.4, set(), "FAISS is fast", 0.25) == 0.75 * 0.4


def test_search_finds_the_right_file_and_ignores_the_rest(folder, store):
    write(folder, "cats.txt", "Cats sleep most of the day and eat fish.")
    write(folder, "trains.txt", "Trains run on steel rails between cities.")
    store.sync(folder, 200, 40)
    matches = store.search("What do cats eat?", 3, 0.25, 0.25)
    assert [match.source for match in matches] == ["cats.txt"]
    assert store.search("How are volcanoes formed?", 3, 0.25, 0.25) == []
    assert store.search("   ", 3, 0, 0.25) == []


def test_results_are_limited_and_sorted(folder, store):
    for i in range(6):
        write(folder, f"{i}.txt", "cats " + "filler words here " * i)
    store.sync(folder, 500, 40)
    scores = [match.score for match in store.search("cats", 4, 0, 0.25)]
    assert len(scores) == 4
    assert scores == sorted(scores, reverse=True)


def test_sync_follows_the_folder(folder, store):
    write(folder, "a.txt", "Apples are red.")
    write(folder, "b.txt", "Bananas are yellow.")
    first = store.sync(folder, 200, 40)
    assert first.added == ("a.txt", "b.txt")
    assert not store.sync(folder, 200, 40).changed

    write(folder, "a.txt", "Apricots are orange.")
    (folder / "b.txt").unlink()
    write(folder, "c.txt", "Cherries are small.")
    second = store.sync(folder, 200, 40)
    assert (second.added, second.updated, second.removed) == (("c.txt",), ("a.txt",), ("b.txt",))
    assert store.sources() == ["a.txt", "c.txt"]
    assert len(store) == 2
    assert "Apricots" in store.search("apricots", 1, 0, 0.25)[0].text


def test_new_chunk_settings_rebuild_the_index(folder, store):
    write(folder, "a.txt", "some words to split " * 40)
    store.sync(folder, 400, 40)
    before = len(store)
    assert store.sync(folder, 100, 20).updated == ("a.txt",)
    assert len(store) > before


def test_a_half_indexed_file_is_repaired(folder, store):
    write(folder, "a.txt", "some words to split " * 40)
    store.sync(folder, 100, 20)
    complete = len(store)
    store._collection.delete(ids=["a.txt#3"])  # as if the program was closed while indexing
    assert store.sync(folder, 100, 20).updated == ("a.txt",)
    assert len(store) == complete


def test_a_file_that_becomes_empty_leaves_the_index(folder, store):
    write(folder, "a.txt", "Apples are red.")
    store.sync(folder, 200, 40)
    write(folder, "a.txt", "")
    assert store.sync(folder, 200, 40).skipped == ("a.txt",)
    assert len(store) == 0


def test_the_index_is_kept_on_disk(folder, tmp_path):
    write(folder, "a.txt", "Apples are red.")
    DocumentStore(tmp_path / "kept", WordEmbedding()).sync(folder, 200, 40)
    reopened = DocumentStore(tmp_path / "kept", WordEmbedding())
    assert reopened.sources() == ["a.txt"]
    assert not reopened.sync(folder, 200, 40).changed
