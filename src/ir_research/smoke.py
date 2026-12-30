"""Exercise the pipeline with one canned response, without querying a service."""

import argparse
from collections.abc import Mapping, Sequence
from pathlib import Path

from .experiment import run_experiment
from .models import Dataset, Document, Hit, Qrel, Query


class FixtureRetriever:
    def index(self, documents: Sequence[Document], *, seed: int) -> None:
        pass

    def search(self, query: Query, *, top_k: int) -> Sequence[Hit]:
        return (Hit("d1", 1.0),)


class FixtureEvaluator:
    def evaluate(
        self, rankings: Mapping[str, Sequence[Hit]], qrels: Sequence[Qrel]
    ) -> dict[str, float]:
        if rankings != {"q1": (Hit("d1", 1.0),)} or qrels != (Qrel("q1", "d1", 1),):
            raise ValueError("Unexpected smoke fixture")
        return {"fixture_match": 1.0}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "config", type=Path, nargs="?", default=Path("experiments/smoke.toml")
    )
    args = parser.parse_args()
    dataset = Dataset(
        documents=(Document("d1", "実験用の文書"),),
        queries=(Query("q1", "実験"),),
        qrels=(Qrel("q1", "d1", 1),),
    )
    print(run_experiment(args.config, dataset, FixtureRetriever(), FixtureEvaluator()))
