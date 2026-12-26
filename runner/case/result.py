from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class ResultStatus(Enum):
	PASSED = "passed"
	FAILED = "failed"
	TIMED_OUT = "timed_out"


@dataclass(frozen=True, slots=True)
class CaseResult:
	test_script_path: Path
	status: ResultStatus
	duration_seconds: float
	failure_reason: str | None = None
	exit_code: int | None = None

	@property
	def passed(self) -> bool:
		return self.status is ResultStatus.PASSED

	def to_dictionary(self) -> dict[str, str | float | int | None]:
		return {
			"test_script_path": str(self.test_script_path),
			"status": self.status.value,
			"duration_seconds": self.duration_seconds,
			"failure_reason": self.failure_reason,
			"exit_code": self.exit_code,
		}

	def __str__(self) -> str:
		summary = f"{self.test_script_path}: {self.status.value} ({self.duration_seconds:.3f}s)"

		if self.failure_reason is not None:
			summary += f": {self.failure_reason}"

		if self.exit_code is not None:
			summary += f" [exit code: {self.exit_code}]"

		return summary
