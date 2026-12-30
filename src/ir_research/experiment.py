"""Coordinate retrieval and evaluation, keeping each invocation separate."""

import hashlib
import json
import platform
import subprocess
import tomllib
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .evaluation import Evaluator
from .models import Dataset, Rankings
from .search import Retriever


@dataclass(frozen=True)
class ExperimentConfig:
    name: str
    top_k: int
    seed: int

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be a non-empty string")
        if type(self.top_k) is not int or self.top_k < 1:
            raise ValueError("top_k must be a positive integer")
        if type(self.seed) is not int:
            raise ValueError("seed must be an integer")


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _write(path: Path, value: object) -> None:
    path.write_text(_json(value) + "\n", encoding="utf-8")


def _git(*args: str) -> str | None:
    try:
        return subprocess.check_output(
            ["git", *args], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except OSError, subprocess.CalledProcessError:
        return None


def _metadata(dataset: Dataset, retriever: Retriever, evaluator: Evaluator) -> dict:
    digest = hashlib.sha256()
    for records in (dataset.documents, dataset.queries, dataset.qrels):
        for record in records:
            digest.update((_json(asdict(record)) + "\n").encode())
    status = _git("status", "--porcelain")
    return {
        "python": platform.python_version(),
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": bool(status) if status is not None else None,
        "dataset_sha256": digest.hexdigest(),
        "retriever": f"{type(retriever).__module__}.{type(retriever).__qualname__}",
        "evaluator": f"{type(evaluator).__module__}.{type(evaluator).__qualname__}",
        "files_sha256": {
            name: hashlib.sha256(Path(name).read_bytes()).hexdigest()
            for name in ("uv.lock", "compose.yaml")
        },
    }


def run_experiment(
    config_path: Path,
    dataset: Dataset,
    retriever: Retriever,
    evaluator: Evaluator,
    *,
    output_dir: Path = Path("runs"),
) -> Path:
    raw = config_path.read_bytes()
    config = ExperimentConfig(**tomllib.loads(raw.decode()))
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    run = output_dir / f"{timestamp}-{uuid4().hex[:12]}"
    run.mkdir(parents=True)
    (run / "config.toml").write_bytes(raw)

    def log(event: str, **fields: object) -> None:
        entry = {"time": datetime.now(UTC).isoformat(), "event": event, **fields}
        with (run / "events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(_json(entry) + "\n")

    log("started", name=config.name)
    try:
        _write(run / "metadata.json", _metadata(dataset, retriever, evaluator))
        retriever.index(dataset.documents, seed=config.seed)
        log("indexed", documents=len(dataset.documents))
        doc_ids = {doc.doc_id for doc in dataset.documents}
        rankings: Rankings = {}
        for query in dataset.queries:
            hits = tuple(retriever.search(query, top_k=config.top_k))
            ids = {hit.doc_id for hit in hits}
            if len(hits) > config.top_k or len(ids) != len(hits) or not ids <= doc_ids:
                raise ValueError(f"Invalid ranking for {query.query_id}")
            rankings[query.query_id] = hits
        _write(
            run / "rankings.json",
            {key: [asdict(hit) for hit in hits] for key, hits in rankings.items()},
        )
        log("retrieved", queries=len(rankings))
        metrics = evaluator.evaluate(rankings, dataset.qrels)
        _write(run / "metrics.json", metrics)
        log("completed")
    except Exception as error:
        log("failed", error=type(error).__name__)
        error.add_note(f"Run artifacts: {run}")
        raise
    return run
