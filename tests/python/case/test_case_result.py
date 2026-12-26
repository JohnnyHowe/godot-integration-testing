import unittest
from pathlib import Path

from addons.integration_testing.runner.case.result import CaseResult, ResultStatus


class TestCaseResult(unittest.TestCase):
	def test_passed_is_true_for_passed_result(self) -> None:
		result = CaseResult(
			test_script_path=Path("tests/example.integration_test.gd"),
			status=ResultStatus.PASSED,
			duration_seconds=1.5,
		)

		self.assertTrue(result.passed)
		self.assertIsNone(result.failure_reason)
		self.assertIsNone(result.exit_code)

	def test_passed_is_false_for_failed_result(self) -> None:
		result = CaseResult(
			test_script_path=Path("tests/example.integration_test.gd"),
			status=ResultStatus.FAILED,
			duration_seconds=1.5,
			failure_reason="Godot reported an error.",
			exit_code=1,
		)

		self.assertFalse(result.passed)

	def test_passed_is_false_for_timed_out_result(self) -> None:
		result = CaseResult(
			test_script_path=Path("tests/example.integration_test.gd"),
			status=ResultStatus.TIMED_OUT,
			duration_seconds=30.0,
			failure_reason="Test timed out.",
		)

		self.assertFalse(result.passed)

	def test_converts_to_dictionary(self) -> None:
		result = CaseResult(
			test_script_path=Path("tests/example.integration_test.gd"),
			status=ResultStatus.FAILED,
			duration_seconds=1.5,
			failure_reason="Godot reported an error.",
			exit_code=1,
		)

		self.assertEqual(
			result.to_dictionary(),
			{
				"test_script_path": "tests/example.integration_test.gd",
				"status": "failed",
				"duration_seconds": 1.5,
				"failure_reason": "Godot reported an error.",
				"exit_code": 1,
			},
		)

if __name__ == "__main__":
	unittest.main()
