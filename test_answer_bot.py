from __future__ import annotations
import json
from pathlib import Path

from answer_bot import REFUSAL, RecordedAdapter, answer, baseline, load_pages

ROOT = Path(__file__).parent
FIXTURES = ROOT / "fixtures"
CHUNKS = load_pages(FIXTURES / "help-center")


def score(cases, run):
    counts = dict(correct_answers=0, correct_refusals=0, wrong_answers=0)
    for case in cases:
        response = run(case["question"])
        expected = case["expected_phrase"]
        if expected is None and response.text == REFUSAL and response.citation is None:
            counts["correct_refusals"] += 1
        elif expected and expected.casefold() in response.text.casefold() and response.citation == case["page"]:
            counts["correct_answers"] += 1
        else:
            counts["wrong_answers"] += 1
    return counts


def test_benchmark():
    cases = json.loads((FIXTURES / "questions.json").read_text(encoding="utf-8"))
    adapter = RecordedAdapter(FIXTURES / "recorded_replies.json")
    assert len({chunk.page for chunk in CHUNKS}) == 20
    assert len({case["question"] for case in cases}) == 30
    assert sum(case["expected_phrase"] is not None for case in cases) == 20
    results = {
        "before": score(cases, lambda question: baseline(question, CHUNKS)),
        "after": score(cases, lambda question: answer(question, CHUNKS, adapter)),
    }
    assert results["after"] == dict(correct_answers=20, correct_refusals=10, wrong_answers=0)
    (ROOT / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


def test_citation_requires_a_retrieved_passage():
    class OffTopicAdapter:
        def reply(self, question, context):
            assert context
            return {
                "chunk": "printing.md#overview",
                "quote": "Every booking includes 10 black-and-white pages.",
            }

    response = answer("When does the waitlist offer expire?", CHUNKS, OffTopicAdapter())
    assert response.text == REFUSAL
    assert response.citation is None
