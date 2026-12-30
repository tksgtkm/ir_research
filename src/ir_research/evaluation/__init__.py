"""Evaluation consumes saved or in-memory rankings without a search backend."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from ..models import Hit, Qrel


class Evaluator(Protocol):
    def evaluate(
        self, rankings: Mapping[str, Sequence[Hit]], qrels: Sequence[Qrel]
    ) -> dict[str, float]: ...
