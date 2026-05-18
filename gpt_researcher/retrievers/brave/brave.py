"""Brave Search API retriever for GPT Researcher."""

import os
import sys
import time

import requests


class BraveSearch:
    """Brave Search API retriever."""

    def __init__(self, query, headers=None, topic="general", query_domains=None, **kwargs):
        """
        Initializes the BraveSearch object.

        Args:
            query (str): The search query string.
            headers (dict, optional): Additional headers to include in the request.
            topic (str, optional): Unused, kept for interface compatibility.
            query_domains (list, optional): List of domains to include in the search.
            **kwargs: Ignored extra keyword arguments passed by some call sites.
        """
        self.query = query
        self.headers = headers or {}
        self.topic = topic
        self.query_domains = query_domains or None
        self.base_url = "https://api.search.brave.com/res/v1/web/search"
        self.api_key = self.get_api_key()
        self.last_response_headers = {}
        self.last_rate_limit_remaining = None
        self.last_rate_limit_reset = None
        self.last_status_code = None
        self.last_error = None

    def get_api_key(self):
        """Get the Brave Search API key."""
        api_key = self.headers.get("brave_api_key")
        if not api_key:
            api_key = os.getenv("BRAVE_API_KEY", "")
        return api_key

    def _search(self, max_results=10):
        """Internal search method that calls the Brave Search API.

        The base Brave Search plan does not allow the higher-tier
        ``extra_snippets`` parameter, so this retriever intentionally
        avoids sending it.
        """
        params = {
            "q": self.query,
            "count": min(max_results, 20),
            "safesearch": "moderate",
        }
        if self.query_domains:
            params["site"] = ",".join(self.query_domains)

        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self.api_key,
        }

        last_error = None
        self.last_error = None
        for attempt, delay in enumerate((0, 1, 2), start=1):
            if delay:
                time.sleep(delay)

            try:
                response = requests.get(
                    self.base_url,
                    headers=headers,
                    params=params,
                    timeout=15,
                )
            except requests.RequestException as exc:
                last_error = exc
                break

            self.last_status_code = response.status_code
            self.last_response_headers = dict(response.headers)
            self.last_rate_limit_remaining = response.headers.get("x-ratelimit-remaining")
            self.last_rate_limit_reset = response.headers.get("x-ratelimit-reset")

            if response.status_code == 429 and attempt < 3:
                last_error = requests.HTTPError("429 Too Many Requests", response=response)
                continue

            response.raise_for_status()
            return response.json()

        if last_error:
            self.last_error = last_error
            raise last_error
        raise Exception("Brave Search API request failed.")

    def search(self, max_results=10):
        """
        Search the current query and normalize Brave results.

        Returns:
            list: List of search results with "href" and "body".
        """
        try:
            results = self._search(max_results=max_results)
            sources = results.get("web", {}).get("results", [])
            search_response = []

            for result in sources:
                body = result.get("description", "").strip()
                if not result.get("url") or not body:
                    continue
                search_response.append({
                    "href": result["url"],
                    "body": body,
                })

            return search_response
        except Exception as exc:
            print(
                f"Error: {exc}. Failed fetching sources from Brave Search. Resulting in empty response.",
                file=sys.stderr,
            )
            return []
