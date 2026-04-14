"""Workflow orchestration for multi-agent pipelines."""

import asyncio
from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from enum import Enum

from .agent import Agent, TaskResult


class StageStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class Stage:
    """A single stage in a workflow pipeline."""

    name: str
    agent: Agent
    approval_required: bool = False
    condition: Optional[Callable[[Any], bool]] = None
    on_failure: str = "stop"  # stop, skip, retry
    max_retries: int = 3
    status: StageStatus = StageStatus.PENDING
    result: Optional[TaskResult] = None


@dataclass
class Pipeline:
    """A sequence of stages to execute."""

    stages: list[Stage] = field(default_factory=list)
    current_index: int = 0

    def add(self, stage: Stage):
        self.stages.append(stage)

    def current(self) -> Optional[Stage]:
        if self.current_index < len(self.stages):
            return self.stages[self.current_index]
        return None

    def advance(self):
        self.current_index += 1

    def is_complete(self) -> bool:
        return self.current_index >= len(self.stages)


class Workflow:
    """Orchestrates multi-agent workflows with approval gates."""

    def __init__(self, name: str):
        self.name = name
        self.pipeline = Pipeline()
        self.results: list[TaskResult] = []
        self._approval_callback: Optional[Callable[[Stage, Any], bool]] = None

    def add_stage(
        self,
        name: str,
        agent: Agent,
        approval_required: bool = False,
        condition: Optional[Callable[[Any], bool]] = None,
    ):
        """Add a stage to the workflow."""
        stage = Stage(
            name=name,
            agent=agent,
            approval_required=approval_required,
            condition=condition,
        )
        self.pipeline.add(stage)

    def set_approval_callback(self, callback: Callable[[Stage, Any], bool]):
        """Set callback for approval gates."""
        self._approval_callback = callback

    async def run(
        self,
        input_data: Any,
        approval_gates: Optional[list[str]] = None,
    ) -> list[TaskResult]:
        """Execute the workflow pipeline."""
        approval_gates = approval_gates or []
        current_data = input_data

        while not self.pipeline.is_complete():
            stage = self.pipeline.current()
            if stage is None:
                break

            # Check condition
            if stage.condition and not stage.condition(current_data):
                stage.status = StageStatus.SKIPPED
                self.pipeline.advance()
                continue

            # Check approval requirement
            if stage.name in approval_gates or stage.approval_required:
                stage.status = StageStatus.AWAITING_APPROVAL
                if self._approval_callback:
                    approved = self._approval_callback(stage, current_data)
                    if not approved:
                        stage.status = StageStatus.SKIPPED
                        self.pipeline.advance()
                        continue
                else:
                    # Default: require manual approval
                    print(f"[APPROVAL REQUIRED] Stage: {stage.name}")
                    print(f"Data preview: {str(current_data)[:200]}...")
                    response = input("Approve? (y/n): ")
                    if response.lower() != "y":
                        stage.status = StageStatus.SKIPPED
                        self.pipeline.advance()
                        continue

            # Validate constraints
            valid, errors = stage.agent.validate_constraints(current_data)
            if not valid:
                hard_errors = [e for e in errors if "[HARD]" in e]
                if hard_errors:
                    stage.status = StageStatus.FAILED
                    result = TaskResult(
                        success=False,
                        error="; ".join(hard_errors),
                        agent_name=stage.agent.name,
                    )
                    stage.result = result
                    self.results.append(result)

                    if stage.on_failure == "stop":
                        break
                    elif stage.on_failure == "skip":
                        self.pipeline.advance()
                        continue

            # Execute stage
            stage.status = StageStatus.RUNNING
            try:
                import time
                start = time.time()
                output = await stage.agent.process(current_data)
                duration = int((time.time() - start) * 1000)

                result = TaskResult(
                    success=True,
                    data=output,
                    agent_name=stage.agent.name,
                    duration_ms=duration,
                )
                stage.status = StageStatus.COMPLETED
                current_data = output

            except Exception as e:
                result = TaskResult(
                    success=False,
                    error=str(e),
                    agent_name=stage.agent.name,
                )
                stage.status = StageStatus.FAILED

                if stage.on_failure == "stop":
                    stage.result = result
                    self.results.append(result)
                    break

            stage.result = result
            self.results.append(result)
            self.pipeline.advance()

        return self.results

    def status(self) -> dict:
        """Get current workflow status."""
        return {
            "name": self.name,
            "stages": [
                {
                    "name": s.name,
                    "status": s.status.value,
                    "agent": s.agent.name,
                }
                for s in self.pipeline.stages
            ],
            "current_index": self.pipeline.current_index,
            "is_complete": self.pipeline.is_complete(),
        }
