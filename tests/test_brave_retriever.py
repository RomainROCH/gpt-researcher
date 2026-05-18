import unittest
from unittest.mock import MagicMock, patch

import requests

from gpt_researcher.retrievers import BraveSearch


class TestBraveSearch(unittest.TestCase):
    @patch.dict("os.environ", {"BRAVE_API_KEY": "test-brave-key"}, clear=False)
    @patch("gpt_researcher.retrievers.brave.brave.requests.get")
    def test_search_normalizes_brave_results(self, mock_get):
        response = MagicMock()
        response.status_code = 200
        response.headers = {
            "x-ratelimit-remaining": "48",
            "x-ratelimit-reset": "11148663",
        }
        response.json.return_value = {
            "web": {
                "results": [
                    {
                        "url": "https://example.com/python-asyncio",
                        "description": "Main description.",
                    }
                ]
            }
        }
        mock_get.return_value = response

        retriever = BraveSearch("python asyncio")

        results = retriever.search(25)

        self.assertEqual(
            results,
            [
                {
                    "href": "https://example.com/python-asyncio",
                    "body": "Main description.",
                }
            ],
        )
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["params"]["count"], 20)
        self.assertNotIn("extra_snippets", kwargs["params"])
        self.assertEqual(kwargs["timeout"], 15)
        self.assertEqual(kwargs["headers"]["X-Subscription-Token"], "test-brave-key")
        self.assertEqual(retriever.last_rate_limit_remaining, "48")
        self.assertEqual(retriever.last_rate_limit_reset, "11148663")

    @patch.dict("os.environ", {"BRAVE_API_KEY": "test-brave-key"}, clear=False)
    @patch("gpt_researcher.retrievers.brave.brave.time.sleep")
    @patch("gpt_researcher.retrievers.brave.brave.requests.get")
    def test_search_retries_429_then_returns_empty_on_failure(self, mock_get, mock_sleep):
        first = MagicMock(status_code=429)
        first.raise_for_status.side_effect = requests.HTTPError(response=first)
        second = MagicMock(status_code=429)
        second.raise_for_status.side_effect = requests.HTTPError(response=second)
        third = MagicMock(status_code=429)
        third.raise_for_status.side_effect = requests.HTTPError(response=third)
        mock_get.side_effect = [first, second, third]

        retriever = BraveSearch("python asyncio")

        results = retriever.search(5)

        self.assertEqual(results, [])
        self.assertEqual(mock_get.call_count, 3)
        self.assertEqual(mock_sleep.call_args_list[0].args[0], 1)
        self.assertEqual(mock_sleep.call_args_list[1].args[0], 2)


if __name__ == "__main__":
    unittest.main()
