import unittest
from pathlib import Path

from addons.integration_testing.runner.case.result import CaseResult, ResultStatus
from addons.integration_testing.runner.suite.result import SuiteResult


class TestSuiteResult(unittest.TestCase):
	def test_passed_suite(self) -> None:
		result = SuiteResult.from_results(
			[
				CaseResult(Path("tests/first.integration_test.gd"), ResultStatus.PASSED, 1.0),
				CaseResult(Path("tests/second.integration_test.gd"), ResultStatus.PASSED, 2.0),
			],
			duration_seconds=3.5,
		)

		self.assertTrue(result.passed)
		self.assertEqual(result.total_count, 2)
		self.assertEqual(result.count(ResultStatus.PASSED), 2)

	def test_failed_or_timed_out_case_fails_suite(self) -> None:
		result = SuiteResult.from_results(
			[
				CaseResult(Path("tests/passed.integration_test.gd"), ResultStatus.PASSED, 1.0),
				CaseResult(Path("tests/failed.integration_test.gd"), ResultStatus.FAILED, 2.0),
				CaseResult(Path("tests/timed_out.integration_test.gd"), ResultStatus.TIMED_OUT, 3.0),
			],
			duration_seconds=6.5,
		)

		self.assertFalse(result.passed)
		self.assertEqual(result.count(ResultStatus.PASSED), 1)
		self.assertEqual(result.count(ResultStatus.FAILED), 1)
		self.assertEqual(result.count(ResultStatus.TIMED_OUT), 1)

	def test_converts_result_iterable_to_tuple(self) -> None:
		case_result = CaseResult(
			Path("tests/example.integration_test.gd"),
			ResultStatus.PASSED,
			1.0,
		)

		result = SuiteResult.from_results(iter([case_result]), duration_seconds=1.5)

		self.assertEqual(result.case_results, (case_result,))

	def test_empty_suite_passes(self) -> None:
		result = SuiteResult.from_results([], duration_seconds=0.25)

		self.assertTrue(result.passed)
		self.assertEqual(result.total_count, 0)

	def test_string_summary(self) -> None:
		result = SuiteResult.from_results(
			[
				CaseResult(Path("tests/passed.integration_test.gd"), ResultStatus.PASSED, 1.0),
				CaseResult(Path("tests/failed.integration_test.gd"), ResultStatus.FAILED, 2.0),
			],
			duration_seconds=3.25,
		)

		self.assertEqual(result.__str__(), "2 tests: 1 passed, 1 failed, 0 timed out (3.250s)")

	def test_converts_to_dictionary(self) -> None:
		result = SuiteResult.from_results(
			[
				CaseResult(Path("tests/passed.integration_test.gd"), ResultStatus.PASSED, 1.0),
				CaseResult(
					Path("tests/failed.integration_test.gd"),
					ResultStatus.FAILED,
					2.0,
					failure_reason="Godot reported an error.",
					exit_code=1,
				),
			],
			duration_seconds=3.25,
		)

		self.assertEqual(
			result.to_dictionary(),
			{
				"passed": False,
				"duration_seconds": 3.25,
				"summary": {
					"total": 2,
					"passed": 1,
					"failed": 1,
					"timed_out": 0,
				},
				"cases": [
					{
						"test_script_path": "tests/passed.integration_test.gd",
						"status": "passed",
						"duration_seconds": 1.0,
						"failure_reason": None,
						"exit_code": None,
					},
					{
						"test_script_path": "tests/failed.integration_test.gd",
						"status": "failed",
						"duration_seconds": 2.0,
						"failure_reason": "Godot reported an error.",
						"exit_code": 1,
					},
				],
			},
		)


if __name__ == "__main__":
	unittest.main()
