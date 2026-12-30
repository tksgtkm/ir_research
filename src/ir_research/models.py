"""Shared records. A ranking is ordered best first, including ties."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    doc_id: str
    text: str


@dataclass(frozen=True)
class Query:
    query_id: str
    text: str


@dataclass(frozen=True)
class Qrel:
    query_id: str
    doc_id: str
    relevance: int


@dataclass(frozen=True)
class Hit:
    doc_id: str
    score: float


type Rankings = dict[str, tuple[Hit, ...]]


@dataclass(frozen=True)
class Dataset:
    documents: tuple[Document, ...]
    queries: tuple[Query, ...]
    qrels: tuple[Qrel, ...]

    def __post_init__(self) -> None:
        doc_ids = {doc.doc_id for doc in self.documents}
        query_ids = {query.query_id for query in self.queries}
        if len(doc_ids) != len(self.documents) or len(query_ids) != len(self.queries):
            raise ValueError("Duplicate document or query ID")
        if any(not key.strip() for key in doc_ids | query_ids):
            raise ValueError("Blank document or query ID")
        pairs = set()
        for qrel in self.qrels:
            if qrel.doc_id not in doc_ids or qrel.query_id not in query_ids:
                raise ValueError(f"Unknown document or query in {qrel}")
            pair = (qrel.query_id, qrel.doc_id)
            if pair in pairs:
                raise ValueError(f"Duplicate qrel: {pair}")
            pairs.add(pair)
