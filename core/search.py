"""
core/search.py — Web search + full page fetching
DuckDuckGo search + actual page reading, no API key needed.
"""

import requests
import urllib.parse
import re


# ── Search ────────────────────────────────────────────────────────────────────

def search(query: str, max_results: int = 6) -> list:
    """Search DuckDuckGo, return list of {title, url, snippet}."""
    try:
        params = {"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"}
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get("https://api.duckduckgo.com/", params=params,
                            headers=headers, timeout=15)
        data = resp.json()
        results = []

        if data.get("AbstractText"):
            results.append({
                "title":   data.get("Heading", query),
                "url":     data.get("AbstractURL", ""),
                "snippet": data["AbstractText"]
            })

        for topic in data.get("RelatedTopics", []):
            if len(results) >= max_results:
                break
            if isinstance(topic, dict) and topic.get("Text"):
                results.append({
                    "title":   topic.get("Text", "")[:80],
                    "url":     topic.get("FirstURL", ""),
                    "snippet": topic.get("Text", "")
                })

        if not results:
            results = _scrape_ddg(query, max_results)

        return results[:max_results]
    except Exception as e:
        return [{"title": "Search error", "url": "", "snippet": str(e)}]


def _scrape_ddg(query: str, max_results: int = 6) -> list:
    """Scrape DuckDuckGo HTML results — returns real URLs."""
    try:
        url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        resp = requests.get(url, headers=headers, timeout=15)
        html = resp.text
        results = []
        snippets = re.findall(r'<a class="result__snippet"[^>]*>(.*?)</a>', html, re.DOTALL)
        titles   = re.findall(r'<a class="result__a"[^>]*>(.*?)</a>', html, re.DOTALL)
        urls     = re.findall(r'<a class="result__a" href="([^"]+)"', html)
        for i in range(min(len(snippets), max_results)):
            snippet = re.sub(r'<[^>]+>', '', snippets[i]).strip()
            title   = re.sub(r'<[^>]+>', '', titles[i]).strip() if i < len(titles) else query
            url_    = urls[i] if i < len(urls) else ""
            if snippet:
                results.append({"title": title, "url": url_, "snippet": snippet})
        return results
    except Exception as e:
        return [{"title": "Search failed", "url": "", "snippet": str(e)}]


# ── Full page fetcher ─────────────────────────────────────────────────────────

def fetch_page(url: str, max_chars: int = 4000) -> str:
    """
    Fetch a webpage and extract clean readable text.
    Returns plain text, no HTML tags.
    """
    if not url or not url.startswith("http"):
        return ""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }
        resp = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
        if resp.status_code != 200:
            return ""
        html = resp.text

        # Remove noise
        html = re.sub(r'<script[^>]*>.*?</script>', ' ', html, flags=re.DOTALL)
        html = re.sub(r'<style[^>]*>.*?</style>',   ' ', html, flags=re.DOTALL)
        html = re.sub(r'<nav[^>]*>.*?</nav>',        ' ', html, flags=re.DOTALL)
        html = re.sub(r'<footer[^>]*>.*?</footer>',  ' ', html, flags=re.DOTALL)
        html = re.sub(r'<header[^>]*>.*?</header>',  ' ', html, flags=re.DOTALL)
        html = re.sub(r'<!--.*?-->',                 ' ', html, flags=re.DOTALL)

        # Extract meaningful text blocks
        # Headings
        headings = re.findall(r'<h[1-4][^>]*>(.*?)</h[1-4]>', html, re.DOTALL)
        # Paragraphs
        paragraphs = re.findall(r'<p[^>]*>(.*?)</p>', html, re.DOTALL)
        # List items
        list_items = re.findall(r'<li[^>]*>(.*?)</li>', html, re.DOTALL)

        all_blocks = headings + paragraphs + list_items

        # Clean HTML tags from each block
        clean_blocks = []
        for block in all_blocks:
            text = re.sub(r'<[^>]+>', ' ', block)
            text = re.sub(r'&nbsp;', ' ', text)
            text = re.sub(r'&amp;',  '&', text)
            text = re.sub(r'&lt;',   '<', text)
            text = re.sub(r'&gt;',   '>', text)
            text = re.sub(r'&#\d+;', ' ', text)
            text = re.sub(r'\s+',    ' ', text).strip()
            if len(text) > 40:  # skip tiny fragments
                clean_blocks.append(text)

        result = "\n".join(clean_blocks)
        return result[:max_chars] if result else ""

    except Exception:
        return ""


