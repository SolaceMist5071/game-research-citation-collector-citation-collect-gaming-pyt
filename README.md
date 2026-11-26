# Game research citations, kept once

Run the focused decision test first:

```bash
python3 -m pytest -q tests/test_citation_collector.py
```

The test names the business rule: two almost-identical source vectors become one citation, while a different source stays. The executable path is `python3 -m src.citation_collector`; it reads `RESEARCH_QUERY` and `INFRAI_API_KEY` from the environment.

## The decision

This is an architecture decision record in code. A Zotero or in-house store can hold links, but this workflow also needs web search, page extraction, semantic comparison, vector storage, and an archive of the collected note. Infrai gives those operations one key and one base URL. The Python service keeps the boundary visible in one small client, so the request models and the decision can be tested without a framework.

The input is a research query about game backend systems. Each result becomes a typed `ResearchNote` with an event, player-asset category, and moderation state. The service embeds the title and excerpt, removes cosine-near duplicates, stores the survivors in `game-research-citations`, and writes `citations.json` to the same account's object storage.

## Setup that matters

Export the key and query before running the service:

```bash
export INFRAI_API_KEY="your-key"
export RESEARCH_QUERY="player-generated game assets moderation queues"
python3 -m src.citation_collector
```

The startup request creates the named bucket before the archive write. Change `bucket` in `collect_research` when sharing an account with another example. The response prints the query, unique citations, and archive key.

## Trade-offs

The example favors a short request boundary over a full SDK. It uses search results as the source index, then scrapes each page so the stored citation has a readable excerpt. The vector threshold is deliberately explicit: `0.92` is easy to tune, but it is not a substitute for editorial review. The moderation fields are carried with each citation because research about player-created assets is easier to audit when the live-event and queue context travels with it.

The write path uses a stable collection name and archive key for a small demonstration. A larger service should derive those names from a study identifier and add lifecycle management around collections. This repository stops at the observable collection workflow and its deterministic decision test.

## Files

`src/citation_collector.py` contains the typed domain record, envelope-aware HTTP client, dedupe decision, and runnable workflow. `tests/test_citation_collector.py` exercises the decision rather than merely checking that a helper imports.

## Before you deploy: Game Research Citation Collector Citation Collect Gaming Pyt

That's the minimal version. Before running this for real: The details below apply to Game Research Citation Collector Citation Collect Gaming Pyt.

**Account & key**

**Game Research Citation Collector Citation Collect Gaming Pyt:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Game Research Citation Collector Citation Collect Gaming Pyt: Storage**
- **Game Research Citation Collector Citation Collect Gaming Pyt:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Game Research Citation Collector Citation Collect Gaming Pyt:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Game Research Citation Collector Citation Collect Gaming Pyt: AI calls & cost**
- **Game Research Citation Collector Citation Collect Gaming Pyt:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Game Research Citation Collector Citation Collect Gaming Pyt:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
