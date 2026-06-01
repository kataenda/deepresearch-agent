import logging
from typing import Any

import anthropic
from tavily import TavilyClient

from .config import Settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a professional research analyst. Your job is to produce accurate,
well-structured research reports based on web search results. Always cite sources by URL.
Be factual, comprehensive, and objective. Structure your output clearly."""

REPORT_PROMPT = """Based on the following web search results, produce a detailed research report on:

**Topic:** {query}

**Search Results:**
{sources_text}

---

Write your report in this exact structure:

## Executive Summary
(2-3 sentences capturing the key insight)

## Key Findings
- (5-7 bullet points with the most important facts, each citing a source URL)

## Detailed Analysis
(3-4 paragraphs with in-depth analysis)

## Conclusion
(1-2 paragraphs summarizing implications and next steps)

## Sources
(List all URLs used)

Be factual and cite sources inline where appropriate."""


class DeepResearcher:
    def __init__(self, settings: Settings):
        self.claude = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.tavily = TavilyClient(api_key=settings.tavily_api_key)
        self.settings = settings

    def research(self, query: str) -> dict[str, Any]:
        logger.info(f"Searching web for: {query}")
        search_response = self.tavily.search(
            query=query,
            max_results=self.settings.max_search_results,
            include_raw_content=False,
            include_answer=True,
        )

        results = search_response.get("results", [])
        if not results:
            raise ValueError(f"No search results found for query: {query}")

        sources_text = "\n\n".join(
            f"[Source {i+1}] {r.get('title', 'Untitled')}\n"
            f"URL: {r['url']}\n"
            f"Content: {r.get('content', '')}"
            for i, r in enumerate(results)
        )

        logger.info(f"Synthesizing {len(results)} sources with Claude...")
        response = self.claude.messages.create(
            model=self.settings.model,
            max_tokens=self.settings.max_tokens,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": REPORT_PROMPT.format(
                        query=query,
                        sources_text=sources_text,
                    ),
                }
            ],
        )

        report = response.content[0].text
        sources = [
            {"url": r["url"], "title": r.get("title", "Untitled")}
            for r in results
        ]

        return {
            "query": query,
            "report": report,
            "sources": sources,
            "source_count": len(sources),
            "model": self.settings.model,
        }