def deep_search(query: str, max_results: int = 4, fetch_pages: int = 2) -> tuple:
    """
    Full deep search:
    1. Search DuckDuckGo for URLs
    2. Fetch actual page content from top results
    Returns (snippet_results, page_contents_dict)
    """
    results = search(query, max_results)
    page_contents = {}

    fetched = 0
    for r in results:
        if fetched >= fetch_pages:
            break
        url = r.get("url", "")
        if url and url.startswith("http"):
            content = fetch_page(url, max_chars=1500)
            if content:
                page_contents[url] = {
                    "title":   r.get("title", url),
                    "content": content
                }
                fetched += 1

    return results, page_contents


# ── Direct domain fetch ──────────────────────────────────────────────────────

def is_domain(text: str) -> bool:
    """Check if query looks like a website domain."""
    import re
    text = text.strip().lower()
    return bool(re.match(r'^[a-z0-9\-]+\.[a-z]{2,}(\.[a-z]{2,})?$', text))


def fetch_domain(domain: str) -> dict:
    """
    Directly fetch a website and return its content.
    Tries https first, then http.
    """
    for scheme in ["https", "http"]:
        url = f"{scheme}://{domain}"
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
            }
            resp = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
            if resp.status_code == 200:
                content = fetch_page(url, max_chars=4000)
                # Also try to get page title
                import re as re2
                title_match = re2.search(r'<title[^>]*>(.*?)</title>', resp.text, re2.IGNORECASE)
                title = title_match.group(1).strip() if title_match else domain
                return {
                    "success": True,
                    "url": url,
                    "title": title,
                    "content": content
                }
        except Exception:
            continue
    return {"success": False, "url": domain, "title": domain, "content": ""}


# ── Query extraction ──────────────────────────────────────────────────────────

def extract_query(user_text: str) -> str:
    """Extract clean search topic from user message."""
    text = user_text.lower()

    remove_phrases = [
        "open the file when you are done", "open the file after you are done",
        "show your findings in a text file", "show your findings",
        "and show your findings and open that text file",
        "and open that text file", "open that text file",
        "and open the file", "open the file for me",
        "open the text file for me", "open the file for me",
        "write your findings in a text file", "write findings in a text file",
        "write your findings", "write it in a text file",
        "in a text file", "in a file", "to a file", "into a file",
        "save it to a file", "save to a file",
        "open the file", "open the text file",
        "then open", "and then", "for me",
        "write the findings", "write findings",
        "research on", "research", "reserch", "resarch",
        "search for", "search", "look up",
        "open google", "google",
        "please", "can you", "could you",
        "tell me about", "find out about", "find information on",
        "find out", "write it", "save it", "about",
    ]
    for phrase in sorted(remove_phrases, key=len, reverse=True):
        text = text.replace(phrase, " ")

    # Remove leftover single words that are just conjunctions
    query = " ".join(text.split()).strip(" ,.")
    query = re.sub(r"\b(and|or|the|a|an|to|in|on|at|for|of|with|by)\b", " ", query)
    query = " ".join(query.split()).strip(" ,.")
    return query if query else user_text[:60]


# ── Format for AI ─────────────────────────────────────────────────────────────

def format_for_ai(query: str, results: list,
                  page_contents: dict = None) -> str:
    """
    Format search results + fetched page content into clean text for AI.
    Much richer than snippets alone.
    """
    lines = [f"Web research results for: '{query}'\n"]

    # Snippets
    if results:
        lines.append("── Search Snippets ──")
        for i, r in enumerate(results, 1):
            lines.append(f"[{i}] {r['title']}")
            lines.append(f"    {r['snippet']}")
            if r.get("url"):
                lines.append(f"    {r['url']}")
            lines.append("")

    # Full page content
    if page_contents:
        lines.append("── Full Page Content ──")
        for url, data in page_contents.items():
            lines.append(f"\n[ {data['title']} ]")
            lines.append(f"Source: {url}")
            lines.append(data["content"])
            lines.append("")

    if not results and not page_contents:
        return f"No results found for: {query}"

    return "\n".join(lines)
