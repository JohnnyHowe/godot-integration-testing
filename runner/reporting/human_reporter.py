from ..case.result import CaseResult
from ..suite.result import SuiteResult


class HumanReporter:
	@staticmethod
	def create_case_report(result: CaseResult) -> str:
		lines = [
			f"{result.status.value.upper():<9} "
			f"{result.test_script_path} "
			f"({result.duration_seconds:.3f}s)"
		]

		if result.failure_reason is not None:
			lines.append(f"          {result.failure_reason}")

		return "\n".join(lines)

	@staticmethod
	def create_summary(result: SuiteResult) -> str:
		return str(result)

	@staticmethod
	def create_report(result: SuiteResult) -> str:
		sections = [
			HumanReporter.create_case_report(case_result)
			for case_result in result.case_results
		]
		sections.append(HumanReporter.create_summary(result))
		return "\n".join(sections)
