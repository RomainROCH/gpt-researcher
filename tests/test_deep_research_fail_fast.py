import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from gpt_researcher.exceptions import RetrievalFailureError
from gpt_researcher.skills.deep_research import DeepResearchSkill
from gpt_researcher.utils.enum import Tone


class FailingNestedResearcher:
    def __init__(self, *args, **kwargs):
        self.budget_state = kwargs.get("budget_state")
        self.research_costs = 0.0
        self.visited_urls = set()
        self.research_sources = []

    async def conduct_research(self):
        raise RetrievalFailureError(["q1", "q2", "q3"])


class DeepResearchFailFastTests(unittest.IsolatedAsyncioTestCase):
    async def test_deep_research_reraises_retrieval_failures(self):
        parent_researcher = SimpleNamespace(
            cfg=SimpleNamespace(
                deep_research_breadth=1,
                deep_research_depth=1,
                deep_research_concurrency=2,
                config_path=None,
            ),
            websocket=None,
            tone=Tone.Objective,
            headers={},
            visited_urls=set(),
            mcp_configs=None,
            mcp_strategy=None,
            budget_state={"max_cost_usd": 1.0, "total_cost_usd": 0.0},
            research_costs=0.0,
        )
        skill = DeepResearchSkill(parent_researcher)
        skill.generate_search_queries = AsyncMock(
            return_value=[{"query": "sub-query", "researchGoal": "goal"}]
        )

        with patch("gpt_researcher.GPTResearcher", FailingNestedResearcher):
            with self.assertRaises(RetrievalFailureError):
                await skill.deep_research("root query", breadth=1, depth=1)


if __name__ == "__main__":
    unittest.main()
