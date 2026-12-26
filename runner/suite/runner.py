import argparse
import warnings
from collections.abc import Callable
from concurrent.futures import as_completed, ThreadPoolExecutor
from pathlib import Path
from time import monotonic
from typing import Iterable

from ..case.result import CaseResult
from ..case.runner import CaseRunner, DEFAULT_FIXED_FPS, DEFAULT_PROCESS_TIMEOUT_SECONDS
from ..discovery.discover_tests import discover_tests
from ..reporting.human_reporter import HumanReporter
from ..reporting.json_reporter import JsonReporter
from ..support.find_godot_project import find_godot_project
from .result import SuiteResult


class SuiteRunner:
	def __init__(
		self,
		godot_project_path: Path,
		test_script_paths: Iterable[Path],
		godot_executable_path: str = "godot",
		max_concurrent_cases: int = 4,
		headless: bool = True,
		on_case_completed: Callable[[CaseResult], None] | None = None,
		process_timeout_seconds: float = DEFAULT_PROCESS_TIMEOUT_SECONDS,
		fixed_fps: int = DEFAULT_FIXED_FPS,
	) -> None:
		if max_concurrent_cases < 1:
			raise ValueError("max_concurrent_cases must be at least 1.")
		if process_timeout_seconds <= 0:
			raise ValueError("process_timeout_seconds must be greater than zero.")
		if fixed_fps < 1:
			raise ValueError("fixed_fps must be at least 1.")
		if max_concurrent_cases > 1:
			warnings.warn(
				"Test user-data isolation is not implemented. Concurrent test results may be inconsistent.",
				RuntimeWarning,
				stacklevel=2,
			)

		self._godot_project_path = godot_project_path
		self._test_script_paths = tuple(test_script_paths)
		self._godot_executable_path = godot_executable_path
		self._max_concurrent_cases = max_concurrent_cases
		self._headless = headless
		self._on_case_completed = on_case_completed
		self._process_timeout_seconds = process_timeout_seconds
		self._fixed_fps = fixed_fps

	def run(self) -> SuiteResult:
		start_time = monotonic()

		case_results: list[CaseResult | None] = [None] * len(self._test_script_paths)

		with ThreadPoolExecutor(max_workers=self._max_concurrent_cases) as executor:
			future_indices = {
				executor.submit(self._run_case, test_script_path): index
				for index, test_script_path in enumerate(self._test_script_paths)
			}

			for future in as_completed(future_indices):
				index = future_indices[future]
				case_result = future.result()
				case_results[index] = case_result

				if self._on_case_completed is not None:
					self._on_case_completed(case_result)

		return SuiteResult.from_results(
			case_results=(result for result in case_results if result is not None),
			duration_seconds=monotonic() - start_time,
		)

	def _run_case(self, test_script_path: Path) -> CaseResult:
		return CaseRunner(
			godot_project_path=self._godot_project_path,
			relative_test_script_path=test_script_path,
			godot_executable_path=self._godot_executable_path,
			headless=self._headless,
			process_timeout_seconds=self._process_timeout_seconds,
			fixed_fps=self._fixed_fps,
		).run()


def main() -> None:
	parser = argparse.ArgumentParser(description="Run an integration test suite.")
	parser.add_argument(
		"--max-concurrent-cases",
		type=int,
		default=4,
		help="Maximum number of tests to run at once (default: 4).",
	)
	parser.add_argument(
		"--godot-executable",
		default="godot",
		help="Godot executable to use (default: godot).",
	)
	parser.add_argument(
		"--headless",
		action=argparse.BooleanOptionalAction,
		default=True,
		help="Run Godot without a display (default: enabled).",
	)
	parser.add_argument(
		"--human-report",
		type=Path,
		help="Write the completed human-readable report to this file.",
	)
	parser.add_argument(
		"--json-report",
		type=Path,
		help="Write the completed JSON report to this file.",
	)
	parser.add_argument(
		"--live-results",
		action=argparse.BooleanOptionalAction,
		default=True,
		help="Print each human-readable case result when it completes (default: enabled).",
	)
	parser.add_argument(
		"--fixed-fps",
		type=int,
		default=DEFAULT_FIXED_FPS,
		help=f"Run each Godot process at a fixed frame rate (default: {DEFAULT_FIXED_FPS}).",
	)
	parser.add_argument(
		"--process-timeout-seconds",
		type=float,
		default=DEFAULT_PROCESS_TIMEOUT_SECONDS,
		help=(
			"Maximum time to allow each Godot process to run "
			f"(default: {DEFAULT_PROCESS_TIMEOUT_SECONDS:g} seconds)."
		),
	)
	args = parser.parse_args()

	project_path = find_godot_project()
	test_script_paths = discover_tests(project_path)
	on_case_completed: Callable[[CaseResult], None] | None = None

	if args.live_results:
		on_case_completed = lambda case_result: print(
			HumanReporter.create_case_report(case_result),
			flush=True,
		)

	result = SuiteRunner(
		godot_project_path=project_path,
		test_script_paths=test_script_paths,
		godot_executable_path=args.godot_executable,
		max_concurrent_cases=args.max_concurrent_cases,
		headless=args.headless,
		on_case_completed=on_case_completed,
		process_timeout_seconds=args.process_timeout_seconds,
		fixed_fps=args.fixed_fps,
	).run()

	human_report = HumanReporter.create_report(result)

	if args.live_results:
		print(HumanReporter.create_summary(result), flush=True)

	if args.human_report is not None:
		args.human_report.write_text(f"{human_report}\n", encoding="utf-8")

	if args.json_report is not None:
		json_report = JsonReporter.create_report(result)
		args.json_report.write_text(f"{json_report}\n", encoding="utf-8")

	raise SystemExit(0 if result.passed else 1)


if __name__ == "__main__":
	main()
