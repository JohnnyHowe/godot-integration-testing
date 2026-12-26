# Integration Testing

Godot integration tests are executed in isolated Godot processes and orchestrated by a Python runner.

## Running Tests

Run commands from the Godot project root.

There are two entry points: suite runner (multiple tests) and case runner (single test).\
The follow two commands show those called with `--help` arg.

@nobones-art  notice the first line in each block. That's the command (excluding `$`)!

Running all tests in project:

```bash
$ python -m addons.integration_testing.runner.suite.runner --help
usage: python -m addons.integration_testing.runner.suite.runner [-h] [--max-concurrent-cases MAX_CONCURRENT_CASES]
                                                                [--godot-executable GODOT_EXECUTABLE]
                                                                [--headless | --no-headless] [--human-report HUMAN_REPORT]
                                                                [--json-report JSON_REPORT]
                                                                [--live-results | --no-live-results]
                                                                [--process-timeout-seconds PROCESS_TIMEOUT_SECONDS]

Run an integration test suite.

options:
  -h, --help            show this help message and exit
  --max-concurrent-cases MAX_CONCURRENT_CASES
                        Maximum number of tests to run at once (default: 4).
  --godot-executable GODOT_EXECUTABLE
                        Godot executable to use (default: godot).
  --headless, --no-headless
                        Run Godot without a display (default: enabled).
  --human-report HUMAN_REPORT
                        Write the completed human-readable report to this file.
  --json-report JSON_REPORT
                        Write the completed JSON report to this file.
  --live-results, --no-live-results
                        Print each human-readable case result when it completes (default: enabled).
  --process-timeout-seconds PROCESS_TIMEOUT_SECONDS
                        Maximum time to allow each Godot process to run (default: 120 seconds).
```

Running a specific test:

```bash
$ python -m addons.integration_testing.runner.case.runner --help
usage: python -m addons.integration_testing.runner.case.runner [-h] [--headless | --no-headless]
                                                               [--process-timeout-seconds PROCESS_TIMEOUT_SECONDS]
                                                               test_script_path

Run an integration test.

positional arguments:
  test_script_path      Must be relative to Godot project root.

options:
  -h, --help            show this help message and exit
  --headless, --no-headless
                        Run Godot without a display (default: enabled).
  --process-timeout-seconds PROCESS_TIMEOUT_SECONDS
                        Maximum time to allow the Godot process to run (default: 120 seconds).
```

###

## Structure

- `godot/` contains scripts executed by Godot.
- `runner/` contains the Python test orchestration package.
- `ci/` contains CI-only acquisition and validation helpers.
- `tests/python/` contains tests for the Python runner.
- `docs/` contains design and workflow documentation.
- `action.yml` defines the reusable GitHub composite action.

## Design Notes

- [CI workflow plan](./docs/ci-workflow-plan.md)
- [User-data isolation](./docs/user-data-isolation.md)
- [Folder-structure improvements](./docs/folder-structure-improvements.md)
