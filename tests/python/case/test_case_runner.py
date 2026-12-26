import unittest
from pathlib import Path
from unittest.mock import call, MagicMock, patch

from addons.integration_testing.runner.case import runner as case_runner_module
from addons.integration_testing.runner.case.result import ResultStatus
from addons.integration_testing.runner.case.runner import CaseRunner


class TestCaseRunner(unittest.TestCase):
	def setUp(self) -> None:
		self.test_script_path = Path("tests/example.integration_test.gd")
		self.runner = CaseRunner(Path("."), self.test_script_path)

	def test_successful_process_returns_passed_result(self) -> None:
		process = MagicMock()
		process.stdout = ["[Integration Test Status] Test Passed\n"]
		process.wait.return_value = 0
		process.poll.return_value = 0

		with (
			patch.object(self.runner, "_build_command", return_value=["godot"]),
			patch.object(case_runner_module.subprocess, "Popen", return_value=process),
			patch.object(case_runner_module, "monotonic", side_effect=[10.0, 10.5, 11.0, 11.5]),
		):
			result = self.runner.run()

		self.assertEqual(result.test_script_path, self.test_script_path)
		self.assertEqual(result.status, ResultStatus.PASSED)
		self.assertEqual(result.duration_seconds, 1.5)
		self.assertEqual(result.exit_code, 0)
		self.assertIsNone(result.failure_reason)

	def test_zero_exit_without_passed_message_returns_failed_result(self) -> None:
		process = MagicMock()
		process.stdout = []
		process.wait.return_value = 0
		process.poll.return_value = 0

		with (
			patch.object(self.runner, "_build_command", return_value=["godot"]),
			patch.object(case_runner_module.subprocess, "Popen", return_value=process),
			patch.object(case_runner_module, "monotonic", side_effect=[10.0, 11.0, 11.5]),
		):
			result = self.runner.run()

		self.assertEqual(result.status, ResultStatus.FAILED)
		self.assertEqual(result.failure_reason, "Godot exited without reporting that the test passed.")
		self.assertEqual(result.exit_code, 0)

	def test_prints_process_output_live_when_enabled(self) -> None:
		runner = CaseRunner(Path("."), self.test_script_path, print_live_output=True)
		process = MagicMock()
		process.stdout = ["Godot output\n", "[Integration Test Status] Test Passed\n"]
		process.wait.return_value = 0
		process.poll.return_value = 0

		with (
			patch.object(runner, "_build_command", return_value=["godot"]),
			patch.object(case_runner_module.subprocess, "Popen", return_value=process),
			patch.object(
				case_runner_module,
				"monotonic",
				side_effect=[10.0, 10.25, 10.5, 10.75, 11.0],
			),
			patch("builtins.print") as print_mock,
		):
			result = runner.run()

		self.assertEqual(result.status, ResultStatus.PASSED)
		self.assertEqual(
			print_mock.call_args_list,
			[
				call("Godot output", flush=True),
				call("[Integration Test Status] Test Passed", flush=True),
			],
		)

	def test_passed_message_takes_precedence_over_later_shutdown_error(self) -> None:
		process = MagicMock()
		process.stdout = (
			"[Integration Test Status] Test Passed\n"
			"ERROR: Error emitted while Godot shuts down\n",
		)[0].splitlines(keepends=True)
		process.wait.return_value = 1
		process.poll.return_value = 1

		with (
			patch.object(self.runner, "_build_command", return_value=["godot"]),
			patch.object(case_runner_module.subprocess, "Popen", return_value=process),
			patch.object(case_runner_module, "monotonic", side_effect=[10.0, 10.5, 11.0, 11.25, 11.5]),
		):
			result = self.runner.run()

		self.assertEqual(result.status, ResultStatus.PASSED)
		self.assertIsNone(result.failure_reason)
		self.assertEqual(result.exit_code, 1)

	def test_godot_error_returns_failed_result(self) -> None:
		process = MagicMock()
		process.stdout = ["ERROR: Something failed\n"]
		process.wait.return_value = 1
		process.poll.return_value = 1

		with (
			patch.object(self.runner, "_build_command", return_value=["godot"]),
			patch.object(case_runner_module.subprocess, "Popen", return_value=process),
			patch.object(case_runner_module, "monotonic", side_effect=[10.0, 10.5, 11.0, 12.0]),
		):
			result = self.runner.run()

		self.assertEqual(result.status, ResultStatus.FAILED)
		self.assertEqual(result.failure_reason, "ERROR: Something failed")
		self.assertEqual(result.exit_code, 1)

	def test_nonzero_exit_returns_failed_result(self) -> None:
		process = MagicMock()
		process.stdout = []
		process.wait.return_value = 2
		process.poll.return_value = 2

		with (
			patch.object(self.runner, "_build_command", return_value=["godot"]),
			patch.object(case_runner_module.subprocess, "Popen", return_value=process),
			patch.object(case_runner_module, "monotonic", side_effect=[10.0, 11.0, 12.0]),
		):
			result = self.runner.run()

		self.assertEqual(result.status, ResultStatus.FAILED)
		self.assertEqual(result.failure_reason, "Godot exited with code 2.")
		self.assertEqual(result.exit_code, 2)

	def test_process_timeout_terminates_then_kills_process(self) -> None:
		runner = CaseRunner(Path("."), self.test_script_path, process_timeout_seconds=5)
		process = MagicMock()
		process.stdout = []
		process.poll.return_value = None
		process.wait.side_effect = [
			case_runner_module.subprocess.TimeoutExpired("godot", 1),
			-9,
		]
		process.returncode = -9

		with (
			patch.object(runner, "_build_command", return_value=["godot"]),
			patch.object(case_runner_module.subprocess, "Popen", return_value=process),
			patch.object(case_runner_module, "_read_output"),
			patch.object(case_runner_module, "monotonic", side_effect=[10.0, 10.0, 15.0]),
			patch.object(case_runner_module.Queue, "get", side_effect=case_runner_module.Empty),
		):
			result = runner.run()

		self.assertEqual(result.status, ResultStatus.TIMED_OUT)
		self.assertEqual(result.duration_seconds, 5.0)
		self.assertEqual(result.failure_reason, "Godot process exceeded the 5.000s process timeout.")
		self.assertEqual(result.exit_code, -9)
		process.terminate.assert_called_once_with()
		process.kill.assert_called_once_with()

	def test_godot_timeout_returns_timed_out_result(self) -> None:
		process = MagicMock()
		process.stdout = (
			"[Integration Test Status] Test Timed Out\n"
			"ERROR: Integration test timed out after 5.000 seconds.\n",
		)[0].splitlines(keepends=True)
		process.wait.return_value = 124
		process.poll.return_value = 124

		with (
			patch.object(self.runner, "_build_command", return_value=["godot"]),
			patch.object(case_runner_module.subprocess, "Popen", return_value=process),
			patch.object(case_runner_module, "monotonic", side_effect=[10.0, 11.0, 12.0, 13.0, 15.0]),
		):
			result = self.runner.run()

		self.assertEqual(result.status, ResultStatus.TIMED_OUT)
		self.assertEqual(result.duration_seconds, 5.0)
		self.assertEqual(result.failure_reason, "ERROR: Integration test timed out after 5.000 seconds.")
		self.assertEqual(result.exit_code, 124)

	def test_rejects_non_positive_process_timeout(self) -> None:
		with self.assertRaisesRegex(ValueError, "must be greater than zero"):
			CaseRunner(Path("."), self.test_script_path, process_timeout_seconds=0)

	def test_rejects_non_positive_fixed_fps(self) -> None:
		with self.assertRaisesRegex(ValueError, "must be at least 1"):
			CaseRunner(Path("."), self.test_script_path, fixed_fps=0)

	def test_command_is_headless_by_default(self) -> None:
		with patch.object(case_runner_module, "find_godot_runner", return_value=Path("runner.gd")):
			command = self.runner._build_command()

		self.assertEqual(
			command[:6],
			["godot", "--headless", "--fixed-fps", "30", "--script", "runner.gd"],
		)

	def test_command_can_run_with_display(self) -> None:
		runner = CaseRunner(Path("."), self.test_script_path, headless=False)

		with patch.object(case_runner_module, "find_godot_runner", return_value=Path("runner.gd")):
			command = runner._build_command()

		self.assertNotIn("--headless", command)

	def test_command_includes_fixed_fps(self) -> None:
		runner = CaseRunner(Path("."), self.test_script_path, fixed_fps=60)

		with patch.object(case_runner_module, "find_godot_runner", return_value=Path("runner.gd")):
			command = runner._build_command()

		self.assertEqual(command[:6], ["godot", "--headless", "--fixed-fps", "60", "--script", "runner.gd"])


if __name__ == "__main__":
	unittest.main()
