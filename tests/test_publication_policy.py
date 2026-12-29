from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parents[1]
PUBLIC_DIRECTORIES = (".github", "examples", "src", "tests")
PUBLIC_SUFFIXES = {".json", ".md", ".py", ".toml", ".yaml", ".yml"}


def public_text_files() -> list[Path]:
    files = [path for path in ROOT.iterdir() if path.is_file()]
    for directory in PUBLIC_DIRECTORIES:
        files.extend(
            path
            for path in (ROOT / directory).rglob("*")
            if path.is_file()
            and path.suffix in PUBLIC_SUFFIXES
            and not any(part.endswith(".egg-info") for part in path.parts)
            and "__pycache__" not in path.parts
        )
    return files


def test_default_install_has_no_ai_or_imap_dependency() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]

    assert project["dependencies"] == []
    assert project["requires-python"] == ">=3.11,<3.14"
    extras = project["optional-dependencies"]
    assert list(extras) == ["imap", "ai-anthropic", "dev"]
    assert all(
        "anthropic" not in dependency.casefold() for dependency in extras["imap"]
    )
    assert all(
        "imapclient" not in dependency.casefold()
        for dependency in extras["ai-anthropic"]
    )


def test_examples_are_synthetic_and_use_reserved_domains() -> None:
    messages = json.loads(
        (ROOT / "examples/messages.example.json").read_text(encoding="utf-8")
    )

    assert messages
    assert all(
        message["sender"].endswith(("@example.com", "@example.net"))
        for message in messages
    )
    public_text = "\n".join(
        path.read_text(encoding="utf-8") for path in public_text_files()
    )
    assert (
        re.search(
            r"[a-z0-9._%+-]+@(?!example\.(?:com|net|org)\b)[a-z0-9.-]+\.[a-z]{2,}",
            public_text,
            re.IGNORECASE,
        )
        is None
    )


def test_ci_is_hosted_read_only_pinned_and_secret_free() -> None:
    workflow = (ROOT / ".github/workflows/test.yml").read_text(encoding="utf-8")

    assert "runs-on: ubuntu-latest" in workflow
    assert "self-hosted" not in workflow
    assert "contents: read" in workflow
    assert "3.11" in workflow and "3.12" in workflow and "3.13" in workflow
    assert "actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803" in workflow
    assert "actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1" in workflow
    assert "persist-credentials: false" in workflow
    assert "secrets." not in workflow
    assert "pip==26.2.1" in workflow
    assert "setuptools==84.1.0" in workflow
    action_references = re.findall(r"uses:\s+[^@\s]+@([^\s]+)", workflow)
    assert action_references
    assert all(
        re.fullmatch(r"[0-9a-f]{40}", revision) for revision in action_references
    )


def test_public_docs_state_the_safety_and_provenance_boundaries() -> None:
    required_files = [
        "README.md",
        "SECURITY.md",
        "CONTRIBUTING.md",
        "SUPPORT.md",
        "LICENSE",
    ]
    assert all((ROOT / name).is_file() for name in required_files)

    readme = (ROOT / "README.md").read_text(encoding="utf-8").casefold()
    for phrase in (
        "new public edition",
        "production source remains private",
        "credential-free demo",
        "does not mutate a mailbox",
        "--confirm",
        "--consent-provider",
        "transmitted fields",
        "threat model",
        "least privilege",
        "retention",
        "redaction",
        "ai-assisted",
    ):
        assert phrase in readme
