from io import StringIO
import sys
from pathlib import Path

from runbraid.providers.base import AgentProvider, ProviderRequest, ProviderResult
from runbraid.providers.command import CommandProvider
from runbraid.providers.manual import ManualProvider


def test_manual_provider_prints_prompt_and_continues() -> None:
    output = StringIO()
    provider = ManualProvider(output=output, input_func=lambda _: "")

    result = provider.next_action(
        ProviderRequest(
            loop_name="feature-loop",
            iteration=1,
            step_name="plan",
            prompt="Plan the next change.",
            failures=[],
        )
    )

    assert isinstance(provider, AgentProvider)
    assert isinstance(result, ProviderResult)
    assert result.status == "continued"
    assert "Plan the next change." in output.getvalue()
    assert "feature-loop" in output.getvalue()


def request(prompt: str = "hello from runbraid") -> ProviderRequest:
    return ProviderRequest(
        loop_name="command-loop",
        iteration=1,
        step_name="agent",
        prompt=prompt,
        failures=[],
    )


def test_command_provider_sends_prompt_to_stdin_and_captures_success(tmp_path: Path) -> None:
    script = tmp_path / "agent.py"
    script.write_text(
        "import sys\n"
        "prompt = sys.stdin.read()\n"
        "print('received:' + prompt[:5])\n",
        encoding="utf-8",
    )
    provider = CommandProvider(command=[sys.executable, str(script)], cwd=tmp_path)

    result = provider.next_action(request("abcde prompt"))

    assert result.status == "succeeded"
    assert result.metadata["exit_code"] == 0
    assert result.metadata["stdout"] == "received:abcde\n"
    assert result.metadata["stderr"] == ""
    assert result.metadata["command"] == [sys.executable, str(script)]
    assert result.metadata["duration_seconds"] >= 0
    assert result.metadata["started_at"]
    assert result.metadata["ended_at"]


def test_command_provider_captures_non_zero_exit(tmp_path: Path) -> None:
    script = tmp_path / "agent.py"
    script.write_text(
        "import sys\n"
        "print('bad stdout')\n"
        "print('bad stderr', file=sys.stderr)\n"
        "sys.exit(7)\n",
        encoding="utf-8",
    )
    provider = CommandProvider(command=[sys.executable, str(script)], cwd=tmp_path)

    result = provider.next_action(request())

    assert result.status == "failed"
    assert result.metadata["exit_code"] == 7
    assert "bad stdout" in result.metadata["stdout"]
    assert "bad stderr" in result.metadata["stderr"]


def test_command_provider_timeout_is_reported(tmp_path: Path) -> None:
    script = tmp_path / "agent.py"
    script.write_text("import time\ntime.sleep(2)\n", encoding="utf-8")
    provider = CommandProvider(
        command=[sys.executable, str(script)],
        timeout_seconds=1,
        cwd=tmp_path,
    )

    result = provider.next_action(request())

    assert result.status == "failed"
    assert result.metadata["timed_out"] is True
    assert result.metadata["exit_code"] == 124


def test_command_provider_blocks_denied_command() -> None:
    provider = CommandProvider(
        command=["git", "status"],
        allowed_commands=["git"],
        denied_commands=["git"],
    )

    result = provider.next_action(request())

    assert result.status == "failed"
    assert result.metadata["policy_allowed"] is False
    assert result.metadata["policy_reason"] == "command 'git' is denied by policy"
    assert result.metadata["exit_code"] == 126
