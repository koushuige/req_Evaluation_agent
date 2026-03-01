"""
搜索与网页爬取服务
"""

import httpx
from typing import Optional
from playwright.sync_api import sync_playwright
import trafilatura


class SearchService:
    """搜索与网页爬取服务"""

    def __init__(self, tavily_api_key: Optional[str] = None):
        self.tavily_api_key = tavily_api_key
        self.tavily_base_url = "https://api.tavily.com"

    def search(self, query: str, num_results: int = 5) -> list[dict]:
        """
        使用 Tavily 搜索

        Returns:
            搜索结果列表 [{"title": "...", "url": "...", "content": "..."}]
        """
        if not self.tavily_api_key:
            raise ValueError("Tavily API Key 未配置")

        response = httpx.post(
            f"{self.tavily_base_url}/search",
            json={
                "api_key": self.tavily_api_key,
                "query": query,
                "search_depth": "advanced",
                "max_results": num_results,
                "include_answer": True,
                "include_raw_content": True,
            },
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()

        results = []
        for result in data.get("results", []):
            results.append(
                {
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "content": result.get("content", ""),
                    "raw_content": result.get("raw_content", ""),
                }
            )

        return results

    def fetch_page(self, url: str) -> dict:
        """
        抓取网页内容

        Returns:
            {"title": "...", "content": "...", "text": "..."}
        """
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            try:
                page.goto(url, wait_until="networkidle", timeout=30000)
                html = page.content()

                # 使用 trafilatura 提取正文
                text = trafilatura.extract(
                    html,
                    include_comments=False,
                    include_tables=False,
                    include_images=False,
                )

                title = page.title()

                return {"url": url, "title": title, "html": html, "text": text or ""}
            finally:
                browser.close()

    def search_and_fetch(self, query: str, num_results: int = 3) -> list[dict]:
        """搜索并抓取详细内容"""
        search_results = self.search(query, num_results)

        fetched = []
        for result in search_results:
            try:
                content = self.fetch_page(result["url"])
                fetched.append(
                    {
                        "title": result["title"],
                        "url": result["url"],
                        "content": content["text"] or result["content"],
                        "source_type": "official_doc"
                        if "doc" in result["url"].lower()
                        or "help" in result["url"].lower()
                        else "web",
                    }
                )
            except Exception as e:
                # 如果抓取失败，使用搜索结果中的内容
                fetched.append(
                    {
                        "title": result["title"],
                        "url": result["url"],
                        "content": result["content"],
                        "source_type": "web",
                        "error": str(e),
                    }
                )

        return fetched
