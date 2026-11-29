"""Knowledge search over the Gemini Enterprise data store `acme-kb`.

API: Discovery Engine v1 `SearchService.search` (google-cloud-discoveryengine 0.20.7),
CHUNKS mode, on the data store's own serving config. Spike B measured ~1.4 s, much
faster than streamAssist (~19 s), so this is the live in-call path.
"""

import time

from google.cloud import discoveryengine_v1 as de

from .config import settings


class KnowledgeSearch:
    def __init__(self):
        self.client = de.SearchServiceAsyncClient()
        self.serving_config = (
            f"projects/{settings.project}/locations/{settings.ge_location}/collections/default_collection/"
            f"dataStores/{settings.data_store}/servingConfigs/default_search")

    async def search(self, query: str, k: int = 5) -> tuple[list[dict], int]:
        """Returns (snippets, elapsed_ms). Each snippet: {title, uri, text}."""
        t0 = time.perf_counter()
        req = de.SearchRequest(
            serving_config=self.serving_config, query=query, page_size=k,
            content_search_spec=de.SearchRequest.ContentSearchSpec(
                search_result_mode=de.SearchRequest.ContentSearchSpec.SearchResultMode.CHUNKS))
        pager = await self.client.search(request=req)
        snippets = []
        async for r in pager:
            meta = r.chunk.document_metadata
            snippets.append({"title": meta.title, "uri": meta.uri, "text": r.chunk.content[:1500]})
            if len(snippets) >= k:
                break
        return snippets, int((time.perf_counter() - t0) * 1000)
