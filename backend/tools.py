from langchain.tools import tool
from tavily import TavilyClient
import requests
from bs4 import BeautifulSoup
import os
from rich import print
from dotenv import load_dotenv

load_dotenv()

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


@tool
def web_search(query: str) -> list:
    """Search the web and return structured results (title, url, snippet)."""
    response = tavily.search(query=query, max_results=5)

    results = []
    for r in response["results"]:
        results.append({
            "title": r["title"],
            "url": r["url"],
            "snippet": r["content"][:300]
        })

    return results

@tool
def scrape_url(url: str) -> dict:
    """Scrape a webpage and return cleaned main content."""
    try:
        response = requests.get(
            url,
            timeout=8,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        soup = BeautifulSoup(response.text, "html.parser")

        # remove noise
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        # extract paragraphs only (cleaner)
        paragraphs = [p.get_text(strip=True) for p in soup.find_all("p")]

        content = " ".join(paragraphs)

        return {
            "url": url,
            "content": content[:2000]  # limit size
        }

    except Exception as e:
        return {
            "url": url,
            "content": f"Error: {str(e)}"
        }
