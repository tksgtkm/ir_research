import json
from pathlib import Path

import pytest

from ir_research.experiment import run_experiment
from ir_research.models import Dataset, Document, Hit, Qrel, Query
from ir_research.smoke import FixtureEvaluator, FixtureRetriever

CONFIG = Path("experiments/smoke.toml")
DATA = Dataset(
    documents=(Document("d1", "テスト"), Document("d2", "別文書")),
    queries=(Query("q1", "テスト"), Query("q2", "結果なし")),
    qrels=(Qrel("q1", "d1", 2),),
)


def events(run):
    return [
        json.loads(line)["event"]
        for line in (run / "events.jsonl").read_text(encoding="utf-8").splitlines()
    ]


def test_pipeline_and_replay(tmp_path):
    class Search:
        def index(self, documents, *, seed):
            assert documents == DATA.documents
            assert seed == 42

        def search(self, query, *, top_k):
            assert top_k == 1
            return [Hit("d1", 0.75)] if query.query_id == "q1" else []

    class Evaluation:
        def evaluate(self, rankings, qrels):
            assert rankings == {"q1": (Hit("d1", 0.75),), "q2": ()}
            assert qrels == DATA.qrels
            return {"test": 0.5}

    first = run_experiment(CONFIG, DATA, Search(), Evaluation(), output_dir=tmp_path)
    second = run_experiment(
        first / "config.toml", DATA, Search(), Evaluation(), output_dir=tmp_path
    )
    assert first != second
    assert (first / "config.toml").read_bytes() == CONFIG.read_bytes()
    assert events(first) == ["started", "indexed", "retrieved", "completed"]
    for file in ("metadata.json", "rankings.json", "metrics.json"):
        assert (first / file).read_bytes() == (second / file).read_bytes()
    assert json.loads((first / "rankings.json").read_bytes()) == {
        "q1": [{"doc_id": "d1", "score": 0.75}],
        "q2": [],
    }
    assert json.loads((first / "metrics.json").read_bytes()) == {"test": 0.5}
    metadata = json.loads((first / "metadata.json").read_bytes())
    assert len(metadata["dataset_sha256"]) == 64
    assert set(metadata["files_sha256"]) == {"compose.yaml", "uv.lock"}


@pytest.mark.parametrize("top_k", ["0", "-1", "true", "1.5"])
def test_invalid_config_is_rejected_before_indexing(tmp_path, top_k):
    config = tmp_path / "bad.toml"
    config.write_text(f'name = "bad"\nseed = 1\ntop_k = {top_k}\n')
    with pytest.raises(ValueError, match="top_k"):
        run_experiment(
            config, DATA, FixtureRetriever(), FixtureEvaluator(), output_dir=tmp_path
        )
    assert list(tmp_path.iterdir()) == [config]


@pytest.mark.parametrize(
    "hits",
    [
        [Hit("unknown", 0.2)],
        [Hit("d1", 1.0), Hit("d1", 0.4)],
        [Hit("d1", 1.0), Hit("d2", 0.4)],
        [Hit("d1", float("nan"))],
    ],
)
def test_invalid_ranking_stops_evaluation(tmp_path, hits):
    class Broken(FixtureRetriever):
        def search(self, query, *, top_k):
            return hits

    with pytest.raises(ValueError):
        run_experiment(CONFIG, DATA, Broken(), FixtureEvaluator(), output_dir=tmp_path)
    (run,) = tmp_path.iterdir()
    assert events(run) == ["started", "indexed", "failed"]
    assert not (run / "metrics.json").exists()


def test_evaluation_failure_preserves_retrieval(tmp_path):
    class Failure:
        def evaluate(self, rankings, qrels):
            raise RuntimeError("failed")

    with pytest.raises(RuntimeError):
        run_experiment(CONFIG, DATA, FixtureRetriever(), Failure(), output_dir=tmp_path)
    (run,) = tmp_path.iterdir()
    assert events(run)[-2:] == ["retrieved", "failed"]
    assert (run / "rankings.json").is_file()
    assert not (run / "metrics.json").exists()
