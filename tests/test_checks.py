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
