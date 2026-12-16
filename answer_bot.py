from __future__ import annotations
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

REFUSAL = "not in the docs"
STOP = set("a an and are can do does for from how i in is it me my of on or the to what when where which with you your".split())


def terms(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP


@dataclass(frozen=True)
class Chunk:
    page: str
    title: str
    heading: str
    text: str

    @property
    def id(self):
        return f"{self.page}#{self.heading}"


@dataclass(frozen=True)
class Answer:
    text: str
    chunk: Chunk | None = None

    @property
    def citation(self):
        return self.chunk.page if self.chunk else None


class ModelAdapter(Protocol):
    def reply(self, question: str, context: list[Chunk]) -> dict | None: ...


class RecordedAdapter:
    def __init__(self, path):
        self.replies = json.loads(Path(path).read_text(encoding="utf-8"))

    def reply(self, question, context):
        return self.replies.get(question)


def load_pages(directory):
    pages = []
    for path in sorted(Path(directory).glob("*.md")):
        title, *sections = path.read_text(encoding="utf-8").strip().split("\n\n")
        heading = "overview"
        for section in sections:
            if section.startswith("## "):
                heading = section[3:]
            else:
                pages.append(Chunk(path.name, title[2:], heading, section))
    return pages


def baseline(question, chunks):
    query = terms(question)
    page_terms = {}
    first_chunks = {}
    for chunk in chunks:
        page_terms.setdefault(chunk.page, set()).update(
            terms(f"{chunk.title} {chunk.heading} {chunk.text}")
        )
        first_chunks.setdefault(chunk.page, chunk)
    if not page_terms:
        return Answer(REFUSAL)
    best = max(page_terms, key=lambda page: len(query & page_terms[page]))
    if not query & page_terms[best]:
        return Answer(REFUSAL)
    return Answer(first_chunks[best].text, first_chunks[best])


def retrieve(question, chunks, limit=4):
    query = terms(question)
    indexed = [(chunk, terms(f"{chunk.title} {chunk.heading} {chunk.text}")) for chunk in chunks]
    frequency = Counter(word for _, vocabulary in indexed for word in vocabulary)
    ranked = [
        (sum(1 / frequency[word] for word in sorted(query & vocabulary)), chunk)
        for chunk, vocabulary in indexed
        if query & vocabulary
    ]
    ranked.sort(key=lambda match: match[0], reverse=True)
    return [chunk for _, chunk in ranked[:limit]]


def answer(question, chunks, adapter: ModelAdapter):
    context = retrieve(question, chunks)
    if not context:
        return Answer(REFUSAL)
    reply = adapter.reply(question, context)
    if not isinstance(reply, dict):
        return Answer(REFUSAL)
    quote = reply.get("quote")
    for chunk in context:
        if chunk.id == reply.get("chunk") and isinstance(quote, str):
            # Only return complete sentences verbatim from the cited passage.
            sentences = re.split(r"(?<=[.!?])\s+", chunk.text)
            if quote.strip() and quote in sentences:
                return Answer(quote, chunk)
    return Answer(REFUSAL)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Replay a sample help-centre answer.")
    parser.add_argument("question")
    args = parser.parse_args()
    fixtures = Path(__file__).parent / "fixtures"
    response = answer(
        args.question, load_pages(fixtures / "help-center"),
        RecordedAdapter(fixtures / "recorded_replies.json"),
    )
    print(response.text)
    if response.citation:
        print(f"Source: {fixtures / 'help-center' / response.citation}")
