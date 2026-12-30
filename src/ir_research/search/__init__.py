"""Implement each retrieval method in its own module."""

from collections.abc import Sequence
from typing import Protocol

from ..models import Document, Hit, Query


class Retriever(Protocol):
    def index(self, documents: Sequence[Document], *, seed: int) -> None: ...

    def search(self, query: Query, *, top_k: int) -> Sequence[Hit]: ...
