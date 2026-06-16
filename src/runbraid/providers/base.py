from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ProviderRequest:
    loop_name: str
    iteration: int
    step_name: str
    prompt: str
    failures: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ProviderResult:
    status: str
    message: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class AgentProvider(ABC):
    @abstractmethod
    def next_action(self, request: ProviderRequest) -> ProviderResult:
        raise NotImplementedError
