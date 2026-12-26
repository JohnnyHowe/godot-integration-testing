# Integration Test CI Workflow Plan

## Goal

Run the Godot integration test suite automatically for:

- Every push to the `dev` branch.
- Every pull request targeting the `dev` branch.
- Manual workflow dispatches when troubleshooting is required.

The workflow should provide useful live output, retain human-readable and JSON reports as artifacts, and reliably fail when tests cannot run or do not pass.

## Reference

This project currently has this set up for a different unit testing system.

See [.github/workflows/run-unit-tests.yaml](../../../../.github/workflows/run-unit-tests.yaml)

This is a good reference for how it should behave from a users perspective only.

## Requirements

- CI runs on Linux.
- Repository submodules are checked out recursively.
- The Godot project is imported before integration tests run.
- The Python suite runner is launched from the `godot/` project root with:

  ```powershell
  python -m addons.integration_testing.runner
  ```

- Integration tests run serially in CI until per-test `user://` isolation is implemented.
- Human-readable case results are printed as each case completes.
- A complete human-readable report and JSON report are written even when one or more test cases fail normally.
- Reports are uploaded with `actions/upload-artifact` whether tests pass or fail.
- Missing reports, missing exit-code state, runner failures, timeouts, and test failures all fail the workflow.
- The suite process exit code is the primary test success signal. The JSON report's top-level `passed` value is an additional integrity check.
- A suite that discovers zero integration tests must fail rather than produce a successful empty result.
- The workflow job retains an outer timeout as a final safeguard even though individual Godot processes have their own timeout.

## Work Required Before Enabling the Workflow

### 1. Reject Empty Test Suites

`SuiteResult.passed` currently uses `all()` over its case results. An empty collection therefore passes. This could hide a discovery or working-directory mistake in CI.

The suite runner should fail explicitly when discovery returns no integration tests. The failure should be visible in terminal output and should result in a nonzero process exit code.

### 2. Provide Python With a Real Godot Executable

How?

## Proposed Workflow

Suggested environment values:

```yaml
env:
  GODOT_VERSION: "4.6"
  GODOT_PROJECT_PATH: "godot"
  RESULTS_FILE_HUMAN: "${{ github.workspace }}/integration-test-results.txt"
  RESULTS_FILE_JSON: "${{ github.workspace }}/integration-test-results.json"
  TEST_EXIT_CODE: "${{ github.workspace }}/integration-test-exit-code.txt"
```

## Final Validation Rules

The final workflow step should fail if any of the following are true:

- The human-readable report does not exist.
- The JSON report does not exist.
- The exit-code file does not exist.
- The exit-code file cannot be parsed as an integer.
- The captured suite exit code is nonzero.
- The JSON cannot be parsed.
- The JSON top-level `passed` property is not `true`.
- The JSON reports zero test cases.

Checking both the process exit code and JSON content protects against a runner that exits incorrectly or writes an incomplete result.

## Artifact Contents

Upload one artifact named `integration-test-results` containing:

- `integration-test-results.txt`
- `integration-test-results.json`

Use `if-no-files-found: warn` on the upload step so the final validation step can provide the more specific failure message.

Raw per-case Godot logs are not currently retained and are outside the initial workflow scope.

## Failure and Timeout Behavior

Expected mappings are:

| Situation | Case status | Suite exit |
| --- | --- | --- |
| Godot reports pass | `passed` | Zero if every case passes |
| Godot reports its test timeout | `timed_out` | Nonzero |
| Python kills an overlong Godot process | `timed_out` | Nonzero |
| Godot reports a script error and exits | `failed` | Nonzero |
| Godot exits nonzero without a recognized status | `failed` | Nonzero |
| No tests are discovered | Suite error | Nonzero |
| Runner crashes before writing reports | No complete result | Nonzero through final validation |

The GitHub job timeout remains the last line of defense and should be larger than the maximum expected serial suite duration.

## Acceptance Criteria

The workflow is ready to enable when all of the following are true:

- An empty suite returns a nonzero exit code.
- Python launches the real Godot executable on `windows-latest`.
- A known passing integration test passes in the workflow environment.
- A deliberately timing-out test is classified as `timed_out` before Python's process timeout is reached.
- A Python process timeout terminates or kills Godot and returns a result.
- Live human output appears in the Actions log as cases complete.
- Human and JSON reports are uploaded for passing and normally failing suites.
- A passing suite produces a successful check.
- A failed or timed-out case produces a failed check.
- Missing or invalid reports produce a failed check.
- Pull requests targeting `dev` and pushes to `dev` trigger the workflow.

## Follow-Up Work

The following improvements are desirable but do not block the initial serial workflow:

- Implement isolated `user://` directories for each test case.
- Enable parallel test execution after isolation is verified.
- Capture and upload complete Godot logs for failed cases.
- Make test discovery order deterministic.
- Preserve partial reports when an unexpected Python exception occurs.
- Add automated end-to-end fixtures for pass, failure, Godot timeout, and Python process timeout behavior.
- Document local integration-test commands and CI troubleshooting in the addon README.
