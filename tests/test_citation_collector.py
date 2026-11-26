from src.citation_collector import ResearchNote, distinct_notes


def test_near_duplicate_citations_are_dropped_but_distinct_sources_remain():
    notes = [
        ResearchNote("a", "Asset rules", "https://a.example", "rules", "event-1", "asset", "pending-review"),
        ResearchNote("b", "Asset rules mirror", "https://b.example", "same", "event-1", "asset", "pending-review"),
        ResearchNote("c", "Moderation queue", "https://c.example", "queue", "event-2", "asset", "pending-review"),
    ]
    vectors = [[1.0, 0.0], [0.99, 0.01], [0.0, 1.0]]
    kept = distinct_notes(notes, vectors)
    assert [note.source_id for note in kept] == ["a", "c"]
