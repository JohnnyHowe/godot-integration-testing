import argparse
from collections.abc import Callable
from pathlib import Path
import shutil
import subprocess
import sys

from .case.result import CaseResult
from .case.runner import DEFAULT_FIXED_FPS, DEFAULT_PROCESS_TIMEOUT_SECONDS
from .discovery.discover_tests import discover_tests
from .reporting.human_reporter import HumanReporter
from .reporting.json_reporter import JsonReporter
from .suite.runner import SuiteRunner
from .support.find_godot_project import find_godot_project


DEFAULT_IMPORT_TIMEOUT_SECONDS = 300.0


def run_integration_tests(
	godot_executable: str | Path,
	project_path: Path,
	human_report_path: Path,
	json_report_path: Path,
	max_concurrent_cases: int = 1,
	process_timeout_seconds: float = DEFAULT_PROCESS_TIMEOUT_SECONDS,
	import_timeout_seconds: float = DEFAULT_IMPORT_TIMEOUT_SECONDS,
	headless: bool = True,
	live_results: bool = True,
	fixed_fps: int = DEFAULT_FIXED_FPS,
) -> int:
	godot_executable = _resolve_godot_executable(godot_executable)
	project_path = project_path.resolve()

	if not (project_path / "project.godot").is_file():
		raise FileNotFoundError(f'Godot project not found beneath: "{project_path}".')

	_import_project(
		godot_executable=godot_executable,
		project_path=project_path,
		timeout_seconds=import_timeout_seconds,
	)

	test_script_paths = tuple(discover_tests(project_path))
	if not test_script_paths:
		raise RuntimeError(f'No integration tests were discovered beneath "{project_path}".')

	on_case_completed: Callable[[CaseResult], None] | None = None
	if live_results:
		on_case_completed = lambda case_result: print(
			HumanReporter.create_case_report(case_result),
			flush=True,
		)

	result = SuiteRunner(
		godot_project_path=project_path,
		test_script_paths=test_script_paths,
		godot_executable_path=str(godot_executable),
		max_concurrent_cases=max_concurrent_cases,
		headless=headless,
		on_case_completed=on_case_completed,
		process_timeout_seconds=process_timeout_seconds,
		fixed_fps=fixed_fps,
	).run()

	if live_results:
		print(HumanReporter.create_summary(result), flush=True)

	_write_report(human_report_path, HumanReporter.create_report(result))
	_write_report(json_report_path, JsonReporter.create_report(result))
	return 0 if result.passed else 1


def _resolve_godot_executable(value: str | Path) -> Path:
	resolved_path = shutil.which(str(value))
	if resolved_path is None:
		raise FileNotFoundError(
			f'Godot executable "{value}" was not found or is not executable.'
		)

	return Path(resolved_path).resolve()


def _import_project(
	godot_executable: Path,
	project_path: Path,
	timeout_seconds: float,
) -> None:
	if timeout_seconds <= 0:
		raise ValueError("import_timeout_seconds must be greater than zero.")

	command = [
		str(godot_executable),
		"--headless",
		"--import",
		"--path",
		str(project_path),
	]

	try:
		completed_process = subprocess.run(command, timeout=timeout_seconds, check=False)
	except subprocess.TimeoutExpired as error:
		raise RuntimeError(
			f"Godot project import exceeded the {timeout_seconds:.3f}s timeout."
		) from error

	if completed_process.returncode != 0:
		raise RuntimeError(
			f"Godot project import exited with code {completed_process.returncode}."
		)


def _write_report(path: Path, report: str) -> None:
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(f"{report}\n", encoding="utf-8")


def _write_exit_code(path: Path, exit_code: int) -> None:
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(f"{exit_code}\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description="Import a Godot project and run its integration test suite."
	)
	parser.add_argument(
		"--godot-executable",
		default="godot",
		help='Godot executable path or command name (default: "godot").',
	)
	parser.add_argument(
		"--project-path",
		type=Path,
		help="Godot project root (default: discover it from the integration testing addon).",
	)
	parser.add_argument(
		"--human-report",
		required=True,
		type=Path,
		help="Path at which to write the human-readable report.",
	)
	parser.add_argument(
		"--json-report",
		required=True,
		type=Path,
		help="Path at which to write the JSON report.",
	)
	parser.add_argument(
		"--exit-code-file",
		required=True,
		type=Path,
		help="Path at which to record the script exit code.",
	)
	parser.add_argument(
		"--max-concurrent-cases",
		type=int,
		default=1,
		help="Maximum number of tests to run at once (default: 1).",
	)
	parser.add_argument(
		"--fixed-fps",
		type=int,
		default=DEFAULT_FIXED_FPS,
		help=f"Run each Godot test process at a fixed frame rate (default: {DEFAULT_FIXED_FPS}).",
	)
	parser.add_argument(
		"--process-timeout-seconds",
		type=float,
		default=DEFAULT_PROCESS_TIMEOUT_SECONDS,
		help=(
			"Maximum time to allow each Godot test process to run "
			f"(default: {DEFAULT_PROCESS_TIMEOUT_SECONDS:g} seconds)."
		),
	)
	parser.add_argument(
		"--import-timeout-seconds",
		type=float,
		default=DEFAULT_IMPORT_TIMEOUT_SECONDS,
		help=(
			"Maximum time to allow the Godot project import to run "
			f"(default: {DEFAULT_IMPORT_TIMEOUT_SECONDS:g} seconds)."
		),
	)
	parser.add_argument(
		"--headless",
		action=argparse.BooleanOptionalAction,
		default=True,
		help="Run integration test processes without a display (default: enabled).",
	)
	parser.add_argument(
		"--live-results",
		action=argparse.BooleanOptionalAction,
		default=True,
		help="Print each human-readable case result when it completes (default: enabled).",
	)
	return parser


def main() -> int:
	args = build_parser().parse_args()
	project_path = args.project_path or find_godot_project()
	exit_code = 1

	try:
		exit_code = run_integration_tests(
			godot_executable=args.godot_executable,
			project_path=project_path,
			human_report_path=args.human_report,
			json_report_path=args.json_report,
			max_concurrent_cases=args.max_concurrent_cases,
			process_timeout_seconds=args.process_timeout_seconds,
			import_timeout_seconds=args.import_timeout_seconds,
			headless=args.headless,
			live_results=args.live_results,
			fixed_fps=args.fixed_fps,
		)
	except Exception as error:
		print(error, file=sys.stderr)

	try:
		_write_exit_code(args.exit_code_file, exit_code)
	except Exception as error:
		print(f"Unable to write exit-code file: {error}", file=sys.stderr)
		return 1

	return exit_code


if __name__ == "__main__":
	raise SystemExit(main())
