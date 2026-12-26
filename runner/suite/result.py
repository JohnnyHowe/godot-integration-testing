from dataclasses import dataclass
from typing import Iterable

from ..case.result import CaseResult, ResultStatus


@dataclass(frozen=True, slots=True)
class SuiteResult:
	case_results: tuple[CaseResult, ...]
	duration_seconds: float

	@classmethod
	def from_results(
		cls,
		case_results: Iterable[CaseResult],
		duration_seconds: float,
	) -> "SuiteResult":
		return cls(tuple(case_results), duration_seconds)

	@property
	def passed(self) -> bool:
		return all(result.passed for result in self.case_results)

	@property
	def total_count(self) -> int:
		return len(self.case_results)

	def count(self, status: ResultStatus) -> int:
		return sum(result.status is status for result in self.case_results)

	def to_dictionary(self) -> dict[str, object]:
		return {
			"passed": self.passed,
			"duration_seconds": self.duration_seconds,
			"summary": {
				"total": self.total_count,
				"passed": self.count(ResultStatus.PASSED),
				"failed": self.count(ResultStatus.FAILED),
				"timed_out": self.count(ResultStatus.TIMED_OUT),
			},
			"cases": [result.to_dictionary() for result in self.case_results],
		}

	def __str__(self) -> str:
		return (
			f"{self.total_count} tests: "
			f"{self.count(ResultStatus.PASSED)} passed, "
			f"{self.count(ResultStatus.FAILED)} failed, "
			f"{self.count(ResultStatus.TIMED_OUT)} timed out "
			f"({self.duration_seconds:.3f}s)"
		)
