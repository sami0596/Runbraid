from io import StringIO

from runbraid.providers.base import AgentProvider, ProviderRequest, ProviderResult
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
