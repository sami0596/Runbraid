from __future__ import annotations

import sys
from collections.abc import Callable
from typing import TextIO

from runbraid.providers.base import AgentProvider, ProviderRequest, ProviderResult


class ManualProvider(AgentProvider):
    def __init__(
        self,
        output: TextIO | None = None,
        input_func: Callable[[str], str] = input,
    ) -> None:
        self.output = output or sys.stdout
        self.input_func = input_func

    def next_action(self, request: ProviderRequest) -> ProviderResult:
        self._print_request(request)
        self.input_func("Press Enter after you have acted on this prompt...")
        return ProviderResult(status="continued", message="manual step completed")

    def _print_request(self, request: ProviderRequest) -> None:
        print("", file=self.output)
        print("=" * 72, file=self.output)
        print(f"Runbraid manual provider: {request.loop_name}", file=self.output)
        print(f"Iteration {request.iteration} / step: {request.step_name}", file=self.output)
        print("-" * 72, file=self.output)
        print(request.prompt, file=self.output)
        if request.failures:
            print("-" * 72, file=self.output)
            print("Previous check failures:", file=self.output)
            for failure in request.failures:
                print(f"- {failure}", file=self.output)
        print("=" * 72, file=self.output)
