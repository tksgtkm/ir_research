"""Check the P01 collaboration files from the repository root."""

import json
import re
import subprocess
import tomllib
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROLES = {"architect", "developer", "experimenter", "researcher", "reviewer", "tester"}


def check_codex() -> None:
    settings = tomllib.loads(Path(".codex/config.toml").read_text(encoding="utf-8"))
    if settings != {
        "agents": {
            "enabled": True,
            "max_concurrent_threads_per_session": 3,
            "max_depth": 1,
        }
    }:
        raise SystemExit("Review project settings against ADR-0001")
    files = list(Path(".codex/agents").glob("*.toml"))
    if {path.stem for path in files} != ROLES:
        raise SystemExit("Unexpected set of P01 role files")

    # Keep the prompt local. It can include user-specific context.
    prompt = json.loads(subprocess.check_output(["codex", "debug", "prompt-input"]))
    rendered = json.dumps(prompt, ensure_ascii=False)
    for path in files:
        role = tomllib.loads(path.read_text(encoding="utf-8"))
        if set(role) != {"name", "description", "developer_instructions"} or not all(
            isinstance(value, str) and value.strip() for value in role.values()
        ):
            raise SystemExit(f"Invalid role fields in {path}")
        if (
            role["name"] != path.stem
            or "再委任禁止" not in role["developer_instructions"]
        ):
            raise SystemExit(f"Check role name and delegation rules in {path}")
        if role["description"] not in rendered:
            raise SystemExit(f"Role description missing from CLI prompt: {path}")
    print(f"OK: project settings and {len(files)} role descriptions")


def check_links() -> None:
    pages = [Path("README.md"), Path("AGENTS.md")]
    for root in ("collaboration", "docs"):
        pages.extend(Path(root).rglob("*.md"))
    broken = []
    for page in pages:
        for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            url = urlsplit(target)
            if url.scheme or not url.path:
                continue
            if not (page.parent / unquote(url.path)).exists():
                broken.append(f"{page} -> {target}")
    if broken:
        raise SystemExit("\n".join(broken))
    print(f"OK: local inline links in {len(pages)} Markdown files")


if __name__ == "__main__":
    check_codex()
    check_links()
