# Folder Structure Improvements

The addon is organized by runtime responsibility rather than implementation language:

```text
integration_testing/
├── action.yml
├── godot/
├── runner/
├── ci/
├── tests/python/
└── docs/
```

- `godot/` contains code executed by Godot.
- `runner/` contains the Python orchestration package and its public module entry point.
- `ci/` contains CI-only Godot acquisition and result-validation helpers.
- `tests/python/` contains tests of the Python runner.
- `docs/` contains design notes and workflow documentation.

The composite action remains at the addon root so the directory can be consumed directly as a GitHub Action. The supported runner command is:

```bash
python -m addons.integration_testing.runner
```
