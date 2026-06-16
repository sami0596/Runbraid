from __future__ import annotations

from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11
    import tomli as tomllib

from runbraid import __version__
from runbraid.loader import load_loop
from runbraid.schema import loop_schema


def test_version_metadata_is_consistent() -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))

    assert __version__ == "0.4.1"
    assert pyproject["project"]["version"] == __version__
    assert loop_schema()["version"] == __version__


def test_all_example_loops_load() -> None:
    examples = sorted(Path("examples/loops").glob("*.yaml"))

    assert examples
    for example in examples:
        loop = load_loop(example)
        assert loop.name
        assert loop.steps


def test_readme_mentions_safe_first_run_and_command_safety() -> None:
    readme = Path("README.md").read_text(encoding="utf-8").lower()

    assert "safe first run" in readme
    assert "safe-command-provider.yaml --dry-run" in readme
    assert "command safety" in readme


def test_gitignore_excludes_runbraid_artifacts() -> None:
    gitignore = Path(".gitignore").read_text(encoding="utf-8")

    assert ".runbraid/" in gitignore
    assert "__pycache__/" in gitignore
    assert ".pytest_cache/" in gitignore
