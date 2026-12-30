"""Read-only probes for the local Compose stack."""

import json
import os
import sys
from urllib.request import urlopen

import psycopg


def check_opensearch() -> str:
    port = int(os.getenv("OPENSEARCH_PORT", "9200"))
    base = f"http://127.0.0.1:{port}"
    with urlopen(base, timeout=5) as response:
        version = json.load(response)["version"]["number"]
    with urlopen(f"{base}/_cluster/health", timeout=5) as response:
        status = json.load(response)["status"]
    if status not in {"green", "yellow"}:
        raise RuntimeError(f"cluster status: {status}")
    return f"{version} ({status})"


def check_postgres() -> str:
    with psycopg.connect(
        host="127.0.0.1",
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname="ir_research",
        user="ir",
        password=os.getenv("POSTGRES_PASSWORD") or "ir_local",
        connect_timeout=5,
        options="-c statement_timeout=5000",
    ) as conn:
        row = conn.execute(
            "SELECT current_setting('server_version'), extversion "
            "FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()
        if row is None:
            raise RuntimeError("pgvector extension is missing")
        conn.execute("SELECT '[1,2]'::vector").fetchone()
        return f"{row[0]}, pgvector {row[1]}"


def main() -> int:
    exit_code = 0
    for name, probe in (
        ("OpenSearch", check_opensearch),
        ("PostgreSQL", check_postgres),
    ):
        try:
            print(f"OK {name}: {probe()}")
        except (OSError, psycopg.Error, RuntimeError, ValueError, KeyError) as error:
            print(f"FAIL {name}: {error}", file=sys.stderr)
            exit_code = 1
    return exit_code
