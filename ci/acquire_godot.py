import argparse
import os
from pathlib import Path
import platform
import shutil
import stat
import sys
import tempfile
import urllib.request
import zipfile


GODOT_RELEASES_URL = "https://github.com/godotengine/godot/releases/download"
SUPPORTED_ARCHITECTURE = "x86_64"


def acquire_godot(
	version: str,
	install_directory: Path,
	tag: str | None = None,
	force: bool = False,
) -> Path:
	_ensure_supported_platform()

	if not version.strip():
		raise ValueError("version must not be empty.")

	resolved_tag = tag.strip() if tag is not None else f"{version.strip()}-stable"
	if not resolved_tag:
		raise ValueError("tag must not be empty.")

	archive_name = f"Godot_v{resolved_tag}_linux.{SUPPORTED_ARCHITECTURE}.zip"
	executable_name = archive_name.removesuffix(".zip")
	install_directory = install_directory.resolve()
	executable_path = install_directory / resolved_tag / executable_name

	if executable_path.is_file() and not force:
		_make_executable(executable_path)
		return executable_path

	download_url = f"{GODOT_RELEASES_URL}/{resolved_tag}/{archive_name}"
	executable_path.parent.mkdir(parents=True, exist_ok=True)

	with tempfile.TemporaryDirectory(prefix="acquire-godot-", dir=install_directory) as temporary_directory:
		temporary_path = Path(temporary_directory)
		archive_path = temporary_path / archive_name
		extracted_executable_path = temporary_path / executable_name

		print(f"Downloading {download_url}", file=sys.stderr)
		_download(download_url, archive_path)
		_extract_executable(archive_path, executable_name, extracted_executable_path)
		_make_executable(extracted_executable_path)
		os.replace(extracted_executable_path, executable_path)

	return executable_path


def _ensure_supported_platform() -> None:
	if platform.system().lower() != "linux":
		raise RuntimeError("Godot acquisition currently supports Linux only.")

	architecture = platform.machine().lower()
	if architecture not in ("amd64", "x86_64"):
		raise RuntimeError(
			f"Unsupported Linux architecture \"{architecture}\". "
			f"Expected {SUPPORTED_ARCHITECTURE}."
		)


def _download(url: str, destination: Path) -> None:
	request = urllib.request.Request(url, headers={"User-Agent": "DwarfHold integration testing"})
	with (
		urllib.request.urlopen(request) as response,
		destination.open("wb") as destination_file,
	):
		shutil.copyfileobj(response, destination_file)


def _extract_executable(archive_path: Path, executable_name: str, destination: Path) -> None:
	with zipfile.ZipFile(archive_path, "r") as archive:
		matching_members = [
			member
			for member in archive.infolist()
			if not member.is_dir() and Path(member.filename).name == executable_name
		]

		if len(matching_members) != 1:
			raise RuntimeError(
				f"Expected one \"{executable_name}\" in the Godot archive, "
				f"found {len(matching_members)}."
			)

		with archive.open(matching_members[0]) as source, destination.open("wb") as target:
			shutil.copyfileobj(source, target)


def _make_executable(path: Path) -> None:
	path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description="Acquire a cached Godot executable for Linux integration tests."
	)
	parser.add_argument("--version", required=True, help="Godot version, such as 4.6 or 4.6.1.")
	parser.add_argument(
		"--install-directory",
		required=True,
		type=Path,
		help="Directory in which versioned Godot installations are stored.",
	)
	parser.add_argument(
		"--tag",
		help="Release tag override, such as 4.6-stable (default: <version>-stable).",
	)
	parser.add_argument(
		"--force",
		action="store_true",
		help="Download Godot even when the requested executable is already installed.",
	)
	return parser


def main() -> int:
	args = build_parser().parse_args()
	executable_path = acquire_godot(
		version=args.version,
		install_directory=args.install_directory,
		tag=args.tag,
		force=args.force,
	)
	print(executable_path)
	return 0


if __name__ == "__main__":
	try:
		raise SystemExit(main())
	except Exception as error:
		print(error, file=sys.stderr)
		raise SystemExit(1)
