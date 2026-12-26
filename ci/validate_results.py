import argparse
import json
from pathlib import Path
import sys
from typing import Any


def validate_results(
	human_report_path: Path,
	json_report_path: Path,
	exit_code_path: Path,
) -> list[str]:
	errors: list[str] = []

	for description, path in (
		("Human-readable report", human_report_path),
		("JSON report", json_report_path),
		("Exit-code file", exit_code_path),
	):
		if not path.is_file():
			errors.append(f'{description} was not created: "{path}".')

	if not exit_code_path.is_file() or not json_report_path.is_file():
		return errors

	_validate_exit_code(exit_code_path, errors)
	_validate_json_report(json_report_path, errors)
	return errors


def _validate_exit_code(path: Path, errors: list[str]) -> None:
	try:
		exit_code = int(path.read_text(encoding="utf-8").strip())
	except (OSError, ValueError) as error:
		errors.append(f'Unable to read a valid integer exit code from "{path}": {error}')
		return

	if exit_code != 0:
		errors.append(f"Integration test runner exited with code {exit_code}.")


def _validate_json_report(path: Path, errors: list[str]) -> None:
	try:
		report = json.loads(path.read_text(encoding="utf-8"))
	except (OSError, json.JSONDecodeError) as error:
		errors.append(f'Unable to read a valid JSON report from "{path}": {error}')
		return

	if not isinstance(report, dict):
		errors.append("JSON report root must be an object.")
		return

	if report.get("passed") is not True:
		errors.append('JSON report property "passed" is not true.')

	_validate_case_count(report, errors)


def _validate_case_count(report: dict[str, Any], errors: list[str]) -> None:
	cases = report.get("cases")
	if not isinstance(cases, list):
		errors.append('JSON report property "cases" must be an array.')
		return

	if not cases:
		errors.append("JSON report contains zero test cases.")

	summary = report.get("summary")
	if not isinstance(summary, dict):
		errors.append('JSON report property "summary" must be an object.')
		return

	total = summary.get("total")
	if not isinstance(total, int) or isinstance(total, bool):
		errors.append('JSON report property "summary.total" must be an integer.')
		return

	if total != len(cases):
		errors.append(
			f'JSON report property "summary.total" is {total}, '
			f"but the report contains {len(cases)} cases."
		)


def build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description="Validate integration test reports and the runner exit code."
	)
	parser.add_argument(
		"--human-report",
		required=True,
		type=Path,
		help="Path to the human-readable integration test report.",
	)
	parser.add_argument(
		"--json-report",
		required=True,
		type=Path,
		help="Path to the JSON integration test report.",
	)
	parser.add_argument(
		"--exit-code-file",
		required=True,
		type=Path,
		help="Path to the file containing the integration test runner exit code.",
	)
	return parser


def main() -> int:
	args = build_parser().parse_args()
	errors = validate_results(
		human_report_path=args.human_report,
		json_report_path=args.json_report,
		exit_code_path=args.exit_code_file,
	)

	for error in errors:
		print(f"ERROR: {error}", file=sys.stderr)

	if errors:
		return 1

	print("Integration test results are valid.")
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
