import pytest

from brew_buddy import retrieval


def test_retrieve_ranks_bounded_matches_and_preserves_entries():
    entries = retrieval.retrieve("What grind should I use to make COLD-BREW in a French press?")

    assert len(entries) == 3
    assert [entry.kb_id for entry in entries[:2]] == ["kb-008", "kb-002"]
    assert [entry.score for entry in entries] == sorted(
        (entry.score for entry in entries), reverse=True
    )
    for entry in entries:
        assert entry.content.encode("utf-8") == (
            retrieval._KB_DIR / f"{entry.kb_id}.txt"
        ).read_bytes()


@pytest.mark.parametrize("question", ["?!", "Could you tell me?", "Who painted Guernica?"])
def test_retrieve_without_meaningful_matches(question):
    assert retrieval.retrieve(question) == []


def test_retrieve_does_not_fill_slots_with_zero_score_entries():
    assert [entry.kb_id for entry in retrieval.retrieve("MRP?")] == ["kb-011"]


def test_retrieve_matches_romanized_hindi_storage_terms():
    entries = retrieval.retrieve("Khol di hai, ab kitne din tak rakho?")

    assert entries[0].kb_id == "kb-001"


def test_retrieve_empty_knowledge_base(tmp_path, monkeypatch):
    monkeypatch.setattr(retrieval, "_KB_DIR", tmp_path)

    assert retrieval.retrieve("caffeine") == []
