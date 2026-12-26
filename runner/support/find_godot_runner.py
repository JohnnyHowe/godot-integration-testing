from pathlib import Path


def find_godot_runner() -> Path:
	return Path(__file__).resolve().parents[2] / "godot/runner/runner.gd"


if __name__ == "__main__":
	print(find_godot_runner())
