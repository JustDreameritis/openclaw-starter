"""Base agent class for OpenClaw agents."""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

import anthropic
from pydantic import BaseModel


@dataclass
class AgentConfig:
    """Configuration for an agent."""

    name: str
    model: str = "claude-sonnet-4-20250514"
    max_tokens: int = 4096
    temperature: float = 0.7
    system_prompt: Optional[str] = None


class Constraint:
    """A constraint that limits agent behavior."""

    def __init__(
        self,
        name: str,
        check: Callable[[Any], bool] | Any,
        message: str = "",
        hard: bool = True,
    ):
        self.name = name
        self.check = check if callable(check) else lambda x: x == check
        self.message = message
        self.hard = hard

    def validate(self, value: Any) -> tuple[bool, str]:
        """Validate a value against this constraint."""
        try:
            result = self.check(value)
            if not result:
                return False, self.message or f"Constraint '{self.name}' failed"
            return True, ""
        except Exception as e:
            return False, f"Constraint '{self.name}' error: {e}"


class Agent(ABC):
    """Base class for all OpenClaw agents."""

    name: str = "base_agent"
    constraints: list[Constraint] = []

    def __init__(self, config: Optional[AgentConfig] = None):
        self.config = config or AgentConfig(name=self.name)
        self.client = anthropic.Anthropic(
            api_key=os.getenv("ANTHROPIC_API_KEY")
        )
        self._history: list[dict] = []

    def validate_constraints(self, data: Any) -> tuple[bool, list[str]]:
        """Check all constraints against input data."""
        errors = []
        for constraint in self.constraints:
            valid, message = constraint.validate(data)
            if not valid:
                if constraint.hard:
                    errors.append(f"[HARD] {message}")
                else:
                    errors.append(f"[SOFT] {message}")
        return len([e for e in errors if "[HARD]" in e]) == 0, errors

    async def think(self, prompt: str) -> str:
        """Send a prompt to Claude and get a response."""
        messages = self._history + [{"role": "user", "content": prompt}]

        response = self.client.messages.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            system=self.config.system_prompt or f"You are {self.name}, an AI agent.",
            messages=messages,
        )

        assistant_message = response.content[0].text
        self._history.append({"role": "user", "content": prompt})
        self._history.append({"role": "assistant", "content": assistant_message})

        return assistant_message

    @abstractmethod
    async def process(self, input_data: Any) -> Any:
        """Process input data. Must be implemented by subclasses."""
        pass

    def reset(self):
        """Clear conversation history."""
        self._history = []


class TaskResult(BaseModel):
    """Result of an agent task."""

    success: bool
    data: Any = None
    error: Optional[str] = None
    agent_name: str = ""
    duration_ms: int = 0
