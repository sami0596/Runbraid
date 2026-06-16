from runbraid.policy import evaluate_command_policy, normalize_executable


def test_normalizes_common_executable_shapes() -> None:
    assert normalize_executable("python") == "python"
    assert normalize_executable("python.exe") == "python"
    assert normalize_executable("/usr/bin/python") == "python"
    assert normalize_executable(r"C:\Tools\Python\python.exe") == "python"


def test_allowed_command_passes_policy() -> None:
    result = evaluate_command_policy(["python", "agent.py"], allowed=["python"], denied=[])

    assert result.allowed is True
    assert result.executable == "python"
    assert result.reason == "allowed by policy"


def test_denied_command_is_blocked() -> None:
    result = evaluate_command_policy(["git", "status"], allowed=[], denied=["git"])

    assert result.allowed is False
    assert result.reason == "command 'git' is denied by policy"


def test_deny_wins_over_allow() -> None:
    result = evaluate_command_policy(["git", "status"], allowed=["git"], denied=["git"])

    assert result.allowed is False
    assert result.reason == "command 'git' is denied by policy"


def test_missing_allowlist_entry_is_blocked() -> None:
    result = evaluate_command_policy(
        "powershell -Command Write-Host nope",
        allowed=["python"],
        denied=[],
    )

    assert result.allowed is False
    assert result.reason == "command 'powershell' is not in allowed policy"


def test_missing_policy_warns_but_allows() -> None:
    result = evaluate_command_policy(["python", "agent.py"], allowed=[], denied=[])

    assert result.allowed is True
    assert result.warning == "no allow/deny policy configured"
