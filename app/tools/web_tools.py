import httpx

from app.tools.registry import registry


@registry.register(
    "web_search",
    "Search the web via DuckDuckGo's instant-answer API for a quick factual lookup.",
    {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False},
)
async def web_search(query: str):
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
        )
        resp.raise_for_status()
        data = resp.json()
    return {
        "abstract": data.get("AbstractText"),
        "abstract_source": data.get("AbstractSource"),
        "related_topics": [
            t.get("Text") for t in data.get("RelatedTopics", []) if isinstance(t, dict) and t.get("Text")
        ][:5],
    }


@registry.register(
    "get_weather",
    "Get current weather for a city.",
    {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"], "additionalProperties": False},
)
async def get_weather(city: str):
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(f"https://wttr.in/{city}", params={"format": "j1"})
        resp.raise_for_status()
        data = resp.json()
    current = data["current_condition"][0]
    return {
        "city": city,
        "temperature_C": current["temp_C"],
        "feels_like_C": current["FeelsLikeC"],
        "description": current["weatherDesc"][0]["value"],
        "humidity_pct": current["humidity"],
    }


@registry.register(
    "wikipedia_summary",
    "Get a short Wikipedia summary for a topic.",
    {"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"], "additionalProperties": False},
)
async def wikipedia_summary(topic: str):
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic.replace(' ', '_')}"
        )
        if resp.status_code == 404:
            return {"found": False, "message": f"No Wikipedia page found for '{topic}'"}
        resp.raise_for_status()
        data = resp.json()
    return {"found": True, "title": data.get("title"), "extract": data.get("extract")}
