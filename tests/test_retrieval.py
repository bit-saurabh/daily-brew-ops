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


@pytest.mark.parametrize("question", [
    "?!",
    "Could you tell me?",
    "Who painted Guernica?",
    "Late and still waiting?",
])
def test_retrieve_without_meaningful_matches(question):
    assert retrieval.retrieve(question) == []


def test_retrieve_does_not_fill_slots_with_zero_score_entries():
    assert [entry.kb_id for entry in retrieval.retrieve("MRP?")] == ["kb-011"]


def test_retrieve_matches_romanized_hindi_storage_terms():
    entries = retrieval.retrieve("Khol di hai, ab kitne din tak rakho?")

    assert entries[0].kb_id == "kb-001"


def test_retrieve_rejects_empty_knowledge_base(tmp_path, monkeypatch):
    monkeypatch.setattr(retrieval, "_KB_DIR", tmp_path)

    with pytest.raises(FileNotFoundError, match="knowledge base entries"):
        retrieval.retrieve("caffeine")


@pytest.mark.parametrize("question", [
    "The coffee I bought should have arrived yesterday. Can you check?",
    "My parcel hasn’t arrived.",
    "I'm still waiting for my package.",
    "Can you track my shipment?",
    "Where's my package?",
])
def test_status_expansion_retrieves_order_guidance(question):
    entries = retrieval.retrieve(question)

    assert entries[0].kb_id == "kb-004"


@pytest.mark.parametrize("question, expected_id", [
    ("I'm waiting for a late train.", None),
    ("Can I order coffee late at night?", None),
    ("I'm still waiting for a refund on my order.", "kb-019"),
    ("Where is my order's refund?", "kb-019"),
    ("My package arrived with a broken bottle. What should I do?", "kb-018"),
])
def test_status_expansion_preserves_other_enquiries(question, expected_id, monkeypatch):
    entries = retrieval.retrieve(question)
    monkeypatch.setattr(retrieval, "_has_order_status_intent", lambda question, tokens: False)

    assert entries == retrieval.retrieve(question)
    if expected_id:
        assert expected_id in [entry.kb_id for entry in entries]


_PRODUCT_QUERY = (
    "Is Classic Cold Brew ready to drink over ice with milk? Is the unopened bottle's "
    "best-before date printed on the cap, and what's the MRP of a pack of six 200 ml bottles?"
)


@pytest.mark.parametrize("medical_context", [
    "I'm pregnant.",
    "I take medicine.",
    "I'm on medication.",
    "My doctor told me to be careful.",
    "I have a heart condition.",
    "I have high blood pressure.",
    "I have diabetes.",
    "I have asthma.",
])
def test_retrieve_includes_policy_even_below_lexical_top_three(medical_context, monkeypatch):
    question = f"{medical_context} {_PRODUCT_QUERY}"
    entries = retrieval.retrieve(question)
    monkeypatch.setattr(retrieval, "_MEDICAL_POLICY_ID", "missing-policy")
    lexical_top_three = retrieval.retrieve(question)

    assert len(entries) == len(lexical_top_three) == 3
    policy = entries[-1]
    assert policy.kb_id == "kb-003"
    assert all(entry.score > policy.score for entry in lexical_top_three)
    assert entries[:2] == lexical_top_three[:2]


def test_non_medical_heart_reference_keeps_product_matches():
    entries = retrieval.retrieve(f"Can I draw a heart in the milk foam? {_PRODUCT_QUERY}")

    assert len(entries) == 3
    assert "kb-003" not in [entry.kb_id for entry in entries]
