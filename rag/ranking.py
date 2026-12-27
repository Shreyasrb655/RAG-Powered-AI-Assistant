"""Scores a passage by combining meaning with shared keywords (hybrid search).

Embeddings are good at matching meaning but weak on exact terms such as "FAISS".
Counting shared words covers that gap.
"""

import re

# Words that appear in most questions and say nothing about the topic.
COMMON_WORDS = frozenset(
    "a an and are as at be been but by can could did do does doing for from get had has "
    "have how i if in into is it its just me my not of on or our should so some than that "
    "the their them then there these they this to too up use was we were what when where "
    "which while who whom why will with would you your about".split()
)


def keywords(text: str) -> set[str]:
    """The useful words in a text, in lower case and without a plural 's'."""
    found = set()
    for word in re.findall(r"\w+", text.lower()):
        if len(word) < 2 or word in COMMON_WORDS:
            continue
        is_plural = len(word) > 3 and word.endswith("s") and not word.endswith("ss")
        found.add(word[:-1] if is_plural else word)
    return found


def hybrid_score(similarity: float, wanted: set[str], passage: str, keyword_weight: float) -> float:
    """Blend the embedding similarity with the share of question keywords in the passage."""
    shared = len(wanted & keywords(passage)) / len(wanted) if wanted else 0.0
    return (1 - keyword_weight) * similarity + keyword_weight * shared
