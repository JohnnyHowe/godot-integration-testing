import argparse
from pathlib import Path
from typing import Iterator


def discover_tests(search_root: Path = Path("./"), test_script_suffix: str = ".integration_test.gd") -> Iterator[Path]:
	"""
	Recursively find test scripts beneath ``search_root``.

	A test script is any file whose name ends with ``test_script_suffix``.
	Yielded paths are relative to ``search_root`` and their order is not guaranteed.
	``search_root`` must be an existing directory.

	Args:
		search_root: Directory from which discovery starts.
		test_script_suffix: Case-sensitive suffix used to identify test files.

	Yields:
		Paths to matching test scripts, relative to ``search_root``.
	"""
	if not search_root.exists():
		raise FileNotFoundError(f"\"{search_root}\" does not exist! Cannot search for test scripts.")

	for test_path in _discover_tests_recursive(search_root, test_script_suffix):
		yield test_path.relative_to(search_root)


def _discover_tests_recursive(search_root: Path = Path("./"), test_script_suffix: str = ".integration_test.gd") -> Iterator[Path]:
	for directory_item in search_root.iterdir():

		if _is_test_file(directory_item, test_script_suffix):
			yield directory_item

		elif _is_directory_to_search_in(directory_item):
			yield from _discover_tests_recursive(directory_item, test_script_suffix)


def _is_test_file(path: Path, test_script_suffix: str) -> bool:
	return path.is_file() and str(path).endswith(test_script_suffix)


def _is_directory_to_search_in(path: Path) -> bool:
	return path.is_dir() and not str(path.name).startswith(".")


def main() -> None:
	parser = argparse.ArgumentParser(description="Discover integration tests. Excludes folders beginning with a period.")
	parser.add_argument(
		"--search-root",
		type=Path,
		default=Path("./"),
		help="Directory to recursively search (default: current directory).",
	)
	parser.add_argument(
		"--test-script-suffix",
		default=".integration_test.gd",
		help="Case-sensitive suffix identifying test scripts.",
	)
	args = parser.parse_args()

	for file_path in discover_tests(args.search_root, args.test_script_suffix):
		print(file_path)


if __name__ == "__main__":
	main()
