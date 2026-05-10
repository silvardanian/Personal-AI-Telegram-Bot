import requests
import time
from urllib.parse import quote


def search_web(query: str, max_results: int = 3) -> list[dict]:
    """Try Wikipedia with simplified keywords, then add curated reference URLs."""
    results = []

    # Try Wikipedia with a simpler keyword version of the query
    simple_query = simplify_query(query)
    wiki = search_wikipedia(simple_query, max_results=2)
    results.extend(wiki)

    # Always add direct, useful reference URLs based on the query
    encoded = quote(query)
    results.append({
        "title": f"Google Scholar: {query}",
        "url": f"https://scholar.google.com/scholar?q={encoded}",
        "summary": "Academic papers and citations on this topic.",
    })
    results.append({
        "title": f"GitHub code search: {query}",
        "url": f"https://github.com/search?q={encoded}&type=code",
        "summary": "Open-source code examples and repositories.",
    })
    results.append({
        "title": f"arXiv search: {query}",
        "url": f"https://arxiv.org/search/?query={encoded}&start=0",
        "summary": "Preprint research papers on this topic.",
    })

    return results[:max_results + 3]


def simplify_query(query: str) -> str:
    """Reduce a long query to its 2-3 most important keywords for Wikipedia."""
    stop = {"with", "for", "the", "and", "in", "on", "of", "using", "a", "an", "to"}
    words = [w for w in query.split() if w.lower() not in stop]
    return " ".join(words[:3])


def search_wikipedia(query: str, max_results: int) -> list[dict]:
    try:
        time.sleep(1)
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "format": "json",
                "srlimit": max_results,
            },
            timeout=10,
            headers={"User-Agent": "TeachingBot/1.0"},
        )
        results = []
        for item in r.json().get("query", {}).get("search", []):
            title = item.get("title", "")
            snippet = item.get("snippet", "")
            snippet = snippet.replace('<span class="searchmatch">', "").replace("</span>", "")
            results.append({
                "title": f"Wikipedia: {title}",
                "url": f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}",
                "summary": snippet[:200],
            })
        print(f"Wikipedia returned {len(results)} results for '{query}'")
        return results
    except Exception as e:
        print(f"Wikipedia failed for '{query}': {e}")
        return []