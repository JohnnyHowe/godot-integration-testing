import json

from ..suite.result import SuiteResult


class JsonReporter:
	@staticmethod
	def create_report(result: SuiteResult, indent: int | None = 2) -> str:
		return json.dumps(result.to_dictionary(), indent=indent)
