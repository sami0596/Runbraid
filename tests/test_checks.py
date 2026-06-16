import sys
from pathlib import Path

from runbraid.checks import run_checks
from runbraid.models import CheckDefinition


def test_runs_passing_check(tmp_path: Path) -> None:
    results = run_checks(
        [CheckDefinition(name="pass", command=f'{sys.executable} -c "print(123)"')],
        cwd=tmp_path,
    )

    assert results[0].passed is True
    assert results[0].exit_code == 0
    assert "123" in results[0].stdout


def test_captures_failing_check(tmp_path: Path) -> None:
    results = run_checks(
        [
            CheckDefinition(
                name="fail",
                command=f'{sys.executable} -c "import sys; print(456); sys.exit(7)"',
            )
        ],
        cwd=tmp_path,
    )

    assert results[0].passed is False
    assert results[0].exit_code == 7
    assert "456" in results[0].stdout


def test_skips_check_when_confirmation_is_declined(tmp_path: Path) -> None:
    marker = tmp_path / "ran.txt"

    results = run_checks(
        [
            CheckDefinition(
                name="dangerous",
                command=f'{sys.executable} -c "from pathlib import Path; Path(r\'{marker}\').write_text(\'ran\')"',
            )
        ],
        cwd=tmp_path,
        confirm=True,
        confirm_func=lambda check: False,
    )

    assert results[0].passed is False
    assert results[0].skipped is True
    assert "skipped by user" in results[0].stderr
    assert not marker.exists()


def test_allows_check_command_by_policy(tmp_path: Path) -> None:
    results = run_checks(
        [CheckDefinition(name="pass", command=f'{sys.executable} -c "print(123)"')],
        cwd=tmp_path,
        allowed_commands=[Path(sys.executable).name],
    )

    assert results[0].passed is True
    assert results[0].policy_allowed is True
    assert results[0].policy_reason == "allowed by policy"


def test_blocks_denied_check_command(tmp_path: Path) -> None:
    marker = tmp_path / "ran.txt"
    results = run_checks(
        [
            CheckDefinition(
                name="blocked",
                command=f'{sys.executable} -c "from pathlib import Path; Path(r\'{marker}\').write_text(\'ran\')"',
            )
        ],
        cwd=tmp_path,
        allowed_commands=[Path(sys.executable).name],
        denied_commands=[Path(sys.executable).name],
    )

    assert results[0].passed is False
    assert results[0].policy_allowed is False
    assert "denied by policy" in results[0].policy_reason
    assert "blocked by policy" in results[0].stderr
    assert not marker.exists()
