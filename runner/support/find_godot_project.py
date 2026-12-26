from pathlib import Path

GODOT_PROJECT_FILE_NAME: str = "project.godot"


def find_godot_project() -> Path:
    this_path = Path(__file__)

    candidate_path = this_path
    while candidate_path.exists():
        if _is_project_root(candidate_path):
            return candidate_path
        candidate_path = candidate_path.parent

    raise FileNotFoundError(f"No {GODOT_PROJECT_FILE_NAME} found in any parent directories of runner.")


def _is_project_root(path: Path) -> None:
    if not path.exists():
        return False

    if not path.is_dir():
        return False

    project_file_path = path / GODOT_PROJECT_FILE_NAME
    return project_file_path.exists()


if __name__ == "__main__":
    print(find_godot_project())
