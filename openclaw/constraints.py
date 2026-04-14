"""Constraint engine for enforcing safety rules."""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from enum import Enum


class ConstraintLevel(Enum):
    HARD = "hard"  # Cannot be overridden, blocks execution
    SOFT = "soft"  # Warning only, logs but continues


@dataclass
class ConstraintResult:
    """Result of constraint validation."""

    passed: bool
    constraint_name: str
    level: ConstraintLevel
    message: str = ""
    value: Any = None


@dataclass
class Constraint:
    """A single constraint rule."""

    name: str
    check: Callable[[Any], bool]
    level: ConstraintLevel = ConstraintLevel.HARD
    message: str = ""

    def validate(self, value: Any) -> ConstraintResult:
        """Validate a value against this constraint."""
        try:
            passed = self.check(value)
            return ConstraintResult(
                passed=passed,
                constraint_name=self.name,
                level=self.level,
                message="" if passed else (self.message or f"Constraint '{self.name}' failed"),
                value=value,
            )
        except Exception as e:
            return ConstraintResult(
                passed=False,
                constraint_name=self.name,
                level=self.level,
                message=f"Constraint error: {e}",
                value=value,
            )


class ConstraintEngine:
    """Engine for managing and validating constraints."""

    def __init__(self):
        self._constraints: list[Constraint] = []

    def add_hard_constraint(
        self,
        name: str,
        check: Callable[[Any], bool],
        message: str = "",
    ) -> None:
        """Add a hard constraint that blocks execution."""
        self._constraints.append(
            Constraint(
                name=name,
                check=check,
                level=ConstraintLevel.HARD,
                message=message,
            )
        )

    def add_soft_constraint(
        self,
        name: str,
        check: Callable[[Any], bool],
        warning: str = "",
    ) -> None:
        """Add a soft constraint that only warns."""
        self._constraints.append(
            Constraint(
                name=name,
                check=check,
                level=ConstraintLevel.SOFT,
                message=warning,
            )
        )

    def validate(self, value: Any) -> tuple[bool, list[ConstraintResult]]:
        """
        Validate a value against all constraints.

        Returns:
            Tuple of (can_proceed, list of results)
        """
        results = []
        can_proceed = True

        for constraint in self._constraints:
            result = constraint.validate(value)
            results.append(result)

            if not result.passed and result.level == ConstraintLevel.HARD:
                can_proceed = False

        return can_proceed, results

    def validate_action(
        self,
        action_type: str,
        target: str,
        context: Optional[dict] = None,
    ) -> tuple[bool, list[ConstraintResult]]:
        """Validate an action with context."""
        action_data = {
            "type": action_type,
            "target": target,
            "context": context or {},
        }
        return self.validate(action_data)

    @property
    def hard_constraints(self) -> list[Constraint]:
        return [c for c in self._constraints if c.level == ConstraintLevel.HARD]

    @property
    def soft_constraints(self) -> list[Constraint]:
        return [c for c in self._constraints if c.level == ConstraintLevel.SOFT]


# Common pre-built constraints
def max_size_constraint(max_bytes: int) -> Constraint:
    """Constraint that limits data size."""
    return Constraint(
        name=f"max_size_{max_bytes}",
        check=lambda x: len(str(x).encode()) <= max_bytes,
        level=ConstraintLevel.HARD,
        message=f"Data exceeds maximum size of {max_bytes} bytes",
    )


def allowed_types_constraint(types: list[str]) -> Constraint:
    """Constraint that limits to specific types."""
    return Constraint(
        name="allowed_types",
        check=lambda x: any(str(x).endswith(t) for t in types),
        level=ConstraintLevel.HARD,
        message=f"Type not in allowed list: {types}",
    )


def no_production_writes() -> Constraint:
    """Constraint that blocks writes to production."""
    return Constraint(
        name="no_production_writes",
        check=lambda action: not (
            action.get("type") in ["write", "delete", "update"]
            and action.get("context", {}).get("env") == "production"
        ),
        level=ConstraintLevel.HARD,
        message="Production writes are not allowed",
    )
