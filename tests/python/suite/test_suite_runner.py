import unittest
from pathlib import Path
from unittest.mock import patch

from addons.integration_testing.runner.case.result import CaseResult, ResultStatus
from addons.integration_testing.runner.suite.runner import SuiteRunner


class TestSuiteRunner(unittest.TestCase):
	def test_rejects_less_than_one_concurrent_case(self) -> None:
		with self.assertRaisesRegex(ValueError, "must be at least 1"):
			SuiteRunner(Path("."), [], max_concurrent_cases=0)

	def test_rejects_non_positive_process_timeout(self) -> None:
		with self.assertRaisesRegex(ValueError, "must be greater than zero"):
			SuiteRunner(Path("."), [], process_timeout_seconds=0)

	def test_rejects_non_positive_fixed_fps(self) -> None:
		with self.assertRaisesRegex(ValueError, "must be at least 1"):
			SuiteRunner(Path("."), [], fixed_fps=0)

	def test_runs_cases_and_compiles_results(self) -> None:
		first_path = Path("tests/first.integration_test.gd")
		second_path = Path("tests/second.integration_test.gd")
		runner = SuiteRunner(Path("."), [first_path, second_path], max_concurrent_cases=1)
		results_by_path = {
			first_path: CaseResult(first_path, ResultStatus.PASSED, 1.0),
			second_path: CaseResult(second_path, ResultStatus.FAILED, 2.0),
		}

		with (
			patch.object(
				runner,
				"_run_case",
				side_effect=lambda test_script_path: results_by_path[test_script_path],
			) as run_case,
			patch(
				"addons.integration_testing.runner.suite.runner.monotonic",
				side_effect=[10.0, 13.5],
			),
		):
			result = runner.run()

		self.assertEqual(
			[call.args[0] for call in run_case.call_args_list],
			[first_path, second_path],
		)
		self.assertEqual(
			result.case_results,
			(results_by_path[first_path], results_by_path[second_path]),
		)
		self.assertEqual(result.duration_seconds, 3.5)
		self.assertFalse(result.passed)

	def test_run_case_delegates_to_case_runner(self) -> None:
		project_path = Path("project")
		test_script_path = Path("tests/example.integration_test.gd")
		expected_result = CaseResult(test_script_path, ResultStatus.PASSED, 1.0)
		runner = SuiteRunner(
			project_path,
			[test_script_path],
			godot_executable_path="custom-godot",
			headless=False,
			process_timeout_seconds=45,
		)

		with patch("addons.integration_testing.runner.suite.runner.CaseRunner") as case_runner:
			case_runner.return_value.run.return_value = expected_result

			result = runner._run_case(test_script_path)

		case_runner.assert_called_once_with(
			godot_project_path=project_path,
			relative_test_script_path=test_script_path,
			godot_executable_path="custom-godot",
			headless=False,
			process_timeout_seconds=45,
			fixed_fps=30,
		)
		self.assertIs(result, expected_result)


if __name__ == "__main__":
	unittest.main()
