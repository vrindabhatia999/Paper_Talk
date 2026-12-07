import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from paperlecture import answer_from_paper, build_evidence_map, retrieve_passages


class PaperFeatureTests(unittest.TestCase):
    def test_evidence_map_matches_caption_terms_and_marks_missing(self):
        paper = {
            "paras": [
                {
                    "id": "p1:a1",
                    "page": 1,
                    "kind": "text",
                    "section": "Abstract",
                    "text": "Our method detects cardiac disease from MRI scans and improves early diagnosis for patients.",
                    "roles": [],
                },
                {
                    "id": "p1:f2",
                    "page": 7,
                    "kind": "caption",
                    "text": "Figure 2: Cardiac disease detection from MRI scans.",
                    "bbox": [10, 20, 200, 80],
                },
                {
                    "id": "p1:f3",
                    "page": 8,
                    "kind": "caption",
                    "text": "Figure 3: Training pipeline overview.",
                    "bbox": [10, 20, 200, 80],
                },
                {
                    "id": "p1:a2",
                    "page": 1,
                    "kind": "text",
                    "section": "Abstract",
                    "text": "This work also creates a novel low-cost platform for future rural clinics and remote communities.",
                    "roles": [],
                },
            ]
        }

        mapped = build_evidence_map(paper)

        self.assertEqual(len(mapped), 2)
        self.assertTrue(mapped[0]["found"])
        self.assertEqual(mapped[0]["evidence"][0]["label"], "Figure 2")
        self.assertFalse(mapped[1]["found"])

    def test_retrieve_passages_ranks_relevant_sources(self):
        paras = [
            {"id": "p1", "text": "The experiments use MRI scans to detect cardiac disease.", "page": 4},
            {"id": "p2", "text": "The authors discuss future work and limitations.", "page": 10},
        ]

        self.assertEqual(retrieve_passages(paras, "How do MRI scans detect cardiac disease?")[0]["id"], "p1")

    def test_answer_rejects_uncited_model_response(self):
        paras = [{"id": "p1", "page": 4, "kind": "text", "text": "MRI scans detect cardiac disease in the test set.", "bbox": [1, 2, 3, 4]}]

        async def invoke():
            with patch("paperlecture.ask_json", new=AsyncMock(return_value={
                "found": True,
                "answer": "It detects disease.",
                "cites": ["invented-id"],
            })):
                return await answer_from_paper(paras, "How do MRI scans detect cardiac disease?")

        answer = asyncio.run(invoke())

        self.assertFalse(answer["found"])
        self.assertEqual(answer["citations"], [])

    def test_answer_returns_validated_page_citation(self):
        paras = [{"id": "p1", "page": 4, "kind": "text", "text": "MRI scans detect cardiac disease in the test set.", "bbox": [1, 2, 3, 4]}]

        async def invoke():
            with patch("paperlecture.ask_json", new=AsyncMock(return_value={
                "found": True,
                "answer": "The method uses MRI scans.",
                "cites": ["p1"],
            })):
                return await answer_from_paper(paras, "How do MRI scans detect cardiac disease?")

        answer = asyncio.run(invoke())

        self.assertTrue(answer["found"])
        self.assertEqual(answer["citations"][0]["page"], 4)


if __name__ == "__main__":
    unittest.main()